"""The agent, run through the real SDK tool runner with scripted Claude replies (no network)."""
import json
import sys
from datetime import date
from types import SimpleNamespace

import anthropic
import httpx2
import pytest

import pipeline
from pipeline import agent

GOOD = ("You've both been posting about climbing lately, from the purple route to a first rope. "
        "Meet before mid-January, while you are both still hooked.")
DATA = {
    "meta": {"now": "2026-12-16", "start": "2026-06-17"},
    "people": [{"id": "p0001", "name": "Zoë Kaur", "profile": "Into running."},
               {"id": "p0002", "name": "Ben Silva", "profile": "Into coffee."}],
    "bank": [{"id": "b0001", "topic": "climbing", "text": "Finally sent the purple route."},
             {"id": "b0002", "topic": "climbing", "text": "Bought my own rope."}],
    "posts": [{"person": "p0001", "t": "2026-11-01", "bank_id": "b0001"},
              {"person": "p0001", "t": "2026-12-01", "bank_id": "b0001"},
              {"person": "p0002", "t": "2026-12-10", "bank_id": "b0001"},
              {"person": "p0002", "t": "2026-12-05", "bank_id": "b0002"}],
    "traj": [{"person": "p0001", "t": "2026-12-16", "xyz": [0.1, 0.2, 0.3]}],
    "collisions": [],
    "branches": [],
}


def load_world(path=None):
    return SimpleNamespace(data=DATA, names={p["id"]: p["name"] for p in DATA["people"]},
                           now=date(2026, 12, 16))


def find(world, horizon=8, top=10):
    pair = {"a": "p0001", "b": "p0002", "t_star": "2027-01-12", "d_star": 0.08,
            "meet_before": "2027-01-10", "evidence": {"a": ["b0001"], "b": ["b0002"]}, "reason": ""}
    return [{"id": "c01", **pair}, {"id": "c02", **pair}]


@pytest.fixture
def maker():
    return agent.Matchmaker(load_world(), find, max_intros=1)


@pytest.fixture
def data_file(tmp_path, monkeypatch):
    stub = SimpleNamespace(load_world=load_world, find_collisions=find)
    monkeypatch.setitem(sys.modules, "pipeline.collisions", stub)
    monkeypatch.setattr(pipeline, "collisions", stub, raising=False)
    path = tmp_path / "data.json"
    path.write_text(json.dumps(DATA, indent=1), encoding="utf-8", newline="\n")
    return path


def call(name, **args):
    return {"type": "tool_use", "id": f"toolu_{name}", "name": name, "input": args}


def fake_claude(*turns, status=200):
    """A real client whose server replies with `turns`. Returns it and the requests it received."""
    requests, turns = [], iter(turns)

    def reply(request):
        requests.append((request.headers, json.loads(request.content)))
        if status != 200:
            return httpx2.Response(status, json={"type": "error", "error": {"type": "x", "message": "no"}})
        stop, *content = next(turns)
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
            "content": content, "stop_reason": stop, "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1}})

    http = httpx2.Client(transport=httpx2.MockTransport(reply))
    return anthropic.Anthropic(api_key="test", http_client=http, max_retries=0), requests


SCAN = ("tool_use", call("find_collisions", horizon_weeks=8))
READ = ("tool_use", call("get_evidence", collision_id="c01"))
SEND = ("tool_use", call("send_intro", collision_id="c01", reason=GOOD))
DONE = ("end_turn", {"type": "text", "text": "Done."})


def test_full_run_changes_only_collisions(data_file, capsys):
    bad = ("tool_use", call("send_intro", collision_id="c01", reason="Too short."))
    client, requests = fake_claude(SCAN, READ, bad, SEND, DONE)
    agent.main(["--intros", "1"], client, data_file)

    expected = find(None)
    expected[0]["reason"] = GOOD
    assert data_file.read_bytes() == json.dumps({**DATA, "collisions": expected}, indent=1).encode()
    assert [p.name for p in data_file.parent.iterdir()] == ["data.json"]

    headers, first = requests[0]
    assert first["model"] == "claude-opus-5-5" and first["fallbacks"] == "default"
    assert "server-side-fallback-2026-07-01" in headers["anthropic-beta"]
    assert first["output_config"] == {"effort": "low"}
    assert [t["name"] for t in first["tools"]] == ["find_collisions", "get_evidence", "send_intro"]
    results = [json.dumps(body["messages"][-1]) for _, body in requests[1:]]
    assert "purple route" in results[1] and "exactly 2" in results[2] and "Sent c01" in results[3]
    assert "> send_intro(c01)" in capsys.readouterr().out


@pytest.mark.parametrize("turns", [
    [SCAN, READ, SEND, ("refusal",)],
    [SCAN, READ, SEND, ("max_tokens", {"type": "text", "text": "I"})],
    [SCAN, DONE],             # no intro sent
    [SCAN] * 9,               # never finishes
])
def test_failed_run_writes_nothing(data_file, turns):
    before = data_file.read_bytes()
    with pytest.raises(SystemExit, match="unchanged"):
        agent.main(["--intros", "1"], fake_claude(*turns)[0], data_file)
    assert data_file.read_bytes() == before


def test_rejected_login_gives_one_line(data_file):
    with pytest.raises(SystemExit) as stop:
        agent.main([], fake_claude(status=401)[0], data_file)
    assert stop.value.code == agent.NO_LOGIN


def test_missing_login_gives_one_line(data_file, tmp_path, monkeypatch):
    for name in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(name, raising=False)
    client, requests = fake_claude()
    client.api_key = None
    with pytest.raises(SystemExit) as stop:
        agent.main([], client, data_file)
    assert stop.value.code == agent.NO_LOGIN and not requests


def test_evidence_has_texts_topic_and_own_latest_date(maker):
    maker.find_collisions()
    got = json.loads(maker.get_evidence("c01"))
    assert got["a"] == {"name": "Zoë Kaur", "profile": "Into running.", "posts": [
        {"topic": "climbing", "text": "Finally sent the purple route.", "last_posted": "2026-12-01"}]}
    assert got["b"]["posts"][0]["last_posted"] == "2026-12-05"


def test_send_intro_rules(maker):
    assert "call find_collisions first" in maker.send_intro("c01", GOOD)
    maker.find_collisions()
    assert "unknown id" in maker.send_intro("c99", GOOD)
    assert "get_evidence" in maker.send_intro("c01", GOOD)
    maker.get_evidence("c01")
    for reason in ["", "One sentence only.", GOOD + " And a third one.", GOOD[:-1]]:
        assert "exactly 2" in maker.send_intro("c01", reason)
    assert "characters" in maker.send_intro("c01", "Hello. Meet.")
    assert "characters" in maker.send_intro("c01", "a" * 400 + ". Meet.")
    assert not maker.sent
    assert maker.send_intro("c01", GOOD).startswith("Sent c01")
    assert "already sent" in maker.send_intro("c01", GOOD)
    maker.get_evidence("c02")
    assert "Stop here" in maker.send_intro("c02", GOOD)
    assert "already sent" in maker.find_collisions()  # a rescan must not lose the intros
    assert [c["id"] for c in maker.sent] == ["c01"]
