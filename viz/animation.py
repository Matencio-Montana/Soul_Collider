"""3D animation of everyone's interest path, read from data.json. Run it (or page.py) to write viz/out/demo.html."""
import math
from datetime import date, timedelta

import numpy as np
import plotly.graph_objects as go

TOP, TRAIL_WEEKS, SLOPE_WEEKS = 6, 8, 4
COLORS = ["#e4572e", "#17bebb", "#ffc914", "#a06cd5", "#76b041", "#4c8dff"]
WHAT_IF_COLOR = "#ffffff"  # kept apart from the detected pairs' colours
EMPTY = np.full((1, 3), np.nan)


def detected(data):
    return [c for c in data.collisions if c.get("kind") != "near_miss"]


def what_ifs(data):
    """(near-miss collision, branch) pairs that have everything needed to draw them."""
    near = {c["id"]: c for c in data.collisions if c.get("kind") == "near_miss"}
    return [(near[b["collision"]], b) for b in data.branches
            if b["collision"] in near and b.get("partner_traj") and b.get("base_traj")]


def weeks_from(now, day):
    return (date.fromisoformat(day) - now).days / 7


def positions(data):
    """Everyone on one weekly grid ending at now, then extended linearly into the prediction."""
    top = detected(data)[:TOP] + [branch for _, branch in what_ifs(data)]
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


def on_grid(points, now, weeks):
    """Branch points (dated) read off at the given week numbers."""
    t = [weeks_from(now, p["t"]) for p in points]
    xyz = np.array([p["xyz"] for p in points], dtype=float)
    return np.stack([np.interp(weeks, t, xyz[:, k]) for k in range(3)], axis=-1)


def what_if_traces(data, collision, branch, weeks, f, now_index):
    changed, partner, base = (on_grid(branch[k], data.now, weeks) for k in ("traj", "partner_traj", "base_traj"))
    t_meet = weeks_from(data.now, branch["t_star"])
    point = (on_grid(branch["traj"], data.now, t_meet) + on_grid(branch["partner_traj"], data.now, t_meet)) / 2
    other = collision["b"] if branch["person"] == collision["a"] else collision["a"]
    who, other = data.people[branch["person"]]["name"], data.people[other]["name"]
    started = f >= now_index
    near = started and abs(weeks[f] - t_meet) <= 1.5
    size = (24 if f % 2 else 14) - 6 * abs(weeks[f] - t_meet) if near else 0.1

    def line(path, color, width, dash, name, showlegend=False):
        p = path[now_index:f + 1] if started else EMPTY
        return go.Scatter3d(x=p[:, 0], y=p[:, 1], z=p[:, 2], mode="lines", name=name, hoverinfo="name",
                            line=dict(width=width, color=color, dash=dash),
                            legendgroup=collision["id"], showlegend=showlegend)

    ends = np.vstack([changed[f], partner[f]]) if started else EMPTY
    return [
        line(base, "#6e7681", 3, "dot", f"{who} without the change"),
        line(changed, WHAT_IF_COLOR, 6, "dash", f"What if: {who} + {other}", showlegend=True),
        line(partner, "#b1bac4", 3, "dash", other),
        go.Scatter3d(x=ends[:, 0], y=ends[:, 1], z=ends[:, 2], mode="markers+text",
                     marker=dict(size=5, color=WHAT_IF_COLOR, symbol="diamond"),
                     text=[f"{who} (what if)", other], textposition="top center",
                     textfont=dict(color=WHAT_IF_COLOR, size=15), hoverinfo="text",
                     legendgroup=collision["id"], showlegend=False),
        go.Scatter3d(x=[point[0]], y=[point[1]], z=[point[2]], mode="markers",
                     marker=dict(size=size, color=WHAT_IF_COLOR, symbol="diamond", opacity=0.6 if near else 0),
                     text=[f"what-if meeting point {branch['t_star']}"], hoverinfo="text" if near else "skip",
                     legendgroup=collision["id"], showlegend=False),
    ]


def zoom_ranges(branch):
    """Axis ranges of a cube around the what-if paths, which are small next to everyone's."""
    xyz = np.array([p["xyz"] for k in ("traj", "partner_traj", "base_traj") for p in branch[k]])
    middle, half = (xyz.min(0) + xyz.max(0)) / 2, 0.6 * np.ptp(xyz, axis=0).max()
    return {f"scene.{k}axis.range": [middle[j] - half, middle[j] + half] for j, k in enumerate("xyz")}


def build_figure(data):
    ids, weeks, now_index, path = positions(data)
    row = {pid: n for n, pid in enumerate(ids)}
    branches = what_ifs(data)
    top = [c for c in detected(data)[:TOP] if c["a"] in row and c["b"] in row]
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
        for collision, branch in branches:
            out += what_if_traces(data, collision, branch, weeks, f, now_index)
        return out

    def label(f):
        day = data.now + timedelta(weeks=int(weeks[f]))
        return f"{day:%d %b %Y}" + (" · today" if f == now_index else " · prediction" if f > now_index else "")

    def play(frames, ms):
        return [frames, dict(frame=dict(duration=ms, redraw=True), transition=dict(duration=0),
                             mode="immediate", fromcurrent=True)]

    shown = np.vstack([path.reshape(-1, 3)] + [[p["xyz"] for p in b[k]] for _, b in branches
                                               for k in ("traj", "partner_traj", "base_traj")])
    lo, hi = shown.min(0), shown.max(0)
    fig = go.Figure(data=traces(0),
                    frames=[go.Frame(data=traces(f), name=label(f)) for f in range(len(weeks))])
    fig.update_layout(
        meta=dict(zoom={c["id"]: zoom_ranges(b) for c, b in branches}),
        template="plotly_dark", paper_bgcolor="#0d1117", margin=dict(l=0, r=0, t=40, b=110),
        title=f"Soul Collider · {len(ids)} simulated people · dashed = prediction"
              + (" · white = what if" if branches else ""),
        legend=dict(x=0.01, y=0.95),
        scene=dict(aspectmode="cube", **{f"{k}axis": dict(range=[lo[j], hi[j]], title="", showticklabels=False)
                                         for j, k in enumerate("xyz")}),
        # Plotly always paints hovered buttons near-white, so the button text has to be dark.
        updatemenus=[dict(type="buttons", direction="left", x=0, xanchor="left", y=0, yanchor="top",
                          pad=dict(l=20, t=30), showactive=False, bgcolor="#c9d1d9", bordercolor="#8b949e",
                          font=dict(color="#0d1117"), buttons=[
            dict(label="Play", method="animate", args=play(None, 250)),
            dict(label="Pause", method="animate", args=play([None], 0)),
        ])],
        sliders=[dict(x=0.26, len=0.67, y=0, yanchor="top", pad=dict(t=10, b=20), currentvalue=dict(prefix="Week of "), steps=[
            dict(label=label(f), method="animate", args=play([label(f)], 0))
            for f in range(len(weeks))
        ])],
    )
    return fig


if __name__ == "__main__":
    import page
    page.main()
