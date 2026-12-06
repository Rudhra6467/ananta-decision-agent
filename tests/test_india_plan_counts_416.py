"""Flag 416 (5 Dec 2026): Home's plan card said '1 cuts'. One cut, one buy read in the singular everywhere the plan is counted."""
from jarvis.india import surfaces as IS


def test_counted_singular_and_plural():
    assert IS.counted(1, "cut") == "1 cut"
    assert IS.counted(2, "cut") == "2 cuts"
    assert IS.counted(0, "buy") == "0 buys"
    assert IS.counted(None, "buy") == "0 buys"


def test_plan_sentence_one_cut_reads_singular():
    plan = {"for_session": "2026-12-07", "cuts": [{"symbol": "X", "inr": 5000}], "buys": []}
    s = IS.plan_sentence(plan)
    assert "1 cut frees about" in s and "1 cuts" not in s


def test_plan_sentence_two_cuts_reads_plural():
    plan = {"for_session": "2026-12-07", "cuts": [{"symbol": "X", "inr": 5000}, {"symbol": "Y", "inr": 3000}], "buys": []}
    assert "2 cuts free about" in IS.plan_sentence(plan)
