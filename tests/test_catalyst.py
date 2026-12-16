import json

import numpy as np
import pytest

from pipeline import branch, catalyst
from pipeline.collisions import DATA, load_world


@pytest.fixture(scope="module")
def searcher():
    vecs = np.load(DATA / "bank_vecs.npy")
    world = load_world()
    me, crush = catalyst.pick_pair(world, vecs)
    return catalyst.Searcher(world, vecs, me, crush), vecs


def topic_embedder(vecs, bank, guesses):
    """Stands in for Modal: a guess's posts embed like the bank posts of its 'toward' topic."""
    return lambda texts, local, gpu=False: [vecs[[i for i, b in enumerate(bank) if b["topic"] == g["toward"]]] for g in guesses]


def test_no_match_by_default(searcher):
    s, _ = searcher
    assert json.loads(s.my_matches())["matches"] == 0


def test_the_known_change_makes_them_meet(searcher, monkeypatch):
    s, vecs = searcher
    _, _, spots3 = branch.projection(s.world, vecs)
    known = next(f for f in branch.find_swaps(s.world, spots3) if f["who"] == s.me and f["partner"] == s.crush)
    guesses = [{"give_up": known["old"], "toward": known["new"], "posts": ["a", "b", "c"]}]
    monkeypatch.setattr(catalyst, "embed_guesses", topic_embedder(vecs, s.world.data["bank"], guesses))
    result = json.loads(s.test_futures(guesses))["results"][0]
    assert result["meets"] and result["d_star"] == pytest.approx(known["d"], abs=1e-3)
    assert "Error" in s.make_plan("g999", ["1", "2", "3"], "hi")
    assert s.make_plan(result["id"], ["1", "2", "3"], "hi").startswith("Plan saved")
    out = s.result()
    assert out["plan"]["guess"] == result["id"] and out["guesses"][0]["traj"]


def test_bad_guesses_are_refused(searcher):
    s, _ = searcher
    assert "Error" in s.test_futures([{"give_up": "not mine", "toward": "jazz", "posts": ["a", "b", "c"]}])
    assert "Error" in s.get_person("someone else")
