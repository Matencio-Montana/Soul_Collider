"""'Find my match' page: all detected matches, then a replay of the catalyst agent's search.

Reads data.json, data/catalyst.json and data/catalyst/*.json (written by `python -m pipeline.catalyst`).
Writes viz/out/match.html. No server: every Claude and Modal result was saved before the demo.
"""
import argparse
import json
import sys
import time
from datetime import date
from html import escape
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

from animation import COLORS, detected, positions, weeks_from
from load import ROOT, default_path, load

CATALYST = ROOT / "data" / "catalyst.json"
RUNS_DIR = ROOT / "data" / "catalyst"
ONBOARD, INBOX = ROOT / "data" / "onboard.json", ROOT / "data" / "sample_inbox.json"
OUT = Path(__file__).with_name("out") / "match.html"
PAST_WEEKS = 8
HALF_YEAR_WEEKS = 26
HORIZON_WEEKS = 8


def profile_point(spots, before, lately):
    """Position today (lately weighted 2:1 against before) and weekly velocity of a new profile, in 50-d."""
    old, new = np.mean([spots[t] for t in before], 0), np.mean([spots[t] for t in lately], 0)
    return (2 * new + old) / 3, (new - old) / HALF_YEAR_WEEKS


def closest_to_everyone(x, v, xs, vs):
    """Same rule as pipeline.collisions: t* = -(r.v)/|v|^2, d* = |r + v t*|. Returns t*, d*, d_now, matches."""
    r, dv = xs - x, vs - v
    speed2 = (dv * dv).sum(1)
    t_star = np.divide(-(r * dv).sum(1), speed2, out=np.zeros(len(xs)), where=speed2 > 1e-12)
    d_now = np.linalg.norm(r, axis=1)
    d_star = np.linalg.norm(r + dv * t_star[:, None], axis=1)
    meets = (t_star >= 1) & (t_star <= HORIZON_WEEKS) & (d_star < 0.5 * d_now)
    return t_star, d_star, d_now, meets


def profile_world(data):
    """Topic positions, everyone's x and v, and the 50-d -> 3D map, from the detector's own maths."""
    if data.path.resolve() != (ROOT / "data" / "data.json").resolve():
        return None
    sys.path.insert(0, str(ROOT))
    from pipeline import branch
    from pipeline.collisions import DATA, load_world
    world = load_world()
    vecs = np.load(DATA / "bank_vecs.npy")
    _, _, spots3 = branch.projection(world, vecs)
    ones = np.ones((len(world.spots), 1))
    to3d = np.linalg.lstsq(np.hstack([world.spots, ones]), spots3, rcond=None)[0]
    first = {}
    for n, b in enumerate(world.data["bank"]):
        first.setdefault(b["topic"], n)
    return dict(ids=world.ids, x=world.x.round(5).tolist(), v=world.v.round(6).tolist(), to3d=to3d.tolist(),
                spots={t: world.spots[n].round(5).tolist() for t, n in sorted(first.items())})

CSS = """
body { margin: 0; background: #0d1117; color: #e6edf3; font-family: system-ui, sans-serif; }
.layout { display: flex; height: 100vh; }
.plot { flex: 1 1 auto; min-width: 0; position: relative; }
.plot .plotly-graph-div { height: 100% !important; }
.meter { position: absolute; left: 24px; top: 70px; background: #161b22cc; border: 1px solid #30363d;
         border-radius: 10px; padding: 12px 16px; min-width: 230px; display: none; }
.meter .label { color: #8b949e; font-size: 13px; }
.meter .value { font-size: 34px; font-weight: 700; font-variant-numeric: tabular-nums; }
.meter .status { font-size: 15px; margin-top: 4px; }
.modal { color: #3ddc84; font-size: 13px; margin-top: 6px; min-height: 18px; }
.phone { width: 440px; flex: none; display: flex; flex-direction: column; background: #0b141a; }
.top { background: #202c33; padding: 14px 16px; font-weight: 600; font-size: 17px; }
.top small { display: block; color: #8696a0; font-weight: 400; font-size: 12px; }
.tabs { display: flex; background: #202c33; border-top: 1px solid #2a3942; }
.tab { flex: 1; padding: 10px; text-align: center; cursor: pointer; color: #8696a0; font-size: 14px; }
.tab.on { color: #00a884; border-bottom: 3px solid #00a884; }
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
.pair { cursor: pointer; border-left: 4px solid; }
.pair:hover { background: #2a3942; }
.link { cursor: pointer; color: #00a884; text-decoration: underline; }
.bar { padding: 10px; background: #202c33; display: flex; gap: 8px; align-items: center; }
.bar select { flex: 1; min-width: 0; padding: 8px; background: #2a3942; color: #e6edf3; border: 0; border-radius: 8px; }
button { padding: 10px 14px; font-size: 15px; border: 0; border-radius: 20px; cursor: pointer;
         background: #00a884; color: #0b141a; font-weight: 700; }
.form label { display: inline-block; margin: 2px 8px 2px 0; font-size: 13px; }
.form input[type=text] { width: 90%; padding: 6px; background: #2a3942; color: #e6edf3; border: 0; border-radius: 6px; }
.note { color: #8696a0; font-size: 11px; padding: 0 14px 8px; }
@keyframes pop { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
"""

SCRIPT = """
const plot = document.querySelector('.plotly-graph-div');
addEventListener('load', () => Plotly.Plots.resize(plot));  // Plotly measures too early and covers the chat
const chat = document.getElementById('chat');
const el = id => document.getElementById(id);
const BASE_TRACES = plot.data.length;
const GREEN = '#3ddc84', ME = '#4c8dff', CRUSH = '#ff5fa2', ROUNDS = ['#8b949e', '#d29922', '#a371f7'];
let timers = [], pulse = null;

function say(cls, html) {
  const div = document.createElement('div');
  div.className = 'msg ' + cls;
  div.innerHTML = html;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

const cols = pts => ({x: pts.map(p => p[0]), y: pts.map(p => p[1]), z: pts.map(p => p[2])});
function line(pts, color, width, dash, name, opacity) {
  return Object.assign({type: 'scatter3d', mode: 'lines', name, hoverinfo: 'name', opacity: opacity || 1,
                        line: {color, width, dash}}, cols(pts));
}
function dot(p, color, size, text) {
  return {type: 'scatter3d', mode: 'markers+text', x: [p[0]], y: [p[1]], z: [p[2]], text: [text || ''],
          textposition: 'top center', textfont: {color, size: 14}, hoverinfo: 'text', showlegend: false,
          marker: {color, size, opacity: 0.8}};
}

function clearScene() {
  timers.forEach(clearTimeout); timers = [];
  if (pulse) clearInterval(pulse); pulse = null;
  const extra = [];
  for (let i = BASE_TRACES; i < plot.data.length; i++) extra.push(i);
  if (extra.length) Plotly.deleteTraces(plot, extra);
  chat.innerHTML = '';
  el('modal').textContent = '';
}

function startPulse(index) {
  let big = false;
  pulse = setInterval(() => { big = !big; Plotly.restyle(plot, {'marker.size': big ? 20 : 11}, [index]); }, 500);
}

function setTab(name) {
  document.querySelectorAll('.tab').forEach(t => t.classList.toggle('on', t.dataset.tab === name));
  el('findbar').style.display = name === 'find' ? 'flex' : 'none';
  el('meter').style.display = name === 'find' ? 'block' : 'none';
  clearScene();
  if (name === 'all') showAll(); else if (name === 'find') showFindIntro(); else showProfileForm();
}

function showAll() {
  const traces = [];
  PAGE.matches.forEach((m, n) => {
    traces.push(line(m.a_path, m.color, 5, 'dash', m.names, 1));
    traces.push(line(m.b_path, m.color, 5, 'dash', m.names, 1));
    traces[traces.length - 1].showlegend = false;
  });
  const pulses = PAGE.matches.map(m => dot(m.meet, m.color, 12, ''));
  Plotly.addTraces(plot, traces.concat(pulses));
  const first = BASE_TRACES + traces.length;
  let big = false;
  pulse = setInterval(() => {
    big = !big;
    Plotly.restyle(plot, {'marker.size': big ? 18 : 9}, PAGE.matches.map((_, n) => first + n));
  }, 600);
  Plotly.relayout(plot, PAGE.allZoom);
  say('agent', '<b>' + PAGE.matches.length + ' matches</b> found in the simulated people. Best first:');
  PAGE.matches.forEach(m => {
    const div = say('agent pair', '<b>' + m.names + '</b>\\nmeet before <b>' + m.meet_before + '</b>\\n' + m.reason);
    div.style.borderColor = m.color;
    div.addEventListener('click', () => Plotly.relayout(plot, m.zoom));
  });
  const end = say('agent', 'No match for you? <span class="link">Pick your crush.</span>');
  end.querySelector('.link').addEventListener('click', () => setTab('find'));
}

function fillCrushes() {
  const me = el('me').value, crush = el('crush');
  const saved = PAGE.order.filter(id => PAGE.runs[me + '|' + id]);
  const rest = PAGE.order.filter(id => id !== me && !PAGE.runs[me + '|' + id]);
  crush.innerHTML = saved.concat(rest).map(id =>
    '<option value="' + id + '">' + (PAGE.runs[me + '|' + id] ? '✓ ' : '') + PAGE.names[id] + '</option>').join('');
}

function showFindIntro() {
  say('agent', 'Pick yourself and your crush below, then press <b>▶ Find my match</b>. ✓ marks a saved agent run.');
  el('dstar').textContent = '-';
  el('status').innerHTML = '';
}

function nearestIndex(traj, day) {
  let best = 0;
  traj.forEach((p, i) => { if (Math.abs(Date.parse(p.t) - Date.parse(day)) < Math.abs(Date.parse(traj[best].t) - Date.parse(day))) best = i; });
  return best;
}

function play() {
  clearScene();
  const me = el('me').value, crushId = el('crush').value, run = PAGE.runs[me + '|' + crushId];
  if (!run) {
    say('agent', 'No saved run for this pair yet. Run: <code>uv run --locked python -m pipeline.catalyst --me ' +
        me + ' --crush ' + crushId + '</code>, then rebuild the page.');
    return;
  }
  const pts = traj => traj.map(p => p.xyz);
  const meName = PAGE.names[me], crushName = PAGE.names[crushId];
  const scene = [
    line(PAGE.past[me], ME, 6, 'solid', meName + ' (last 8 weeks)'),
    line(pts(run.base_traj), ME, 4, 'dot', meName + ' with no change'),
    line(PAGE.past[crushId], CRUSH, 6, 'solid', crushName + ' (last 8 weeks)'),
    line(pts(run.crush_traj), CRUSH, 4, 'dot', crushName + ' ahead'),
    dot(run.base_traj[0].xyz, ME, 7, 'you (' + meName + ')'),
    dot(run.crush_traj[0].xyz, CRUSH, 7, crushName),
  ];
  Plotly.addTraces(plot, scene);
  Plotly.relayout(plot, run.zoom);
  const guessTrace = {};
  let next = BASE_TRACES + scene.length;
  const roundOf = {};
  run.rounds.forEach(r => r.guesses.forEach(g => roundOf[g] = r.round));
  const fresh = run.guesses.map(g => {
    guessTrace[g.id] = next++;
    const color = ROUNDS[(roundOf[g.id] - 1) % ROUNDS.length];
    return line([g.traj[0].xyz], color, 3, 'dash', 'what if: ' + g.give_up + ' → ' + g.toward);
  });
  Plotly.addTraces(plot, fresh);
  el('dstar').textContent = run.start_d_star.toFixed(3);
  el('status').innerHTML = '<span class="no">no meeting</span>';

  let t = 300;
  const at = (ms, fn) => { t += ms; timers.push(setTimeout(fn, t)); };
  const byId = {};
  run.guesses.forEach(g => byId[g.id] = g);
  at(0, () => say('agent', 'I looked at where everyone is heading. <b>No match for you right now.</b>'));
  at(1400, () => say('user', 'What about ' + crushName + '? 🙈'));
  at(1200, () => say('agent', 'Your paths pass close but never cross. Let me test a few futures for you.'));
  for (const r of run.rounds) {
    if (r.thought) at(1300, () => say('think', r.thought));
    at(700, () => el('modal').textContent = '⚡ Modal: ' + r.guesses.length + ' futures in parallel');
    for (const gid of r.guesses) {
      const g = byId[gid], index = guessTrace[gid];
      for (let k = 2; k <= g.traj.length; k++) {
        at(120, () => Plotly.restyle(plot, (u => ({x: [u.x], y: [u.y], z: [u.z]}))(cols(pts(g.traj.slice(0, k)))), [index]));
      }
      at(200, () => {
        const mark = g.meets ? '<span class="ok">✓ you meet ' + g.when + '</span>' : '<span class="no">✗ no meeting</span>';
        say('test', 'what if ' + g.give_up + ' → ' + g.toward + '\\nd* = ' + g.d_star.toFixed(3) + '  ' + mark);
        el('dstar').textContent = g.d_star.toFixed(3);
        el('status').innerHTML = g.meets ? '<span class="ok">you meet ' + g.when + '</span>' : '<span class="no">no meeting</span>';
      });
    }
    at(400, () => {
      const failed = r.guesses.filter(id => !byId[id].meets).map(id => guessTrace[id]);
      if (failed.length) Plotly.restyle(plot, {opacity: 0.25}, failed);
      el('modal').textContent = '';
    });
  }
  const plan = run.plan;
  if (!plan) { at(1200, () => say('agent', 'No future met ' + crushName + ' this time.')); return; }
  const kept = byId[plan.guess];
  at(1200, () => {
    Plotly.restyle(plot, {'line.color': GREEN, 'line.width': 10, 'line.dash': 'solid', opacity: 1}, [guessTrace[kept.id]]);
    const i = nearestIndex(kept.traj, kept.t_star), j = nearestIndex(run.crush_traj, kept.t_star);
    const meet = kept.traj[i].xyz.map((v, k) => (v + run.crush_traj[j].xyz[k]) / 2);
    Plotly.addTraces(plot, dot(meet, GREEN, 12, 'meet ' + kept.when));
    startPulse(plot.data.length - 1);
    el('dstar').textContent = kept.d_star.toFixed(3);
    el('status').innerHTML = '<span class="ok">you meet ' + kept.when + '</span>';
    say('agent plan', '<b>Found it.</b> Move a little from ' + kept.give_up + ' to ' + kept.toward +
        ' and your paths cross around <b>' + kept.when + '</b>.\\n\\n' + plan.steps.map((s, n) => (n + 1) + '. ' + s).join('\\n'));
  });
  at(2000, () => say('agent', 'And when you do, send this:'));
  at(1100, () => say('first', plan.first_message));
}

const P = PAGE.profile;
const to3 = x => [0, 1, 2].map(k => x.reduce((s, xi, i) => s + xi * P.to3d[i][k], 0) + P.to3d[x.length][k]);
const mean = list => list[0].map((_, k) => list.reduce((s, p) => s + p[k], 0) / list.length);

function profilePoint(before, lately) {
  const old = mean(before.map(t => P.spots[t])), now = mean(lately.map(t => P.spots[t]));
  return {x: now.map((n, k) => (2 * n + old[k]) / 3), v: now.map((n, k) => (n - old[k]) / 26)};
}

function closestToEveryone(x, v) {
  return P.x.map((xs, n) => {
    const r = xs.map((a, k) => a - x[k]), dv = P.v[n].map((a, k) => a - v[k]);
    const speed2 = dv.reduce((s, a) => s + a * a, 0);
    const t = speed2 > 1e-12 ? -r.reduce((s, a, k) => s + a * dv[k], 0) / speed2 : 0;
    const dNow = Math.hypot(...r), d = Math.hypot(...r.map((a, k) => a + dv[k] * t));
    return {n, t, d, dNow, meets: t >= 1 && t <= 8 && d < 0.5 * dNow};
  });
}

function boxes(group, max) {
  return Object.keys(P.spots).map(t => '<label><input type="checkbox" name="' + group + '" value="' + t + '"> ' + t + '</label>').join('');
}

function showProfileForm() {
  if (!P) { say('agent', 'Profiles need the real data.json (the fake one has no embeddings).'); return; }
  const form = say('agent form', '<b>Create my profile</b>\\nName <input type="text" id="pname" value="You">\\n' +
    '<b>What were you into six months ago?</b> (2 to 3)\\n' + boxes('before') +
    '\\n<b>What are you getting into lately?</b> (1 to 2)\\n' + boxes('lately') +
    '\\n<button id="place">Place me</button>' + (P.gmail ? ' <button id="gmail">Connect Gmail (simulated)</button>' : ''));
  form.style.maxWidth = '100%';
  el('place').addEventListener('click', placeMe);
  if (P.gmail) el('gmail').addEventListener('click', replayGmail);
}

function picked(group) { return [...document.querySelectorAll('input[name=' + group + ']:checked')].map(i => i.value); }

function replayGmail() {
  const g = P.gmail;
  say('agent', 'Reading a <b>simulated inbox</b> (no real account). Emails Claude opened:');
  g.opened.forEach((s, n) => timers.push(setTimeout(() => say('test', '✉ ' + s), 400 * (n + 1))));
  timers.push(setTimeout(() => {
    el('pname').value = g.name;
    document.querySelectorAll('input[type=checkbox]').forEach(i =>
      i.checked = (i.name === 'before' ? g.before : g.lately).includes(i.value));
    if (g.explanation) say('agent', g.explanation);
    placeMe();
  }, 400 * (g.opened.length + 2)));
}

function placeMe() {
  const before = picked('before'), lately = picked('lately');
  if (before.length < 2 || before.length > 3 || lately.length < 1 || lately.length > 2) {
    say('agent', 'Pick 2 to 3 topics from six months ago and 1 to 2 from lately.'); return;
  }
  const name = el('pname').value.replace(/[<>&"]/g, '');
  const {x, v} = profilePoint(before, lately);
  const path = [...Array(9).keys()].map(w => to3(x.map((a, k) => a + v[k] * w)));
  const all = closestToEveryone(x, v).filter(m => m.meets).sort((a, b) => a.d - b.d);
  const traces = [line(path, '#ffffff', 5, 'dash', name + ', next 8 weeks'), dot(path[0], '#ffffff', 9, name)];
  const focus = path.slice();
  all.slice(0, 3).forEach(m => {
    const other = [...Array(9).keys()].map(w => to3(P.x[m.n].map((a, k) => a + P.v[m.n][k] * w)));
    traces.push(line(other, GREEN, 4, 'dash', P.names[m.n]));
    focus.push(...other);
  });
  Plotly.addTraces(plot, traces);
  const lo = [0, 1, 2].map(k => Math.min(...focus.map(p => p[k]))), hi = [0, 1, 2].map(k => Math.max(...focus.map(p => p[k])));
  const half = 0.7 * Math.max(...hi.map((h, k) => h - lo[k]), 0.02);
  const zoom = {};
  'xyz'.split('').forEach((a, k) => zoom['scene.' + a + 'axis.range'] = [(lo[k] + hi[k]) / 2 - half, (lo[k] + hi[k]) / 2 + half]);
  Plotly.relayout(plot, zoom);
  if (all.length) {
    const best = all[0], day = new Date(Date.parse(P.now) + Math.round(best.t * 7) * 86400000);
    const when = day.toLocaleDateString('en-GB', {day: '2-digit', month: 'long'});
    say('agent plan', 'You already match with <b>' + P.names[best.n] + '</b>: meet before <b>' + when + '</b>.' +
        (all.length > 1 ? '\\nAlso close: ' + all.slice(1, 3).map(m => P.names[m.n]).join(', ') + '.' : ''));
  } else {
    const end = say('agent', 'No match yet. <span class="link">Pick your crush.</span>');
    end.querySelector('.link').addEventListener('click', () => setTab('find'));
  }
}

document.querySelectorAll('.tab').forEach(t => t.addEventListener('click', () => setTab(t.dataset.tab)));
el('me').innerHTML = PAGE.order.map(id =>
  '<option value="' + id + '">' + (PAGE.saved_me.includes(id) ? '✓ ' : '') + PAGE.names[id] + '</option>').join('');
el('me').addEventListener('change', fillCrushes);
fillCrushes();
el('play').addEventListener('click', play);
setTab('all');
"""


def nice(day):
    return f"{date.fromisoformat(day):%d %B}" if day else "?"


def cube(points, margin=0.6):
    points = np.asarray(points, dtype=float)
    middle, half = (points.min(0) + points.max(0)) / 2, margin * max(np.ptp(points, axis=0).max(), 1e-3)
    return {f"scene.{k}axis.range": [middle[j] - half, middle[j] + half] for j, k in enumerate("xyz")}


def load_runs(paths):
    runs = {}
    for path in paths:
        try:
            run = json.loads(path.read_text(encoding="utf-8"))
            runs[f"{run['me']}|{run['crush']}"] = run
        except (OSError, ValueError, KeyError) as error:
            print(f"skipped {path}: {error}")
    return runs


def clean_run(run, past):
    """Escape Claude's text and keep only what the page replays."""
    guesses = [dict(id=g["id"], give_up=escape(g["give_up"]), toward=escape(g["toward"]), meets=g["meets"],
                    d_star=g["d_star"], t_star=g["t_star"], when=nice(g["t_star"]), traj=g["traj"])
               for g in run["guesses"]]
    plan = run.get("plan")
    if plan:
        plan = dict(guess=plan["guess"], steps=[escape(s) for s in plan["steps"]],
                    first_message=escape(plan["first_message"]))
    focus = [p["xyz"] for k in ("base_traj", "crush_traj") for p in run[k]]
    focus += [p["xyz"] for g in run["guesses"] for p in g["traj"]] + past[run["me"]] + past[run["crush"]]
    start = run.get("start_d_star", min((g["d_star"] for g in run["guesses"]), default=0.0))
    return dict(base_traj=run["base_traj"], crush_traj=run["crush_traj"], guesses=guesses, plan=plan,
                rounds=[dict(round=r["round"], guesses=r["guesses"], thought=escape(r.get("thought") or ""))
                        for r in run["rounds"]],
                start_d_star=start, zoom=cube(focus))


def onboard_replay(topics):
    """The saved 'Connect Gmail (simulated)' run, if Agent 1 wrote one."""
    try:
        run = json.loads(ONBOARD.read_text(encoding="utf-8"))
        subjects = {e["id"]: e["subject"] for e in json.loads(INBOX.read_text(encoding="utf-8"))["emails"]}
    except (OSError, ValueError, KeyError):
        return None
    if not set(run["before"] + run["lately"]) <= topics:
        return None
    return dict(name=escape(run["name"]), before=run["before"], lately=run["lately"],
                opened=[escape(subjects.get(i, i)) for i in run["opened"]],
                explanation=escape(run.get("explanation", "")))


def page_data(data, runs):
    ids, weeks, now_index, path = positions(data)
    row = {pid: n for n, pid in enumerate(ids)}
    past = {pid: path[row[pid], now_index - PAST_WEEKS:now_index + 1].round(4).tolist() for pid in ids}
    names = {pid: escape(data.people[pid]["name"]) for pid in ids}

    matches = []
    for n, c in enumerate(c for c in detected(data) if c["a"] in row and c["b"] in row):
        t_meet = weeks_from(data.now, c["t_star"])
        last = min(now_index + int(np.ceil(t_meet)), len(weeks) - 1)
        a, b = (path[row[pid], now_index:last + 1] for pid in (c["a"], c["b"]))
        meet = [(float(np.interp(t_meet, weeks, path[row[c["a"]], :, k])) +
                 float(np.interp(t_meet, weeks, path[row[c["b"]], :, k]))) / 2 for k in range(3)]
        matches.append(dict(names=f"{names[c['a']]} + {names[c['b']]}", color=COLORS[n % len(COLORS)],
                            meet_before=nice(c.get("meet_before")), reason=escape(c.get("reason") or "") or "reason pending",
                            a_path=a.round(4).tolist(), b_path=b.round(4).tolist(), meet=meet,
                            zoom=cube(np.vstack([a, b]))))
    all_points = [p for m in matches for p in m["a_path"] + m["b_path"]]

    saved = [k.split("|") for k in runs if all(pid in row for pid in k.split("|"))]
    saved_me = [me for me, _ in saved]
    order = saved_me + sorted((pid for pid in ids if pid not in saved_me), key=lambda pid: names[pid])
    profile = profile_world(data)
    if profile:
        profile["names"] = [escape(data.people[pid]["name"]) for pid in profile["ids"]]
        profile["now"] = data.now.isoformat()
        profile["gmail"] = onboard_replay(set(profile["spots"]))
    return dict(names=names, order=order, saved_me=saved_me, past=past, matches=matches, profile=profile,
                allZoom=cube(all_points) if all_points else {},
                runs={f"{me}|{crush}": clean_run(runs[f"{me}|{crush}"], past) for me, crush in saved})


def build_figure(data, page):
    everyone = []
    for pts in page["past"].values():
        everyone += pts + [[None] * 3]
    xs, ys, zs = zip(*everyone) if everyone else ([], [], [])
    fig = go.Figure([go.Scatter3d(x=xs, y=ys, z=zs, mode="lines", name="everyone, last 8 weeks",
                                  line=dict(width=1.5, color="#6e7681"), opacity=0.35, hoverinfo="skip")])
    fig.update_layout(
        template="plotly_dark", paper_bgcolor="#0d1117", margin=dict(l=0, r=0, t=40, b=0),
        title="Simulated people · past 8 weeks, then possible futures", legend=dict(x=0.01, y=0.02),
        scene=dict(aspectmode="cube", **{f"{k}axis": dict(title="", showticklabels=False) for k in "xyz"}),
    )
    return fig


def build_page(data, runs):
    page = page_data(data, runs)
    plot = build_figure(data, page).to_html(full_html=False, include_plotlyjs=True,
                                             default_width="100%", default_height="100%")
    page_json = json.dumps(page, ensure_ascii=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Soul Collider · find my match</title><style>{CSS}</style></head>
<body><div class="layout">
<div class="plot">{plot}
  <div class="meter" id="meter"><div class="label">closest you and your crush get (d*)</div>
    <div class="value" id="dstar">-</div><div class="status" id="status"></div><div class="modal" id="modal"></div></div>
</div>
<div class="phone">
  <div class="top">Soul Collider<small>chat with your matchmaker agent</small></div>
  <div class="tabs"><div class="tab" data-tab="all">All matches</div><div class="tab" data-tab="find">Find my match</div>
    <div class="tab" data-tab="profile">Create my profile</div></div>
  <div class="chat" id="chat"></div>
  <div class="note">Simulated people. Replay of real agent runs (Claude + Modal), saved before the demo.</div>
  <div class="bar" id="findbar"><select id="me" title="Me"></select><select id="crush" title="My crush"></select>
    <button id="play">▶ Find my match</button></div>
</div>
</div><script>const PAGE = {page_json};</script><script>{SCRIPT}</script></body></html>"""


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=None)
    args = parser.parse_args(argv)
    started = time.perf_counter()
    data = load(args.data or default_path())
    paths = ([CATALYST] if CATALYST.exists() else []) + sorted(RUNS_DIR.glob("*.json"))
    runs = load_runs(paths)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(build_page(data, runs), encoding="utf-8")
    print(f"{len(runs)} saved runs, written {OUT} in {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
