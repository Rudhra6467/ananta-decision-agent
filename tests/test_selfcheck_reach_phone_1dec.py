"""1 Dec 2026, pre-live T14 (flag 354): a HIGH self-check line went only by web push and email; no device was subscribed and email was not
set up, so it reached no phone, yet it was marked told and stayed quiet for a day. It now goes the phone's own road too (Apple push and
ntfy at WARN), and a line that no road took is not marked told. No real phone: both roads are stubs here."""
from jarvis import selfcheck

ITEM = [{"severity": "high", "what": "Claude's API credit has run out", "source": "self-scan"}]
NOW = 1_764_600_000.0


def test_a_high_line_goes_the_phone_road_when_web_push_reaches_nobody(tmp_path):
    phone = []
    push = selfcheck.reach_phone(None, web=lambda t, b: {"web": 0, "email": False}, phone=lambda t, b: phone.append((t, b)) or "sent")
    assert selfcheck.tell(ITEM, push, NOW, tmp_path / "told.json") and len(phone) == 1
    assert "credit" in phone[0][1]


def test_a_line_no_road_took_is_not_marked_told_and_is_tried_again(tmp_path):
    state = tmp_path / "told.json"
    tries = []
    push = selfcheck.reach_phone(None, web=lambda t, b: {"web": 0, "email": False}, phone=lambda t, b: tries.append(1) or "failed: HTTP 500")
    assert selfcheck.tell(ITEM, push, NOW, state) == [] and not state.exists()
    assert selfcheck.tell(ITEM, push, NOW + 900, state) == [] and len(tries) == 2      # tried again, not silenced for a day


def test_one_road_failing_never_stops_the_other(tmp_path):
    def boom(t, b):
        raise RuntimeError("web push down")
    push = selfcheck.reach_phone(None, web=boom, phone=lambda t, b: "sent")
    assert push("x", "y") is True
    push = selfcheck.reach_phone(None, web=lambda t, b: {"web": 1}, phone=boom)
    assert push("x", "y") is True
