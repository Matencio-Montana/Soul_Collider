"""Find pairs of people whose paths are about to meet. Run: python -m pipeline.collisions"""
import json
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA

from pipeline.paths import smooth, topic_positions

DATA = Path(__file__).parents[1] / "data"
DIMS = 50
RECENT = 8  # weeks of posts that count as evidence


@dataclass
class World:
    data: dict
    ids: list
    names: dict          # id -> name
    x: np.ndarray        # position today, one row per person
    v: np.ndarray        # velocity per week
    now: date
    spots: np.ndarray    # position of each bank post, same space as x
    posts: dict          # id -> [(week, bank index)], week 0 is today


def make_world(data, vecs):
    now = date.fromisoformat(data["meta"]["now"])
    spots = topic_positions(data["bank"], vecs)
    spots = PCA(min(DIMS, *spots.shape), svd_solver="full").fit_transform(spots)
    index = {b["id"]: i for i, b in enumerate(data["bank"])}
    posts = {p["id"]: [] for p in data["people"]}
    for p in data["posts"]:
        week = (date.fromisoformat(p["t"]) - now).days / 7
        posts[p["person"]].append((week, index[p["bank_id"]]))
    fits = [smooth([w for w, _ in ps], spots[[i for _, i in ps]], 0) for ps in posts.values()]
    x, v = (np.array([f[k][0] for f in fits]) for k in (0, 1))
    names = {p["id"]: p["name"] for p in data["people"]}
    return World(data, list(posts), names, x, v, now, spots, posts)


def load_world(path=None):
    """`path` is another data.json; the bank vectors always come from data/."""
    data = json.loads(Path(path or DATA / "data.json").read_text(encoding="utf-8"))
    return make_world(data, np.load(DATA / "bank_vecs.npy"))


def closest_approach(x, v):
    """For every pair a < b: when they are closest if both keep going straight, and how close.

    t_star is negative for pairs that are already moving apart.
    """
    a, b = np.triu_indices(len(x), k=1)
    r, dv = x[a] - x[b], v[a] - v[b]
    speed2 = (dv**2).sum(1)
    # Same velocity: the distance never changes, so "closest" is today.
    t_star = np.divide(-(r * dv).sum(1), speed2, out=np.zeros(len(a)), where=speed2 > 1e-12)
    d_now = np.linalg.norm(r, axis=1)
    d_star = np.linalg.norm(r + dv * t_star[:, None], axis=1)
    return a, b, t_star, d_now, d_star


def evidence(world, a, b, t_star, k=3):
    """Up to k recent posts per person, from the topics nearest to where they will meet.

    `t_star` is a date string, as in a collision, or a number of weeks from now.
    """
    if isinstance(t_star, str):
        t_star = (date.fromisoformat(t_star) - world.now).days / 7
    pair = [world.ids.index(a), world.ids.index(b)]
    meeting = (world.x[pair] + world.v[pair] * t_star).mean(0)
    bank = world.data["bank"]
    dist = np.linalg.norm(world.spots - meeting, axis=1)

    def ranked(person):
        """Newest post of each near topic, then the second newest of each, and so on."""
        recent, seen = {}, set()
        for week, i in sorted(world.posts[person], reverse=True):
            if week >= -RECENT and i not in seen:
                seen.add(i)
                recent.setdefault(bank[i]["topic"], []).append(i)
        topics = sorted(recent.values(), key=lambda own: dist[own[0]])
        near = [own for own in topics if dist[own[0]] <= 1.25 * dist[topics[0][0]]]
        far = [own for own in topics if own not in near]
        turns = [(turn, i) for own in near for turn, i in enumerate(own)]
        return [i for _, i in sorted(turns, key=lambda p: p[0])] + [i for own in far for i in own]

    queues, chosen = [ranked(a), ranked(b)], ([], [])
    for _ in range(k):  # take turns, so a post both have written goes to only one of them
        for queue, mine in zip(queues, chosen):
            free = [i for i in queue if i not in chosen[0] and i not in chosen[1]]
            mine.extend(free[:1])
    return {side: [bank[i]["id"] for i in mine] for side, mine in zip("ab", chosen)}


def find_collisions(world, horizon=8, top=10):
    """Pairs that meet within `horizon` weeks, closest meeting first."""
    a, b, t_star, d_now, d_star = closest_approach(world.x, world.v)
    ok = np.flatnonzero((t_star >= 1) & (t_star <= horizon) & (d_star < 0.5 * d_now))
    found = []
    for n, i in enumerate(ok[np.argsort(d_star[ok], kind="stable")][:top], 1):
        pa, pb = world.ids[a[i]], world.ids[b[i]]
        meet = world.now + timedelta(days=round(float(t_star[i]) * 7))
        found.append({
            "id": f"c{n:02d}", "a": pa, "b": pb,
            "t_star": meet.isoformat(), "d_star": round(float(d_star[i]), 4),
            # Rule: 2 days before the paths are closest, as in the SCHEMA.md example.
            "meet_before": (meet - timedelta(days=2)).isoformat(),
            "evidence": evidence(world, pa, pb, float(t_star[i])),
            "reason": "",
        })
    return found


def main():
    world = load_world()
    topic = {p["id"]: p["topic"] for p in world.data["bank"]}
    for c in find_collisions(world):
        print(f"{c['id']}  {world.names[c['a']]} + {world.names[c['b']]}  "
              f"closest {c['t_star']}, meet before {c['meet_before']}, d_star {c['d_star']:.3f}")
        for side in "ab":
            print(f"     {world.names[c[side]]}: {', '.join(topic[i] for i in c['evidence'][side])}")


if __name__ == "__main__":
    main()
