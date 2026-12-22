"""The OHL1 paper line (flag 443; registrations/ohl1_paper_v1.md), on made-up quotes and bars only: no Kite call, no India data written."""
import datetime as dt
import json

import numpy as np
import pytest

from india import costs, ohl1paper as op

DAY = dt.date(2026, 12, 15)


def q(o, h, l, bid, ask, tok=1):
    return {"instrument_token": tok, "timestamp": "2026-12-15 10:15:05", "last_price": (bid + ask) / 2 if bid and ask else o,
            "ohlc": {"open": o, "high": h, "low": l, "close": o},
            "depth": {"buy": [{"price": bid or 0, "quantity": 10 if bid else 0, "orders": 1}], "sell": [{"price": ask or 0, "quantity": 10 if ask else 0, "orders": 1}]}}


def bars(entry_open=100.0, path=None):
    """75 flat bars at 100 (09:15 to 15:25); path maps a bar index to (open, high, low)."""
    O, H, L = np.full(75, 100.0), np.full(75, 100.02), np.full(75, 99.98)
    O[op.CHECK] = entry_open
    for j, (o, h, l) in (path or {}).items():
        O[j], H[j], L[j] = o, h, l
    return O, H, L


def test_band_both_ways():
    assert op.classify(100, 100.05, 99.0) == "short"          # the high exactly at the band
    assert op.classify(100, 100.06, 99.0) is None              # just over
    assert op.classify(100, 101.0, 99.95) == "buy"
    assert op.classify(100, 101.0, 99.94) is None
    assert op.classify(0, 1, 1) is None


def test_two_way_is_skipped_and_counted():
    rows = op.quote_rows(["X"], {"NSE:X": q(100, 100.03, 99.97, 100.0, 100.01)}, {"X": 1})
    d = op.decide(DAY, rows)
    assert d["signals"] == [] and d["counts"]["two_way"] == 1


def test_entry_at_bid_or_ask_and_the_levels():
    rows = op.quote_rows(["S", "B"], {"NSE:S": q(100, 100.04, 99.5, 99.80, 99.85), "NSE:B": q(200, 202, 199.95, 200.50, 200.60)}, {"S": 3, "B": 4})
    sig = {s["symbol"]: s for s in op.decide(DAY, rows)["signals"]}
    s, b = sig["S"], sig["B"]
    assert s["side"] == -1 and s["entry"] == 99.80 and s["stop"] == pytest.approx(100 * 1.001)
    assert s["target"] == pytest.approx(99.80 - 1.5 * (100.1 - 99.80))
    assert b["side"] == 1 and b["entry"] == 200.60 and b["stop"] == pytest.approx(200 * 0.999)
    assert b["target"] == pytest.approx(200.60 + 1.5 * (200.60 - 199.8))
    assert s["spread_frac"] == pytest.approx(0.05 / 99.80)


def test_entry_beyond_the_stop_is_missed():
    rows = op.quote_rows(["S"], {"NSE:S": q(100, 100.05, 99.5, 100.10, 100.15)}, {"S": 1})     # the bid already at the stop
    d = op.decide(DAY, rows)
    assert d["signals"][0]["status"] == "missed" and d["counts"]["missed"] == 1 and d["counts"]["line_a_entered"] == 0
    assert d["yardstick"] == {}


def test_no_book_is_not_entered():
    rows = op.quote_rows(["S"], {"NSE:S": q(100, 100.05, 99.5, None, 99.9)}, {"S": 1})
    assert op.decide(DAY, rows)["signals"][0]["status"] == "no_book"


def test_line_b_is_top_50_shorts_only():
    qs = {"NSE:A": q(100, 100.0, 99, 99.5, 99.55), "NSE:C": q(100, 100.0, 99, 99.5, 99.55), "NSE:D": q(100, 101, 100.0, 100.5, 100.55)}
    rows = op.quote_rows(["A", "C", "D"], qs, {"A": 10, "C": 60, "D": 5})
    sig = {s["symbol"]: s for s in op.decide(DAY, rows)["signals"]}
    assert sig["A"]["line_b"] and not sig["C"]["line_b"] and not sig["D"]["line_b"]
    assert all(s["line_a"] for s in sig.values())


def test_yardstick_seed_repeats_and_moves_with_the_date():
    qs = {f"NSE:N{i}": q(100, 100.0 if i == 0 else 101, 99, 99.5, 99.55) for i in range(30)}
    rows = op.quote_rows([f"N{i}" for i in range(30)], qs, {})
    a, b = op.decide(DAY, rows)["yardstick"], op.decide(DAY, rows)["yardstick"]
    c = op.decide(DAY + dt.timedelta(days=1), rows)["yardstick"]
    assert a == b and len(a["N0"]) == 20
    assert [p["symbol"] for p in a["N0"]] != [p["symbol"] for p in c["N0"]]
    p = a["N0"][0]
    assert (p["stop"] - p["entry"]) / p["entry"] == pytest.approx((100.1 - 99.5) / 99.5)    # same signed stop distance from its own entry


def test_stop_first_when_a_bar_touches_both():
    it = {"symbol": "S", "side": -1, "entry": 99.8, "stop": 100.1, "target": 99.35}
    ex = op.exits([it], {"S": bars(100.0, {13: (99.8, 100.2, 99.0)})})[0]
    assert ex["how"] == "stop" and ex["exit"] == pytest.approx(100.1)
    assert ex["gross"] == pytest.approx(-(100.1 / 99.8 - 1))
    assert ex["bar_open_1015"] == 100.0 and ex["entry_vs_study"] == pytest.approx(-(1 - 99.8 / 100))


def test_a_gap_beyond_the_stop_fills_at_the_bar_open():
    it = {"symbol": "B", "side": 1, "entry": 100.0, "stop": 99.9, "target": 100.15}
    ex = op.exits([it], {"B": bars(100.0, {14: (99.5, 99.6, 99.4)})})[0]
    assert ex["how"] == "stop" and ex["exit"] == pytest.approx(99.5) and ex["stop_slip"] == pytest.approx(99.5 / 99.9 - 1)


def test_target_then_time_exit_and_missing_bars():
    it = {"symbol": "B", "side": 1, "entry": 100.0, "stop": 99.9, "target": 100.15}
    assert op.exits([it], {"B": bars(100.0, {20: (100.05, 100.2, 100.0)})})[0]["how"] == "target"
    t = op.exits([it], {"B": bars(100.0, {op.EXIT_BAR: (100.07, 100.08, 100.06)})})[0]
    assert t["how"] == "time" and t["exit"] == pytest.approx(100.07)
    O, H, L = bars()
    O[op.EXIT_BAR] = np.nan
    assert op.exits([it], {"B": (O, H, L)})[0]["scored"] is False


def test_measured_cost_is_fees_plus_the_spread_on_both_legs():
    f = op.fees_frac(-1, 100.0, 99.0, DAY)
    sell, buy = 100_000.0, 99_000.0
    assert f == pytest.approx((costs.cost("intraday", "sell", sell, 2026, when=DAY) + costs.cost("intraday", "buy", buy, 2026, when=DAY)) / 100_000)
    assert op.measured_cost(-1, 100.0, 99.0, 0.0005, DAY) == pytest.approx(f + 0.001)
    assert 0.0005 < f < 0.0015


def test_the_hash_and_a_changed_file_is_not_scored(tmp_path):
    p = tmp_path / f"{DAY}_signals.json"
    sha = op.write_hashed(p, {"a": 1})
    assert op.check_hash(p) and len(sha) == 64
    assert json.loads((tmp_path / "hashes.jsonl").read_text().splitlines()[0])["sha256"] == sha
    p.write_text(p.read_text().replace("1", "2"))
    assert not op.check_hash(p)
    r = op.score_day(DAY, root=tmp_path, bars={}, state={})
    assert "fault" in r and not (tmp_path / f"{DAY}_scored.json").exists()


def test_holiday_and_weekend_write_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(op, "ROOT", tmp_path)
    monkeypatch.setattr(op, "specials", lambda: set())
    boom = lambda: (_ for _ in ()).throw(AssertionError("no Kite on a holiday"))  # noqa: E731
    r = op.signal(DAY, hol={DAY}, kite_factory=boom, lst={"names": ["X"]}, now_fn=lambda: dt.datetime(2026, 12, 15, 10, 14, tzinfo=op.IST))
    assert "skipped" in r and not any(tmp_path.iterdir())
    sat = dt.date(2026, 12, 19)
    assert "skipped" in op.signal(sat, hol=set(), kite_factory=boom, lst={"names": ["X"]}, now_fn=lambda: dt.datetime(2026, 12, 19, 10, 14, tzinfo=op.IST))


class _Clock:
    def __init__(self, t):
        self.t = t

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += dt.timedelta(seconds=s)


class _FakeKite:
    calls = 0

    def __init__(self, quotes):
        self.quotes = quotes

    def get(self, path, params=None):
        assert path == "/quote"
        _FakeKite.calls += 1
        return {k: self.quotes[k] for _, k in params if k in self.quotes}


def test_one_live_session_end_to_end(tmp_path, monkeypatch):
    monkeypatch.setattr(op, "ROOT", tmp_path)
    monkeypatch.setattr(op, "specials", lambda: set())
    clk = _Clock(dt.datetime(2026, 12, 15, 10, 14, 0, tzinfo=op.IST))
    qs = {"NSE:S": q(100, 100.04, 99.5, 99.80, 99.85, 1), "NSE:B": q(200, 202, 199.95, 200.5, 200.6, 2), "NSE:N": q(50, 51, 49, 50.0, 50.05, 3)}
    lst = {"fo_file_date": "2026-12-14", "names": ["B", "N", "S"], "dropped_ca": [], "ranks": {"S": 1, "B": 2, "N": 3}}
    _FakeKite.calls = 0
    r = op.signal(DAY, hol=set(), lst=lst, kite_factory=lambda: _FakeKite(qs), now_fn=clk.now, sleep=clk.sleep)
    assert _FakeKite.calls == 1 and r["counts"]["line_a_entered"] == 2 and r["counts"]["line_b_entered"] == 1
    sig = json.loads((tmp_path / f"{DAY}_signals.json").read_text())
    assert sig["read_started"] >= "2026-12-15T10:15:05" and op.check_hash(tmp_path / f"{DAY}_signals.json")
    again = op.signal(DAY, hol=set(), lst=lst, kite_factory=lambda: _FakeKite(qs), now_fn=clk.now, sleep=clk.sleep)
    assert "skipped" in again                                                       # nothing is added later
    bs = {"S": bars(100.0, {13: (99.8, 99.9, 99.2)}), "B": bars(200.0), "N": bars(50.0)}
    bs["B"] = tuple(a * 2 for a in bars(100.0))
    bs["N"] = tuple(a / 2 for a in bars(100.0))
    out = op.score_day(DAY, root=tmp_path, bars=bs, state={"trend": "up", "vix_band": "low"})
    t = {x["symbol"]: x for x in out["trades"]}
    assert t["S"]["how"] == "target" and t["S"]["net_measured"] < t["S"]["gross"] and t["S"]["yard_n"] == 20
    assert t["S"]["net_model"] == pytest.approx(t["S"]["gross"] - t["S"]["cost_model"])
    s = op.summary(tmp_path, write=False)
    assert s["sessions"] == 1 and s["verdict"].startswith("no verdict") and s["lines"]["B"]["trades"] == 1


def test_a_late_read_is_a_fault_not_a_session(tmp_path, monkeypatch):
    monkeypatch.setattr(op, "ROOT", tmp_path)
    monkeypatch.setattr(op, "specials", lambda: set())
    clk = _Clock(dt.datetime(2026, 12, 15, 10, 25, 0, tzinfo=op.IST))
    lst = {"fo_file_date": "2026-12-14", "names": ["S"], "dropped_ca": [], "ranks": {}}
    r = op.signal(DAY, hol=set(), lst=lst, kite_factory=lambda: _FakeKite({}), now_fn=clk.now, sleep=clk.sleep)
    assert "fault" in r and not (tmp_path / f"{DAY}_signals.json").exists()


def test_verdict_holm():
    good = {"trades": 200, "mean_net_measured_pct": 0.1, "vs_random_measured_pct": 0.1}
    v = op.verdict({"A": {**good, "p_mean_above_0": 0.01, "p_vs_random": 0.02}, "B": {**good, "p_mean_above_0": 0.04, "p_vs_random": 0.03}})
    assert v["A"]["pass"] and v["B"]["pass"]
    v = op.verdict({"A": {**good, "p_mean_above_0": 0.03, "p_vs_random": 0.01}, "B": {**good, "p_mean_above_0": 0.04, "p_vs_random": 0.04}})
    assert not v["A"]["pass"] and not v["B"]["pass"]                                # Holm stops at the first
    v = op.verdict({"A": {**good, "trades": 100, "p_mean_above_0": 0.001, "p_vs_random": 0.001}, "B": {"trades": 0}})
    assert not v["A"]["pass"]


def test_turnover_rank_is_within_the_list_and_needs_20_sessions():
    import pandas as pd
    days = pd.bdate_range("2026-09-01", periods=70)
    cm = pd.DataFrame([{"date": d, "symbol": s, "turnover": t} for d in days for s, t in (("BIG", 9e9), ("MID", 5e9), ("OUT", 1e12))]
                      + [{"date": d, "symbol": "NEW", "turnover": 1e11} for d in days[-10:]])
    r = op.turnover_ranks(days[-1].date() + dt.timedelta(days=1), ["BIG", "MID", "NEW"], cm)
    assert r == {"BIG": 1, "MID": 2}


def test_the_list_reader_refuses_another_purpose_and_history():
    from india import sealed
    with pytest.raises(PermissionError):
        sealed.read_fo_names("integrity", DAY.isoformat())
    with pytest.raises(PermissionError):
        sealed.read_fo_names("ohl1_paper", "2023-06-01")       # history is never a live paper day
    with pytest.raises(PermissionError):
        sealed.read_fo_names("ohl1_paper", (dt.date.today() + dt.timedelta(days=5)).isoformat())
