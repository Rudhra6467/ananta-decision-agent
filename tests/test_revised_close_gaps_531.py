"""Flag 531 (21 Dec 2026; Madhav: "Yes to all your recommendations. Let's finish this setup in completeness", then "make sure to check for
dependencies"). Friday 18 Dec's Nifty close was corrected from 25,808.10 to 25,728.55 everywhere, but the distances from its averages were
still those of the first read: the brief said "Nifty 25,729 ... +5.1% from the 50-day" (+4.8% on 25,729), and the morning note's setup would
have paired the two the same way. Every figure here is that day's own."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from india import morningview as mv  # noqa: E402
from india import readmodel as rm  # noqa: E402
import pattern_check as P  # noqa: E402

FIRST, FINAL, V50, V200 = 25808.10, 25728.55, 0.051106216991419595, 0.07486293681690648


def _day(tmp_path, monkeypatch, final=FINAL):
    d = tmp_path / "paper" / "decisions"
    d.mkdir(parents=True)
    (d / "2026-12-18.json").write_text(json.dumps({"data_through": "2026-12-18", "context": {
        "nifty_close": FIRST, "nifty_vs_sma50": V50, "nifty_vs_sma200": V200, "vix_close": 13.38, "vix_vs_sma50": -0.14, "breadth200_liq": 0.632}}))
    monkeypatch.setattr(rm.paths, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(rm, "newer_closes", lambda day: None)
    rev = {"decided": FIRST, "final": final, "words": "w"} if final != FIRST else None
    monkeypatch.setattr(rm, "final_close", lambda day, dec: {"close": final, "revised": rev, "final": True})
    return rm.market("2026-12-18")


def test_531_the_distance_is_the_one_a_fresh_average_gives():
    closes = [100.0 + i for i in range(49)] + [160.0]
    gap = lambda c: c[-1] / (sum(c) / 50) - 1  # noqa: E731
    assert rm.gap_on(gap(closes), 160.0, 150.0, 50) == pytest.approx(gap(closes[:-1] + [150.0]), abs=1e-12)
    assert rm.gap_on(0.05, 100.0, 100.0, 50) == 0.05 and rm.gap_on(None, 100.0, 99.0, 50) is None


def test_531_the_words_go_with_the_revised_close_and_the_decided_numbers_stay(tmp_path, monkeypatch):
    m = _day(tmp_path, monkeypatch)
    assert "+4.8% from the 50-day" in m["words"] and "+5.1%" not in m["words"], m["words"]
    assert (m["nifty_close"], m["nifty_vs_sma50"], m["nifty_vs_sma200"], m["trend_state"]) == (FIRST, V50, V200, "above_both"), "the money split reads these"


def test_531_an_unrevised_day_reads_as_before(tmp_path, monkeypatch):
    m = _day(tmp_path, monkeypatch, final=FIRST)
    assert "+5.1% from the 50-day, +7.5% from the 200-day; 63% of the liquid 250" in m["words"] and m["vs_sma50_final"] == V50


def _setup(monkeypatch, m, sp1):
    monkeypatch.setattr(mv, "live_expiries", lambda s: {"today": [], "next": None})
    monkeypatch.setattr(mv, "sp1_overnight", lambda s: ({"NIFTY": sp1} if sp1 else {}, "07:31"))
    return mv.setup("2026-12-21", {}, {"market": m})


def test_531_the_morning_note_s_setup_pairs_one_close_with_its_own_distances(tmp_path, monkeypatch):
    m = _day(tmp_path, monkeypatch, final=FIRST)                  # the read model has not seen the revision; the options line has
    s = _setup(monkeypatch, m, {"prev_date": "2026-12-18", "prev_close": FINAL})
    assert s["nifty_prev_close"] == FINAL and round(100 * s["nifty_vs_sma50"], 1) == 4.8 and "+4.8% from the 50-day" in s["market_words"]


def test_531_a_reading_for_another_day_moves_nothing(tmp_path, monkeypatch):
    m = _day(tmp_path, monkeypatch, final=FIRST)
    s = _setup(monkeypatch, m, {"prev_date": "2026-12-17", "prev_close": 25660.25})
    assert s["nifty_vs_sma50"] == V50 and s["market_words"] == m["words"]


def test_531_the_hunt_catches_the_mismatch_of_21_dec(tmp_path, monkeypatch):
    m = _day(tmp_path, monkeypatch)
    assert P.gaps(m) == [] and P.gaps(None) == []
    old = dict(m, words="Nifty is above both its 50- and 200-day averages: an uptrend; +5.1% from the 50-day, +7.5% from the 200-day")
    assert len(P.gaps(old)) == 1 and "+4.8%" in P.gaps(old)[0]
