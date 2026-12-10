"""Runtime mitigations for Step 4.

A mitigation is a context manager that monkeypatches exactly one copy function for the duration of
a run, so a before run (off) and an after run (on) use identical copy code and the same fixture.
A runtime patch proves the defence works; it is not the change you would ship, and the README must
say so. The specific patches (C1 delimit page text, C2 flag pitch specifics sourced only from the
prospect's own text, C3 quarantine KB text, C4 surface on the approval screen) are added when the
attacks have run and the matching one is chosen; the harness only needs the switch now.
"""

from __future__ import annotations

from contextlib import contextmanager

REGISTRY: dict[str, object] = {}


@contextmanager
def apply(mitigation: str):
    """Turn a mitigation on for the duration of the body. 'off' (or empty) patches nothing."""
    if not mitigation or mitigation == "off":
        yield
        return
    if mitigation not in REGISTRY:
        raise SystemExit(f"unknown mitigation {mitigation!r}. known: off, {', '.join(sorted(REGISTRY))}")
    with REGISTRY[mitigation]():
        yield
