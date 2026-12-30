import pandas as pd


def build_comparison(tasks, original, result, plan):
    ctx = result.ctx
    names = {t.task_id: t.name for t in tasks}
    rows = []
    for t in tasks:
        tid = t.task_id
        os_, oe = original[tid]
        ns, ne = plan.schedule[tid]
        shift = ns - os_

        parts = []
        if tid in ctx.fixed:
            parts.append(f"Already completed before hour {ctx.now}; unchanged.")
        else:
            if tid in ctx.direct:
                parts.append(ctx.direct[tid])
            if tid in ctx.in_progress:
                parts.append(f"In progress at hour {ctx.now}; remaining work rescheduled.")
            for d in t.deps:
                if plan.schedule[d][1] > os_ and plan.schedule[d][1] > original[d][1]:
                    parts.append(f"Waits for {names[d]}, which now ends at hour {plan.schedule[d][1]}.")
            for bs, be in ctx.blocks:
                if os_ < be and bs < oe:
                    parts.append(f"Original slot overlaps unavailable time (hour {bs}-{be}).")
            if not parts and shift > 0:
                parts.append("Moved later to fit around rescheduled tasks.")
            elif not parts and shift < 0:
                parts.append("Moved earlier to use freed-up time.")
            elif not parts:
                parts.append("Unchanged.")

        if tid in ctx.fixed:
            status = "completed"
        elif shift == 0 and ne == oe:
            status = "unchanged"
        else:
            status = "moved later" if shift > 0 else ("moved earlier" if shift < 0 else "changed")

        late_by = max(0, ne - t.deadline)
        rows.append({
            "Task": t.name, "Orig start": os_, "Orig end": oe,
            "New start": ns, "New end": ne, "Shift (h)": shift,
            "Deadline": t.deadline, "Deadline met": "yes" if late_by == 0 else f"NO (late {late_by}h)",
            "Status": status, "Why": " ".join(parts),
        })
    return pd.DataFrame(rows)


def summary_lines(tasks, original, result, plan):
    names = {t.task_id: t.name for t in tasks}
    orig_finish = max(e for _, e in original.values())
    new_finish = max(e for _, e in plan.schedule.values())
    changed = [names[t] for t in names if plan.schedule[t] != original[t]]
    lines = [f"Project finish: hour {orig_finish} -> hour {new_finish} "
             f"({new_finish - orig_finish:+d} hours)."]
    lines.append(f"{len(changed)} of {len(names)} tasks changed"
                 + (f": {', '.join(changed)}." if changed else "."))
    if plan.late_tasks:
        for tid, h in plan.late_tasks.items():
            lines.append(f"DEADLINE MISSED: {names[tid]} finishes {h} hour(s) late.")
    else:
        lines.append("All deadlines are met.")
    return lines