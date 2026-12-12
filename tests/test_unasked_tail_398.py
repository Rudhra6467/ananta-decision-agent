"""Flag 398 (stress run 2, 4 Dec, bank C1): "where is the Nifty right now?" was answered right, then closed with an unasked internal
line (the self-check's sign-in and firewall-branch items, with a UTC time). The self-check's tail now comes only when the question bears
on how things are running, or when a finding is high. Tested without the model."""
from jarvis import selfcheck
from jarvis.india import ask

MEDIUM = {"items": [{"market": "india", "severity": "medium", "source": "fact map", "what": "the fact map found 2 places"}]}
HIGH = {"items": [{"market": "india", "severity": "high", "source": "jobs", "what": "the evening run failed"}]}


def _setup(monkeypatch, tmp_path, found):
    monkeypatch.setattr(ask, "ASK_DIR", tmp_path)
    monkeypatch.setattr(selfcheck, "check", lambda market=None, now=None: found)


def test_market_question_gets_no_medium_tail(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path, MEDIUM)
    assert ask.oversight_nudge("t1", "The Nifty is at 26,100.", question="Where is the Nifty right now?") == ""


def test_health_question_gets_the_tail(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path, MEDIUM)
    assert "isn't right" in ask.oversight_nudge("t2", "All jobs ran.", question="Is everything running?")


def test_a_high_finding_is_always_told(monkeypatch, tmp_path):
    _setup(monkeypatch, tmp_path, HIGH)
    assert "evening run failed" in ask.oversight_nudge("t3", "The Nifty is at 26,100.", question="Where is the Nifty right now?")
