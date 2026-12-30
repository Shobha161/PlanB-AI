import pandas as pd
import pytest

from models import ValidationError, tasks_from_dataframe

COLS = ["task_id", "name", "duration", "deadline", "deps", "earliest_start"]


def make(rows):
    return pd.DataFrame(rows, columns=COLS)


def test_valid_table_converts():
    tasks = tasks_from_dataframe(make([["A", "First", 2, 10, "", 0], ["B", "Second", 3, 20, "A", None]]))
    assert [t.task_id for t in tasks] == ["A", "B"]
    assert tasks[1].deps == ["A"]
    assert tasks[1].earliest_start == 0


def test_blank_rows_are_ignored():
    rows = [["A", "First", 2, 10, "", 0], [None, None, None, None, None, None]]
    assert len(tasks_from_dataframe(make(rows))) == 1


def test_missing_duration_rejected():
    with pytest.raises(ValidationError, match="duration"):
        tasks_from_dataframe(make([["A", "First", None, 10, "", 0]]))


def test_non_numeric_value_rejected():
    with pytest.raises(ValidationError, match="whole number"):
        tasks_from_dataframe(make([["A", "First", "abc", 10, "", 0]]))


def test_decimal_value_rejected():
    with pytest.raises(ValidationError, match="whole number"):
        tasks_from_dataframe(make([["A", "First", 2.5, 10, "", 0]]))


def test_comma_separated_dependencies():
    rows = [["A", "a", 1, 10, "", 0], ["B", "b", 1, 10, "", 0], ["C", "c", 1, 30, "A, B", 0]]
    assert tasks_from_dataframe(make(rows))[2].deps == ["A", "B"]


def test_unknown_dependency_rejected():
    with pytest.raises(ValidationError, match="unknown dependency"):
        tasks_from_dataframe(make([["A", "First", 2, 10, "Z", 0]]))


def test_empty_table_rejected():
    with pytest.raises(ValidationError, match="No tasks"):
        tasks_from_dataframe(make([]))