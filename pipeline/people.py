"""Simulated people: each one drifts between topics and posts along the way."""
import numpy as np

WEEKS = 26           # length of the history
POSTS_PER_WEEK = 7
TURN = 16            # planted pairs start converging this many weeks before today

FIRST = ("Amara Ben Chloe Diego Elif Farah Goran Hana Idris Jonas Kavya Leo Mina Noor Oskar Priya "
         "Quinn Rosa Sami Tess Umar Vera Wen Yara Zeke").split()
LAST = "Okafor Lindqvist Moreau Tanaka Silva Novak Haddad Byrne Kaur Rossi Mensah Fischer".split()


def topic_neighbours(topic_vecs, k=4):
    """The k most similar topics of each topic."""
    unit = topic_vecs / np.linalg.norm(topic_vecs, axis=1, keepdims=True)
    similar = unit @ unit.T
    np.fill_diagonal(similar, -np.inf)
    return np.argsort(-similar, axis=1)[:, :k]


def mix(topics, n_topics, shares=None):
    w = np.zeros(n_topics)
    w[list(topics)] = shares if shares is not None else 1 / len(topics)
    return w


def wander(rng, near):
    """Interest shares at 7 monthly steps: each month one interest slides to a similar topic."""
    n = len(near)
    w = mix(rng.choice(n, rng.integers(2, 4), replace=False), n)
    steps = [w]
    for _ in range(6):
        w = w.copy()
        old = rng.choice(n, p=w)
        moved = w[old] * rng.uniform(0.3, 0.7)
        w[old] -= moved
        w[rng.choice(near[old])] += moved
        steps.append(w)
    return np.linspace(-WEEKS, 0, 7), np.array(steps)


def converge(start, target, meet):
    """Stay at `start`, then head straight for `target`, arriving `meet` weeks from today."""
    done = TURN / (TURN + meet)
    now = (1 - done) * start + done * target
    return np.array([-WEEKS, -TURN, 0.0]), np.array([start, start, now])


def simulate(n_people, near, rng, n_collisions=6, n_near_misses=4):
    """Returns one (times, shares) path per person, and the planted pairs (for tests only)."""
    n = len(near)
    paths = [wander(rng, near) for _ in range(n_people)]
    order = rng.permutation(n_people)
    planted = []
    for k in range(n_collisions + n_near_misses):
        a, b = sorted(int(i) for i in order[2 * k:2 * k + 2])
        p, q, r, *start = rng.choice(n, 7, replace=False)
        near_miss = k >= n_collisions
        meet = float(rng.uniform(3, 6))
        if near_miss:  # they share their main new topic, but each has a different second one
            targets = mix([p, q], n, [0.8, 0.2]), mix([p, r], n, [0.8, 0.2])
        else:
            targets = mix([p, q], n), mix([p, q], n)
        paths[a] = converge(mix(start[:2], n), targets[0], meet)
        paths[b] = converge(mix(start[2:], n), targets[1], meet)
        planted.append({"a": a, "b": b, "weeks": round(meet, 1),
                        "kind": "near_miss" if near_miss else "collision"})
    return paths, planted


def write_posts(path, posts_by_topic, rng):
    """(week, bank index) pairs along a path. Week 0 is today.

    Each topic earns credit in proportion to its share of the person's interest, and the topic
    with the most credit is posted next. Fully random picks would bury the drift in noise.
    """
    times, shares = path
    weeks = np.sort(rng.uniform(-WEEKS, 0, WEEKS * POSTS_PER_WEEK))
    credit = rng.uniform(0, 1, shares.shape[1])
    unused, out = {}, []
    for week in weeks:
        share = np.array([np.interp(week, times, s) for s in shares.T])
        credit += share
        topic = int(np.argmax(np.where(share > 0, credit, -np.inf)))
        credit[topic] -= 1
        if not unused.get(topic):  # use every post of a topic before repeating one
            unused[topic] = list(rng.permutation(posts_by_topic[topic]))
        out.append((float(week), int(unused[topic].pop())))
    return out


def names(n, rng):
    every = [f"{f} {l}" for f in FIRST for l in LAST]
    if n > len(every):
        raise ValueError(f"only {len(every)} different names, asked for {n}")
    return [every[i] for i in rng.permutation(len(every))[:n]]
