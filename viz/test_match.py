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
