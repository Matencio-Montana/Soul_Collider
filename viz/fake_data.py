"""Write viz/fake/data.json in the SCHEMA.md format, with collisions computed from fake paths."""
import argparse
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import config  # noqa: E402

NOW, START = date(2026, 12, 16), date(2026, 6, 16)
DIM, PAST_WEEKS, PLANTED, TOP, POSTS_PER_PERSON = 10, 26, 5, 10, 20
HORIZON_WEEKS = 8

BANK = {
    "climbing": [
        "Finally sent the green overhang at the bouldering gym tonight.",
        "Rented shoes for the last time. Bought my own pair today.",
        "Anyone up for an early session at the climbing wall on Saturday?",
        "Taped fingers, sore forearms, very happy.",
        "Watched a documentary on free solo and could not sleep after.",
        "First time leading outdoors. Terrified, then hooked.",
        "Hangboard routine week 3: still alive.",
        "Climbing is just puzzles you solve with your whole body.",
    ],
    "robotics": [
        "Soldered my first servo board. Only one small burn.",
        "Built a robot hand that can almost hold a cup.",
        "Spent the evening tuning a PID loop. It finally stopped wobbling.",
        "Ordered a cheap robot arm kit to learn inverse kinematics.",
        "Grippers are so much harder than they look.",
        "My line-following robot beat my nephew's. Proud and petty.",
        "Reading about soft robotics: tentacles made of silicone.",
        "Taught a tiny robot to wave hello. It waves at the fridge too.",
    ],
    "baking": [
        "Day 4 of keeping a sourdough starter alive. Named it Doug.",
        "My first loaf with a real ear. Photos do not do it justice.",
        "Tried laminated dough. Kitchen is now 40% butter.",
        "Swapped some starter with a neighbour. Bread friends are real.",
        "Burned the bottom, nailed the crumb. Progress.",
        "Rye is a different beast. Sticky, sour, great.",
        "Baked cinnamon buns at 6am for no reason.",
        "Learning to read dough instead of the clock.",
    ],
    "jazz piano": [
        "Learning my first ii-V-I voicings. Fingers confused.",
        "Went to a late jazz jam and stayed until 2am.",
        "Transcribed eight bars of a Bill Evans solo. Took all weekend.",
        "Bought a second-hand keyboard. Neighbours not consulted.",
        "Walking bass lines in the left hand feel like magic.",
        "Played in public for the first time. Hands shaking, worth it.",
        "Practising scales with a metronome on 2 and 4.",
        "Every chord sounds better with a ninth.",
    ],
    "gardening": [
        "Planted garlic in the balcony boxes. See you in July.",
        "Our community garden has a waiting list. I am on it.",
        "Tomatoes: 3. Snails: 40.",
        "Composting is just slow cooking for worms.",
        "Saved seeds from this year's beans for the first time.",
        "Built a raised bed out of old pallets.",
        "Learning which weeds are actually salad.",
        "Morning watering before work is my meditation now.",
    ],
}

FIRST_NAMES = [
    "Ada", "Ben", "Chloe", "Dev", "Elif", "Farah", "Gus", "Hana", "Ilan", "Jade", "Kofi", "Lena",
    "Malik", "Nora", "Omar", "Priya", "Quinn", "Rosa", "Sami", "Tara", "Uma", "Viktor", "Wen",
    "Xavi", "Yara", "Zane", "Amir", "Bea", "Cyrus", "Dara", "Eli", "Freya", "Gio", "Hugo", "Isla",
    "Jonas", "Kira", "Luca", "Mei", "Nico", "Olga", "Pablo", "Rhea", "Sven", "Theo", "Ines",
    "Wanda", "Yusuf", "Zoe", "Arlo",
]
LAST_INITIALS = "ABCDEFGHJKLMNPRSTW"
CITIES = ["London", "Paris", "Berlin", "Lisbon", "Madrid", "Amsterdam"]


def closest_approach(x, v, a, b):
    """For pairs (a, b) moving linearly: t* = -(r.v)/|v|^2, d* = |r + v t*|, d_now = |r|."""
    r, u = x[a] - x[b], v[a] - v[b]
    t_star = -(r * u).sum(1) / ((u * u).sum(1) + 1e-12)
    d_star = np.linalg.norm(r + u * t_star[:, None], axis=1)
    return t_star, d_star, np.linalg.norm(r, axis=1)


def iso(d):
    return d.isoformat()


def week_date(weeks_from_now):
    return NOW + timedelta(days=round(7 * float(weeks_from_now)))


def make(n_people):
    rng = np.random.default_rng(config.SEED)
    weeks = np.arange(-PAST_WEEKS, 1)  # 0 = now

    topics = list(BANK)
    topic_centre = rng.normal(0, 1, (len(topics), DIM))
    bank = []
    for k, topic in enumerate(topics):
        for text in BANK[topic]:
            bank.append({"id": f"b{len(bank) + 1:04d}", "topic": topic, "text": text})
    bank_topic = np.array([topics.index(b["topic"]) for b in bank])

    pos_now = rng.normal(0, 1, (n_people, DIM))
    speed = rng.normal(0, 0.03, (n_people, DIM))
    for k in range(PLANTED):  # converging pairs; the detector below never reads this
        meet, when = topic_centre[k % len(topics)] + rng.normal(0, 0.3, DIM), rng.integers(3, 7)
        for p in (2 * k, 2 * k + 1):
            pos_now[p] = meet + rng.normal(0, 0.35, DIM)
            speed[p] = (meet - pos_now[p]) / when
    wobble = rng.normal(0, 0.008, (n_people, len(weeks), DIM)).cumsum(1)
    wobble -= wobble[:, -1:, :]
    past = pos_now[:, None, :] + speed[:, None, :] * weeks[None, :, None] + wobble

    x, v = past[:, -1], (past[:, -1] - past[:, -5]) / 4  # velocity: mean weekly move, last 4 weeks
    a, b = np.triu_indices(n_people, 1)
    t_star, d_star, d_now = closest_approach(x, v, a, b)
    ok = (t_star >= 1) & (t_star <= HORIZON_WEEKS) & (d_star < 0.5 * d_now)
    best = [i for i in np.argsort(d_star) if ok[i]][:TOP]

    ahead = np.arange(1, HORIZON_WEEKS + 1)
    future = x[:, None, :] + v[:, None, :] * ahead[None, :, None]
    flat = np.concatenate([past, future], axis=1).reshape(-1, DIM)
    mean = flat.mean(0)
    pca_axes = np.linalg.svd(flat - mean, full_matrices=False)[2][:3]

    def project(points):
        return np.round((points - mean) @ pca_axes.T, 4).tolist()

    pid = [f"p{i + 1:04d}" for i in range(n_people)]

    def nearest_topics(point):
        return np.argsort(np.linalg.norm(topic_centre - point, axis=1))

    people, posts = [], []
    for i in range(n_people):
        name = f"{FIRST_NAMES[i % len(FIRST_NAMES)]} {LAST_INITIALS[(i * 7) % len(LAST_INITIALS)]}."
        favourite = [topics[k] for k in nearest_topics(x[i])[:2]]
        people.append({"id": pid[i], "name": name,
                       "profile": f"{rng.integers(22, 45)}, {CITIES[i % len(CITIES)]}. "
                                  f"Into {favourite[0]} and {favourite[1]}."})
        for w in np.sort(rng.choice(len(weeks), POSTS_PER_PERSON)):
            dist = np.linalg.norm(topic_centre - past[i, w], axis=1)
            weight = np.exp(-(dist ** 2) / 2)
            topic = rng.choice(len(topics), p=weight / weight.sum())
            post_date = week_date(weeks[w]) - timedelta(days=int(rng.integers(0, 7)))
            bank_id = bank[rng.choice(np.flatnonzero(bank_topic == topic))]["id"]
            posts.append({"person": pid[i], "t": iso(max(post_date, START)), "bank_id": bank_id})

    traj = [{"person": pid[i], "t": iso(week_date(w)), "xyz": xyz}
            for i in range(n_people) for w, xyz in zip(weeks, project(past[i]))]

    bank_topic_by_id = {bk["id"]: bk["topic"] for bk in bank}

    def evidence_for(person, topic, exclude):
        mine = [p["bank_id"] for p in reversed(posts) if p["person"] == person]
        on_topic = [bid for bid in mine if bank_topic_by_id[bid] == topic and bid not in exclude]
        others = [bid for bid in mine if bid not in exclude and bid not in on_topic]
        return list(dict.fromkeys(on_topic + others))[:2]

    collisions = []
    for rank, i in enumerate(best, 1):
        meeting_point = (x[a[i]] + x[b[i]] + (v[a[i]] + v[b[i]]) * t_star[i]) / 2
        topic = topics[nearest_topics(meeting_point)[0]]
        ev_a = evidence_for(pid[a[i]], topic, exclude=set())
        ev_b = evidence_for(pid[b[i]], topic, exclude=set(ev_a))
        meet = week_date(t_star[i])
        meet_before = max(meet - timedelta(days=3), NOW + timedelta(days=1))
        name_a, name_b = people[a[i]]["name"], people[b[i]]["name"]
        collisions.append({
            "id": f"c{rank:02d}", "a": pid[a[i]], "b": pid[b[i]],
            "t_star": iso(meet), "d_star": round(float(d_star[i]), 3),
            "meet_before": iso(meet_before),
            "evidence": {"a": ev_a, "b": ev_b},
            "reason": f"{name_a} and {name_b}, you have both been drifting toward {topic} "
                      f"for weeks. Meet before {meet_before:%d %B}, before your paths split.",
        })

    branches = []
    if best:  # what if the pair with the widest gap (a near-miss) had one person aim at the other?
        rank = int(np.argmax([d_star[i] for i in best]))
        i = best[rank]
        pa, pb = a[i], b[i]
        weeks_to_meet = max(2, int(round(t_star[i])) - 1)
        target = x[pb] + v[pb] * weeks_to_meet
        new_v = (target - x[pa]) / weeks_to_meet
        steps = np.arange(1, weeks_to_meet + 4)
        branch_path = x[pa] + new_v * steps[:, None]
        bt, bd, _ = closest_approach(np.stack([x[pa], x[pb]]), np.stack([new_v, v[pb]]),
                                     np.array([0]), np.array([1]))
        branches.append({
            "collision": collisions[rank]["id"], "person": pid[pa],
            "trait": topics[nearest_topics(target)[0]], "t0": iso(NOW),
            "traj": [{"t": iso(week_date(s)), "xyz": xyz}
                     for s, xyz in zip(steps, project(branch_path))],
            "t_star": iso(week_date(bt[0])), "d_star": round(float(bd[0]), 3),
        })

    planted = {(2 * k, 2 * k + 1) for k in range(PLANTED)}
    for c, i in zip(collisions, best):
        tag = "planted" if (a[i], b[i]) in planted else "natural"
        print(f"{c['id']} {c['a']}+{c['b']}: d_now {d_now[i]:.2f} -> d* {d_star[i]:.2f} "
              f"in {t_star[i]:.1f} weeks ({tag})")

    return {
        "meta": {"now": iso(NOW), "start": iso(START)},
        "people": people, "bank": bank, "posts": posts, "traj": traj,
        "collisions": collisions, "branches": branches,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--n", type=int, default=50)
    parser.add_argument("--out", type=Path, default=Path(__file__).with_name("fake") / "data.json")
    args = parser.parse_args()
    data = make(args.n)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(data, indent=1), encoding="utf-8")
    print(f"written: {args.out}")
