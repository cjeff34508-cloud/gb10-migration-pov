"""Embedders. `BgeM3` is the real one (CPU, 1024-d, multilingual); `HashEmbedder` is a deterministic stand-in for tests."""

from __future__ import annotations

import hashlib
import math
import os
import re
from pathlib import Path

DIM = 1024


class HashEmbedder:
    """Bag-of-words hashing into DIM buckets, L2-normalised. No model, no network: tests and CI only."""

    name = "hash-1024"
    dim = DIM

    def encode(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            v = [0.0] * DIM
            for w in re.findall(r"\w+", t.lower()):
                h = int.from_bytes(hashlib.blake2b(w.encode(), digest_size=4).digest(), "big")
                v[h % DIM] += 1.0 if h & 1 else -1.0
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / n for x in v])
        return out


def _load(threads: int):
    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(threads)
    cache = Path(os.environ.get("MODELS_DIR", Path.home() / "models" / "hf"))
    # bf16 on the Grace CPU: 1.5x faster than fp32, vectors within cosine 0.998 (measured 2026-12-01).
    dtype = torch.bfloat16 if os.environ.get("ATLAS_EMBED_DTYPE", "bf16") == "bf16" else torch.float32
    m = SentenceTransformer(BgeM3.name, device="cpu", cache_folder=str(cache), model_kwargs={"dtype": dtype})
    m.max_seq_length = 512  # chunks are <= ~300 words
    return m


_WORKER = None


def _worker_init(threads: int) -> None:
    global _WORKER
    _WORKER = _load(threads)


def _worker_encode(texts: list[str]):
    return _WORKER.encode(texts, batch_size=16, normalize_embeddings=True, show_progress_bar=False)


class BgeM3:
    """BAAI/bge-m3 dense vectors via sentence-transformers on CPU. Weights cached under MODELS_DIR (ADR-002).

    Large jobs (>= PARALLEL_MIN texts, e.g. a full re-index) are split across WORKERS processes of THREADS threads:
    3 x 6 was 1.8x faster than one 18-thread process on the 20-core Grace CPU (measured 2026-12-01)."""

    name = "BAAI/bge-m3"
    dim = DIM
    PARALLEL_MIN = 256

    def __init__(self, workers: int | None = None, threads: int | None = None):
        cores = os.cpu_count() or 4
        self.workers = workers or int(os.environ.get("ATLAS_EMBED_WORKERS", "3"))
        self.threads = threads or max(1, (cores - 2) // self.workers)
        self.model = _load(max(1, cores - 2))
        self._pool = None

    def encode(self, texts: list[str]) -> list[list[float]]:
        if len(texts) < self.PARALLEL_MIN or self.workers < 2:
            return self.model.encode(texts, batch_size=16, normalize_embeddings=True, show_progress_bar=False).tolist()
        if self._pool is None:
            import multiprocessing as mp

            self._pool = mp.get_context("spawn").Pool(self.workers, _worker_init, (self.threads,))
        # Length-sorted slices of 64 keep padding low; imap preserves order.
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
        slices = [[texts[i] for i in order[k : k + 64]] for k in range(0, len(order), 64)]
        out: list = [None] * len(texts)
        pos = 0
        for vecs in self._pool.imap(_worker_encode, slices):
            for v in vecs:
                out[order[pos]] = v.tolist()
                pos += 1
        return out


class VllmBgeM3:
    """The same BAAI/bge-m3 served on the GPU by vLLM (`deploy/embed-gpu/start-bge-m3.sh`, OpenAI /v1/embeddings).

    Used for full re-indexes in a window when no LLM holds the GPU (ADR-014). Vectors match the CPU embedder
    (checked by `scripts/compare_embedders.py`), so both may write to and query the same index."""

    name = "BAAI/bge-m3"
    dim = DIM

    def __init__(self, url: str | None = None, batch: int = 64, concurrency: int = 4):
        self.url = url or os.environ.get("ATLAS_EMBED_URL", "http://127.0.0.1:8712/v1/embeddings")
        self.batch, self.concurrency = batch, concurrency

    def _post(self, texts: list[str]) -> list[list[float]]:
        import json
        import urllib.request

        body = json.dumps({"model": "bge-m3", "input": texts, "truncate_prompt_tokens": 512}).encode()
        req = urllib.request.Request(self.url, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            data = json.loads(r.read())["data"]
        out = []
        for d in sorted(data, key=lambda d: d["index"]):
            v = d["embedding"]
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / n for x in v])
        return out

    def encode(self, texts: list[str]) -> list[list[float]]:
        from concurrent.futures import ThreadPoolExecutor

        parts = [texts[i : i + self.batch] for i in range(0, len(texts), self.batch)]
        with ThreadPoolExecutor(self.concurrency) as ex:
            return [v for part in ex.map(self._post, parts) for v in part]


def get(name: str | None = None):
    name = name or os.environ.get("ATLAS_EMBEDDER", "bge-m3")
    return {"hash": HashEmbedder, "bge-m3-gpu": VllmBgeM3}.get(name, BgeM3)()
