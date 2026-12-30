from dataclasses import dataclass, field, replace
from typing import Dict, List, Tuple

from ortools.sat.python import cp_model

from models import Task, validate_tasks
from scheduler import verify_schedule

Schedule = Dict[str, Tuple[int, int]]

STRATEGIES = [("Minimal change", "minimal_change"), ("Earliest finish", "earliest_finish"),
              ("Protect deadlines", "protect_deadlines")]

@dataclass
class Context:
    tasks: List[Task]                     # revised task definitions
    fixed: Dict[str, Tuple[int, int]]     # completed tasks (frozen)
    blocks: List[Tuple[int, int]]         # unavailable windows
    notes: List[str]
    direct: Dict[str, str]                # task_id -> how a disruption hit it
    in_progress: set
    now: int


@dataclass
class RecoveryPlan:
    name: str
    status: str
    schedule: Schedule
    problems: List[str] = field(default_factory=list)      # verifier findings (empty = valid)
    late_tasks: Dict[str, int] = field(default_factory=dict)  # task_id -> hours late


@dataclass
class RecoveryResult:
    feasible: bool          # True only if a plan meets ALL deadlines
    plans: List[RecoveryPlan]
    ctx: Context


def apply_disruptions(tasks, original, disruptions, now=0) -> Context:
    fixed, in_progress, direct, notes, blocks = {}, set(), {}, [], []
    revised = {}
    for t in tasks:
        s, e = original[t.task_id]
        if e <= now:
            fixed[t.task_id] = (s, e)
            revised[t.task_id] = t
        elif s < now:
            in_progress.add(t.task_id)
            revised[t.task_id] = replace(t, duration=e - now,
                                         earliest_start=max(t.earliest_start, now))
        else:
            revised[t.task_id] = replace(t, earliest_start=max(t.earliest_start, now))
    names = {t.task_id: t.name for t in tasks}

    for d in disruptions:
        if d.kind == "BLOCK_TIME":
            bs = d.start if d.start is not None else now
            be = d.end if d.end is not None else bs + d.amount
            bs = max(bs, now)
            if be <= bs:
                notes.append(f"Unavailable time ending at hour {be} is already in the past; ignored.")
                continue
            blocks.append((bs, be))
            notes.append(f"Unavailable from hour {bs} to hour {be}.")
            continue

        tid = d.task_id
        if tid is None or tid not in revised:
            continue
        name = names[tid]
        if tid in fixed:
            notes.append(f"{name} was already completed by hour {now}; disruption ignored.")
            continue
        t = revised[tid]
        s, e = original[tid]
        if d.kind == "EXTEND_DURATION":
            revised[tid] = replace(t, duration=t.duration + d.amount)
            direct[tid] = f"{name} needs {d.amount} extra hour(s)."
        elif d.kind == "SET_DURATION":
            elapsed = max(0, now - s) if tid in in_progress else 0
            revised[tid] = replace(t, duration=max(d.amount - elapsed, 1))
            direct[tid] = f"{name} now needs {d.amount} hour(s) in total."
        elif d.kind == "DELAY_START":
            new_es = (s + d.amount) if d.amount is not None else d.until
            revised[tid] = replace(t, earliest_start=max(t.earliest_start, new_es))
            direct[tid] = f"{name} cannot start before hour {new_es}."
        notes.append(direct[tid])

    return Context([revised[t.task_id] for t in tasks], fixed, blocks, notes,
                   direct, in_progress, now)


def _solve(ctx, original, strategy, soft, time_limit):
    tasks = ctx.tasks
    horizon = (max(t.deadline for t in tasks) + sum(t.duration for t in tasks)
               + sum(be - bs for bs, be in ctx.blocks) + ctx.now + 1)
    m = cp_model.CpModel()
    start, end, intervals, late, shifts = {}, {}, [], [], []

    for t in tasks:
        tid = t.task_id
        start[tid] = m.NewIntVar(0, horizon, f"s_{tid}")
        end[tid] = m.NewIntVar(0, horizon, f"e_{tid}")
        intervals.append(m.NewIntervalVar(start[tid], t.duration, end[tid], f"i_{tid}"))
        if tid in ctx.fixed:
            m.Add(start[tid] == ctx.fixed[tid][0])
            continue
        m.Add(start[tid] >= t.earliest_start)
        if soft:
            lv = m.NewIntVar(0, horizon, f"late_{tid}")
            m.Add(lv >= end[tid] - t.deadline)
            late.append(lv)
        else:
            m.Add(end[tid] <= t.deadline)
        sh = m.NewIntVar(0, horizon, f"shift_{tid}")
        orig_s = original[tid][0]
        m.Add(sh >= start[tid] - orig_s)
        m.Add(sh >= orig_s - start[tid])
        shifts.append(sh)

    for t in tasks:
        if t.task_id in ctx.fixed:
            continue
        for d in t.deps:
            m.Add(start[t.task_id] >= end[d])

    for i, (bs, be) in enumerate(ctx.blocks):
        intervals.append(m.NewIntervalVar(bs, be - bs, be, f"block_{i}"))
    m.AddNoOverlap(intervals)

    makespan = m.NewIntVar(0, horizon, "makespan")
    for e in end.values():
        m.Add(makespan >= e)
    sum_end = sum(end.values())
    minslack = m.NewIntVar(-horizon, horizon, "minslack")
    for t in tasks:
        if t.task_id not in ctx.fixed:
            m.Add(minslack <= t.deadline - end[t.task_id])
    if strategy == "minimal_change":
        obj = 100 * sum(shifts) + sum_end
    elif strategy == "protect_deadlines":
        obj = -100000 * minslack + sum_end
    else:
        obj = 1000 * makespan + sum_end
    if soft:
        obj = 100000 * sum(late) + obj
    m.Minimize(obj)

    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit
    solver.parameters.num_workers = 1
    status = solver.Solve(m)
    name = solver.StatusName(status)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return name, {t.task_id: (solver.Value(start[t.task_id]), solver.Value(end[t.task_id]))
                      for t in tasks}
    return name, None


def recover(tasks, original, disruptions, now=0, time_limit=10.0) -> RecoveryResult:
    validate_tasks(tasks)
    ctx = apply_disruptions(tasks, original, disruptions, now)
    validate_tasks(ctx.tasks)

    plans = []
    for name, strategy in STRATEGIES:
        status, sched = _solve(ctx, original, strategy, False, time_limit)
        if sched is None or any(p.schedule == sched for p in plans):
            continue
        problems = verify_schedule(ctx.tasks, sched, ctx.blocks)
        plans.append(RecoveryPlan(name, status, sched, problems))
    if plans:
        return RecoveryResult(True, plans, ctx)

    # No plan meets every deadline: relax deadlines and minimise lateness.
    status, sched = _solve(ctx, original, "minimal_change", True, time_limit)
    if sched is None:
        return RecoveryResult(False, [], ctx)
    no_deadline = [replace(t, deadline=10**6) for t in ctx.tasks]
    problems = verify_schedule(no_deadline, sched, ctx.blocks)
    late = {t.task_id: sched[t.task_id][1] - t.deadline
            for t in ctx.tasks if sched[t.task_id][1] > t.deadline}
    plan = RecoveryPlan("Best effort (some deadlines missed)", status, sched, problems, late)
    return RecoveryResult(False, [plan], ctx)