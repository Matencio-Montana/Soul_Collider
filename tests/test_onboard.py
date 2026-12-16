import json

from pipeline.onboard import Onboarder

INBOX = {"name": "Test Person", "emails": [
    {"id": "e1", "from": "a", "subject": "hike", "date": "2026-06-01", "body": "hike"},
    {"id": "e2", "from": "b", "subject": "photo", "date": "2026-06-02", "body": "photo"},
    {"id": "e3", "from": "c", "subject": "clay", "date": "2026-11-01", "body": "clay"},
]}
TOPICS = {"hiking", "photography", "ceramics", "climbing"}


def opened_all():
    o = Onboarder(INBOX, TOPICS)
    for i in ("e1", "e2", "e3"):
        o.read_email(i)
    return o


GOOD = dict(before=["hiking", "photography"], lately=["ceramics"],
            evidence={"hiking": ["e1"], "photography": ["e2"], "ceramics": ["e3"]})


def test_list_emails_hides_bodies():
    listed = json.loads(Onboarder(INBOX, TOPICS).list_emails())
    assert listed and all("body" not in e for e in listed)


def test_accepts_valid_interests():
    o = opened_all()
    assert o.set_interests(**GOOD) == "Saved."
    assert o.result["evidence"]["ceramics"] == ["e3"]


def test_refuses_topic_not_in_bank():
    o = opened_all()
    args = {**GOOD, "lately": ["knitting"], "evidence": {**GOOD["evidence"], "knitting": ["e3"]}}
    assert o.set_interests(**args).startswith("Error") and o.result is None


def test_refuses_topic_without_evidence():
    o = opened_all()
    args = {**GOOD, "evidence": {"hiking": ["e1"], "photography": ["e2"]}}
    assert o.set_interests(**args).startswith("Error")


def test_refuses_evidence_from_unopened_email():
    o = Onboarder(INBOX, TOPICS)
    o.read_email("e1")
    o.read_email("e2")
    assert o.set_interests(**GOOD).startswith("Error")


def test_refuses_wrong_counts():
    o = opened_all()
    assert o.set_interests(**{**GOOD, "before": ["hiking"]}).startswith("Error")
    assert o.set_interests(**{**GOOD, "lately": []}).startswith("Error")


def test_opened_keeps_order_without_repeats():
    o = Onboarder(INBOX, TOPICS)
    for i in ("e3", "e1", "e3"):
        o.read_email(i)
    assert o.opened == ["e3", "e1"]
