from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from ortools.sat.python import cp_model

from models import Task, validate_tasks


@dataclass
class ScheduleResult:
    status: str                                   # OPTIMAL, FEASIBLE, INFEASIBLE...
    schedule: Dict[str, Tuple[int, int]] = field(default_factory=dict)

    @property
    def feasible(self):
        return self.status in ("OPTIMAL", "FEASIBLE")


def solve_schedule(tasks: List[Task], horizon: Optional[int] = None,
                   time_limit: float = 10.0) -> ScheduleResult:
    validate_tasks(tasks)
    if horizon is None:
        horizon = max(t.deadline for t in tasks)

    m = cp_model.CpModel()
    start, end, intervals = {}, {}, []
    for t in tasks:
        start[t.task_id] = m.NewIntVar(0, horizon, f"s_{t.task_id}")
        end[t.task_id] = m.NewIntVar(0, horizon, f"e_{t.task_id}")
        intervals.append(m.NewIntervalVar(start[t.task_id], t.duration,
                                          end[t.task_id], f"i_{t.task_id}"))
        m.Add(start[t.task_id] >= t.earliest_start)
        m.Add(end[t.task_id] <= t.deadline)
    for t in tasks:
        for d in t.deps:
            m.Add(start[t.task_id] >= end[d])
    m.AddNoOverlap(intervals)
    m.Minimize(sum(end.values()))

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 1          # deterministic results
    status = solver.Solve(m)
    name = solver.StatusName(status)

    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        sched = {t.task_id: (solver.Value(start[t.task_id]),
                             solver.Value(end[t.task_id])) for t in tasks}
        return ScheduleResult(name, sched)
    return ScheduleResult(name)


def verify_schedule(tasks: List[Task], schedule: Dict[str, Tuple[int, int]],
                    blocks=None) -> List[str]:
    """Independent checker. Returns a list of violations (empty = valid)."""
    problems = []
    for t in tasks:
        if t.task_id not in schedule:
            problems.append(f"{t.task_id}: missing from schedule")
            continue
        s, e = schedule[t.task_id]
        if e - s != t.duration:
            problems.append(f"{t.task_id}: wrong duration")
        if s < t.earliest_start:
            problems.append(f"{t.task_id}: starts before earliest_start")
        if e > t.deadline:
            problems.append(f"{t.task_id}: misses deadline")
        for d in t.deps:
            if d in schedule and s < schedule[d][1]:
                problems.append(f"{t.task_id}: starts before dependency {d} ends")
    spans = sorted((s, e, i) for i, (s, e) in schedule.items())
    for (s1, e1, i1), (s2, e2, i2) in zip(spans, spans[1:]):
        if e1 > s2:
            problems.append(f"{i1} and {i2} overlap")
    for bs, be in (blocks or []):
        for t in tasks:
            if t.task_id in schedule:
                s, e = schedule[t.task_id]
                if s < be and bs < e:
                    problems.append(f"{t.task_id} overlaps unavailable time {bs}-{be}")
    return problems