import json
from pathlib import Path

from guardrails import Result, safe_query
from scoring import same_result
from shop_db import build


def res(*rows, truncated=False):
    return Result([""] * len(rows[0]) if rows else [], list(rows), truncated)


def test_ignores_row_and_column_order_and_rounding():
    assert same_result(res(("a", 1.001), ("b", 2)), res((2, "b"), (1.0, "a")))


def test_row_order_matters_when_asked():
    assert not same_result(res(("a",), ("b",)), res(("b",), ("a",)), ordered=True)


def test_wrong_values_missing_rows_and_duplicates_fail():
    assert not same_result(res(("a", 1)), res(("a", 2)))
    assert not same_result(res(("a",), ("b",)), res(("a",)))
    assert not same_result(res(("a",), ("b",)), res(("a",), ("a",)))


def test_extra_columns_allowed_but_limited():
    assert same_result(res(("a",)), res((7, "a")))
    assert not same_result(res(("a",)), res((7, 8, 9, "a")))


def test_truncated_never_counts():
    assert not same_result(res(("a",)), res(("a",), truncated=True))


def test_every_reference_query_passes_the_guardrails(tmp_path):
    db = build(tmp_path / "shop.db")
    questions = json.loads((Path(__file__).parents[1] / "questions.json").read_text(encoding="utf-8"))
    assert len(questions) == 30
    for q in questions:
        result = safe_query(q["sql"], db)
        assert result.rows and not result.truncated, q["question"]
