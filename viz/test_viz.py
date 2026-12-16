import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fake_data import closest_approach  # noqa: E402
from load import FAKE_PATH, REQUIRED_KEYS, broken_references, load  # noqa: E402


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
