from models import Task, load_tasks_from_csv
from scheduler import solve_schedule, verify_schedule


def test_sample_project_is_feasible_and_verified():
    tasks = load_tasks_from_csv("data/sample_project.csv")
    result = solve_schedule(tasks)
    assert result.feasible
    assert verify_schedule(tasks, result.schedule) == []


def test_dependency_order_respected():
    tasks = [Task("A", "a", 3, 20), Task("B", "b", 2, 20, ["A"])]
    result = solve_schedule(tasks)
    assert result.schedule["B"][0] >= result.schedule["A"][1]


def test_impossible_deadline_is_infeasible():
    tasks = [Task("A", "a", 5, 20), Task("B", "b", 5, 6, ["A"])]
    assert solve_schedule(tasks).status == "INFEASIBLE"


def test_two_tasks_cannot_both_fit_in_same_window():
    tasks = [Task("A", "a", 5, 5), Task("B", "b", 5, 5)]
    assert not solve_schedule(tasks).feasible


def test_verifier_catches_overlap_and_late_task():
    tasks = [Task("A", "a", 3, 10), Task("B", "b", 3, 4)]
    bad = {"A": (0, 3), "B": (2, 5)}
    problems = verify_schedule(tasks, bad)
    assert any("overlap" in p for p in problems)
    assert any("misses deadline" in p for p in problems)