import json
from datetime import date

import numpy as np
import pytest

from pipeline.collisions import DATA, closest_approach, evidence, find_collisions, load_world


@pytest.fixture(scope="module")
def world():
    return load_world()


@pytest.fixture(scope="module")
def found(world):
    return find_collisions(world)


@pytest.fixture(scope="module")
def planted():
    pairs = json.loads((DATA / "planted.json").read_text(encoding="utf-8"))
    return {(p["a"], p["b"]): p["weeks"] for p in pairs if p["kind"] == "collision"}


def test_closest_approach_by_hand():
    # 0 and 1 approach head-on, 1 apart sideways; 2 moves away from both.
    x = np.array([[0.0, 0.0], [4.0, 1.0], [-2.0, 0.0]])
    v = np.array([[1.0, 0.0], [-1.0, 0.0], [-1.0, 0.0]])
    a, b, t, d_now, d_star = closest_approach(x, v)
    assert list(zip(a, b)) == [(0, 1), (0, 2), (1, 2)]
    assert t == pytest.approx([2, -1, 0])  # (1, 2) have equal velocities
    assert d_now == pytest.approx([17**0.5, 2, 37**0.5])
    assert d_star == pytest.approx([1, 0, 37**0.5])


def test_planted_collisions_are_found(found, planted):
    assert len({(c["a"], c["b"]) for c in found} & set(planted)) >= 5


def test_predicted_time_is_close(world, found, planted):
    for c in found:
        if (c["a"], c["b"]) in planted:
            weeks = (date.fromisoformat(c["t_star"]) - world.now).days / 7
            assert abs(weeks - planted[c["a"], c["b"]]) <= 2


def test_evidence_rules(world, found):
    assert found
    own = {(p["person"], p["bank_id"]) for p in world.data["posts"]}
    for c in found:
        a, b = c["evidence"]["a"], c["evidence"]["b"]
        assert len(a) == len(b) == 3
        assert len(set(a + b)) == 6
        assert {(c["a"], i) for i in a} | {(c["b"], i) for i in b} <= own
        # The agent may pass the date string instead of weeks.
        again = evidence(world, c["a"], c["b"], c["t_star"])
        assert len(set(again["a"] + again["b"])) == 6


def test_output_is_json(found):
    assert json.loads(json.dumps(found)) == found
