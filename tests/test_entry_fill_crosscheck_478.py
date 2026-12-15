"""Flag 478 (15 Dec 2026): the second check of the fill verdicts reads the minute candle that covers most of the order's one minute."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _m():
    spec = importlib.util.spec_from_file_location("crosscheck_478", ROOT / "scripts" / "entry_fill_crosscheck_478.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


BARS = [["2026-12-15T09:15:00+0530", 960.0, 1065.9, 878.2, 1000.0, 1], ["2026-12-15T09:16:00+0530", 1000.0, 1020.0, 974.9, 990.0, 1]]


def test_an_entry_early_in_its_minute_reads_that_minutes_candle():
    j = _m().judge(BARS, "2026-12-15T09:15:10+05:30", 927.55, 936.2)
    assert j["minute"] == "09:15" and j["fills_at_limit"] is True           # the 09:16 candle (low 974.9) would have said no


def test_an_entry_late_in_its_minute_reads_the_next_minutes_candle():
    j = _m().judge(BARS, "2026-12-15T09:15:43+05:30", 927.55, 960.0)
    assert j["minute"] == "09:16" and j["fills_at_limit"] is False and j["fills_at_quote"] is False


def test_a_missing_candle_is_unknown_not_a_miss():
    j = _m().judge([], "2026-12-15T09:15:43+05:30", 927.55, 936.2)
    assert j["fills_at_limit"] is None and j["fills_at_quote"] is None
