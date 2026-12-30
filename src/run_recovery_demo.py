import argparse

from compare import build_comparison, summary_lines
from models import load_tasks_from_csv
from nlp import parse_disruptions
from recovery import recover
from scheduler import solve_schedule

SCENARIOS = [
    ("Build will take 3 hours longer", 0),
    ("Build will take 5 hours longer", 10),
    ("I am unavailable from hour 8 to hour 14", 0),
    ("Build cannot start until hour 25", 0),
    ("Build will take 3 hours longer. I lost 4 hours at hour 10", 0),
]


def run(tasks, original, text, now):
    print("=" * 78)
    print(f"Disruption: {text!r}   (happens at hour {now})")
    parsed = parse_disruptions(text, tasks)
    usable = []
    for d in parsed:
        if d.kind == "UNKNOWN":
            print(f"  Could not understand: {d.text!r} -> {d.message}")
        else:
            print(f"  Parsed: {d.kind} task={d.task_id} amount={d.amount} "
                  f"start={d.start} end={d.end} until={d.until}")
            usable.append(d)
    if not usable:
        print("  Nothing to recover from.")
        return

    result = recover(tasks, original, usable, now)
    for n in result.ctx.notes:
        print("  Applied:", n)
    if not result.feasible:
        print("  !! No plan can meet all deadlines. Best-effort plan shown below.")
    for plan in result.plans:
        check = "PASSED" if not plan.problems else plan.problems
        print(f"\n-- Plan: {plan.name} | solver: {plan.status} | independent check: {check}")
        print(build_comparison(tasks, original, result, plan).to_string(index=False))
        for line in summary_lines(tasks, original, result, plan):
            print("  *", line)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("text", nargs="?", help="disruption sentence(s)")
    ap.add_argument("--now", type=int, default=0, help="hour at which the disruption happens")
    args = ap.parse_args()

    tasks = load_tasks_from_csv("data/sample_project.csv")
    original = solve_schedule(tasks).schedule
    if args.text:
        run(tasks, original, args.text, args.now)
    else:
        for text, now in SCENARIOS:
            run(tasks, original, text, now)