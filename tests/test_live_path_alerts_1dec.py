"""1 Dec 2026, pre-live T14 (flags 355 and 356; Madhav's yes in chat 1 Dec): a live-path note that carries a step goes at once (never the
digest), is tried twice, and leaves its result word in the live folder, so a note that did not go shows up. No real phone: the post is a stub."""
import json

from india import live_alerts as alerts


def _env(tmp_path, monkeypatch, topic="t-test"):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live"))
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("ANANTA_NTFY_TOPIC", topic)


def test_a_step_note_goes_at_once_at_top_priority_and_is_logged(tmp_path, monkeypatch):
    _env(tmp_path, monkeypatch)
    sent = []
    r = alerts.send("Exit not filled", "Open Kite, Positions, exit BANKNIFTY 26DEC 64300 PE, 1 lot.", post=lambda u, d, h: sent.append(h) or 200)
    assert r == "sent" and len(sent) == 1 and sent[0]["Priority"] == "5"
    row = json.loads((tmp_path / "live" / "alerts.jsonl").read_text().splitlines()[-1])
    assert row["result"] == "sent" and row["kind"] == "STEP"


def test_a_failed_note_is_tried_twice_and_its_failure_is_written(tmp_path, monkeypatch):
    _env(tmp_path, monkeypatch)
    tries = []
    r = alerts.send("x", "y", post=lambda u, d, h: tries.append(1) or 503)
    assert r == "failed: HTTP 503" and len(tries) == 2
    def boom(u, d, h):
        raise ConnectionError("no network")
    assert alerts.send("x", "y", post=boom) == "failed: ConnectionError"
    rows = [json.loads(x) for x in (tmp_path / "live" / "alerts.jsonl").read_text().splitlines()]
    assert [x["result"] for x in rows] == ["failed: HTTP 503", "failed: ConnectionError"]


def test_no_topic_is_a_written_failure_not_silence(tmp_path, monkeypatch):
    _env(tmp_path, monkeypatch, topic="")
    assert alerts.send("x", "y", post=lambda u, d, h: 200) == "failed: no phone topic"
    assert "no phone topic" in (tmp_path / "live" / "alerts.jsonl").read_text()


def test_the_live_notes_never_use_the_digest():
    src = open(alerts.__file__).read()
    assert "import digest" not in src and "digest." not in src.split('"""', 2)[2]
