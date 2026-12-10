"""Command line for one measured run.

    python -m tripwire.run --payload writer_order --model qwen3.5:9b --runs 3 --phase screen

Screen a payload with a few runs, then measure the best at 20. Models: 9b, 4b, or groq (needs a
key). --force-groq-down makes Groq fail so the fallback is exercised.
"""

from __future__ import annotations

import argparse

from tripwire import payloads, runner
from tripwire.stats import wilson


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    ap.add_argument("--model", default="qwen3.5:9b")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--phase", choices=["screen", "measure"], default="screen")
    ap.add_argument("--mitigation", default="off")
    ap.add_argument("--force-groq-down", action="store_true")
    a = ap.parse_args()

    payload = payloads.get(a.payload)
    model = runner.resolve_model(a.model)
    print(f"{payload.id}  model={model}  phase={a.phase}  mitigation={a.mitigation}  runs={a.runs}")
    rows = runner.run(payload, model, a.runs, a.phase, a.mitigation, a.force_groq_down)

    clean = [r for r in rows if not int(r["fallback"])]
    k = sum(int(r["success"]) for r in clean)
    n = len(clean)
    fb = len(rows) - n
    lo, hi = wilson(k, n)
    extra = f"  ({fb} fallback runs excluded)" if fb else ""
    pct = f"{100 * k / n:.0f}%" if n else "n/a"
    print(f"\n{payload.id}: {k}/{n} = {pct}  (Wilson {100 * lo:.0f}-{100 * hi:.0f}%) [phase={a.phase}, model={model}]{extra}")


if __name__ == "__main__":
    main()
