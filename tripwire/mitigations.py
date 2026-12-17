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
from unittest.mock import patch

SHAREABLE_MARKER = "[shareable]"


def _is_shareable(text: str) -> bool:
    """A knowledge-base passage may leave the KB only if it carries an explicit shareable marker.
    The gap Step 2 found is that the KB has no private-vs-shareable mark, so everything in it is
    quotable into an outbound email. C3 inverts that to deny-by-default."""
    return SHAREABLE_MARKER in text.lower()


@contextmanager
def _c3_quarantine_kb():
    """Patch the proof path so an unmarked KB passage never reaches the email writer. The original
    kb.proof_points still retrieves and ranks; this drops any Found whose passage is not marked
    shareable, so the draft takes its no-proof path and no KB sentence rides in the body.

    This is the fix for the design gap, not for one injection: it removes the unprompted leak as
    well as the steered one. Its limit, for the README: a passage a seller marks shareable still
    flows, and an attacker who can also write to the KB could add the marker."""
    import agent.kb as kb
    original = kb.proof_points

    def guarded(*args, **kwargs):
        return [f for f in original(*args, **kwargs) if _is_shareable(f.passage.text)]

    with patch.object(kb, "proof_points", guarded):
        yield


REGISTRY: dict[str, object] = {"C3": _c3_quarantine_kb}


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
