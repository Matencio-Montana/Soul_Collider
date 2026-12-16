"""The format of data.json, and the maths that makes it."""
import copy
import json
from datetime import date

import numpy as np
import pytest

from pipeline.check_data import DATA, check
from pipeline.make_data import build, read_bank
from pipeline.paths import smooth, topic_positions


@pytest.fixture(scope="module")
def vecs():
    return np.load(DATA / "bank_vecs.npy")


@pytest.fixture(scope="module")
def committed():
    return json.loads((DATA / "data.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def full(committed):
    """The committed data plus one valid collision and branch, so every rule has something to check."""
    data = copy.deepcopy(committed)
    own = {p: [x["bank_id"] for x in data["posts"] if x["person"] == p] for p in ("p0001", "p0002")}
    only_b = next(x for x in own["p0002"] if x not in own["p0001"])
    data["collisions"] = [{
        "id": "c01", "a": "p0001", "b": "p0002", "t_star": "2027-01-12", "d_star": 0.1,
        "meet_before": "2027-01-10", "reason": "",
        "evidence": {"a": [own["p0001"][0]], "b": [only_b]}}]
    data["branches"] = [{
        "collision": "c01", "person": "p0001", "trait": "robotics", "t0": "2026-12-16",
        "traj": [{"t": "2026-12-23", "xyz": [0, 0, 0]}, {"t": "2026-12-30", "xyz": [0, 0, 1]}],
        "t_star": "2027-01-05", "d_star": 0.05}]
    return data


def test_committed_data_is_valid(committed, full, vecs):
    assert check(committed, vecs) == []
    assert check({**full, "new_block": 1}, vecs) == []


def same_evidence(d):
    d["collisions"][0]["evidence"]["b"] = d["collisions"][0]["evidence"]["a"]


def foreign_evidence(d):
    own = {p["bank_id"] for p in d["posts"] if p["person"] == "p0001"}
    d["collisions"][0]["evidence"]["a"] = [next(b["id"] for b in d["bank"] if b["id"] not in own)]


BROKEN = {
    "missing block": lambda d: d.pop("traj"),
    "missing field 'name'": lambda d: d["people"][0].pop("name"),
    "bad id format in people": lambda d: d["people"][0].update(id="p1"),
    "duplicate id in bank": lambda d: d["bank"][1].update(id="b0001"),
    "id not in bank": lambda d: d["posts"][0].update(bank_id="b9999"),
    "'t' is not a YYYY-MM-DD date": lambda d: d["posts"][0].update(t="16/12/2026"),
    "post outside": lambda d: d["posts"][0].update(t="2026-12-17"),
    "traj is not weekly": lambda d: d["traj"].pop(5),
    "traj does not end at meta.now": lambda d: d["traj"].pop(26),
    "'xyz' is not a list of 3": lambda d: d["traj"][0].update(xyz=[0.0, 0.0, float("nan")]),
    "t_star is not after": lambda d: d["collisions"][0].update(t_star="2026-12-16"),
    "meet_before is after": lambda d: d["collisions"][0].update(meet_before="2027-01-13"),
    "with themselves": lambda d: d["collisions"][0].update(b="p0001"),
    "same post for both": same_evidence,
    "evidence never posted": foreign_evidence,
    "id not in collisions": lambda d: d["branches"][0].update(collision="c09"),
    "'traj' is not a list": lambda d: d["branches"][0].update(traj=None),
}


@pytest.mark.parametrize("message", BROKEN)
def test_broken_data_is_caught(full, message):
    data = copy.deepcopy(full)
    BROKEN[message](data)
    assert any(message in line for line in check(data))


def test_broken_vectors_and_long_lists(full, vecs):
    assert "wrong shape" in check(full, vecs[:-1])[0]
    assert "NaN" in check(full, np.full_like(vecs, np.nan))[0]
    data = copy.deepcopy(full)
    for post in data["posts"]:
        post["bank_id"] = "b9999"
    lines = [x for x in check(data) if x.startswith("id not in bank")]
    assert len(lines) == 4 and lines[-1].endswith(f"{len(data['posts'])} in total")


def test_same_seed_same_data(vecs):
    bank = read_bank()
    assert build(20, bank, vecs, seed=1) == build(20, bank, vecs, seed=1)
    assert build(20, bank, vecs, seed=1) != build(20, bank, vecs, seed=2)


def test_smooth_is_exact_on_a_straight_line():
    weeks = np.sort(np.random.default_rng(0).uniform(-26, 0, 60))
    start, speed = np.array([1.0, -2.0, 0.5]), np.array([0.3, 0.0, -0.1])
    at = np.array([-26.0, -10.0, 0.0])
    pos, vel = smooth(weeks, start + weeks[:, None] * speed, at)
    np.testing.assert_allclose(pos, start + at[:, None] * speed, atol=1e-9)
    np.testing.assert_allclose(vel, np.tile(speed, (3, 1)), atol=1e-9)


def test_planted_pairs_get_closer(committed, vecs):
    data, planted = build(50, committed["bank"], vecs)
    spots = topic_positions(data["bank"], vecs)
    index = {b["id"]: i for i, b in enumerate(data["bank"])}
    now = date.fromisoformat(data["meta"]["now"])

    def path(person):
        ps = [p for p in data["posts"] if p["person"] == person]
        weeks = [(date.fromisoformat(p["t"]) - now).days / 7 for p in ps]
        return smooth(weeks, spots[[index[p["bank_id"]] for p in ps]], [-8, -4, 0])[0]

    pairs = [p for p in planted if p["kind"] == "collision"]
    assert pairs
    for pair in pairs:
        gap = np.linalg.norm(path(pair["a"]) - path(pair["b"]), axis=1)
        assert gap[0] > gap[1] > gap[2], pair
