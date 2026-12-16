import json
import sys
from datetime import timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fake_data import closest_approach  # noqa: E402
from animation import build_figure  # noqa: E402
from load import FAKE_PATH, REQUIRED_KEYS, broken_references, load  # noqa: E402
from page import build_page, page_data  # noqa: E402


def test_closest_approach_head_on():
    x = np.array([[0.0, 1.0], [0.0, -1.0]])
    v = np.array([[1.0, -0.5], [1.0, 0.5]])
    t_star, d_star, d_now = closest_approach(x, v, np.array([0]), np.array([1]))
    assert np.allclose([t_star[0], d_star[0], d_now[0]], [2.0, 0.0, 2.0])


def test_closest_approach_parallel_miss():
    x = np.array([[0.0, 0.0], [3.0, 1.0]])
    v = np.array([[1.0, 0.0], [0.0, 0.0]])
    t_star, d_star, _ = closest_approach(x, v, np.array([0]), np.array([1]))
    assert np.allclose([t_star[0], d_star[0]], [3.0, 1.0])


def test_fake_data_matches_schema():
    raw = json.loads(FAKE_PATH.read_text(encoding="utf-8"))
    assert set(REQUIRED_KEYS) <= set(raw)
    data = load(FAKE_PATH)
    assert broken_references(data) == []
    for _, xyz in data.traj.values():
        assert xyz.shape[1] == 3


def add_what_if(data):
    """Turn the fake data's last two people into a near miss with a branch."""
    a, b = list(data.traj)[-2:]
    start, end = data.traj[a][1][-1], data.traj[b][1][-1]
    days = [str(data.now + timedelta(weeks=i)) for i in range(6)]

    def points(to):
        return [{"t": t, "xyz": list(start + (to - start) * i / 5)} for i, t in enumerate(days)]

    data.collisions = data.collisions + [{
        "id": "c99", "a": a, "b": b, "kind": "near_miss", "t_star": days[3], "d_star": 0.2,
        "meet_before": days[2], "evidence": {"a": [], "b": []}, "reason": ""}]
    data.branches = [{"collision": "c99", "person": a, "trait": "robotics", "instead_of": "chess", "t0": days[0],
                      "traj": points(end), "base_traj": points(start + 1), "t_star": days[4], "d_star": 0.05,
                      "partner_traj": [{"t": t, "xyz": list(end)} for t in days]}]


def test_what_if_is_drawn_only_from_today():
    data = load(FAKE_PATH)
    add_what_if(data)
    fig = build_figure(data)
    today = next(i for i, f in enumerate(fig.frames) if "today" in f.name)
    for i, frame in enumerate(fig.frames):
        ghost = next(t for t in frame.data if (t.name or "").startswith("What if"))
        assert bool(np.isfinite(np.array(ghost.x, dtype=float)).any()) == (i >= today)
        assert all(t.opacity is None for t in frame.data)  # the picker's dimming relies on this


def test_page_with_and_without_what_if():
    data = load(FAKE_PATH)
    data.branches = []
    for c in data.collisions:
        c["reason"] = ""
    assert page_data(data)["whatIf"] is None
    add_what_if(data)
    what_if = page_data(data)["whatIf"]
    assert (what_if["trait"], what_if["instead"]) == ("robotics", "chess")
    assert all(p["id"] != "c99" for p in page_data(data)["pairs"])  # a near miss is not a detected pair
    assert "__DATA__" not in build_page(data)
