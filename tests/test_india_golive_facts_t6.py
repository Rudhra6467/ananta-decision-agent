"""Pre-live T6 (27 Nov 2026), flags 295, 296, 297 and 298: facts the India Ask needed for the go-live questions were missing or unclear.
295: the live options rules of 25 Nov (Rs 75,000, a Rs 37,500 cap on 1 lot, one position overnight; paper stays Rs 50,000).
296: the yardstick's line (stocks against random; the options line against always long and a coin flip).
297: the go-live line apart from the open list (the gate's count and what the decision waits for).
298: two 'next session' fields with no owner: the read model's is now named as its own."""
import inspect
import os
from pathlib import Path

import pytest

from jarvis.india import ask

RECORDS = Path(os.getenv("ANANTA_RECORDS", os.path.expanduser("~/code/ananta-records")))


def test_the_live_rules_are_in_the_facts_and_say_they_are_not_live():
    r = ask.LIVE_RULES
    assert r["options_money_live_inr"] == 75000 and r["premium_cap_1_lot_inr"] == 37500 and r["paper_options_money_inr"] == 50000
    assert "not live" in r["state"] and "Rs 37,500" in r["words"] and "one options position held overnight" in r["words"]
    assert "over Rs 25,000" not in r["words"]                      # the first cap, replaced 25 Nov; the Rs 25,000 said now is the bank reserve (12 Dec)


def test_the_live_rules_still_stand_in_their_source():
    p = RECORDS / "india" / "registrations" / "pass_marks_v1.md"
    if not p.exists():
        pytest.skip("the records checkout is not on this machine")
    s = p.read_text()
    assert "Rs 75,000" in s and "Rs 37,500" in s and "at most one options position held overnight" in s


def test_the_yardstick_line_is_read_from_the_morning_summary(tmp_path, monkeypatch):
    reg = tmp_path / "india" / "registrations"
    reg.mkdir(parents=True)
    (reg / "india_morning.md").write_text("# India morning summary\n\n## Yardstick: is Ananta better than luck?\n\n"
                                          "- Stocks (through 2026-12-02): 20 days +0.56% vs random +6.69% (worse; 1th percentile).\n\n## Next\n- not this\n")
    monkeypatch.setattr(ask, "RECORDS", tmp_path)
    y = ask.yardstick_facts()
    assert y["line"].startswith("Stocks (through 2026-12-02)") and "not this" not in y["line"] and y["as_of"].startswith("the morning summary of")
    (reg / "india_morning.md").write_text("# nothing\n")
    assert ask.yardstick_facts()["line"] is None


def test_the_go_live_line_and_the_two_next_sessions():
    g = ask.go_live_facts({"research": {"gate_counters": {"D15": "46 of 30 nightly runs; 29 clean sessions in a row (the gate needs 30 in a row)"}}})
    assert "29 clean sessions in a row" in g["g02_clean_sessions"] and "flag 238" in g["decision"] and g["live_rules"] is ask.LIVE_RULES
    src = inspect.getsource(ask.facts)
    assert '"next_session_after_the_nightly_data": rm.get("next_session")' in src and '"go_live": go_live_facts(rm, owner)' in src      # a guest never hears whose account (519, 565)
    assert '"next_session": rm.get("next_session")' not in src
