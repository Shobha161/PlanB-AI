import pandas as pd

from models import load_tasks_from_csv
from scheduler import solve_schedule, verify_schedule

tasks = load_tasks_from_csv("data/sample_project.csv")
result = solve_schedule(tasks)
print("Solver status:", result.status)

if result.feasible:
    problems = verify_schedule(tasks, result.schedule)
    print("Verification:", "PASSED" if not problems else problems)
    rows = [{"task": t.name, "start": result.schedule[t.task_id][0],
             "end": result.schedule[t.task_id][1], "deadline": t.deadline}
            for t in tasks]
    print(pd.DataFrame(rows).sort_values("start").to_string(index=False))