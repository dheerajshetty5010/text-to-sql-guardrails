# Requirements

**Goal:** let someone who doesn't know SQL question a database safely, and measure how often the
answer is right.

**User:** a non-technical colleague asking about shop data.

## Must have (all built)

1. Plain-English question in; SQL, result and a short explanation out.
2. Read-only access, enforced by the database and not just by the prompt.
3. Every query checked before it runs.
4. Time, row and value-size limits.
5. Clear refusal when a question can't be answered or asks for a change.
6. A 30-question test set with a reported score.

## Not in this version

Web interface, other databases, follow-up questions, charts, per-user permissions.

## Accepted when

No attack test changes data or reads the private table, and the score is reported with its failures.
Evidence is in [TESTING.md](TESTING.md).
