from ortools.sat.python import cp_model

# Time unit: 1 = 1 hour. Horizon = 40 hours (one work week).
TASKS = {
    "Design": {"dur": 4, "deadline": 20, "deps": []},
    "Build":  {"dur": 8, "deadline": 30, "deps": ["Design"]},
    "Test":   {"dur": 5, "deadline": 36, "deps": ["Build"]},
    "Docs":   {"dur": 3, "deadline": 40, "deps": ["Design"]},
}
HORIZON = 40


def solve(tasks):
    m = cp_model.CpModel()
    start, end, ivs = {}, {}, []
    for t, d in tasks.items():
        start[t] = m.NewIntVar(0, HORIZON, f"s_{t}")
        end[t] = m.NewIntVar(0, HORIZON, f"e_{t}")
        ivs.append(m.NewIntervalVar(start[t], d["dur"], end[t], f"i_{t}"))
        m.Add(end[t] <= d["deadline"])          # deadline constraint
    for t, d in tasks.items():
        for dep in d["deps"]:
            m.Add(start[t] >= end[dep])         # dependency constraint
    m.AddNoOverlap(ivs)                         # one task at a time
    m.Minimize(sum(end.values()))
    solver = cp_model.CpSolver()
    status = solver.Solve(m)
    name = solver.StatusName(status)
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return name, {t: (solver.Value(start[t]), solver.Value(end[t])) for t in tasks}
    return name, None


def check(tasks, sched):
    """Independent validator: does not trust the solver."""
    for t, d in tasks.items():
        s, e = sched[t]
        assert e - s == d["dur"], f"{t}: wrong duration"
        assert e <= d["deadline"], f"{t}: misses deadline"
        for dep in d["deps"]:
            assert s >= sched[dep][1], f"{t}: starts before {dep} ends"
    spans = sorted(sched.values())
    for (s1, e1), (s2, e2) in zip(spans, spans[1:]):
        assert e1 <= s2, "tasks overlap"
    return True


if __name__ == "__main__":
    status, sched = solve(TASKS)
    print("Feasible case:", status, sched)
    print("Validator passed:", check(TASKS, sched))

    # Impossible case: Build must finish by hour 5, but needs Design (4h) + 8h
    bad = {k: dict(v) for k, v in TASKS.items()}
    bad["Build"]["deadline"] = 5
    status, sched = solve(bad)
    print("Impossible case:", status)