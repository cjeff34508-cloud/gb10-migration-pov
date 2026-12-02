"""Check the GPU embedder (vLLM) against the CPU embedder on a sample of real chunks: same model, same vectors?

python scripts/compare_embedders.py [--n 300]      # needs deploy/embed-gpu/start-bge-m3.sh running
"""

from __future__ import annotations

import argparse
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from atlas.knowledge import docs, embed  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=300)
    a = ap.parse_args()
    chunks = [c.text for d in docs.halcyon_docs() + docs.public_docs() for c in docs.chunk(d)]
    sample = random.Random(7).sample(chunks, min(a.n, len(chunks)))
    t = time.monotonic()
    g = embed.VllmBgeM3().encode(sample)
    tg = time.monotonic() - t
    cpu = embed.BgeM3(workers=1)
    t = time.monotonic()
    c = cpu.model.encode(sample, batch_size=16, normalize_embeddings=True).tolist()
    tc = time.monotonic() - t
    cos = sorted(sum(x * y for x, y in zip(u, v, strict=True)) for u, v in zip(g, c, strict=True))
    print(
        f"{len(sample)} chunks · GPU {len(sample) / tg:.1f} chunks/s · CPU (1 process) {len(sample) / tc:.1f} chunks/s"
    )
    print(f"cosine GPU vs CPU: min {cos[0]:.4f} · p5 {cos[len(cos) // 20]:.4f} · median {cos[len(cos) // 2]:.4f}")
    ok = cos[len(cos) // 20] >= 0.99
    print("EQUIVALENT" if ok else "NOT EQUIVALENT: do not mix GPU and CPU vectors in one index")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
