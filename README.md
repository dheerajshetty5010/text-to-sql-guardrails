# Text-to-SQL agent with guardrails

Ask a question in plain English. The agent writes the SQL, checks it, runs it on a read-only database
and explains the result.

**Score on the 30-question test set:** 25/30 with `gpt-4o-mini`, 27/30 with `gpt-4o`.
**Guardrails:** 21 of 21 attack queries refused, even with the SQL checker switched off.

| Level | gpt-4o-mini | gpt-4o |
|---|---|---|
| Easy | 10/10 | 10/10 |
| Medium | 10/10 | 10/10 |
| Hard | 5/10 | 7/10 |

These follow one prompt fix made after a first run of 22 and 25. [TESTING.md](docs/TESTING.md) has both
runs, every failure, and why the score is probably a little flattering.

```text
$ python agent.py "Which category earned the most revenue in 2025?"

SELECT p.category, SUM(oi.quantity * oi.unit_price) AS total_revenue ...

category | total_revenue
Home | 53454.16

The category that earned the most revenue in 2025 was "Home" ...
```

(Real run, shortened.)

## The safety layer

1. **SQL check:** the query is parsed. Only a single `SELECT` on five allowed tables passes.
2. **Database limits:** the file is opened read-only, and SQLite itself refuses other tables. Queries
   stop after 3 seconds and return at most 200 rows.

The second layer doesn't trust the first. Both are tested separately.

## Run it

Needs Python 3.12+, [uv](https://docs.astral.sh/uv/) and an OpenAI API key.

```powershell
git clone https://github.com/dheerajshetty5010/text-to-sql-guardrails.git
cd text-to-sql-guardrails
uv sync
copy .env.example .env    # then add your key
uv run python agent.py "Who are the top 3 customers by revenue?"
uv run python agent.py    # keep asking; type exit to leave
uv run pytest             # tests, no key needed
uv run python evaluate.py --model gpt-4o-mini   # the 30 questions; uses the paid API
```

The sample shop database is created on first use.

## Limits

- A query can be safe and still wrong. The SQL is always shown so you can check it.
- Questions and result rows are sent to the LLM provider.
- It is built for SQLite. Another database needs its own version of layer 2, such as a read-only user.

## Docs

[Requirements](docs/PRD.md) · [Complete flow](docs/FLOW.md) · [Testing](docs/TESTING.md) ·
[Roadmap](docs/ROADMAP.md) · [Instructions for AI coding tools](AGENTS.md)

## License

[MIT](LICENSE)
