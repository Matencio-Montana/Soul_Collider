"""Check data.json against SCHEMA.md. Run: uv run --locked python -m pipeline.check_data [path]"""
import json
import math
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from config import EMBED_DIM

DATA = Path(__file__).parents[1] / "data"
SHOWN = 3  # messages printed per kind of problem

# Fields of each block. Extra fields are allowed.
TEXT, DAY, NUMBER = "text", "YYYY-MM-DD date", "finite number"
LINES = ("traj", "partner_traj", "base_traj")  # of a branch; only traj is required
XYZ, LIST, DICT = "list of 3 finite numbers", "list", "object"
FIELDS = {
    "people": {"id": TEXT, "name": TEXT, "profile": TEXT},
    "bank": {"id": TEXT, "topic": TEXT, "text": TEXT},
    "posts": {"person": TEXT, "t": DAY, "bank_id": TEXT},
    "traj": {"person": TEXT, "t": DAY, "xyz": XYZ},
    "collisions": {"id": TEXT, "a": TEXT, "b": TEXT, "t_star": DAY, "d_star": NUMBER,
                   "meet_before": DAY, "evidence": DICT, "reason": TEXT},
    "branches": {"collision": TEXT, "person": TEXT, "trait": TEXT, "t0": DAY, "traj": LIST,
                 "t_star": DAY, "d_star": NUMBER},
}
IDS = {"people": r"p\d{4}", "bank": r"b\d{4}", "collisions": r"c\d{2}"}
MAY_BE_EMPTY = ("collisions", "branches")


def is_day(v):
    try:
        return isinstance(v, str) and date.fromisoformat(v).isoformat() == v
    except ValueError:
        return False


def is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


IS = {
    TEXT: lambda v: isinstance(v, str),
    DAY: is_day,
    NUMBER: is_number,
    XYZ: lambda v: isinstance(v, list) and len(v) == 3 and all(map(is_number, v)),
    LIST: lambda v: isinstance(v, list),
    DICT: lambda v: isinstance(v, dict),
}


class Problems:
    """Groups messages by kind, so one mistake repeated 1000 times stays readable."""

    def __init__(self):
        self.kinds = defaultdict(list)

    def add(self, kind, where):
        self.kinds[kind].append(where)

    def fields(self, where, row, spec):
        if not isinstance(row, dict):
            return self.add("not an object", where)
        for name, kind in spec.items():
            if name not in row:
                self.add(f"missing field '{name}'", where)
            elif not IS[kind](row[name]):
                self.add(f"'{name}' is not a {kind}", f"{where} = {row[name]!r:.60}")

    def lines(self):
        out = []
        for kind, places in self.kinds.items():
            out += [f"{kind}: {p}" for p in places[:SHOWN]]
            if len(places) > SHOWN:
                out.append(f"{kind}: ... {len(places)} in total")
        return out


def check_shape(data, p):
    """Blocks, fields and types."""
    if not isinstance(data, dict):
        return p.add("not an object", "data.json")
    if "meta" not in data:
        p.add("missing block", "meta")
    else:
        p.fields("meta", data["meta"], {"now": DAY, "start": DAY})
    for block, spec in FIELDS.items():
        rows = data.get(block)
        if not isinstance(rows, list):
            p.add("missing block" if rows is None else "block is not a list", block)
            continue
        if not rows and block not in MAY_BE_EMPTY:
            p.add("empty block", block)
        for i, row in enumerate(rows):
            p.fields(f"{block}[{i}]", row, spec)
            if block == "branches" and isinstance(row, dict):
                p.fields(f"branches[{i}]", row, {k: LIST for k in LINES[1:] if k in row})
                for name in LINES:
                    for j, point in enumerate(row[name] if isinstance(row.get(name), list) else []):
                        p.fields(f"branches[{i}].{name}[{j}]", point, {"t": DAY, "xyz": XYZ})
            if block == "collisions" and isinstance(row, dict) and isinstance(row.get("evidence"), dict):
                check_evidence(i, row["evidence"], p)


def check_evidence(i, evidence, p):
    for side in "ab":
        posts = evidence.get(side)
        if not isinstance(posts, list) or not all(isinstance(x, str) for x in posts):
            p.add("evidence is not a list of bank ids", f"collisions[{i}].evidence.{side}")


def weekly(days):
    days = [date.fromisoformat(d) for d in days]
    return all(b - a == timedelta(days=7) for a, b in zip(days, days[1:]))


def check_content(data, p):
    """Ids, references and dates. Needs a file that passed check_shape."""
    start, now = data["meta"]["start"], data["meta"]["now"]
    if start >= now:
        p.add("meta.start is not before meta.now", f"{start}, {now}")

    ids = {}
    for block, pattern in IDS.items():
        ids[block] = set()
        for row in data[block]:
            if not re.fullmatch(pattern, row["id"]):
                p.add(f"bad id format in {block}", repr(row["id"]))
            if row["id"] in ids[block]:
                p.add(f"duplicate id in {block}", row["id"])
            ids[block].add(row["id"])

    def known(block, value, where):
        if value not in ids[block]:
            p.add(f"id not in {block}", f"{where} -> {value}")

    posted = defaultdict(set)
    for i, post in enumerate(data["posts"]):
        known("people", post["person"], f"posts[{i}]")
        known("bank", post["bank_id"], f"posts[{i}]")
        posted[post["person"]].add(post["bank_id"])
        if not start <= post["t"] <= now:
            p.add("post outside meta.start..meta.now", f"posts[{i}] on {post['t']}")

    days = defaultdict(list)
    for i, point in enumerate(data["traj"]):
        known("people", point["person"], f"traj[{i}]")
        days[point["person"]].append(point["t"])
    for person in sorted(ids["people"]):
        if person not in posted:
            p.add("person without posts", person)
        if person not in days:
            p.add("person without traj", person)
        elif not weekly(days[person]):
            p.add("traj is not weekly and in date order", person)
        elif days[person][-1] != now:
            p.add("traj does not end at meta.now", f"{person} ends {days[person][-1]}")

    pairs = {}
    for c in data["collisions"]:
        pairs[c["id"]] = c["a"], c["b"]
        if c["a"] == c["b"]:
            p.add("collision of a person with themselves", c["id"])
        if c["t_star"] <= now:
            p.add("t_star is not after meta.now", f"{c['id']} {c['t_star']}")
        if c["meet_before"] > c["t_star"]:
            p.add("meet_before is after t_star", f"{c['id']} {c['meet_before']} > {c['t_star']}")
        for side in "ab":
            known("people", c[side], f"{c['id']}.{side}")
            for post in c["evidence"][side]:
                known("bank", post, f"{c['id']}.evidence.{side}")
                if post not in posted[c[side]]:
                    p.add("evidence never posted by that person", f"{c['id']}: {c[side]} {post}")
        for post in sorted(set(c["evidence"]["a"]) & set(c["evidence"]["b"])):
            p.add("evidence shows the same post for both people", f"{c['id']}: {post}")

    for i, b in enumerate(data["branches"]):
        known("people", b["person"], f"branches[{i}]")
        known("collisions", b["collision"], f"branches[{i}]")
        if b["collision"] in pairs and b["person"] not in pairs[b["collision"]]:
            p.add("branch person is not in its collision", f"branches[{i}]")
        if b["t_star"] <= now:
            p.add("t_star is not after meta.now", f"branches[{i}] {b['t_star']}")
        line = [point["t"] for point in b["traj"]]
        if not line:
            p.add("branch without traj", f"branches[{i}]")
        elif not weekly(line) or line[0] < b["t0"]:
            p.add("branch traj is not weekly from t0", f"branches[{i}]")
        for name in LINES[1:]:
            if name in b and [point["t"] for point in b[name]] != line:
                p.add(f"{name} does not have the same dates as traj", f"branches[{i}]")


def check(data, vecs=None):
    """Problems as readable lines. An empty list means the file follows SCHEMA.md."""
    p = Problems()
    check_shape(data, p)
    if not p.kinds:
        check_content(data, p)
    if vecs is not None and isinstance(data, dict) and isinstance(data.get("bank"), list):
        if vecs.shape != (len(data["bank"]), EMBED_DIM):
            p.add("bank_vecs has the wrong shape", f"{vecs.shape}, not {(len(data['bank']), EMBED_DIM)}")
        elif not np.isfinite(vecs).all():
            p.add("bank_vecs has NaN or infinite values", f"{(~np.isfinite(vecs)).sum()} values")
    return p.lines()


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DATA / "data.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"cannot read {path}: {e}")
    vec_file = path.with_name("bank_vecs.npy")
    problems = check(data, np.load(vec_file) if vec_file.exists() else None)
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    print("OK:", ", ".join(f"{len(data[block])} {block}" for block in FIELDS)
          + ("" if vec_file.exists() else " (bank_vecs.npy not found, not checked)"))


if __name__ == "__main__":
    main()
