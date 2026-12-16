"""Test animation on fake data: N people, collisions computed (not given)."""
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

N, DIM, PAST, FUTURE, PLANTED, TOP = 50, 10, 26, 8, 5, 5  # times are in weeks, 0 = today
rng = np.random.default_rng(1)
weeks = np.arange(-PAST + 1, 1)

# 1. Fake past: each person drifts in a DIM-dimensional "interest space".
pos_now = rng.normal(0, 1, (N, DIM))
speed = rng.normal(0, 0.03, (N, DIM))

# Force a few pairs to head for the same place. The detector never sees this list.
planted = []
for k in range(PLANTED):
    a, b = 2 * k, 2 * k + 1
    meet, when = rng.normal(0, 1, DIM), rng.integers(3, 7)
    for p in (a, b):
        pos_now[p] = meet + rng.normal(0, 0.35, DIM)
        speed[p] = (meet - pos_now[p]) / when
    planted.append((a, b))

wobble = rng.normal(0, 0.008, (N, PAST, DIM)).cumsum(1)
wobble -= wobble[:, -1:, :]
past = pos_now[:, None, :] + speed[:, None, :] * weeks[None, :, None] + wobble

# 2. Collision detection: only uses the past trajectories.
x = past[:, -1]
v = (past[:, -1] - past[:, -5]) / 4  # average speed over the last 4 weeks
a, b = np.triu_indices(N, 1)
r, u = x[a] - x[b], v[a] - v[b]
t_star = -(r * u).sum(1) / ((u * u).sum(1) + 1e-12)  # when they are closest
d_now = np.linalg.norm(r, axis=1)
d_star = np.linalg.norm(r + u * t_star[:, None], axis=1)  # how close
ok = (t_star >= 1) & (t_star <= FUTURE) & (d_star < 0.5 * d_now)
best = [i for i in np.argsort(d_star) if ok[i]][:TOP]

for i in best:
    tag = "planted" if (a[i], b[i]) in planted else "natural"
    print(f"p{a[i]:02d} + p{b[i]:02d}: today {d_now[i]:.2f}, "
          f"closest {d_star[i]:.2f} in {t_star[i]:.1f} weeks ({tag})")

# 3. Picture only: extend the future, then project to 3D with one PCA.
ahead = np.arange(1, FUTURE + 1)
future = x[:, None, :] + v[:, None, :] * ahead[None, :, None]
path = np.concatenate([past, future], axis=1)
flat = path.reshape(-1, DIM)
mean = flat.mean(0)
axes = np.linalg.svd(flat - mean, full_matrices=False)[2][:3]
xyz = (path - mean) @ axes.T
times = np.concatenate([weeks, ahead])
colors = ["#e4572e", "#17bebb", "#ffc914", "#a06cd5", "#76b041"]


def traces(f):
    out = [go.Scatter3d(x=xyz[:, f, 0], y=xyz[:, f, 1], z=xyz[:, f, 2], mode="markers",
                        marker=dict(size=3, color="#999", opacity=0.45),
                        text=[f"p{i:02d}" for i in range(N)], hoverinfo="text", name="everyone")]
    for n, i in enumerate(best):
        start = max(0, f - 8)
        pa, pb = xyz[a[i], start:f + 1], xyz[b[i], start:f + 1]
        gap = np.full((1, 3), np.nan)
        trail = np.vstack([pa, gap, pb])
        out.append(go.Scatter3d(x=trail[:, 0], y=trail[:, 1], z=trail[:, 2], mode="lines",
                                line=dict(width=5, color=colors[n]),
                                name=f"p{a[i]:02d} + p{b[i]:02d}"))
        ends = np.vstack([pa[-1], pb[-1]])
        closeness = max(0.0, 1 - np.linalg.norm(path[a[i], f] - path[b[i], f]) / d_now[i])
        out.append(go.Scatter3d(x=ends[:, 0], y=ends[:, 1], z=ends[:, 2], mode="lines+markers",
                                line=dict(width=1 + 10 * closeness, color=colors[n]),
                                marker=dict(size=6, color=colors[n]), showlegend=False))
    return out


def label(f):
    t = times[f]
    return "today" if t == 0 else f"{t:+d} weeks" + (" (prediction)" if t > 0 else "")


def play(frames, ms):
    return [frames, dict(frame=dict(duration=ms, redraw=True), transition=dict(duration=0),
                         mode="immediate", fromcurrent=True)]


lo, hi = xyz.min((0, 1)), xyz.max((0, 1))
fig = go.Figure(
    data=traces(0),
    frames=[go.Frame(data=traces(f), name=label(f)) for f in range(len(times))],
)
fig.update_layout(
    template="plotly_dark", title=f"Collision Detector: {N} fake people",
    scene=dict(aspectmode="cube", **{f"{k}axis": dict(range=[lo[j], hi[j]], title="")
                                     for j, k in enumerate("xyz")}),
    updatemenus=[dict(type="buttons", x=0.05, y=0.05, buttons=[
        dict(label="Play", method="animate", args=play(None, 200)),
        dict(label="Pause", method="animate", args=play([None], 0)),
    ])],
    sliders=[dict(currentvalue=dict(prefix="Time: "), steps=[
        dict(label=label(f), method="animate", args=play([label(f)], 0))
        for f in range(len(times))
    ])],
)
out = Path(__file__).with_name("animation.html")
fig.write_html(out, auto_play=False)
print(f"written: {out}")
