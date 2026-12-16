import json
import shutil
from datetime import date

import numpy as np
import pytest

from pipeline import branch
from pipeline.check_data import DATA, check


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    """(data before, data after) on a copy of the committed file."""
    path = tmp_path_factory.mktemp("branch") / "data.json"
    shutil.copy(DATA / "data.json", path)
    before = json.loads(path.read_text(encoding="utf-8"))
    branch.main(["--data", str(path)])
    first = path.read_bytes()
    branch.main(["--data", str(path)])
    assert path.read_bytes() == first  # running again changes nothing
    return before, json.loads(first)


def test_only_one_near_miss_is_added(result):
    before, after = result
    detected = [c for c in before["collisions"] if "kind" not in c]
    assert after["collisions"][:-1] == detected
    assert after["collisions"][-1]["kind"] == "near_miss"
    assert len(after["branches"]) == 1
    for block in ("meta", "people", "bank", "posts", "traj"):
        assert after[block] == before[block]
    assert check(after) == []


def test_the_change_makes_them_meet(result):
    after = result[1]
    pair, what_if = after["collisions"][-1], after["branches"][0]
    assert what_if["collision"] == pair["id"]
    assert what_if["d_star"] < branch.CLOSE < pair["d_star"]
    weeks = (date.fromisoformat(what_if["t_star"]) - date.fromisoformat(what_if["t0"])).days / 7
    assert 1 <= weeks <= 8
    assert (date.fromisoformat(what_if["traj"][-1]["t"]) - date.fromisoformat(what_if["t_star"])).days >= 7


def test_lines_start_where_traj_ends(result):
    after = result[1]
    pair, what_if = after["collisions"][-1], after["branches"][0]
    partner = pair["b"] if what_if["person"] == pair["a"] else pair["a"]
    today = {p["person"]: p["xyz"] for p in after["traj"] if p["t"] == after["meta"]["now"]}
    for name, person in (("traj", what_if["person"]), ("base_traj", what_if["person"]), ("partner_traj", partner)):
        assert what_if[name][0]["t"] == what_if["t0"] == after["meta"]["now"]
        assert np.allclose(what_if[name][0]["xyz"], today[person], atol=0.005)
