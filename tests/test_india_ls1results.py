"""LS1-R, the results playbook (registration india/registrations/ls1_results_playbook_v1.json, frozen 20 Dec 2026): the tone, the flags,
the plant colour and the suggestion as written; a half-year year-ago filing never compared with a quarter; the reaction against the Nifty
Pharma from the last close the filing could not have moved; and no decision module importing it."""
import ast
from pathlib import Path

import pandas as pd

from india import filingnumbers, ls1results as R


def test_tone_by_the_playbook():
    assert R.tone_of(12, 15, 10, 8, 0.5) == "STRONGER"
    assert R.tone_of(12, 15, 10, 8, -1.5) == "MIXED"           # margin down a point or more is not stronger
    assert R.tone_of(-1, 20, 10, 8, 1) == "WEAKER"
    assert R.tone_of(8, -20, 5, 6, 0) == "WEAKER"
    assert R.tone_of(15, None, 5, -2, 0) == "STRONGER"          # a profit after a loss
    assert R.tone_of(None, None, 5, 6, None) == "NOT_COMPARABLE"


def test_flags():
    assert "ONE_OFF" in R.flags_of(5, 80, {})
    assert "ONE_OFF" in R.flags_of(20, 20, {"exceptional": -1e7})
    assert "OTHER_INCOME_HEAVY" in R.flags_of(5, 5, {"other_income": 30, "pbt": 100})
    assert R.flags_of(55, 30, {}) == ["LARGE_CHANGE"]


def test_plant_colour_order():
    w = R.spec()["regulatory_words"]
    items = [{"when_ist": "2026-12-01 09:00", "text": "USFDA inspection concluded with zero observations"},
             {"when_ist": "2026-11-01 09:00", "text": "Receipt of warning letter from USFDA"}]
    assert R.plant_colour(items, w)["colour"] == "RED"            # red anywhere in the window comes first
    assert R.plant_colour(items[:1], w)["colour"] == "GREEN"      # 'zero observations' is green, not amber
    assert R.plant_colour([{"when_ist": "x", "text": "Form 483 with 3 observations"}], w)["colour"] == "AMBER"
    assert R.plant_colour([], w)["colour"] == "NONE"


def test_suggestions():
    assert R.suggest("WEAKER", "NONE", False, True, True, None)[0] == "LAST_LOOK_FLAG"
    assert R.suggest("STRONGER", "RED", True, False, True, None)[0] == "REVIEW_HOLDING"
    assert R.suggest("STRONGER", "NONE", True, False, True, None)[0] == "KEEP_WATCHING"
    assert R.suggest("STRONGER", "NONE", False, False, True, None)[0] == "WATCH_FOR_SETUP"
    assert R.suggest("STRONGER", "NONE", False, False, False, None)[0] == "NO_ACTION"   # below its 200-day: no setup watch
    assert R.suggest("STRONGER", "NONE", False, False, True, "DISAGREES")[0] == "STUDY_CASE"
    assert R.suggest("MIXED", "NONE", False, False, True, None)[0] == "NO_ACTION"


def test_half_year_is_not_a_quarter():
    assert filingnumbers._quarter({"period_start": "2026-07-01", "period_end": "2026-09-30"})
    assert not filingnumbers._quarter({"period_start": "2025-04-01", "period_end": "2025-09-30"})


def test_reaction_from_the_last_unmoved_close():
    d = pd.bdate_range("2026-11-02", periods=30)
    c = pd.Series(range(100, 130), index=d, dtype=float)
    ph = pd.Series(1000.0, index=d)
    after_close = R.reaction(c, ph, pd.Timestamp("2026-11-04 17:00"))   # after 15:30: that day's close is the base
    in_session = R.reaction(c, ph, pd.Timestamp("2026-11-04 11:00"))    # during the session: the day before
    assert after_close["from"] == "2026-11-04" and in_session["from"] == "2026-11-03"
    assert after_close["d1_vs_pharma_pct"] > 0 and "d20_vs_pharma_pct" in after_close


def test_no_decision_module_imports_ls1results():
    root = Path(R.__file__).parents[1]
    for f in root.rglob("*.py"):
        rel = f.relative_to(root).parts
        if f.name == "ls1results.py" or rel[0] in ("tests", ".venv", "venv", "node_modules") or "site-packages" in rel:
            continue
        for n in ast.walk(ast.parse(f.read_text(errors="ignore"))):
            names = [a.name for a in n.names] if isinstance(n, (ast.Import, ast.ImportFrom)) else []
            mod = (n.module or "") if isinstance(n, ast.ImportFrom) else ""
            assert "ls1results" not in mod and not any(x.endswith("ls1results") for x in names), f"{f} imports ls1results"
