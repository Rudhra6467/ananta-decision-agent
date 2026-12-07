"""7 Dec 2026, flag 399 (stress run 2, 4 Dec): the words harness fixed every moment's clock at Wed 25 Nov while the stand-in prices were
built on the run day's closes, so answers met two dates. The moments now take their clock from the data's own last session. No model."""
import datetime as dt
import importlib.util
from pathlib import Path


def _m():
    p = Path(__file__).resolve().parents[1] / "scripts" / "india_stress_words.py"
    spec = importlib.util.spec_from_file_location("india_stress_words_clock_399", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def test_the_moment_is_the_next_session_after_the_data(monkeypatch):
    m = _m()
    monkeypatch.setattr(m.L, "_holidays", lambda: set())
    thr, after, mid = m.moments("2026-12-04")                          # Fri 4 Dec: the next session is Mon 7 Dec
    assert thr == "2026-12-04"
    assert after.astimezone(IST) == dt.datetime(2026, 12, 7, 16, 0, tzinfo=IST)
    assert mid.astimezone(IST) == dt.datetime(2026, 12, 7, 11, 0, tzinfo=IST)


def test_a_holiday_is_skipped(monkeypatch):
    m = _m()
    monkeypatch.setattr(m.L, "_holidays", lambda: {dt.date(2026, 11, 24)})
    thr, after, _ = m.moments("2026-11-23")                            # Tue 24 Nov an NSE holiday: Wed 25 Nov, as the first run had it
    assert after == m.AFTER_CLOSE


def test_the_block_clock_and_the_prices_share_one_day(monkeypatch):
    m = _m()
    monkeypatch.setattr(m.L, "_holidays", lambda: set())
    fx = {"nifty": {"ret": -0.13, "gap": -0.05}, "bank": {"ret": -0.12, "gap": -0.04}}
    prev = {"NSE:NIFTY 50": 26000.0, "NSE:NIFTY BANK": 60000.0, "NSE:INDIA VIX": 15.0}
    monkeypatch.setattr(m.L, "options_today", lambda clk, fetch: {"words": ""})
    thr, after, _ = m.moments("2026-12-04")
    b = m.block(after, fx, prev, through=thr)
    assert str(b["clock"].get("latest_session"))[:10] == "2026-12-07"
    assert "25 Nov" not in b["clock"]["words"]
