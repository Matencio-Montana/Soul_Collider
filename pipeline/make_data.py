"""Build data/data.json. Run: uv run --locked python -m pipeline.make_data [--people 50] [--local] [--force]"""
import argparse
import hashlib
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from sklearn.decomposition import PCA

import config
from pipeline import people
from pipeline.collisions import find_collisions, make_world
from pipeline.paths import smooth, topic_positions

ROOT = Path(__file__).parents[1]
DATA = ROOT / "data"
NOW = date(2026, 12, 16)


def day(week):
    return (NOW + timedelta(days=round(week * 7))).isoformat()


def read_bank():
    bank, topic = [], None
    for line in (ROOT / "pipeline/bank.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("# "):
            topic = line[2:]
        elif line:
            bank.append({"id": f"b{len(bank) + 1:04d}", "topic": topic, "text": line})
    return bank


def bank_vectors(bank, local):
    """Embed the bank once. Runs again only if a post or the model changes."""
    texts = [b["text"] for b in bank]
    key = hashlib.sha256("\n".join([config.EMBED_REVISION, *texts]).encode()).hexdigest()
    vec_file, key_file = DATA / "bank_vecs.npy", DATA / "bank_vecs.key"
    if vec_file.exists() and key_file.exists() and key_file.read_text().strip() == key:
        return np.load(vec_file)
    from pipeline.embed import embed

    vecs = embed(texts, local=local)
    np.save(vec_file, vecs)
    key_file.write_text(key + "\n")
    return vecs


def build(n_people, bank, vecs, seed=config.SEED):
    rng = np.random.default_rng(seed)
    topics = list(dict.fromkeys(b["topic"] for b in bank))
    by_topic = [[i for i, b in enumerate(bank) if b["topic"] == t] for t in topics]
    near = people.topic_neighbours(np.array([vecs[i].mean(0) for i in by_topic]))

    paths, planted = people.simulate(n_people, near, rng)
    ids = [f"p{i + 1:04d}" for i in range(n_people)]
    written = [people.write_posts(p, by_topic, rng) for p in paths]

    persons = []
    for pid, name, (_, shares) in zip(ids, people.names(n_people, rng), paths):
        first = [topics[i] for i in np.argsort(-shares[0], kind="stable") if shares[0][i] > 0]
        persons.append({"id": pid, "name": name, "profile": "Into " + ", ".join(first) + "."})

    grid = np.arange(-people.WEEKS, 1)
    spots = topic_positions(bank, vecs)
    tracks = np.array([smooth([w for w, _ in ps], spots[[i for _, i in ps]], grid)[0]
                       for ps in written])
    flat = tracks.reshape(-1, tracks.shape[-1])
    xyz = PCA(3, svd_solver="full").fit_transform(flat).reshape(n_people, len(grid), 3)

    data = {
        "meta": {"now": NOW.isoformat(), "start": day(-people.WEEKS)},
        "people": persons,
        "bank": bank,
        "posts": [{"person": pid, "t": day(w), "bank_id": bank[i]["id"]}
                  for pid, ps in zip(ids, written) for w, i in ps],
        "traj": [{"person": pid, "t": day(w), "xyz": [round(float(v), 4) for v in xyz[p, g]]}
                 for p, pid in enumerate(ids) for g, w in enumerate(grid)],
        "collisions": [],
        "branches": [],
    }
    for pair in planted:
        pair["a"], pair["b"] = ids[pair["a"]], ids[pair["b"]]
    return data, planted


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--people", type=int, default=50)
    args.add_argument("--local", action="store_true", help="embed on this computer, not Modal")
    args.add_argument("--force", action="store_true", help="overwrite intros written by Claude")
    args = args.parse_args()
    DATA.mkdir(exist_ok=True)
    out = DATA / "data.json"
    if out.exists() and not args.force:
        if any(c["reason"] for c in json.loads(out.read_text(encoding="utf-8"))["collisions"]):
            raise SystemExit("data.json holds intros written by Claude. Use --force to erase them.")
    bank = read_bank()
    vecs = bank_vectors(bank, args.local)
    data, planted = build(args.people, bank, vecs)
    data["collisions"] = find_collisions(make_world(data, vecs))  # pipeline.agent adds the reasons
    for name, content in [("data.json", data), ("planted.json", planted)]:
        (DATA / name).write_text(json.dumps(content, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(data['people'])} people, {len(bank)} bank posts, {len(data['posts'])} posts, "
          f"{len(data['traj'])} path points, {len(data['collisions'])} collisions -> data/data.json")


if __name__ == "__main__":
    main()
