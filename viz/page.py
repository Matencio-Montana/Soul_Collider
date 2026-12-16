"""The demo page: 3D animation plus a WhatsApp-style intro card. Writes viz/out/demo.html."""
import re
import time
from datetime import date
from html import escape
from pathlib import Path

from animation import COLORS, TOP, WHAT_IF_COLOR, build_figure, detected, what_ifs
from load import load, path_from_args

OUT = Path(__file__).with_name("out") / "demo.html"

CSS = """
body { margin: 0; background: #0d1117; color: #e6edf3; font-family: system-ui, sans-serif; }
.layout { display: flex; height: 100vh; }
.plot { flex: 1 1 auto; min-width: 0; }
.plot > div, .plot .plotly-graph-div { height: 100% !important; }
.side { order: 1; flex: none; width: 420px; padding: 16px; box-sizing: border-box; overflow-y: auto; background: #161b22; }
select { width: 100%; padding: 8px; font-size: 15px; background: #0d1117; color: #e6edf3;
         border: 1px solid #30363d; border-radius: 6px; }
.card { display: none; margin-top: 14px; border-radius: 12px; overflow: hidden;
        background: #0b141a; border-top: 6px solid var(--accent); }
.card.shown { display: block; }
.head { background: #202c33; padding: 12px 14px; }
.head .who { font-weight: 600; font-size: 17px; }
.head .profile { color: #8696a0; font-size: 13px; margin-top: 2px; }
.chat { padding: 14px; background: #0b141a; }
.bubble { background: #005c4b; border-radius: 8px 0 8px 8px; padding: 12px 14px; margin-left: 24px; }
.reason { font-size: 21px; line-height: 1.35; }
.pending { color: #8696a0; font-style: italic; }
.meet { margin-top: 10px; font-size: 19px; font-weight: 700; color: #ffd279; }
.evidence { margin-top: 14px; }
.evidence h4 { margin: 10px 0 6px; font-size: 13px; color: #8696a0; font-weight: 600; }
.post { background: #202c33; border-radius: 0 8px 8px 8px; padding: 8px 10px; margin: 0 24px 6px 0;
        font-size: 14px; }
.post .topic { color: #8696a0; font-size: 11px; text-transform: uppercase; }
.small { color: #8696a0; font-size: 12px; margin-top: 12px; }
.note { color: #8696a0; font-size: 12px; margin-top: 14px; }
"""

SCRIPT = """
const picker = document.getElementById('collision');
const everyone = {};
for (const k of 'xyz') everyone[`scene.${k}axis.range`] =
  [...document.querySelector('.plotly-graph-div').layout.scene[`${k}axis`].range];
picker.addEventListener('change', () => {
  document.querySelectorAll('.card').forEach(card =>
    card.classList.toggle('shown', card.dataset.id === picker.value));
  // Frames never set the trace-level opacity, so this dimming survives while the animation plays.
  const plot = document.querySelector('.plotly-graph-div');
  const drawn = plot.data.some(t => t.legendgroup === picker.value);
  Plotly.restyle(plot, {opacity: plot.data.map(t =>
    !drawn || !t.legendgroup || t.legendgroup === picker.value ? 1 : 0.12)});
  Plotly.relayout(plot, plot.layout.meta.zoom[picker.value] || everyone);
});
"""


def person_line(person):
    return f'<div class="who">{escape(person["name"])}</div><div class="profile">{escape(person.get("profile", ""))}</div>'


def evidence_block(data, person, bank_ids):
    posts = "".join(
        f'<div class="post"><div class="topic">{escape(data.bank[bid]["topic"])}</div>'
        f'{escape(data.bank[bid]["text"])}</div>'
        for bid in bank_ids if bid in data.bank)
    return f'<h4>{escape(person["name"])} posted</h4>{posts or "<div class=pending>no posts</div>"}'


def nice_date(day):
    try:
        return f"{date.fromisoformat(day):%d %B}"
    except (TypeError, ValueError):
        return escape(str(day))


def what_if_html(data, collision, branch):
    name = escape(data.people[branch["person"]]["name"])
    trait, old = (escape(re.sub(r"\bai\b", "AI", branch[k])) for k in ("trait", "instead_of"))
    return (f'On their current paths, they just miss each other. What if {name} got into {trait} instead of {old}? '
            f'Then they would meet around {nice_date(branch["t_star"])}.')


def card(data, collision, rank, shown, branch=None):
    a, b = data.people[collision["a"]], data.people[collision["b"]]
    reason = (collision.get("reason") or "").strip()
    reason_html = escape(reason) if reason else '<span class="pending">reason pending</span>'
    meet_before = collision.get("meet_before")
    meet_html = f'<div class="meet">Meet before {nice_date(meet_before)}</div>' if meet_before else ""
    evidence = collision.get("evidence", {})
    accent = COLORS[rank % len(COLORS)] if rank < TOP else "#8696a0"
    gap = "Interests closest on"
    if branch:
        reason_html, meet_html, accent = what_if_html(data, collision, branch), "", WHAT_IF_COLOR
        gap = "Without the change, interests closest on"
    return f"""
<div class="card{' shown' if shown else ''}" data-id="{escape(collision['id'])}" style="--accent:{accent}">
  <div class="head">{person_line(a)}</div>
  <div class="head">{person_line(b)}</div>
  <div class="chat">
    <div class="bubble"><div class="reason">{reason_html}</div>{meet_html}</div>
    <div class="evidence">
      {evidence_block(data, a, evidence.get("a", []))}
      {evidence_block(data, b, evidence.get("b", []))}
    </div>
    <div class="small">{gap} {nice_date(collision.get("t_star", "?"))}
      · gap {escape(str(collision.get("d_star", "?")))} (0 = same interests)</div>
  </div>
</div>"""


def build_page(data, fig):
    usable = [c for c in detected(data) if c["a"] in data.people and c["b"] in data.people]
    options = "".join(
        f'<option value="{escape(c["id"])}">#{n + 1} {escape(data.people[c["a"]]["name"])} + '
        f'{escape(data.people[c["b"]]["name"])} · {escape(str(c.get("t_star", "")))}</option>'
        for n, c in enumerate(usable))
    cards = "".join(card(data, c, n, n == 0) for n, c in enumerate(usable))
    branches = what_ifs(data)
    for c, branch in branches:
        options += (f'<option value="{escape(c["id"])}">What if: {escape(data.people[c["a"]]["name"])} + '
                    f'{escape(data.people[c["b"]]["name"])}</option>')
        cards += card(data, c, TOP, not usable, branch)
    what_if_note = " The what if is computed, not a detected pair." if branches else ""
    plot = fig.to_html(full_html=False, include_plotlyjs=True, auto_play=False,
                       default_width="100%", default_height="100%")
    # The side panel comes first in the page: Plotly measures its space as soon as it is reached.
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Soul Collider</title><style>{CSS}</style></head>
<body><div class="layout">
<div class="side">
  <select id="collision">{options or '<option>no collisions</option>'}</select>
  {cards}
  <div class="note">All people are simulated. Intro texts written by Claude from their posts.{what_if_note}</div>
</div>
<div class="plot">{plot}</div>
</div><script>{SCRIPT}</script></body></html>"""


def main():
    started = time.perf_counter()
    data = load(path_from_args())
    html = build_page(data, build_figure(data))
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"read {data.path}, written {OUT} in {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
