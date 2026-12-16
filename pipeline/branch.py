"""One "what if": a pair that will just miss each other, and the small change that makes them meet.

Run: uv run --locked python -m pipeline.branch [--data path]
"""
import argparse
import json
import math
import os
from datetime import timedelta
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA

from pipeline.collisions import DATA, RECENT, closest_approach, evidence, load_world
from pipeline.paths import smooth, topic_positions
from pipeline.people import WEEKS

HORIZON = 8                        # weeks, like the detector
SHIFTS = (0.02, 0.03, 0.04, 0.05)  # share of attention moved per week, smallest first
CLOSE = 0.05                       # the changed pair must get at least this close


def meets(t, d_now, d_star):
    """The detector's own rule, see find_collisions."""
    return (t >= 1) & (t <= HORIZON) & (d_star < 0.5 * d_now)


def projection(world, vecs):
    """The 3D view of `traj`: (position today, velocity per week, position of each bank post)."""
    spots = topic_positions(world.data["bank"], vecs)
    fits = [smooth([w for w, _ in ps], spots[[i for _, i in ps]], np.arange(-WEEKS, 1))
            for ps in world.posts.values()]
    past = np.array([x for x, _ in fits])
    pca = PCA(3, svd_solver="full").fit(past.reshape(-1, past.shape[-1]))
    mine = pca.transform(past.reshape(-1, past.shape[-1]))

    stored = {(p["person"], p["t"]): p["xyz"] for p in world.data["traj"]}
    days = [(world.now + timedelta(weeks=int(w))).isoformat() for w in range(-WEEKS, 1)]
    stored = np.array([stored[pid, day] for pid in world.ids for day in days])
    sign = np.where((mine * stored).sum(0) < 0, -1, 1)  # a refit can flip an axis
    error = np.abs(mine * sign - stored).max()
    if error > 0.005:
        raise SystemExit(f"the 3D projection does not match traj (off by {error:.4f})")
    velocity = np.array([v[-1] for _, v in fits]) @ pca.components_.T
    return pca.transform(past[:, -1]) * sign, velocity * sign, pca.transform(spots) * sign


def find_swaps(world, spots3):
    """Every swap that turns a near-miss into a meeting, biggest change in the 3D view first."""
    topics = [b["topic"] for b in world.data["bank"]]
    first = {t: topics.index(t) for t in dict.fromkeys(topics)}
    one_hot = np.array([[t == u for u in first] for t in topics], float)
    column = {t: k for k, t in enumerate(first)}
    recent = [{topics[i] for w, i in ps if w >= -RECENT} for ps in world.posts.values()]
    shares = [smooth([w for w, _ in ps], one_hot[[i for _, i in ps]], 0)
              for ps in world.posts.values()]

    found = []
    a, b, t, d_now, d_star = closest_approach(world.x, world.v)
    near_miss = (t >= 1) & (t <= HORIZON) & ~meets(t, d_now, d_star)
    for n in np.flatnonzero(near_miss):
        for who, partner in ((a[n], b[n]), (b[n], a[n])):
            for old in sorted(recent[who] - recent[partner]):
                for new in sorted(recent[partner] - recent[who]):
                    for s in SHIFTS:
                        v = world.v[[who, partner]]
                        v[0] += s * (world.spots[first[new]] - world.spots[first[old]])
                        _, _, t2, now2, d2 = (r[0] for r in closest_approach(world.x[[who, partner]], v))
                        share, slope = (k[0, column[old]] for k in shares[who])
                        # They cannot give up more of the old topic than they would have by then.
                        if not meets(t2, now2, d2) or d2 >= CLOSE or share + (slope - s) * t2 < 0:
                            continue
                        step3 = s * (spots3[first[new]] - spots3[first[old]])
                        found.append({
                            "a": a[n], "b": b[n], "who": who, "partner": partner, "old": old, "new": new,
                            "s": s, "t_before": t[n], "d_before": d_star[n], "t": t2, "d": d2,
                            "step3": step3, "visible": float(np.linalg.norm(step3) * t2)})
                        break  # the smallest shift that works is enough
    return sorted(found, key=lambda f: -f["visible"])


def make_blocks(world, best, x3, v3):
    """The near-miss collision and its branch, as in SCHEMA.md."""
    def day(weeks):
        return world.now + timedelta(days=round(float(weeks) * 7))

    detected = [c for c in world.data["collisions"] if c.get("kind") != "near_miss"]
    number = max((int(c["id"][1:]) for c in detected), default=0) + 1
    a, b, who, partner = (world.ids[best[k]] for k in ("a", "b", "who", "partner"))
    collision = {
        "id": f"c{number:02d}", "a": a, "b": b,
        "t_star": day(best["t_before"]).isoformat(), "d_star": round(float(best["d_before"]), 4),
        "meet_before": (day(best["t_before"]) - timedelta(days=2)).isoformat(),
        "evidence": evidence(world, a, b, float(best["t_before"])),
        "reason": "", "kind": "near_miss",
    }

    def line(i, step=0):
        return [{"t": day(w).isoformat(), "xyz": [round(float(c), 4) for c in x3[i] + w * (v3[i] + step)]}
                for w in range(math.ceil(best["t"]) + 2)]  # at least a week past the meeting

    branch = {
        "collision": collision["id"], "person": who, "trait": best["new"], "instead_of": best["old"],
        "t0": world.now.isoformat(), "traj": line(best["who"], best["step3"]),
        "partner_traj": line(best["partner"]), "base_traj": line(best["who"]),
        "t_star": day(best["t"]).isoformat(), "d_star": round(float(best["d"]), 4),
    }
    return [*detected, collision], [branch]


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=DATA / "data.json")
    path = parser.parse_args(argv).data
    world = load_world(path)
    x3, v3, spots3 = projection(world, np.load(DATA / "bank_vecs.npy"))
    swaps = find_swaps(world, spots3)
    if not swaps:
        raise SystemExit("No small swap makes a near-miss pair meet. The file is unchanged.")
    for f in swaps[:5]:
        print(f"{world.names[world.ids[f['who']]]} ({world.ids[f['who']]}) with "
              f"{world.names[world.ids[f['partner']]]} ({world.ids[f['partner']]}): "
              f"{f['old']} -> {f['new']}, {f['s']:.0%} a week, d_star {f['d_before']:.3f} -> {f['d']:.3f} "
              f"in {f['t']:.1f} weeks, 3D change {f['visible']:.3f}")
    world.data["collisions"], world.data["branches"] = make_blocks(world, swaps[0], x3, v3)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(world.data, indent=1), encoding="utf-8", newline="\n")
    os.replace(temp, path)
    print(f"{len(swaps)} swaps work, the first one is saved in {path.name}")


if __name__ == "__main__":
    main()
