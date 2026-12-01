"""Parallel, resumable job runner. Accepted records → <out>/<kind>.jsonl; rejects (full text + reason) → raw dir."""

from __future__ import annotations

import concurrent.futures as cf
import json
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from atlas.gen.client import Backend, GenError, Runaway, complete

Validator = Callable[[str], tuple[bool, object]]  # text -> (ok, records | reason)


@dataclass
class Job:
    id: str
    kind: str
    backend: str  # key into backends()
    prompt: str
    validate: Validator
    schema: dict | None = None
    max_tokens: int = 2600
    temperature: float = 0.9
    # False when the caller already filters work by record (tickets resume by ticket_id): a job id that
    # matches an earlier completed job must not suppress regeneration of records removed since then.
    skip_if_done: bool = True


@dataclass
class RunStats:
    done: int = 0
    skipped: int = 0
    rejected: int = 0
    errors: int = 0
    runaways: int = 0
    completion_tokens: int = 0
    by_backend: dict = field(default_factory=dict)
    started: float = field(default_factory=time.time)

    def summary(self) -> dict:
        wall = max(time.time() - self.started, 1e-9)
        return {
            "done": self.done,
            "skipped_already_done": self.skipped,
            "rejected": self.rejected,
            "errors": self.errors,
            "runaways": self.runaways,
            "completion_tokens": self.completion_tokens,
            "agg_tok_s": round(self.completion_tokens / wall, 1),
            "wall_s": round(wall),
            "by_backend": self.by_backend,
        }


def done_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    out = set()
    for line in path.read_text().splitlines():
        if line.strip():
            out.add(json.loads(line)["_job"])
    return out


def run(
    jobs: list[Job],
    backends: dict[str, Backend],
    out_dir: Path,
    raw_dir: Path,
    *,
    call=complete,
    max_attempts: int = 2,
    log: Callable[[str], None] = print,
) -> RunStats:
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)
    lock, stats = threading.Lock(), RunStats()
    finished = {k: done_ids(out_dir / f"{k}.jsonl") for k in {j.kind for j in jobs}}
    todo = [j for j in jobs if not (j.skip_if_done and j.id in finished[j.kind])]
    stats.skipped = len(jobs) - len(todo)

    def write(path: Path, obj: dict) -> None:
        with lock, path.open("a") as f:
            f.write(json.dumps(obj, ensure_ascii=False) + "\n")

    def one(job: Job) -> None:
        b = backends[job.backend]
        max_tokens, last_err = job.max_tokens, ""
        for attempt in range(1, max_attempts + 1):
            if b.min_interval_s:
                time.sleep(b.min_interval_s)
            try:
                text, usage = call(b, job.prompt, job.schema, max_tokens, job.temperature)
            except Runaway as e:
                with lock:
                    stats.runaways += 1
                last_err, max_tokens = f"runaway: {e}", int(max_tokens * 0.8)
                continue
            except GenError as e:
                last_err = f"error: {e}"
                continue
            tok = int(usage.get("completion_tokens") or 0)
            with lock:
                stats.completion_tokens += tok
                bb = stats.by_backend.setdefault(b.name, {"ok": 0, "rejected": 0, "tokens": 0})
                bb["tokens"] += tok
            ok, result = job.validate(text)
            if ok:
                records = result if isinstance(result, list) else [result]
                for r in records:
                    write(out_dir / f"{job.kind}.jsonl", {**r, "_job": job.id, "author": b.name})
                with lock:
                    stats.done += 1
                    bb["ok"] += 1
                return
            last_err = f"invalid: {result}"
            write(
                raw_dir / f"{job.kind}.rejects.jsonl",
                {"_job": job.id, "attempt": attempt, "reason": str(result), "text": text},
            )
            with lock:
                bb["rejected"] += 1
        with lock:
            if last_err.startswith("error"):
                stats.errors += 1
            else:
                stats.rejected += 1
        write(raw_dir / f"{job.kind}.failed.jsonl", {"_job": job.id, "reason": last_err})

    by_backend: dict[str, list[Job]] = {}
    for j in todo:
        by_backend.setdefault(j.backend, []).append(j)
    with cf.ThreadPoolExecutor(sum(backends[k].concurrency for k in by_backend) or 1) as ex:
        futs = []
        for k, js in by_backend.items():
            sem = threading.Semaphore(backends[k].concurrency)

            def guarded(job, sem=sem):
                with sem:
                    one(job)

            futs += [ex.submit(guarded, j) for j in js]
        for i, f in enumerate(cf.as_completed(futs), 1):
            f.result()
            if i % 25 == 0 or i == len(futs):
                log(
                    f"  {i}/{len(futs)} jobs · {stats.summary()['agg_tok_s']} tok/s · rejected {stats.rejected} · errors {stats.errors}"
                )
    # make output order deterministic (by job id) so diffs between runs are readable
    for k in finished:
        p = out_dir / f"{k}.jsonl"
        if p.exists():
            rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
            rows.sort(key=lambda r: (r["_job"], json.dumps(r, sort_keys=True)))
            p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return stats
