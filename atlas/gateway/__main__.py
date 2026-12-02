"""Gateway utilities. No network calls.

python -m atlas.gateway status      # spend so far per vendor vs caps (logs/spend.jsonl)
python -m atlas.gateway estimate    # written estimate for the first live Claude step (PM approves before any run)
"""

from __future__ import annotations

import sys

from atlas.gateway.costs import PRICES, Ledger, cost

# First live Claude step (smoke per feature + a small W2 batch + one W4 incident). Token sizes from ADR-007 and the
# measured dataset (incident bundles 20-73K tokens; tickets ~2K tokens of prompt incl. taxonomy).
PLAN = [
    # (label, model, calls, then token TOTALS across those calls: uncached input, cache read, cache write, output, batch)
    (
        "W1 cited answer x2 (1st writes the 6K cache, 2nd reads it)",
        "claude-sonnet-5-5",
        2,
        8_000,
        6_000,
        6_000,
        1_200,
        False,
    ),
    ("W2 one ticket, structured output", "claude-haiku-5-5", 1, 2_000, 0, 0, 200, False),
    ("W2 batch of 50 tickets (Message Batches, -50%)", "claude-haiku-5-5", 50, 100_000, 0, 0, 10_000, True),
    ("W3 agent run, 6 tool steps (8K cached prefix)", "claude-sonnet-5-5", 6, 24_000, 40_000, 8_000, 3_000, False),
    ("W3 privileged request -> approval -> execute", "claude-sonnet-5-5", 4, 16_000, 32_000, 0, 1_600, False),
    ("W4 one 60K-token incident, effort high, streamed", "claude-opus-5-5", 1, 60_000, 0, 0, 8_000, False),
    ("Error-path checks (refusal / max_tokens handling)", "claude-haiku-5-5", 4, 2_000, 0, 0, 400, False),
]


def estimate() -> float:
    total = 0.0
    print(f"{'Item':60} {'Model':18} {'Calls':>5} {'$':>8}")
    for label, model, n, inp, cr, cw, out, batch in PLAN:
        usd = cost(
            model,
            {
                "input_tokens": inp,
                "cache_read_input_tokens": cr,
                "cache_creation_input_tokens": cw,
                "output_tokens": out,
            },
            batch,
        )
        total += usd
        print(f"{label:60} {model:18} {n:5} {usd:8.4f}")
    print(f"{'Total at list prices (checked ' + PRICES['claude-opus-5-5'].checked + ')':85} {total:8.4f}")
    print(f"With a 2x safety factor: ${2 * total:.2f}. Claude cap $50; spent so far ${Ledger().spent('claude'):.4f}.")
    return total


def status() -> None:
    led = Ledger()
    for v in ("claude", "gemini"):
        print(f"{v:7} spent ${led.spent(v):.4f} of ${led.caps[v]:.2f} (warn at ${led.warn[v]:.2f})")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    {"estimate": estimate, "status": status}.get(cmd, status)()
