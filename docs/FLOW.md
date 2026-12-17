# Complete flow

```mermaid
flowchart TD
    Q[Question] --> L[LLM writes SQL as JSON]
    L -->|not answerable| R[Refuse and say why]
    L --> V{Layer 1: validate}
    V -->|refused| E[Error goes back to the LLM, once]
    V -->|passes| D{Layer 2: read-only SQLite}
    D -->|refused, too slow or SQL error| E
    E --> L
    E -->|second failure| F[Show the error]
    D -->|rows| X[LLM explains the rows]
    X --> A[SQL + table + explanation]
```

## Step by step

1. The LLM gets the question, the schema of the five allowed tables, the dates the data covers and the
   meaning of "revenue". It isn't told that the private table `admin_users` exists.
2. It replies in fixed JSON: `answerable`, `reason`, `sql`.
3. **Layer 1, `validate()`**, parses the SQL with `sqlglot`. It must be exactly one `SELECT` (or `UNION`
   and similar), using only allowed tables and no table functions.
4. **Layer 2, `run_query()`**, opens the file in read-only mode. An SQLite authorizer approves each
   table read as the query is prepared.
5. If either layer refuses or the SQL fails, the error goes back to the LLM for one more try. The new
   query passes through the same checks.
6. The rows, 200 at most, go to the LLM for a short explanation. You see the SQL, the first 10 rows
   and the explanation.

## What stops what

| Risk | Layer 1 | Layer 2 |
|---|---|---|
| Changing or deleting data | Not a `SELECT` | Read-only file, `query_only`, authorizer |
| Several statements in one | One statement only | SQLite driver runs only one |
| Reading `admin_users` or the schema table | Table list | Authorizer |
| Opening or writing another file | Not a `SELECT` | Authorizer |
| Endless query | - | 3-second limit |
| Huge output | - | 200 rows, 1 MB per value |

## Decisions

- **Two layers:** a parser can misread SQL, so the database enforces the rules again by itself.
- **SQLite:** nothing to install, and anyone can reproduce the results.
- **Seeded data:** the same database every time, so reference answers stay valid.
- **Compare results, not SQL text:** many different queries are correct.
- **One retry:** enough to fix a typo without hiding a weak model behind many attempts.
