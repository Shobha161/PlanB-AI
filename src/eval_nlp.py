import sys

import pandas as pd

from models import load_tasks_from_csv
from nlp import parse_sentence

path = sys.argv[1] if len(sys.argv) > 1 else "data/nlp_eval.csv"
tasks = load_tasks_from_csv("data/sample_project.csv")
df = pd.read_csv(path, dtype=str).fillna("")


def num(x):
    return int(x) if x != "" else None


kind_ok = exact_ok = 0
failures = []
for _, row in df.iterrows():
    d = parse_sentence(row["text"], tasks)
    expected = {"task_id": row["task_id"] or None, "amount": num(row["amount"]),
                "start": num(row["start"]), "end": num(row["end"]), "until": num(row["until"])}
    got = {k: getattr(d, k) for k in expected}
    k = d.kind == row["kind"]
    e = k and got == expected
    kind_ok += k
    exact_ok += e
    if not e:
        failures.append((row["text"], row["kind"], expected, d.kind, got))

n = len(df)
print(f"File: {path}")
print(f"Sentences: {n}")
print(f"Correct disruption type: {kind_ok}/{n} ({100 * kind_ok / n:.1f}%)")
print(f"Fully correct (type + task + numbers): {exact_ok}/{n} ({100 * exact_ok / n:.1f}%)")
for text, ek, ev, gk, gv in failures:
    print(f"\nFAILED: {text!r}\n  expected {ek} {ev}\n  got      {gk} {gv}")