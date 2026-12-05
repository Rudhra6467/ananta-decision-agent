"""Flag 391 (Madhav in chat, 3 Dec ~21:45 Toronto: "Yes go ahead and complete them"): phone notes, the service side. Every note carries where
it opens (Apple push data, ntfy Click), notes stack by kind (India, crypto, system), urgent notes go time-sensitive, routine and night notes
go quiet, the badge is the count waiting for his yes, and a kind can be switched off from the app (never an urgent note). No real network."""
import json
from datetime import datetime, timezone

import pytest

from src.intelligence import paper_watch as w

TOKEN = "ExponentPushToken[test-only-token]"
NOON_TORONTO = datetime(2026, 12, 5, 17, 0, tzinfo=timezone.utc)
NIGHT_TORONTO = datetime(2026, 12, 6, 4, 0, tzinfo=timezone.utc)        # 23:00 Toronto


class _Resp:
    def __init__(self, data):
        self.data = data

    def read(self):
        return json.dumps(self.data).encode()

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


@pytest.fixture
def phone(tmp_path, monkeypatch):
    f = tmp_path / "expo_push_tokens.json"
    f.write_text(json.dumps([TOKEN]))
    monkeypatch.setenv("ANANTA_APPLE_PUSH", "1")
    monkeypatch.setenv("ANANTA_EXPO_TOKENS", str(f))
    monkeypatch.setattr(w, "APPLE_LOG", tmp_path / "apple_push.jsonl")
    monkeypatch.setattr(w, "NOTE_SETTINGS", tmp_path / "note_settings.json")
    monkeypatch.setattr(w, "BADGE_FILE", tmp_path / "badge_count.json")
    monkeypatch.setattr(w, "_now", lambda: NOON_TORONTO)
    sent = []

    def urlopen(req, timeout=0):
        sent.append(json.loads(req.data.decode()))
        return _Resp({"data": [{"status": "ok", "id": "x"}]})

    monkeypatch.setattr("urllib.request.urlopen", urlopen)
    return sent


def test_kinds_stack_india_crypto_system():
    assert w.note_kind("Morning view · 12-07", "Nifty gap up") == "india"
    assert w.note_kind("Ananta: Kite", "sign-in failed") == "india"
    assert w.note_kind("Ananta V1_RIDE: paper exit", "SOL STOP net $-3.10") == "crypto"
    assert w.note_kind("Ananta self-check: HIGH", "the India service went quiet") == "system"


def test_urgent_is_a_sign_in_failure_live_money_or_a_warning():
    assert w.is_urgent("Ananta: Kite", "The automatic sign-in failed at 20:10", "ERROR")
    assert w.is_urgent("India", "Kite sign-in did not complete", "EVENT")
    assert w.is_urgent("Live path", "a live order was rejected", "EVENT")
    assert w.is_urgent("x", "y", "WARN")
    assert not w.is_urgent("Pre-open · 12-07", "No change.", "EVENT")


def test_a_tapped_note_knows_where_it_opens():
    assert w.note_where("Planned: flag 391", "phone notes") == {"url": "/page?id=flag%20391", "item": "flag 391"}
    assert w.note_where("Morning view · 12-07", "x")["url"] == "/page?place=home&market=india"
    assert w.note_where("Ananta V1_RIDE: paper exit", "SOL")["url"] == "/page?place=notices&kind=crypto"


def test_apple_push_carries_data_stack_level_and_badge(phone):
    w.write_badge(3)
    assert w.apple_push("Ananta: Kite", "The automatic sign-in failed (no request_token).", level="ERROR") == "sent"
    m = phone[-1][0]
    assert m["data"]["kind"] == "india" and m["data"]["url"].startswith("/page?place=notices") and m["threadId"] == "india"
    assert m["interruptionLevel"] == "time-sensitive" and m["sound"] == "default" and m["priority"] == "high" and m["badge"] == 3
    assert w.apple_push("Ananta's night test", "Asked 5, marked 5.", level="EVENT") == "sent"   # routine: quiet
    m = phone[-1][0]
    assert m["interruptionLevel"] == "passive" and "sound" not in m and m["threadId"] in ("crypto", "india", "system")
    assert w.apple_push("Ananta V1_RIDE: paper exit", "SOL STOP net $-3.10", level="EVENT") == "sent"
    assert phone[-1][0]["interruptionLevel"] == "active" and phone[-1][0]["sound"] == "default"


def test_night_in_toronto_is_quiet_but_urgent_still_rings(phone, monkeypatch):
    monkeypatch.setattr(w, "_now", lambda: NIGHT_TORONTO)
    w.apple_push("Ananta V1_RIDE: paper exit", "SOL STOP net $-3.10", level="EVENT")
    assert phone[-1][0]["interruptionLevel"] == "passive" and "sound" not in phone[-1][0]
    w.apple_push("Ananta: Kite", "sign-in failed", level="ERROR")
    assert phone[-1][0]["interruptionLevel"] == "time-sensitive" and phone[-1][0]["sound"] == "default"


def test_an_old_badge_is_not_sent(phone, monkeypatch):
    w.write_badge(5)
    monkeypatch.setattr(w, "_now", lambda: datetime(2026, 12, 6, 17, 0, tzinfo=timezone.utc))      # 24 h later
    w.apple_push("Ananta V1_RIDE: paper exit", "x", level="EVENT")
    assert "badge" not in phone[-1][0]


def test_a_kind_switched_off_stays_off_the_phone_except_urgent(phone, monkeypatch):
    monkeypatch.setenv("ANANTA_NTFY_TOPIC", "")
    w.set_kind("crypto", False)
    assert w.settings()["kinds"][1] == {"kind": "crypto", "on": False, "label": "Crypto"}
    assert w._send_now("Ananta V1_RIDE: paper exit", "SOL STOP", "EVENT", "", None).startswith("off (crypto notes switched off")
    assert phone == []
    assert w._send_now("Ananta watch: Hands unreachable", "e", "ERROR", "", None) == "sent"        # urgent: always
    w.set_kind("crypto", True)
    assert w._send_now("Ananta V1_RIDE: paper exit", "SOL STOP", "EVENT", "", None) == "sent"
    with pytest.raises(ValueError):
        w.set_kind("sports", False)


def test_ntfy_gets_the_click_link_and_the_kind(monkeypatch, tmp_path):
    monkeypatch.setattr(w, "NOTE_SETTINGS", tmp_path / "note_settings.json")
    got = []
    r = w._ntfy_send("t", "Planned: flag 391", "phone notes", "EVENT", lambda url, data, headers: got.append(headers) or 200)
    assert r == "sent" and got[0]["Click"] == "jarvis://page?id=flag%20391" and got[0]["Tags"].startswith("event,")
    w._ntfy_send("t", "Ananta: Kite", "sign-in failed", "EVENT", lambda url, data, headers: got.append(headers) or 200)
    assert got[-1]["Priority"] == "5"


def test_the_service_has_the_setting_and_writes_the_badge():
    import inspect

    from jarvis.service import app

    src = inspect.getsource(app)
    assert '@app.get("/v3/notes/settings")' in src and '@app.post("/v3/notes/settings")' in src
    assert "write_badge(int(out.get(\"count\") or 0))" in inspect.getsource(app.waiting_list)
