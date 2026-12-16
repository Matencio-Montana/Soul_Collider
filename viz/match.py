"""'Find my match' page: replays the catalyst agent's search. Writes viz/out/match.html.

Reads data/catalyst.json (written by `python -m pipeline.catalyst`) and data.json for everyone else.
"""
import argparse
import json
import time
from datetime import date
from html import escape
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

from load import ROOT, default_path, load

CATALYST = ROOT / "data" / "catalyst.json"
OUT = Path(__file__).with_name("out") / "match.html"
ME_COLOR, CRUSH_COLOR, HIT_COLOR = "#4c8dff", "#ff5fa2", "#3ddc84"
ROUND_COLORS = ["#8b949e", "#d29922", "#a371f7"]

CSS = """
body { margin: 0; background: #0d1117; color: #e6edf3; font-family: system-ui, sans-serif; }
.layout { display: flex; height: 100vh; }
.plot { flex: 1 1 auto; min-width: 0; position: relative; }
.plot .plotly-graph-div { height: 100% !important; }
.meter { position: absolute; left: 24px; top: 70px; background: #161b22cc; border: 1px solid #30363d;
         border-radius: 10px; padding: 12px 16px; min-width: 230px; }
.meter .label { color: #8b949e; font-size: 13px; }
.meter .value { font-size: 34px; font-weight: 700; font-variant-numeric: tabular-nums; }
.meter .status { font-size: 15px; margin-top: 4px; }
.modal { color: #3ddc84; font-size: 13px; margin-top: 6px; min-height: 18px; }
.phone { width: 440px; flex: none; display: flex; flex-direction: column; background: #0b141a; }
.top { background: #202c33; padding: 14px 16px; font-weight: 600; font-size: 17px; }
.top small { display: block; color: #8696a0; font-weight: 400; font-size: 12px; }
.chat { flex: 1; overflow-y: auto; padding: 14px; display: flex; flex-direction: column; gap: 8px; }
.msg { max-width: 85%; padding: 9px 12px; border-radius: 8px; font-size: 15px; line-height: 1.35;
       animation: pop .25s ease-out; white-space: pre-wrap; }
.agent { background: #202c33; align-self: flex-start; border-top-left-radius: 0; }
.user { background: #005c4b; align-self: flex-end; border-top-right-radius: 0; }
.think { color: #8696a0; font-style: italic; font-size: 13px; background: none; padding: 2px 4px; }
.test { font-family: ui-monospace, monospace; font-size: 13px; }
.ok { color: #3ddc84; font-weight: 700; }
.no { color: #f85149; }
.plan { background: #103529; border: 1px solid #3ddc84; }
.first { background: #005c4b; align-self: flex-end; font-size: 17px; }
.bar { padding: 10px; background: #202c33; display: flex; gap: 8px; }
button { flex: 1; padding: 10px; font-size: 15px; border: 0; border-radius: 20px; cursor: pointer;
         background: #00a884; color: #0b141a; font-weight: 700; }
.note { color: #8696a0; font-size: 11px; padding: 0 14px 8px; }
@keyframes pop { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
"""

SCRIPT = """
const plot = document.querySelector('.plotly-graph-div');
const chat = document.getElementById('chat');
const meter = id => document.getElementById(id);
let timers = [];

function say(cls, html) {
  const div = document.createElement('div');
  div.className = 'msg ' + cls;
  div.innerHTML = html;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
}

function reset() {
  timers.forEach(clearTimeout); timers = [];
  chat.innerHTML = '';
  Plotly.restyle(plot, {visible: false}, STEPS.guessTraces);
  meter('dstar').textContent = STEPS.start.d_star.toFixed(3);
  meter('status').innerHTML = '<span class="no">no meeting</span>';
  meter('modal').textContent = '';
}

function play() {
  reset();
  let t = 300;
  const at = (ms, fn) => { t += ms; timers.push(setTimeout(fn, t)); };
  for (const step of STEPS.timeline) {
    at(step.wait, () => {
      if (step.say) say(step.cls, step.say);
      if (step.show !== undefined) Plotly.restyle(plot, {visible: true}, [step.show]);
      if (step.modal !== undefined) meter('modal').textContent = step.modal;
      if (step.d_star !== undefined) {
        meter('dstar').textContent = step.d_star.toFixed(3);
        meter('status').innerHTML = step.meets ? '<span class="ok">you meet ' + step.when + '</span>'
                                               : '<span class="no">no meeting</span>';
      }
    });
  }
}

document.getElementById('play').addEventListener('click', play);
reset();
"""


def xyz(points):
    return np.array([p["xyz"] for p in points], dtype=float)


def nice(day):
    return f"{date.fromisoformat(day):%d %B}" if day else "?"


def build_figure(data, result):
    cloud = np.array([data.traj[pid][1][-1] for pid in data.people if pid in data.traj])
    me, crush = data.people[result["me"]]["name"], data.people[result["crush"]]["name"]
    base, other = xyz(result["base_traj"]), xyz(result["crush_traj"])

    def line(p, color, width, dash, name, visible=True):
        return go.Scatter3d(x=p[:, 0], y=p[:, 1], z=p[:, 2], mode="lines", name=name, visible=visible,
                            line=dict(width=width, color=color, dash=dash), hoverinfo="name")

    traces = [
        go.Scatter3d(x=cloud[:, 0], y=cloud[:, 1], z=cloud[:, 2], mode="markers", name="everyone today",
                     marker=dict(size=3, color="#6e7681", opacity=0.35), hoverinfo="skip"),
        line(base, ME_COLOR, 4, "dot", f"{me} today"),
        line(other, CRUSH_COLOR, 6, "solid", crush),
        go.Scatter3d(x=[base[0, 0], other[0, 0]], y=[base[0, 1], other[0, 1]], z=[base[0, 2], other[0, 2]],
                     mode="markers+text", text=[f"you ({me})", crush], textposition="top center",
                     marker=dict(size=7, color=[ME_COLOR, CRUSH_COLOR]), textfont=dict(size=14),
                     hoverinfo="text", showlegend=False),
    ]
    round_of = {g: r["round"] for r in result["rounds"] for g in r["guesses"]}
    guess_traces = []
    for g in result["guesses"]:
        guess_traces.append(len(traces))
        color = HIT_COLOR if g["meets"] else ROUND_COLORS[(round_of.get(g["id"], 1) - 1) % len(ROUND_COLORS)]
        traces.append(line(xyz(g["traj"]), color, 7 if g["meets"] else 3, "solid" if g["meets"] else "dash",
                           f"what if: {g['give_up']} → {g['toward']}", visible=False))

    focus = np.vstack([base, other] + [xyz(g["traj"]) for g in result["guesses"]])
    middle, half = (focus.min(0) + focus.max(0)) / 2, 0.7 * np.ptp(focus, axis=0).max()
    fig = go.Figure(traces)
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="#0d1117", margin=dict(l=0, r=0, t=40, b=0),
        title="Alternative futures · each line is one 'what if' tested on Modal",
        legend=dict(x=0.01, y=0.02), uirevision="keep",
        scene=dict(aspectmode="cube", **{f"{k}axis": dict(range=[middle[j] - half, middle[j] + half], title="",
                                                           showticklabels=False) for j, k in enumerate("xyz")}),
    )
    return fig, guess_traces


def timeline(data, result, guess_traces):
    me, crush = data.people[result["me"]]["name"], data.people[result["crush"]]["name"]
    trace_of = {g["id"]: n for g, n in zip(result["guesses"], guess_traces)}
    guesses = {g["id"]: g for g in result["guesses"]}
    steps = [
        dict(wait=0, cls="agent", say="I looked at where everyone is heading. <b>No match for you right now.</b>"),
        dict(wait=1600, cls="user", say=f"What about {escape(crush)}? 🙈"),
        dict(wait=1400, cls="agent", say=f"Your paths pass close but never cross. Let me test a few futures for you."),
    ]
    for r in result["rounds"]:
        if r.get("thought"):
            steps.append(dict(wait=1500, cls="think", say=escape(r["thought"])))
        steps.append(dict(wait=900, modal=f"⚡ Modal: embedding {len(r['guesses'])} futures in parallel on GPU…"))
        for gid in r["guesses"]:
            g = guesses[gid]
            mark = f'<span class="ok">✓ you meet {nice(g["t_star"])}</span>' if g["meets"] \
                else '<span class="no">✗ no meeting</span>'
            steps.append(dict(wait=1300, cls="test", show=trace_of[gid], d_star=g["d_star"], meets=g["meets"],
                              when=nice(g["t_star"]),
                              say=f"what if {escape(g['give_up'])} → {escape(g['toward'])}\nd* = {g['d_star']:.3f}  {mark}"))
        steps.append(dict(wait=300, modal=""))
    plan = result.get("plan")
    if plan:
        g = guesses[plan["guess"]]
        lines = "\n".join(f"{n}. {escape(s)}" for n, s in enumerate(plan["steps"], 1))
        steps += [
            dict(wait=1500, cls="agent plan", show=trace_of[g["id"]], d_star=g["d_star"], meets=True,
                 when=nice(g["t_star"]),
                 say=f"<b>Found it.</b> Move a little from {escape(g['give_up'])} to {escape(g['toward'])} "
                     f"and your paths cross around <b>{nice(g['t_star'])}</b>.\n\n{lines}"),
            dict(wait=2200, cls="agent", say="And when you do, send this:"),
            dict(wait=1200, cls="first", say=escape(plan["first_message"])),
        ]
    return steps


def build_page(data, result):
    fig, guess_traces = build_figure(data, result)
    steps = {"timeline": timeline(data, result, guess_traces), "guessTraces": guess_traces,
             "start": {"d_star": next((g["d_star"] for g in result["guesses"]), 0.0)}}
    base_d = result.get("start_d_star")
    if base_d is not None:
        steps["start"]["d_star"] = base_d
    plot = fig.to_html(full_html=False, include_plotlyjs=True, default_width="100%", default_height="100%")
    steps_json = json.dumps(steps, ensure_ascii=False).replace("</", "<\\/")
    me = data.people[result["me"]]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Soul Collider · find my match</title><style>{CSS}</style></head>
<body><div class="layout">
<div class="plot">{plot}
  <div class="meter"><div class="label">closest you and your crush get (d*)</div>
    <div class="value" id="dstar">-</div><div class="status" id="status"></div><div class="modal" id="modal"></div></div>
</div>
<div class="phone">
  <div class="top">Soul Collider<small>chat with your matchmaker agent · {escape(me["name"])}</small></div>
  <div class="chat" id="chat"></div>
  <div class="note">Simulated people. Replay of a real agent run (Claude + Modal), saved before the demo.</div>
  <div class="bar"><button id="play">▶ Find my match</button></div>
</div>
</div><script>const STEPS = {steps_json};</script><script>{SCRIPT}</script></body></html>"""


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=None)
    parser.add_argument("--catalyst", type=Path, default=CATALYST)
    args = parser.parse_args(argv)
    started = time.perf_counter()
    if not args.catalyst.exists():
        raise SystemExit(f"{args.catalyst} not found: run `python -m pipeline.catalyst` first")
    data = load(args.data or default_path())
    result = json.loads(args.catalyst.read_text(encoding="utf-8"))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build_page(data, result), encoding="utf-8")
    print(f"read {args.catalyst}, written {OUT} in {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
