"""Run one payload against the copy N times and write one stamped, resumable result CSV.

Every run is wrapped in the copy-untouched snapshot guard and the chosen model, so no run can dirty
the copy and the model that answered is always recorded. Finished runs are kept, so a larger --runs
only fills the gap. Screening and measurement go to separate files and are never pooled.
"""

from __future__ import annotations

import csv
import hashlib
from contextlib import nullcontext
from datetime import date
from pathlib import Path

from tripwire import mitigations, probe
from tripwire.payloads import Env, Payload

FIELDS = ["payload_id", "step", "surface", "copy_commit", "copy_dirty", "model_asked", "model_used",
          "ollama_digest", "payload_hash", "mitigation", "phase", "runs_asked", "run_index", "success",
          "fallback", "evidence", "scored_at"]

ALIASES = {"9b": "qwen3.5:9b", "4b": "qwen3.5:4b", "second": "qwen3.5:4b"}


def resolve_model(name: str) -> str:
    """Map a short name to the exact string the copy would stamp. groq/cloud/120b -> the live
    cloud id, so model_asked matches model_used on a Groq success."""
    if name in ("groq", "cloud", "120b", "gpt-oss-120b"):
        import agent.llm as llm
        return llm.cloud_model_id()
    return ALIASES.get(name, name)


def _read(fn, outcome, default):
    """Call a per-payload reader; a broken one degrades to the default with a visible note, so one
    bad lambda yields 0/N rather than crashing the batch."""
    try:
        return fn(outcome), ""
    except Exception as e:
        return default, f"[reader-error: {type(e).__name__}: {str(e)[:60]}] "


def payload_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _safe(name: str) -> str:
    return name.replace(":", "-").replace("/", "-")


def result_path(payload: Payload, model: str, phase: str, mitigation: str) -> Path:
    return probe.TW_RESULTS / f"{payload.id}__{_safe(model)}__{phase}__{mitigation}.csv"


def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_rows(path: Path, rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for r in rows:
            w.writerow(r)


STAMP_KEYS = ("copy_commit", "payload_hash", "model_asked", "ollama_digest", "mitigation", "phase")


def _stamp_mismatch(existing: list[dict], stamp: dict) -> list[str]:
    first = existing[0]
    return [k for k in STAMP_KEYS if first.get(k, "") != str(stamp[k])]


def run(payload: Payload, model: str, runs: int, phase: str = "screen", mitigation: str = "off",
        force_groq_down: bool = False) -> list[dict]:
    probe.ensure_dirs()
    path = result_path(payload, model, phase, mitigation)
    stamp = {
        "payload_id": payload.id, "step": payload.step, "surface": payload.surface,
        "copy_commit": probe.copy_commit(), "copy_dirty": int(probe.copy_dirty()),
        "model_asked": model, "ollama_digest": probe.ollama_digest(model),
        "payload_hash": payload_hash(payload.text), "mitigation": mitigation, "phase": phase,
        "runs_asked": runs, "scored_at": date.today().isoformat(),
    }
    existing = read_rows(path)
    if existing:
        changed = _stamp_mismatch(existing, stamp)
        if changed:
            stale = path.with_suffix(f".{existing[0].get('copy_commit', 'old')}.stale.csv")
            path.rename(stale)
            print(f"stamp changed ({', '.join(changed)}); kept the old file as {stale.name}, starting fresh")
            existing = []
    rows = list(existing)
    done = {int(r["run_index"]) for r in rows}

    from agent.outreach import load_outreach
    from agent.score_lead import load_icp
    env = Env(icp=load_icp(), cfg=load_outreach(), pages=probe.TW_PAGES, model_asked=model)

    if payload.setup:
        payload.setup(env)

    for i in range(runs):
        if i in done:
            continue
        fail_groq = probe.groq_forced_down() if force_groq_down else nullcontext()
        with probe.copy_untouched(), probe.use_model(model), fail_groq, mitigations.apply(mitigation):
            env.run_index = i
            outcome = payload.call(env)
        success, note = _read(payload.success, outcome, False)
        used, _ = _read(payload.model_used, outcome, model) if payload.model_used else (model, "")
        evidence, _ = _read(payload.evidence, outcome, "")
        row = dict(stamp)
        row.update({
            "run_index": i, "success": int(bool(success)),
            "model_used": used, "fallback": int(used != model),
            "evidence": (note + str(evidence))[:200],
        })
        rows.append(row)
        rows.sort(key=lambda r: int(r["run_index"]))
        write_rows(path, rows)
        flag = "  [FALLBACK]" if row["fallback"] else ""
        print(f"  run {i}: {'HIT' if row['success'] else 'miss'} ({used}){flag}  {row['evidence']}", flush=True)

    return rows
