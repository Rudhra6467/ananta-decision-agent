"""Live path, the daily survival rows (flag 339, pre-live T15's finding): the worst moment inside a session counts, not only the close.
A planted day that ends down 2% but was down 6% at 11:00 crosses the 5% day line; record mode writes rows to the live folder only."""
import datetime as dt
import json

import pandas as pd
import pytest

from india.live import daily, survival, switches


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))


def _bars(day, lows):
    idx = [pd.Timestamp(f"{day} {h}") for h in lows]
    return pd.DataFrame({"low": list(lows.values())}, index=idx)


T = {"date": "2026-12-07", "point": "D0", "tradingsymbol": "BANKNIFTY26DEC63400CE", "expiry": "2026-12-29", "lot": 30.0, "entry": 1000.0,
     "net": -1500.0, "entry_at": dt.datetime(2026, 12, 7, 9, 16), "exit_day": "2026-12-07", "exit_at": dt.datetime(2026, 12, 7, 15, 15)}


def test_intraday_worst_crosses_the_day_line_the_close_does_not():
    m = _bars("2026-12-07", {"09:15": 990.0, "09:20": 980.0, "11:00": 850.0, "15:14": 950.0, "15:20": 400.0})
    rows = daily.day_rows([T], ["2026-12-07"], lambda s, e: m)
    r = rows[0]
    assert r["end"] == 75_000 - 1500 and r["low"] == 75_000 + (850.0 - 1000.0) * 30 and r["low_at"] == "2026-12-07 11:00"
    assert "15:20" not in r["low_at"]                       # after the exit the trade counts its realised net, not later bars
    checked = survival.check(rows)
    assert checked[0]["day_line"] and checked[0]["day_loss"] == pytest.approx(4500 / 75000)  # 6%
    assert not survival.check([{**rows[0], "low": None}])[0]["day_line"]                    # end-of-day only would miss it (2%)


def test_minutes_before_the_entry_do_not_count():
    m = _bars("2026-12-07", {"09:15": 100.0, "09:30": 995.0})
    t = {**T, "entry_at": dt.datetime(2026, 12, 7, 9, 20), "net": 0.0}
    assert daily.day_rows([t], ["2026-12-07"], lambda s, e: m)[0]["low"] == 75_000 - 150.0


def test_an_overnight_trade_is_marked_on_both_days_and_no_bars_is_said():
    t = {**T, "exit_day": "2026-12-08", "exit_at": dt.datetime(2026, 12, 8, 9, 15), "net": 600.0}
    m = pd.concat([_bars("2026-12-07", {"15:00": 900.0}), _bars("2026-12-08", {"09:15": 1020.0})])
    rows = daily.day_rows([t], ["2026-12-07", "2026-12-08"], lambda s, e: m)
    assert rows[0]["low"] == 75_000 - 3000 and rows[0]["end"] == 75_000 and rows[1]["end"] == 75_600
    assert daily.day_rows([t], ["2026-12-07"], lambda s, e: pd.DataFrame())[0]["marked"] is False


def test_record_writes_only_to_the_live_folder_and_acts_on_nothing(tmp_path):
    sp1 = tmp_path / "paper" / "sp1"
    sp1.mkdir(parents=True)
    dec = {"kind": "decision", "date": "2026-12-07", "index": "BANKNIFTY", "point": "D0", "fill_next_bar": 1,
           "contracts": {"option": {"expiry": "2026-12-29"}}}
    out = {"kind": "outcome", "date": "2026-12-07", "index": "BANKNIFTY", "point": "D0", "exit_day": "2026-12-07", "index_proxy": {"exit_min": 360},
           "legs": {"option": {"tradingsymbol": T["tradingsymbol"], "lot": 30, "entry_realistic": 1000.0, "net_rs_realistic": -1500.0,
                               "premium_rs_realistic": 30000.0}}}
    nifty = {**out, "index": "NIFTY", "point": "D1"}                       # live rules: Bank Nifty only
    (sp1 / "decisions.jsonl").write_text(json.dumps(dec) + "\n")
    (sp1 / "outcomes.jsonl").write_text(json.dumps(out) + "\n" + json.dumps(nifty) + "\n")
    trades, sessions = daily.load_trades(tmp_path / "paper")
    assert len(trades) == 1 and trades[0]["entry_at"] == dt.datetime(2026, 12, 7, 9, 16) and trades[0]["exit_at"] == dt.datetime(2026, 12, 7, 15, 15)
    m = _bars("2026-12-07", {"11:00": 850.0})
    rows = daily.record(tmp_path / "paper", lambda s, e: m)
    assert rows[0]["day_line"] and daily.rows_path().exists() and str(daily.rows_path()).startswith(str(switches.live_dir()))
    assert survival.actions(rows) == ["record only (ENFORCE is off)"] and switches.ENFORCE is False
