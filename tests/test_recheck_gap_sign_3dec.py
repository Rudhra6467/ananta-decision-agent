"""The 10:20 update must not say an index held its opening gap when it is now on the other side of the previous close (3 Dec 2026)."""
from jarvis.india import recheck


def _say(was, now):
    pre = {"indexes": {"NIFTY 50": {"chg_pct": was}}}
    rows = {"NIFTY 50": {"change_pct": now}}
    return recheck.at_opening(None, pre, rows)


def test_3dec_nifty_up_gap_now_slightly_down():
    out = _say(0.43, -0.24)
    assert "held most" not in out["words"]
    assert "given back all of its opening gap" in out["words"]
    assert out["changed"] is True


def test_held_most_still_said_when_same_side():
    out = _say(0.8, 0.6)
    assert "held most of its opening gap" in out["words"]


def test_big_flip_still_reversed():
    out = _say(0.43, -0.48)
    assert "has reversed" in out["words"]
