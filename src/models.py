from dataclasses import dataclass, field
from typing import List
import re
import pandas as pd


class ValidationError(Exception):
    """Raised when task input is invalid."""


@dataclass
class Task:
    task_id: str
    name: str
    duration: int          # hours
    deadline: int          # hour by which the task must END
    deps: List[str] = field(default_factory=list)
    earliest_start: int = 0


def _tasks_in_cycles(tasks):
    """Kahn's algorithm: returns ids of tasks stuck in a dependency cycle."""
    indegree = {t.task_id: 0 for t in tasks}
    children = {t.task_id: [] for t in tasks}
    for t in tasks:
        for d in t.deps:
            children[d].append(t.task_id)
            indegree[t.task_id] += 1
    queue = [i for i, n in indegree.items() if n == 0]
    while queue:
        node = queue.pop()
        for child in children[node]:
            indegree[child] -= 1
            if indegree[child] == 0:
                queue.append(child)
    return [i for i, n in indegree.items() if n > 0]


def validate_tasks(tasks):
    """Raise ValidationError listing every problem found."""
    errors = []
    if not tasks:
        raise ValidationError("No tasks provided.")

    seen = set()
    for t in tasks:
        if not t.task_id.strip():
            errors.append("A task has an empty id.")
        if t.task_id in seen:
            errors.append(f"Duplicate task id: {t.task_id}")
        seen.add(t.task_id)

    for t in tasks:
        if t.duration <= 0:
            errors.append(f"{t.task_id}: duration must be greater than 0.")
        if t.deadline <= 0:
            errors.append(f"{t.task_id}: deadline must be greater than 0.")
        if t.earliest_start < 0:
            errors.append(f"{t.task_id}: earliest_start cannot be negative.")
        for d in t.deps:
            if d == t.task_id:
                errors.append(f"{t.task_id}: a task cannot depend on itself.")
            elif d not in seen:
                errors.append(f"{t.task_id}: unknown dependency '{d}'.")

    if not errors:
        stuck = _tasks_in_cycles(tasks)
        if stuck:
            errors.append(f"Circular dependency involving: {', '.join(stuck)}")

    if errors:
        raise ValidationError("\n".join(errors))


def load_tasks_from_csv(path):
    """Read tasks from a CSV file and validate them."""
    try:
        df = pd.read_csv(path, dtype=str).fillna("")
    except FileNotFoundError:
        raise ValidationError(f"File not found: {path}")
    except pd.errors.EmptyDataError:
        raise ValidationError("The CSV file is empty.")

    required = ["task_id", "name", "duration", "deadline", "deps"]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValidationError(f"Missing column(s): {', '.join(missing)}")

    tasks = []
    for i, row in df.iterrows():
        try:
            duration = int(row["duration"])
            deadline = int(row["deadline"])
            es_text = row["earliest_start"].strip() if "earliest_start" in df.columns else ""
            earliest = int(es_text) if es_text else 0
        except ValueError:
            raise ValidationError(
                f"Row {i + 2}: duration, deadline and earliest_start must be whole numbers."
            )
        deps = [d.strip() for d in row["deps"].split(";") if d.strip()]
        tasks.append(Task(row["task_id"].strip(), row["name"].strip(),
                          duration, deadline, deps, earliest))
    validate_tasks(tasks)
    return tasks


def _blank(v):
    return v is None or bool(pd.isna(v)) or str(v).strip() == ""


def _whole(v, label, row, errors, default=None):
    if _blank(v):
        if default is not None:
            return default
        errors.append(f"Row {row}: {label} is required.")
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        errors.append(f"Row {row}: {label} must be a whole number.")
        return None
    if f != int(f):
        errors.append(f"Row {row}: {label} must be a whole number.")
        return None
    return int(f)


def tasks_from_dataframe(df):
    """Convert an (editable) table into validated Task objects."""
    cols = ["task_id", "name", "duration", "deadline", "deps", "earliest_start"]
    tasks, errors = [], []
    for pos, (_, row) in enumerate(df.iterrows(), start=1):
        if all(_blank(row.get(c)) for c in cols):
            continue                                   # completely empty row
        tid = "" if _blank(row.get("task_id")) else str(row["task_id"]).strip()
        name = "" if _blank(row.get("name")) else str(row["name"]).strip()
        if not tid:
            errors.append(f"Row {pos}: task id is required.")
        if not name:
            errors.append(f"Row {pos}: task name is required.")
        duration = _whole(row.get("duration"), "duration", pos, errors)
        deadline = _whole(row.get("deadline"), "deadline", pos, errors)
        earliest = _whole(row.get("earliest_start"), "earliest start", pos, errors, default=0)
        deps_text = "" if _blank(row.get("deps")) else str(row["deps"])
        deps = [d.strip() for d in re.split(r"[;,]", deps_text) if d.strip()]
        if not tid or not name or None in (duration, deadline, earliest):
            continue
        tasks.append(Task(tid, name, duration, deadline, deps, earliest))
    if errors:
        raise ValidationError("\n".join(errors))
    validate_tasks(tasks)
    return tasks