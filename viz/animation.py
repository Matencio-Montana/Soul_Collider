"""3D animation of everyone's interest path, read from data.json. Run it (or page.py) to write viz/out/demo.html."""
import math
from datetime import date, timedelta

import numpy as np
import plotly.graph_objects as go

TOP, TRAIL_WEEKS, SLOPE_WEEKS = 5, 8, 4
COLORS = ["#e4572e", "#17bebb", "#ffc914", "#a06cd5", "#76b041"]


def weeks_from(now, day):
    return (date.fromisoformat(day) - now).days / 7


def positions(data):
    """Everyone on one weekly grid ending at now, then extended linearly into the prediction."""
    top = data.collisions[:TOP]
    last_meet = max([weeks_from(data.now, c["t_star"]) for c in top] + [0])
    past_weeks = (data.now - data.start).days // 7
    future_weeks = max(1, math.ceil(last_meet) + 1)
    weeks = np.arange(-past_weeks, future_weeks + 1)
    now_index = past_weeks

    grid_days = weeks[: now_index + 1] * 7.0
    now64 = np.datetime64(data.now.isoformat())
    ids = [pid for pid in data.people if pid in data.traj]
    path = np.empty((len(ids), len(weeks), 3))
    for n, pid in enumerate(ids):
        days, xyz = data.traj[pid]
        offset = (days - now64).astype(float)
        past = np.stack([np.interp(grid_days, offset, xyz[:, k]) for k in range(3)], axis=1)
        weekly_move = (past[-1] - past[-1 - SLOPE_WEEKS]) / SLOPE_WEEKS
        ahead = weeks[now_index + 1:, None]
        path[n] = np.vstack([past, past[-1] + weekly_move * ahead])
    return ids, weeks, now_index, path


def build_figure(data):
    ids, weeks, now_index, path = positions(data)
    row = {pid: n for n, pid in enumerate(ids)}
    top = [c for c in data.collisions[:TOP] if c["a"] in row and c["b"] in row]
    names = [data.people[pid]["name"] for pid in ids]
    pair_gap = {c["id"]: np.linalg.norm(path[row[c["a"]]] - path[row[c["b"]]], axis=1) for c in top}

    meeting = {}
    for c in top:
        t = weeks_from(data.now, c["t_star"])
        mid = (path[row[c["a"]]] + path[row[c["b"]]]) / 2
        meeting[c["id"]] = (t, [np.interp(t, weeks, mid[:, k]) for k in range(3)])

    def trail(pid, lo, hi):
        return path[row[pid], lo:hi + 1] if hi >= lo else np.empty((0, 3))

    def two_lines(pa, pb):
        gap = np.full((1, 3), np.nan)
        return np.vstack([pa, gap, pb]) if len(pa) else np.full((1, 3), np.nan)

    def traces(f):
        predicting = f > now_index
        out = [go.Scatter3d(
            x=path[:, f, 0], y=path[:, f, 1], z=path[:, f, 2], mode="markers",
            marker=dict(size=3, color="#999", opacity=0.3 if predicting else 0.45),
            text=names, hoverinfo="text", name="everyone")]
        start = max(0, f - TRAIL_WEEKS)
        for n, c in enumerate(top):
            color = COLORS[n % len(COLORS)]
            label = f"{data.people[c['a']]['name']} + {data.people[c['b']]['name']}"
            past = two_lines(trail(c["a"], start, min(f, now_index)), trail(c["b"], start, min(f, now_index)))
            future_lo = max(start, now_index)
            future = two_lines(trail(c["a"], future_lo, f), trail(c["b"], future_lo, f)) if predicting \
                else np.full((1, 3), np.nan)
            ends = np.vstack([path[row[c["a"]], f], path[row[c["b"]], f]])
            gaps = pair_gap[c["id"]]
            closeness = 1 - gaps[f] / gaps.max()
            t_meet, point = meeting[c["id"]]
            distance = abs(weeks[f] - t_meet)
            near = distance <= 1.5
            pulse = (24 if f % 2 else 14) - 6 * distance if near else 0
            out += [
                go.Scatter3d(x=past[:, 0], y=past[:, 1], z=past[:, 2], mode="lines",
                             line=dict(width=5, color=color), name=label, legendgroup=c["id"]),
                go.Scatter3d(x=future[:, 0], y=future[:, 1], z=future[:, 2], mode="lines",
                             line=dict(width=4, color=color, dash="dash"), name="prediction",
                             legendgroup=c["id"], showlegend=False),
                go.Scatter3d(x=ends[:, 0], y=ends[:, 1], z=ends[:, 2], mode="lines+markers",
                             line=dict(width=1 + 10 * closeness, color=color),
                             marker=dict(size=6, color=color), text=[data.people[c["a"]]["name"],
                                                                     data.people[c["b"]]["name"]],
                             hoverinfo="text", legendgroup=c["id"], showlegend=False),
                go.Scatter3d(x=[point[0]], y=[point[1]], z=[point[2]], mode="markers",
                             marker=dict(size=max(pulse, 0.1), color=color, opacity=0.6 if near else 0,
                                         line=dict(width=2, color="white")),
                             text=[f"meeting point {c['t_star']}"], hoverinfo="text",
                             legendgroup=c["id"], showlegend=False),
            ]
        return out

    def label(f):
        day = data.now + timedelta(weeks=int(weeks[f]))
        return f"{day:%d %b %Y}" + (" · today" if f == now_index else " · prediction" if f > now_index else "")

    def play(frames, ms):
        return [frames, dict(frame=dict(duration=ms, redraw=True), transition=dict(duration=0),
                             mode="immediate", fromcurrent=True)]

    lo, hi = path.min((0, 1)), path.max((0, 1))
    fig = go.Figure(data=traces(0),
                    frames=[go.Frame(data=traces(f), name=label(f)) for f in range(len(weeks))])
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="#0d1117", margin=dict(l=0, r=0, t=40, b=0),
        title=f"Soul Collider · {len(ids)} simulated people · dashed = prediction",
        legend=dict(x=0.01, y=0.95),
        scene=dict(aspectmode="cube", **{f"{k}axis": dict(range=[lo[j], hi[j]], title="", showticklabels=False)
                                         for j, k in enumerate("xyz")}),
        updatemenus=[dict(type="buttons", direction="left", x=0.05, y=0.06, buttons=[
            dict(label="Play", method="animate", args=play(None, 250)),
            dict(label="Pause", method="animate", args=play([None], 0)),
        ])],
        sliders=[dict(x=0.25, len=0.73, y=0.06, currentvalue=dict(prefix="Week of "), steps=[
            dict(label=label(f), method="animate", args=play([label(f)], 0))
            for f in range(len(weeks))
        ])],
    )
    return fig


if __name__ == "__main__":
    import page
    page.main()
