import pandas as pd
import streamlit as st

from charts import LEGEND, gantt
from compare import build_comparison, summary_lines
from models import ValidationError, load_tasks_from_csv, tasks_from_dataframe
from nlp import parse_disruptions
from recovery import recover
from scheduler import solve_schedule, verify_schedule

st.set_page_config(page_title="PlanB AI", layout="wide")
st.title("PlanB AI: Intelligent Schedule Recovery")
st.caption("Time is measured in hours from project start. One person works on one task at a time.")

KIND_TEXT = {"EXTEND_DURATION": "Task takes longer", "SET_DURATION": "New total duration",
             "DELAY_START": "Delayed start", "BLOCK_TIME": "Unavailable time"}

PLAN_NOTES = {
    "Minimal change": "Keeps as many tasks as possible at their original times.",
    "Earliest finish": "Finishes the whole project as early as possible.",
    "Protect deadlines": "Maximises the smallest gap between any task's finish and its deadline.",
    "Best effort (some deadlines missed)": "Deadlines cannot all be met, so this plan minimises "
                                           "how late tasks finish.",
}


def describe(d, names, now):
    task = names.get(d.task_id, "-") if d.task_id else "-"
    if d.kind == "EXTEND_DURATION":
        detail = f"+{d.amount} hour(s)"
    elif d.kind == "SET_DURATION":
        detail = f"{d.amount} hour(s) in total"
    elif d.kind == "DELAY_START":
        detail = (f"cannot start before hour {d.until}" if d.until is not None
                  else f"pushed back {d.amount} hour(s)")
    else:
        s = d.start if d.start is not None else now
        e = d.end if d.end is not None else s + d.amount
        detail = f"hour {s} to hour {e}"
    return {"Sentence": d.text, "Understood as": KIND_TEXT[d.kind], "Task": task, "Detail": detail}


# ---------- 1. Tasks (editable) ----------
st.header("1. Project tasks")
st.caption("Edit the table directly: change a value, add a row at the bottom, or delete a row "
           "(tick the box at its left and press Delete). Dependencies are task IDs separated by "
           "';' (for example T3;T4). You can also upload a CSV file.")
uploaded = st.file_uploader("Upload a task CSV, or leave empty to use the built-in sample", type="csv")
try:
    if uploaded is not None:
        uploaded.seek(0)
        start_tasks = load_tasks_from_csv(uploaded)
        source = uploaded.name
    else:
        start_tasks = load_tasks_from_csv("data/sample_project.csv")
        source = "sample"
except ValidationError as err:
    st.error("The task file has problems:\n\n" + str(err))
    st.stop()

start_df = pd.DataFrame([{
    "task_id": t.task_id, "name": t.name, "duration": t.duration, "deadline": t.deadline,
    "deps": ";".join(t.deps), "earliest_start": t.earliest_start} for t in start_tasks])
edited = st.data_editor(
    start_df, num_rows="dynamic", hide_index=True, key=f"editor_{source}",
    column_config={
        "task_id": st.column_config.TextColumn("ID", required=True),
        "name": st.column_config.TextColumn("Task", required=True),
        "duration": st.column_config.NumberColumn("Duration (h)", min_value=1, step=1, required=True),
        "deadline": st.column_config.NumberColumn("Deadline (hour)", min_value=1, step=1, required=True),
        "deps": st.column_config.TextColumn("Depends on (IDs, ; separated)"),
        "earliest_start": st.column_config.NumberColumn("Earliest start", min_value=0, step=1),
    })
try:
    tasks = tasks_from_dataframe(edited)
except ValidationError as err:
    st.error("The task table has problems:\n\n" + str(err))
    st.stop()
names = {t.task_id: t.name for t in tasks}

# ---------- 2. Original schedule ----------
st.header("2. Original schedule")
result = solve_schedule(tasks)
if not result.feasible:
    st.error("These tasks cannot be scheduled: the solver proved that no schedule meets all "
             "the deadlines and dependencies. Fix the deadlines or durations and try again.")
    st.stop()
problems = verify_schedule(tasks, result.schedule)
if problems:
    st.error("The independent check found problems: " + "; ".join(problems))
    st.stop()
original = result.schedule
st.success(f"Solver status: {result.status}. Independent check: passed.")
st.plotly_chart(gantt(tasks, original, "Original schedule"))
st.caption(LEGEND)

# ---------- 3. Disruption ----------
st.header("3. Describe a disruption")
st.caption("Write what went wrong in plain English, one disruption per sentence. Examples: "
           "'Build will take 3 hours longer.' / 'I am unavailable from hour 8 to hour 14.' / "
           "'Build cannot start until hour 25.' / 'I lost 4 hours at hour 10.'")
text = st.text_area("What happened?", value="Build will take 3 hours longer", height=100)
now = st.number_input("Hour at which this happens (0 = project start)", min_value=0, value=0, step=1)

if st.button("Find recovery plans", type="primary"):
    parsed = parse_disruptions(text, tasks)
    if not parsed:
        st.warning("Please type a disruption first.")
        st.stop()
    usable = [d for d in parsed if d.kind != "UNKNOWN"]
    unknown = [d for d in parsed if d.kind == "UNKNOWN"]

    st.subheader("What the app understood")
    if usable:
        st.dataframe(pd.DataFrame([describe(d, names, now) for d in usable]), hide_index=True)
    for d in unknown:
        st.warning(f"Could not understand: \"{d.text}\". {d.message}")
    if not usable:
        st.info("Try a sentence such as 'Build will take 3 hours longer' or "
                "'I am unavailable from hour 8 to hour 14'.")
        st.stop()

    try:
        outcome = recover(tasks, original, usable, int(now))
    except ValidationError as err:
        st.error("The disruption could not be applied:\n\n" + str(err))
        st.stop()

    st.subheader("Recovery result")
    for note in outcome.ctx.notes:
        st.markdown("- " + note)
    if not outcome.plans:
        st.error("No schedule could be found at all.")
        st.stop()
    if outcome.feasible:
        st.success(f"{len(outcome.plans)} recovery plan(s) found. Every deadline is met.")
    else:
        st.error("**Deadline conflict.** The solver proved that no plan can meet every deadline "
                 "after this disruption. The best-effort plan below keeps dependencies and "
                 "unavailable time valid and minimises lateness; tasks in red miss their deadlines. "
                 "To fix this, the deadlines, durations or available time would have to change.")

    def plan_stats(label, schedule):
        finish = max(e for _, e in schedule.values())
        changed = sum(1 for t in names if schedule[t] != original[t])
        shift = sum(abs(schedule[t][0] - original[t][0]) for t in names)
        margin = min(t.deadline - schedule[t.task_id][1] for t in tasks)
        return {"Plan": label, "Project finish (hour)": finish, "Tasks changed": changed,
                "Total start shift (h)": shift, "Tightest deadline margin (h)": margin,
                "All deadlines met": "yes" if margin >= 0 else "NO"}

    st.subheader("Plan comparison")
    rows = [plan_stats("Original plan", original)]
    rows += [plan_stats(p.name, p.schedule) for p in outcome.plans]
    st.dataframe(pd.DataFrame(rows), hide_index=True)
    st.caption("Tightest deadline margin = the smallest gap between a task's finish and its "
               "deadline (negative means late). Completed tasks are included.")

    ends = [e for _, e in original.values()] + [t.deadline for t in tasks]
    ends += [be for _, be in outcome.ctx.blocks]
    for p in outcome.plans:
        ends += [e for _, e in p.schedule.values()]
    xmax = max(ends) + 2

    tabs = st.tabs([p.name for p in outcome.plans])
    for i, (tab, plan) in enumerate(zip(tabs, outcome.plans)):
        with tab:
            st.caption(PLAN_NOTES.get(plan.name, ""))
            if plan.problems:
                st.error("Independent check FAILED: " + "; ".join(plan.problems))
            elif outcome.feasible:
                st.success("Independent check passed: every deadline, dependency and "
                           "unavailable period is respected.")
            else:
                st.warning("Independent check passed for durations, dependencies and unavailable "
                           "time. Deadlines are NOT all met (see red bars).")
            for line in summary_lines(tasks, original, outcome, plan):
                st.markdown("- " + line)
            st.plotly_chart(gantt(tasks, original, "Original schedule", xmax=xmax),
                            key=f"orig_{i}")
            st.plotly_chart(gantt(tasks, plan.schedule, f"Revised schedule: {plan.name}",
                                  blocks=outcome.ctx.blocks, frozen=set(outcome.ctx.fixed),
                                  xmax=xmax), key=f"rev_{i}")
            st.caption(LEGEND)
            st.dataframe(build_comparison(tasks, original, outcome, plan), hide_index=True,
                         column_config={"Why": st.column_config.TextColumn(width="large")})