import plotly.graph_objects as go


def gantt(tasks, schedule, title, blocks=None, frozen=None, xmax=None):
    """Horizontal timeline. Blue = on time, red = misses deadline,
    grey = already completed, black diamond = deadline, orange band = unavailable."""
    frozen = frozen or set()
    fig = go.Figure()
    for t in tasks:
        s, e = schedule[t.task_id]
        late = e > t.deadline
        if late:
            color = "#d62728"
        elif t.task_id in frozen:
            color = "#7f7f7f"
        else:
            color = "#1f77b4"
        fig.add_trace(go.Bar(
            y=[t.name], x=[e - s], base=[s], orientation="h",
            marker_color=color, showlegend=False,
            text=[f"{s}-{e}"], textposition="inside",
            hovertemplate=f"{t.name}<br>hour {s} to {e}<br>deadline: hour {t.deadline}<extra></extra>",
        ))
        fig.add_trace(go.Scatter(
            x=[t.deadline], y=[t.name], mode="markers", showlegend=False,
            marker=dict(symbol="diamond", size=10, color="black"),
            hovertemplate=f"{t.name} deadline: hour {t.deadline}<extra></extra>",
        ))
    for bs, be in (blocks or []):
        fig.add_vrect(x0=bs, x1=be, fillcolor="orange", opacity=0.25, line_width=0,
                      annotation_text="unavailable", annotation_position="top left")
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(title="Hour from project start", rangemode="tozero")
    if xmax is not None:
                    fig.update_xaxes(range=[0, xmax])
    fig.update_layout(title=title, height=140 + 50 * len(tasks), barmode="overlay",
                      margin=dict(l=10, r=10, t=50, b=10))
    return fig


LEGEND = ("Blue = on time | Red = misses its deadline | Grey = already completed | "
          "Black diamond = deadline | Orange band = unavailable time")