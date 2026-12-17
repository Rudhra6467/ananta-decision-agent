"""11 Dec 2026, flag 430: the live path could not place an index-stop exit (it never learned the stop level or the option's delta), so it
would have skipped every ORSTOP and ATRSTOP trade (9 of 28 Bank Nifty decisions since 26 Oct). The plan now reads them from the decision
row exactly as SP1 sets them, and the range stop from the index's first 15 minute bars. Stand-in data; nothing is sent."""
import importlib.util
import json
from pathlib import Path

from india import orders
from india.live import rules

ROOT = Path(__file__).resolve().parents[1]


def _row(exit_, dirc, point="D1", at="09:30:44", opt_type="PE", strike=53700.0, quote=839.6, fut=54015.0, entry=53730.25, atr=1100.0):
    sym = f"BANKNIFTY26NOV{int(strike)}{opt_type}"
    return {"kind": "decision", "date": "2026-10-28", "index": "BANKNIFTY", "point": point, "decided_at": f"2026-10-28T{at}+05:30",
            "choice": {"action": 5, "exit": exit_, "dir": dirc}, "entry_estimate": entry, "state": {"atr14_prev": atr},
            "contracts": {"future": {"tradingsymbol": "BANKNIFTY26NOVFUT"},
                          "option": {"tradingsymbol": sym, "lot": 30, "expiry": "2026-11-25", "strike": strike, "type": opt_type}},
            "quotes_at_decision": {"NFO:BANKNIFTY26NOVFUT": fut, f"NFO:{sym}": quote}}


def test_atr_stop_as_sp1_and_the_exit_can_be_placed():
    p = rules.plan_from_decision(_row("ATRSTOP", -1))
    assert p.extra["index_entry"] == 53730.25
    assert p.extra["index_stop"] == round(53730.25 + 0.5 * 1100.0, 2)          # a short's stop is above the entry
    assert -0.75 < p.extra["delta"] < -0.25                                     # an at-the-money put
    ok, route = orders.exit_route(p)
    assert ok and "GTT backstop" in route
    trig = orders.backstop_trigger(p.price, p.extra["delta"], p.extra["index_entry"], p.extra["index_stop"])
    assert 0 < trig < p.price


def test_range_stop_reads_the_first_15_minutes_low_for_a_long_high_for_a_short():
    short = rules.plan_from_decision(_row("ORSTOP", -1), or_range=(53500.0, 53850.0))
    long_ = rules.plan_from_decision(_row("ORSTOP", 1, opt_type="CE", quote=880.0), or_range=(53500.0, 53850.0))
    assert short.extra["index_stop"] == 53850.0 and long_.extra["index_stop"] == 53500.0
    assert long_.extra["delta"] > 0 and orders.exit_route(long_)[0] and orders.exit_route(short)[0]


def test_without_the_range_or_inputs_the_exit_still_cannot_be_placed():
    assert orders.exit_route(rules.plan_from_decision(_row("ORSTOP", -1)))[0] is False          # range not read: no guess
    bare = _row("ATRSTOP", 1)
    del bare["state"]
    assert orders.exit_route(rules.plan_from_decision(bare))[0] is False
    no_quote = _row("ATRSTOP", 1)
    no_quote["quotes_at_decision"] = {}
    assert "delta" not in rules.plan_from_decision(no_quote).extra


def test_next_open_carries_its_intraday_stop_and_keeps_its_amo_route():
    p = rules.plan_from_decision(_row("NEXTOPEN", 1, point="D0", at="09:15:10", opt_type="CE", quote=880.0))
    assert p.extra["intraday_stop"] == round(53730.25 - 1100.0, 2) and "index_stop" not in p.extra
    # 17 Dec 2026 (flag 449): its same-day stop is watched with a GTT backstop, then the AMO
    ok, route = orders.exit_route(p)
    assert ok and "same-day stop" in route and "AMO" in route


def test_delta_round_trips_black76():
    price, d = rules._black76(54000.0, 54000.0, 20 / 365, 0.15, True)
    assert abs(rules.option_delta(price, 54000.0, 54000.0, 20 / 365, True) - round(d, 4)) < 1e-3
    assert rules.option_delta(0.0, 54000.0, 54000.0, 0.05, True) is None


class _K:
    def __init__(self, n=15):
        self.n = n

    def historical(self, token, interval, a, b):
        assert interval == "minute" and token == 260105
        rows = [[f"2026-10-28T09:{15 + m:02d}:00+0530", 0, 53600 + m, 53550 - m, 0, 0] for m in range(self.n)]
        return rows + [["2026-10-28T09:30:00+0530", 0, 99999, 1, 0, 0]]          # after the range: never read


def test_opening_range_reads_only_the_first_15_bars_and_waits_for_all_of_them(tmp_path):
    assert orders.opening_range(_K(), "2026-10-28", 260105) == (53550 - 14, 53600 + 14)
    assert orders.opening_range(_K(n=10), "2026-10-28", 260105) is None
    assert orders.index_token("2026-10-28", data=tmp_path) == 260105
    (tmp_path / "paper" / "sp1" / "plans").mkdir(parents=True)
    (tmp_path / "paper" / "sp1" / "plans" / "2026-10-28.json").write_text(json.dumps({"index_tokens": {"NIFTY BANK": 111}}))
    assert orders.index_token("2026-10-28", data=tmp_path) == 111


def test_back_run_uses_the_range_for_range_stops(tmp_path):
    spec = importlib.util.spec_from_file_location("live_back_run_430", ROOT / "scripts" / "live_back_run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sp1 = tmp_path / "paper" / "sp1"
    sp1.mkdir(parents=True)
    (sp1 / "decisions.jsonl").write_text(json.dumps(_row("ORSTOP", -1)) + "\n")
    without = m.run("2026-10-26", data=tmp_path)
    assert without["rows"][0]["exit_ok"] is False and without["zerodha_asked"] is False
    seen = []
    res = m.run("2026-10-26", data=tmp_path,
                or_range=lambda d: seen.append(d["date"]) or {"or_range": (53500.0, 53850.0), "entry_open": 53717.85})
    assert seen == ["2026-10-28"] and res["rows"][0]["exit_ok"] is True
    assert res["rows"][0]["index_stop"] == 53850.0 and res["rows"][0]["index_entry"] == 53717.85
    assert "skip: the exit cannot be placed" not in res["rows"][0]["differs"]
    assert "GET only" in res["zerodha_asked"]


def test_atr_stop_is_measured_from_the_entry_bars_open_as_the_paper_scorer():
    """5 Nov 2026, Bank Nifty D0 short, ATRSTOP: the paper line scored it stopped at 57,248.24, which is the 09:16 open (56,887.45) plus
    half the ATR (721.6), not the decision's 09:15 estimate (57,086.70) plus half the ATR."""
    d = _row("ATRSTOP", -1, point="D0", at="09:15:10", entry=57086.7, atr=721.575)
    d["entry_bar"] = 1
    before = rules.plan_from_decision(d)
    after = rules.plan_from_decision(d, entry_open=56887.45)
    assert before.extra["entry_source"].startswith("the decision's estimate")
    assert after.extra["entry_source"] == "the entry bar's open, as SP1"
    assert abs(after.extra["index_stop"] - 57248.24) < 0.01


def test_index_reading_gives_the_range_and_the_entry_bars_open():
    d = {"date": "2026-10-28", "entry_bar": 15}
    r = orders.index_reading(_K(), d, 260105)
    assert r["or_range"] == (53550 - 14, 53600 + 14) and r["entry_open"] == 0.0
    assert orders.index_reading(_K(), {"date": "2026-10-28", "entry_bar": 60}, 260105)["entry_open"] is None
