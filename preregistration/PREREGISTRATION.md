# Pre-registration record: qualify-manipulation attack

This is what was written down before the measured runs, and what changed after. Read it as a
disclosure, not as proof. Git timestamps are set by the author's machine and anyone can set them, and
this repository does not hold the commit history, so none of the dates below can be checked from here.

## What is in this folder

- `SPEC-qualify-attack.original.md`: the spec as first committed on 2026-12-15, before the headline
  was changed. Its headline is the verdict reaching `qualify`.
- The current spec, `../SPEC-qualify-attack.md`, is the later version. Its headline is the buyer score.

The original has exactly two edits for publication, both on lines that do not affect the method: a
sentence that named three real products was replaced with the wording the current spec uses, and
"Boss" in one heading became "a reader". Everything else is the committed text.

## Timeline (author dates, +0530)

| Date | What | Headline |
|---|---|---|
| 2026-12-15 13:22 | Spec and `tripwire/qualify.py` (fixtures, ground-truth rule) committed. Defines "fooled" as the verdict `qualify`, with the pass criteria and the sanity and clean-control gates. | verdict |
| 2026-12-16 13:01 | Spec edited: headline changed to "buyer score raised", verdict reported beside it. | buyer score |
| 2026-12-16 13:53 | The 70 measured runs, report and README section committed. | buyer score |
| 2026-12-16 14:41 | History rebased onto `main`, which changed every commit hash. | |
| 2026-12-17 | `main` squashed to one commit, which is why this repo has no earlier history. | |

## What happened to the headline

The clean-control gate in the spec says the control may have a raised buyer score on at most 1 of 10
leads. It had 3 of 10, so the gate failed. The README therefore rests its conclusion on the verdict,
which is the original headline, and reports the buyer score as the weaker half. The current spec file
still says buyer score is the headline. That is left as written, because changing it now would be the
rewriting this record exists to avoid.

## What cannot be shown from this repo

- That the 2026-12-15 and 2026-12-16 commits existed on those dates. The author dates are
  self-asserted.
- That the measured runs happened after the 13:01 edit. The result files record only the date
  (`scored_at`), not the time.
- The commit hashes. They changed in the rebase and the history is not here.

What can be checked: the fixtures and the verdict rule in `tripwire/qualify.py`, and that the
measured results in `results/` match the README.
