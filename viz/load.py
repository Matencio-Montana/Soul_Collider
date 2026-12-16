"""Read data.json (SCHEMA.md) and build lookups by id."""
import argparse
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
REAL_PATH = ROOT / "data" / "data.json"
FAKE_PATH = ROOT / "viz" / "fake" / "data.json"
REQUIRED_KEYS = ("meta", "people", "bank", "posts", "traj", "collisions", "branches")


@dataclass
class Data:
    raw: dict
    path: Path
    now: date
    start: date
    people: dict          # id -> person
    bank: dict            # id -> bank post
    posts_by_person: dict  # id -> list of posts, time-sorted
    traj: dict            # id -> (dates array of datetime64[D], xyz array (T, 3)), time-sorted
    collisions: list
    branches: list


def default_path():
    return REAL_PATH if REAL_PATH.exists() else FAKE_PATH


def path_from_args(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=None, help="data.json to read")
    args, _ = parser.parse_known_args(argv)
    return args.data or default_path()


def load(path=None):
    path = Path(path or default_path())
    if not path.exists():
        raise SystemExit(f"data file not found: {path}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    missing = [k for k in REQUIRED_KEYS if k not in raw]
    if missing:
        raise SystemExit(f"{path} is missing top-level keys: {', '.join(missing)} (see SCHEMA.md)")

    posts_by_person = defaultdict(list)
    for post in sorted(raw["posts"], key=lambda p: p["t"]):
        posts_by_person[post["person"]].append(post)

    points = defaultdict(list)
    for point in raw["traj"]:
        points[point["person"]].append((point["t"], point["xyz"]))
    traj = {}
    for pid, pts in points.items():
        pts.sort(key=lambda p: p[0])
        traj[pid] = (np.array([t for t, _ in pts], dtype="datetime64[D]"),
                     np.array([xyz for _, xyz in pts], dtype=float))

    return Data(
        raw=raw, path=path,
        now=date.fromisoformat(raw["meta"]["now"]),
        start=date.fromisoformat(raw["meta"]["start"]),
        people={p["id"]: p for p in raw["people"]},
        bank={b["id"]: b for b in raw["bank"]},
        posts_by_person=dict(posts_by_person),
        traj=traj,
        collisions=raw["collisions"],
        branches=raw["branches"],
    )


def broken_references(data):
    """Return a list of problems: ids used but not defined, shared evidence posts."""
    problems = []

    def need(kind, ids, known):
        for i in ids:
            if i not in known:
                problems.append(f"{kind}: unknown id {i}")

    need("posts.person", (p["person"] for p in data.raw["posts"]), data.people)
    need("posts.bank_id", (p["bank_id"] for p in data.raw["posts"]), data.bank)
    need("traj.person", data.traj, data.people)
    collision_ids = set()
    for c in data.collisions:
        collision_ids.add(c["id"])
        need(f"collision {c['id']}", (c["a"], c["b"]), data.people)
        need(f"collision {c['id']} evidence", c["evidence"]["a"] + c["evidence"]["b"], data.bank)
        if set(c["evidence"]["a"]) & set(c["evidence"]["b"]):
            problems.append(f"collision {c['id']}: same bank post in both evidence lists")
    for br in data.branches:
        need("branch.collision", [br["collision"]], collision_ids)
        need("branch.person", [br["person"]], data.people)
    return problems


if __name__ == "__main__":
    data = load(path_from_args())
    problems = broken_references(data)
    print(f"{data.path}: {len(data.people)} people, {len(data.bank)} bank posts, "
          f"{len(data.raw['posts'])} posts, {len(data.collisions)} collisions, "
          f"{len(data.branches)} branches")
    print("\n".join(problems) if problems else "all references ok")
    raise SystemExit(1 if problems else 0)
