# Instructions for AI coding tools

`CLAUDE.md` imports this file, so keep the rules here only.

## Commands

- Install: `uv sync`
- Test: `uv run pytest` (no network, no API key)
- Ask: `uv run python agent.py "question"` (calls the paid API)
- Score: `uv run python evaluate.py --model gpt-4o-mini` (about 40 to 80 paid calls)

## Map

- `guardrails.py`: the safety layer, `validate()` then `run_query()`
- `agent.py`: prompts, SQL generation with one retry, explanation
- `shop_db.py`: schema and seeded sample data
- `questions.json`, `scoring.py`, `evaluate.py`: the test set, how answers are compared, the runner
- `results/`: saved scores; `results/baseline/` is the first run and must not be overwritten

## Rules

- All generated SQL goes through `safe_query()`. Never open the database another way to run it.
- Never loosen a guardrail to make a question pass. Every guardrail change needs an attack test.
- Attack tests must also pass with `validate()` skipped.
- Don't change a reference answer or the scoring to raise the score. Fix one only if it is wrong, and
  record that in `docs/TESTING.md`.
- Don't put hints for specific test questions in the prompt.
- Changing the seed or data generator changes the answers: rerun everything.
- Never read out, log or commit `.env`.

## Done means

Tests pass, the eval has been rerun if a prompt or model changed, and the scores in `README.md` and
`docs/TESTING.md` match `results/`.
