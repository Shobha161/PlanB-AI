from models import load_tasks_from_csv
from nlp import Disruption
from recovery import recover
from scheduler import solve_schedule

TASKS = load_tasks_from_csv("data/sample_project.csv")
ORIGINAL = solve_schedule(TASKS).schedule


def test_extension_pushes_dependents_and_verifies():
    d = Disruption("EXTEND_DURATION", "x", task_id="T2", amount=3)
    result = recover(TASKS, ORIGINAL, [d])
    assert result.feasible
    for plan in result.plans:
        assert plan.problems == []
        assert plan.schedule["T2"][1] - plan.schedule["T2"][0] == 11
        assert plan.schedule["T3"][0] >= plan.schedule["T2"][1]


def test_blocked_time_is_avoided():
    d = Disruption("BLOCK_TIME", "x", start=8, end=14)
    result = recover(TASKS, ORIGINAL, [d])
    assert result.feasible
    assert result.plans[0].schedule["T2"][0] >= 14
    assert result.plans[0].problems == []


def test_impossible_deadline_is_flagged():
    d = Disruption("DELAY_START", "x", task_id="T2", until=25)
    result = recover(TASKS, ORIGINAL, [d])
    assert result.feasible is False
    assert "T2" in result.plans[0].late_tasks


def test_completed_tasks_are_frozen():
    d = Disruption("EXTEND_DURATION", "x", task_id="T2", amount=5)
    result = recover(TASKS, ORIGINAL, [d], now=10)
    assert len(result.ctx.fixed) >= 1
    for plan in result.plans:
        for tid in result.ctx.fixed:
            assert plan.schedule[tid] == ORIGINAL[tid]


def test_in_progress_task_keeps_remaining_work_only():
    d = Disruption("EXTEND_DURATION", "x", task_id="T2", amount=5)
    result = recover(TASKS, ORIGINAL, [d], now=10)
    s, e = result.plans[0].schedule["T2"]
    assert s >= 10 and e - s == 10      # 5 hours left (15-10) + 5 extra


def test_alternative_plans_are_different_and_verified():
    d = Disruption("EXTEND_DURATION", "x", task_id="T2", amount=3)
    result = recover(TASKS, ORIGINAL, [d])
    assert len(result.plans) >= 2
    first = result.plans[0].schedule
    assert all(p.schedule != first for p in result.plans[1:])
    assert all(p.problems == [] for p in result.plans)


def test_protect_deadlines_has_larger_margin_than_minimal_change():
    d = Disruption("EXTEND_DURATION", "x", task_id="T2", amount=3)
    result = recover(TASKS, ORIGINAL, [d])
    by_name = {p.name: p for p in result.plans}

    def margin(plan):
        return min(t.deadline - plan.schedule[t.task_id][1] for t in result.ctx.tasks)

    assert margin(by_name["Protect deadlines"]) >= margin(by_name["Minimal change"])