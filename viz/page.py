"""The demo page: one 3D scene in five short steps. Writes viz/out/demo.html (offline, one file)."""
import json
import re
import time
from collections import Counter
from datetime import date
from pathlib import Path

import numpy as np

from animation import COLORS, TOP, detected, on_grid, positions, weeks_from, what_ifs
from load import load, path_from_args

TEMPLATE = Path(__file__).with_name("page.html")
OUT = Path(__file__).with_name("out") / "demo.html"


def nice_date(day):
    d = date.fromisoformat(day)
    return f"{d.day} {d:%B}"


def nice_topic(topic):
    return re.sub(r"\bai\b", "AI", topic)


def topics_by_week(data, person, weeks):
    """The two topics a person posts about most around each week, never looking past today."""
    posts = [(weeks_from(data.now, p["t"][:10]), data.bank[p["bank_id"]]["topic"])
             for p in data.posts_by_person.get(person, [])]
    out = []
    for w in weeks[weeks <= 0]:
        near = Counter(topic for t, topic in posts if abs(t - w) <= 3)
        out.append(" + ".join(sorted(nice_topic(t) for t, _ in near.most_common(2))))
    return out


def side(data, collision, key, row, weeks):
    pid = collision[key]
    return {"name": data.people[pid]["name"], "row": row[pid], "topics": topics_by_week(data, pid, weeks),
            "posts": [data.bank[b]["text"] for b in collision.get("evidence", {}).get(key, []) if b in data.bank]}


def what_if(data, collision, branch, row):
    """The what-if pair: three paths from today, one point per week."""
    other = collision["b"] if branch["person"] == collision["a"] else collision["a"]
    weeks = np.arange(len(branch["traj"]))
    path = {k: np.round(on_grid(branch[k], data.now, weeks), 4).tolist()
            for k in ("traj", "base_traj", "partner_traj")}
    return {"id": collision["id"], "rows": [row[collision[k]] for k in "ab" if collision[k] in row], "who": data.people[branch["person"]]["name"], "other": data.people[other]["name"],
            "trait": nice_topic(branch["trait"]), "instead": nice_topic(branch["instead_of"]),
            "meet": weeks_from(data.now, branch["t_star"]), "meetDate": nice_date(branch["t_star"]), **path}


def page_data(data):
    ids, weeks, _, path = positions(data)
    row = {pid: n for n, pid in enumerate(ids)}
    pairs = [{"id": c["id"], "color": COLORS[n % len(COLORS)], "a": side(data, c, "a", row, weeks),
              "b": side(data, c, "b", row, weeks), "meet": weeks_from(data.now, c["t_star"]),
              "before": nice_date(c["meet_before"]), "reason": (c.get("reason") or "").strip()}
             for n, c in enumerate(detected(data)[:TOP]) if c["a"] in row and c["b"] in row]
    return {"now": data.now.isoformat(), "firstWeek": int(weeks[0]), "path": np.round(path, 4).tolist(),
            "pairs": pairs, "whatIf": next((what_if(data, c, b, row) for c, b in what_ifs(data)), None)}


def build_page(data):
    blob = json.dumps(page_data(data), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    html = TEMPLATE.read_text(encoding="utf-8").replace("__PEOPLE__", str(len(data.people)))
    return html.replace("__DATA__", blob)


def main():
    started = time.perf_counter()
    data = load(path_from_args())
    html = build_page(data)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(html, encoding="utf-8")
    print(f"read {data.path}, written {OUT} in {time.perf_counter() - started:.1f}s")


if __name__ == "__main__":
    main()
