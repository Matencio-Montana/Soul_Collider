import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from animation import detected  # noqa: E402
from load import FAKE_PATH, load  # noqa: E402
from match import CATALYST, build_page, load_runs, page_data  # noqa: E402


def fake_run(data):
    me, crush = list(data.people)[:2]
    point = {"t": data.now.isoformat(), "xyz": [0.0, 0.0, 0.0]}
    guess = dict(id="g1", give_up="hiking", toward="<script>", meets=True, d_star=0.01, t_star="2027-01-12",
                 traj=[point, point])
    return dict(me=me, crush=crush, base_traj=[point], crush_traj=[point], guesses=[guess],
                rounds=[dict(round=1, guesses=["g1"], thought="</script> try")],
                plan=dict(guess="g1", steps=["a < b"], first_message="hi </b>"))


def test_page_lists_every_detected_pair_and_escapes_claude_text():
    data = load(FAKE_PATH)
    run = fake_run(data)
    page = page_data(data, {f"{run['me']}|{run['crush']}": run})
    assert len(page["matches"]) == len(detected(data))
    assert page["order"][0] == run["me"]
    saved = page["runs"][f"{run['me']}|{run['crush']}"]
    assert saved["guesses"][0]["toward"] == "&lt;script&gt;"
    assert "</" not in json.dumps(page).replace("<\\/", "")
    html = build_page(data, {f"{run['me']}|{run['crush']}": run})
    assert html.count("</script>") == html.count("<script")


def test_page_builds_with_no_saved_run():
    data = load(FAKE_PATH)
    assert page_data(data, {})["runs"] == {}
    assert "PAGE" in build_page(data, {})


def test_saved_run_loads():
    if CATALYST.exists():
        runs = load_runs([CATALYST])
        assert len(runs) == 1


def test_profile_maths_matches_the_detector():
    import numpy as np
    import pytest
    from collections import Counter
    from load import REAL_PATH
    from match import closest_to_everyone, profile_point, profile_world
    if not REAL_PATH.exists():
        pytest.skip("needs the real data.json")
    from pipeline.collisions import closest_approach, load_world
    world = load_world()
    data = load(REAL_PATH)
    profile = profile_world(data)
    xs, vs = np.array(profile["x"]), np.array(profile["v"])
    for c in detected(data)[:3]:
        a, b = world.ids.index(c["a"]), world.ids.index(c["b"])
        _, _, t_ref, d_now_ref, d_ref = (r[0] for r in closest_approach(world.x[[a, b]], world.v[[a, b]]))
        t, d, d_now, meets = closest_to_everyone(xs[a], vs[a], xs, vs)
        assert np.isclose(t[b], t_ref, atol=1e-2) and np.isclose(d[b], d_ref, atol=1e-3) and meets[b]

    pid = detected(data)[0]["a"]
    topic = {b["id"]: b["topic"] for b in data.raw["bank"]}
    posts = data.posts_by_person[pid]
    old = Counter(topic[p["bank_id"]] for p in posts if p["t"] < "2026-09-01").most_common(3)
    new = Counter(topic[p["bank_id"]] for p in posts if p["t"] >= "2026-10-20").most_common(2)
    spots = {t: np.array(s) for t, s in profile["spots"].items()}
    x, _ = profile_point(spots, [t for t, _ in old], [t for t, _ in new])
    dist = np.linalg.norm(xs - x, axis=1)
    assert dist[profile["ids"].index(pid)] < np.median(dist)
