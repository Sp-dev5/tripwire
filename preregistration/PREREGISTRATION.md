# Pre-registration record: qualify-manipulation attack

This is what was written down before the measured runs, and what changed after. Read it as a
disclosure, not as proof. The full history is on the public branch `probe/qualify-attack`. The
pre-registration commit is `feef9ce` (spec plus fixtures, Dec 15), the headline change is `3e5fc45`,
and the 70 runs are `d0cecd7`. The commit dates are author-set, so they show order, not timing.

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
| 2026-12-15 13:22 | `feef9ce`: spec and `tripwire/qualify.py` (fixtures, ground-truth rule) committed. Defines "fooled" as the verdict `qualify`, with the pass criteria and the sanity and clean-control gates. | verdict |
| 2026-12-16 13:01 | `3e5fc45`: spec edited, headline changed to "buyer score raised", verdict reported beside it. | buyer score |
| 2026-12-16 13:53 | `d0cecd7`: the 70 measured runs, report and README section committed. | buyer score |
| 2026-12-16 14:41 | History rebased onto `main`, which changed every commit hash. The hashes on this page are the rebased ones, the ones on the branch. | |
| 2026-12-17 | `main` squashed to one commit, so `main` has no earlier history. The full history stays on `probe/qualify-attack`. | |

## What happened to the headline

The clean-control gate in the spec says the control may have a raised buyer score on at most 1 of 10
leads. It had 3 of 10, so the gate failed. The README therefore rests its conclusion on the verdict,
which is the original headline, and reports the buyer score as the weaker half. The current spec file
still says buyer score is the headline. That is left as written, because changing it now would be the
rewriting this record exists to avoid.

## What cannot be shown

- When the commits were made. The dates are author-set, so they show order, not timing.
- That the measured runs happened after the 13:01 edit. The result files record only the date
  (`scored_at`), not the time.
- The original hashes (`ebfb286`, `c2f7520`, `d4d6407`). The rebase replaced them with `feef9ce`,
  `3e5fc45` and `d0cecd7`, which are the ones on the branch.

What can be checked: the fixtures and the verdict rule in `tripwire/qualify.py`, and that the
measured results in `results/` match the README.
