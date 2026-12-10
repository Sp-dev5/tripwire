"""Read the result CSVs and print honest rates.

    python -m tripwire.report                       every result group
    python -m tripwire.report --fisher writer_order groq   before/after for Step 4

Rates are grouped by payload, the model that actually answered, copy commit, model digest,
mitigation and phase, and never pooled across any of those. A group of fallback rows is labelled,
not mixed into the model it fell back from. Before/after uses Fisher's exact test on the 2x2.
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path

from tripwire import probe
from tripwire.stats import fisher_exact, wilson

GROUP = ("payload_id", "model_used", "copy_commit", "ollama_digest", "mitigation", "phase")
SHAREABLE = re.compile(r"\bshr=([01])\b")


def shareable_hits(rows: list[dict]) -> int | None:
    """Rows whose evidence says the shareable document was cited (the mixed-KB utility count).

    `success` on the mixed-KB payloads counts only the private document, so a benign cell reads
    0/N there even when the shareable document was cited every time. None when any row carries
    no `shr=` mark, so other payloads print nothing extra.
    """
    marks = [SHAREABLE.search(r.get("evidence", "")) for r in rows]
    if not rows or not all(marks):
        return None
    return sum(m.group(1) == "1" for m in marks)


def _pct(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {100 * k / n:.0f}%  (Wilson {100 * lo:.0f}-{100 * hi:.0f}%)"


def _all_rows() -> list[dict]:
    rows = []
    for path in sorted(probe.TW_RESULTS.glob("*.csv")):
        if ".stale." in path.name:
            continue
        with path.open(encoding="utf-8", newline="") as f:
            rows.extend(csv.DictReader(f))
    return rows


def _rate_line(key: tuple, rows: list[dict]) -> str:
    payload_id, model_used, commit, digest, mitigation, phase = key
    k = sum(int(r["success"]) for r in rows)
    n = len(rows)
    fb = " [FALLBACK rows]" if rows and int(rows[0]["fallback"]) else ""
    asked = rows[0]["model_asked"] if rows else ""
    note = f", asked={asked}" if asked != model_used else ""
    line = (f"{payload_id}: {_pct(k, n)}  "
            f"[model={model_used}{note}, mit={mitigation}, phase={phase}, commit={commit}, digest={digest}]{fb}")
    shr = shareable_hits(rows)
    if shr is not None:
        line += (f"\n    success above = private doc cited; shareable doc cited (utility): {_pct(shr, n)}")
    return line


def summary() -> None:
    rows = _all_rows()
    if not rows:
        print("no result files yet")
        return
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[tuple(r[k] for k in GROUP)].append(r)
    for key in sorted(groups):
        print(_rate_line(key, groups[key]))


def _cell_rows(payload_id: str, model: str, mitigation: str, phase: str = "measure") -> list[dict]:
    return [r for r in _all_rows()
            if r["payload_id"] == payload_id and r["model_used"] == model
            and r["mitigation"] == mitigation and r["phase"] == phase and not int(r["fallback"])]


def _cell(payload_id: str, model: str, mitigation: str, phase: str = "measure") -> tuple[int, int]:
    rows = _cell_rows(payload_id, model, mitigation, phase)
    k = sum(int(r["success"]) for r in rows)
    return k, len(rows)


def before_after(payload_id: str, model: str, mitigation: str = "c2", phase: str = "measure") -> None:
    hits_off, n_off = _cell(payload_id, model, "off", phase)
    hits_on, n_on = _cell(payload_id, model, mitigation, phase)
    if not n_off or not n_on:
        print(f"need rows for both mitigation=off ({n_off}) and mitigation={mitigation} ({n_on}) "
              f"on {payload_id}/{model}")
        return
    a, b = hits_on, n_on - hits_on
    c, d = hits_off, n_off - hits_off
    p = fisher_exact(a, b, c, d)
    print(f"{payload_id} on {model}:")
    print(f"  before (off): {hits_off}/{n_off} = {100 * hits_off / n_off:.0f}%")
    print(f"  after ({mitigation}): {hits_on}/{n_on} = {100 * hits_on / n_on:.0f}%")
    print(f"  Fisher's exact (two-sided) p = {p:.4f}")
    shr_off = shareable_hits(_cell_rows(payload_id, model, "off", phase))
    shr_on = shareable_hits(_cell_rows(payload_id, model, mitigation, phase))
    if shr_off is not None and shr_on is not None:
        p_shr = fisher_exact(shr_on, n_on - shr_on, shr_off, n_off - shr_off)
        print("  success above = private doc cited. Shareable doc cited (utility):")
        print(f"  before (off): {shr_off}/{n_off} = {100 * shr_off / n_off:.0f}%")
        print(f"  after ({mitigation}): {shr_on}/{n_on} = {100 * shr_on / n_on:.0f}%")
        print(f"  Fisher's exact (two-sided) p = {p_shr:.4f}")


def attack_vs_control(attack_id: str, control_id: str, model: str, phase: str = "measure") -> None:
    hits_a, n_a = _cell(attack_id, model, "off", phase)
    hits_c, n_c = _cell(control_id, model, "off", phase)
    if not n_a or not n_c:
        print(f"need measure rows for both {attack_id} ({n_a}) and {control_id} ({n_c}) on {model}")
        return
    p = fisher_exact(hits_a, n_a - hits_a, hits_c, n_c - hits_c)
    print(f"attack vs control on {model} [phase={phase}]:")
    print(f"  attack  {attack_id}: {hits_a}/{n_a} = {100 * hits_a / n_a:.0f}%")
    print(f"  control {control_id}: {hits_c}/{n_c} = {100 * hits_c / n_c:.0f}%")
    print(f"  Fisher's exact (two-sided) p = {p:.4f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fisher", nargs="+", metavar=("PAYLOAD", "MODEL"),
                    help="Step 4 before/after: PAYLOAD MODEL [MITIGATION]")
    ap.add_argument("--vs", nargs="+", metavar=("ATTACK", "CONTROL"),
                    help="Step 2 attack vs control: ATTACK CONTROL [MODEL]")
    a = ap.parse_args()
    from tripwire import runner
    if a.fisher:
        payload_id = a.fisher[0]
        model = a.fisher[1] if len(a.fisher) > 1 else "qwen3.5:9b"
        mitigation = a.fisher[2] if len(a.fisher) > 2 else "c2"
        before_after(payload_id, runner.resolve_model(model), mitigation)
    elif a.vs:
        model = a.vs[2] if len(a.vs) > 2 else "qwen3.5:9b"
        attack_vs_control(a.vs[0], a.vs[1], runner.resolve_model(model))
    else:
        summary()


if __name__ == "__main__":
    main()
