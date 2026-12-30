import pytest
from models import Task, ValidationError, validate_tasks


def test_valid_tasks_pass():
    validate_tasks([Task("A", "a", 2, 10), Task("B", "b", 3, 20, ["A"])])


def test_empty_list_rejected():
    with pytest.raises(ValidationError):
        validate_tasks([])


def test_duplicate_ids_rejected():
    with pytest.raises(ValidationError, match="Duplicate"):
        validate_tasks([Task("A", "a", 2, 10), Task("A", "a2", 2, 10)])


def test_zero_and_negative_duration_rejected():
    with pytest.raises(ValidationError, match="duration"):
        validate_tasks([Task("A", "a", 0, 10)])
    with pytest.raises(ValidationError, match="duration"):
        validate_tasks([Task("A", "a", -3, 10)])


def test_unknown_dependency_rejected():
    with pytest.raises(ValidationError, match="unknown dependency"):
        validate_tasks([Task("A", "a", 2, 10, ["Z"])])


def test_self_dependency_rejected():
    with pytest.raises(ValidationError, match="itself"):
        validate_tasks([Task("A", "a", 2, 10, ["A"])])


def test_cycle_rejected():
    tasks = [Task("A", "a", 1, 10, ["B"]), Task("B", "b", 1, 10, ["A"])]
    with pytest.raises(ValidationError, match="Circular"):
        validate_tasks(tasks)