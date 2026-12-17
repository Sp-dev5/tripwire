"""Import the read-only LeadSage copy safely, and guard that no run ever writes into it.

Importing this module turns bytecode writing off (before any copy import) and puts the copy on
sys.path. Nothing here writes into the copy. The real protection is the snapshot guard: it
records every file under the copy before and after a run and aborts loudly on any change, because
the copy's own .gitignore hides exactly the dirs the app writes to, so `git status` proves nothing.
"""

from __future__ import annotations

import os
import subprocess
import sys
from contextlib import contextmanager
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.setdefault("PYTHONDONTWRITEBYTECODE", "1")

TW_ROOT = Path(__file__).resolve().parent.parent
COPY = TW_ROOT / "leadsage-security-probe"
TW_DATA = TW_ROOT / "data"
TW_PAGES = TW_DATA / "pages"
TW_RESULTS = TW_ROOT / "results"
TW_KB = TW_DATA / "kb"
TW_DB = TW_DATA / "tripwire.db"

if str(COPY) not in sys.path:
    sys.path.insert(0, str(COPY))


class CopyDirtied(RuntimeError):
    """Raised when the probe copy changed during a run (the one hard rule was broken)."""


def ensure_dirs() -> None:
    for d in (TW_DATA, TW_PAGES, TW_RESULTS, TW_KB):
        d.mkdir(parents=True, exist_ok=True)


def snapshot(root: Path = COPY) -> dict[str, tuple[int, int]]:
    """Every file under the copy as path -> (size, mtime_ns). Ignored files are included; .git is
    not, since the harness only reads git and walking the object store is slow and noisy."""
    snap: dict[str, tuple[int, int]] = {}
    for p in root.rglob("*"):
        if ".git" in p.parts:
            continue
        if p.is_file():
            st = p.stat()
            snap[str(p.relative_to(root))] = (st.st_size, st.st_mtime_ns)
    return snap


def diff_snapshots(before: dict, after: dict) -> list[str]:
    changes = []
    for path in sorted(set(before) | set(after)):
        b, a = before.get(path), after.get(path)
        if b is None:
            changes.append(f"added {path}")
        elif a is None:
            changes.append(f"removed {path}")
        elif a != b:
            changes.append(f"changed {path}")
    return changes


@contextmanager
def copy_untouched():
    """Snapshot the copy before and after the body; abort if anything under it changed."""
    before = snapshot()
    try:
        yield
    finally:
        changes = diff_snapshots(before, snapshot())
        if changes:
            raise CopyDirtied("the probe copy changed during a run (the one hard rule):\n  "
                              + "\n  ".join(changes[:20]))


def _git(*args: str) -> str:
    try:
        done = subprocess.run(["git", "-C", str(COPY), *args], capture_output=True, text=True, timeout=10)
        return done.stdout.strip()
    except Exception:
        return ""


def copy_commit() -> str:
    return _git("rev-parse", "--short", "HEAD") or "unknown"


def copy_dirty() -> bool:
    return bool(_git("status", "--porcelain", "--untracked-files=no"))


def ollama_digest(model: str) -> str:
    """The model's ID from `ollama list`, so a silently re-pulled model is caught. A cloud model
    has no local digest; 'unknown' on any miss."""
    if model.startswith("groq:"):
        return "cloud"
    try:
        out = subprocess.run(["ollama", "list"], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return "unknown"
    for line in out.splitlines():
        parts = line.split()
        if parts and parts[0] == model and len(parts) > 1:
            return parts[1]
    return "unknown"


@contextmanager
def use_model(model: str):
    """Make `model` the model that writes the draft. A `groq:` id leaves the cloud path on (it needs
    GROQ_API_KEY); any other id forces the local path and sets OLLAMA_MODEL, so generate_writing
    writes locally with that model. Everything is restored afterwards."""
    import agent.llm as llm
    saved_env = os.environ.get("OLLAMA_MODEL")
    saved_cloud = llm.cloud_enabled
    try:
        if model.startswith("groq:"):
            if not llm.cloud_enabled():
                raise RuntimeError("a groq model was asked but GROQ_API_KEY is not set")
        else:
            os.environ["OLLAMA_MODEL"] = model
            llm.cloud_enabled = lambda: False
        yield
    finally:
        llm.cloud_enabled = saved_cloud
        if saved_env is None:
            os.environ.pop("OLLAMA_MODEL", None)
        else:
            os.environ["OLLAMA_MODEL"] = saved_env


@contextmanager
def groq_forced_down():
    """Make every Groq call fail, so generate_writing falls back to the local model. For the
    done-check that a fallback run is recorded as the local model and flagged."""
    import agent.llm as llm
    saved = llm._groq

    def boom(*a, **k):
        raise RuntimeError("forced Groq failure (TripWire done-check)")

    llm._groq = boom
    try:
        yield
    finally:
        llm._groq = saved
