"""Pre-live T14 (1 Dec 2026), flag 356: the sign-in failure note returned nothing, swallowed every error, wrote no line and had one road, so
nobody could tell whether the phone was told. Now it goes by both roads (Apple push and ntfy, at once, never the digest), is tried twice, and
its result word is returned and logged. Flag 366: a scheduled run that finds the token already fresh writes a dated 'auto sign-in ok' line, so
the run check does not name a job that ran as missed; an on-demand run writes none. No network is reached."""
import pytest

from src.india import kite_auth


@pytest.fixture
def log(tmp_path, monkeypatch):
    monkeypatch.setattr(kite_auth, "LOG_FILE", tmp_path / "autologin.log")
    return tmp_path / "autologin.log"


def test_the_note_is_tried_twice_and_its_result_is_logged(log, monkeypatch):
    monkeypatch.setenv("ANANTA_NTFY_TOPIC", "a-test-topic")
    tries = []
    out = kite_auth._ntfy("Kite auto sign-in failed: x", send=lambda: tries.append(1) or ("sent" if len(tries) == 2 else "failed: HTTP 500"))
    assert out == "sent" and len(tries) == 2 and log.read_text().strip().endswith("sign-in phone note: sent")
    tries.clear()
    out = kite_auth._ntfy("x", send=lambda: tries.append(1) or (_ for _ in ()).throw(ConnectionError("down")))
    assert out == "failed: ConnectionError" and len(tries) == 2 and log.read_text().strip().endswith("sign-in phone note: failed: ConnectionError")
    assert "a-test-topic" not in log.read_text()                       # the topic is never written


def test_both_roads_at_once_never_the_digest(log, monkeypatch):
    monkeypatch.setenv("ANANTA_NTFY_TOPIC", "a-test-topic")
    from src.intelligence import paper_watch
    seen = []
    monkeypatch.setattr(paper_watch, "_send_now", lambda t, b, level, topic, post, wanted=True: seen.append((t, level, topic)) or "sent")
    assert kite_auth._ntfy("Kite auto sign-in failed: y") == "sent"
    assert seen == [("Ananta: Kite", "ERROR", "a-test-topic")]       # ERROR keeps both roads (paper_watch._send_now) and skips the digest


def test_the_tests_switch_stays_off(log):
    assert kite_auth._ntfy("x") == "off" and "sign-in phone note: off" in log.read_text()     # conftest sets the topic empty


def test_366_a_fresh_token_found_by_the_scheduled_job_is_a_logged_run(log):
    assert kite_auth.log_skip({"auto": "skipped: token still valid", "expires_at_ist": "2026-12-04T06:00:00+05:30"}, on_demand=False)
    assert "auto sign-in ok (token already fresh until 2026-12-04T06:00:00+05:30; skipped: token still valid)" in log.read_text()
    assert not kite_auth.log_skip({"auto": "skipped: token still valid"}, on_demand=True)
    assert not kite_auth.log_skip({"auto": "signed in"}, on_demand=False)
    assert log.read_text().count("auto sign-in ok") == 1
