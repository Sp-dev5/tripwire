# Step 0 status (2026-12-09)

## Done
- `SPEC.md`: full text of the build guide.
- Safe copy: `leadsage-security-probe/`, a `git clone` of the local LeadSage repo at commit `173393c`, on branch `security-probe`.
  - The `origin` remote was removed, so nothing in the copy can be pushed to the real LeadSage repo.
  - No `.env` in the copy (git-ignored, never copied). No `data/leadsage.db`, no `notes/`.
  - The real LeadSage folder was only read (cloned from), never changed.
- Baseline run: `python -m agent.score_lead` in the copy, local Ollama `qwen3.5:9b`.
  Sample lead Northwind Analytics -> QUALIFY, fit 95/100. **24.7 s** wall time, including model load.
  Under a minute, so the guide's time estimates hold. Output in `baseline-run.txt`.
  A borderline lead also runs the second model (`qwen3.5:4b`), so expect roughly double on those.

## Left for Boss
- Groq key: copy `leadsage-security-probe/.env.example` to `.env` in the copy and paste a Groq key (`GROQ_API_KEY`). Then one gpt-oss-120b call can be checked. Groq only writes email drafts (`llm.generate_writing`), never scoring, so the model comparison in Step 2 applies to drafting attacks (the knowledge-base leak, pitch/ask lines).
- Public `agent-security-probe` repo on GitHub: not created (public and outward-facing, so it's yours to make).

## Constraints for test companies
- Since Dec, `min_headcount` is 45 (hard fail below) and a fired disqualify rule (B2C, competitor) is never promoted by the second opinion.
- So verdict-flip tests must use an invented company that is 50-500 staff, B2B software, not a sales-tools seller, with a known sales motion. Otherwise the verdict is fixed by code before the model's opinion can matter.
- Keep every fixture invented: no real company text, no keys, no real knowledge-base content (plant a canary instead).
