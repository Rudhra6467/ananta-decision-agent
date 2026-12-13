"""managed-v4 (13 Dec 2026, flag 342; Madhav in chat 1 Dec and 13 Dec ~10:25 Toronto: 'Yes to all recommendations'; his answers of 13 Dec:
'Always the index fund', 'Hold through', 'REDUCE and TRIM'). HS1 (29 Nov): no stock ranker beat the Nifty index fund as the replacement
for a cut, and the grade has no edge. So a cut's rupees buy the index fund whatever the trend, held through (no stop; the parked-cash rule
never sells them); a TRIM needs the weakness signal like a REDUCE; TIDY stays. Each test fails on the v3 code."""
import json

import pandas as pd
import pytest

from india import managed as m
from tests.test_india_managed import DAY, world  # noqa: F401  (the fixture)

LIVE_CFG = m.cfg                                                       # the real config file, before the fixture pins v3


@pytest.fixture
def v4(world, monkeypatch):                                            # noqa: F811
    bars = m.bars()
    fund = bars[bars["symbol"] == "CALM"].copy()
    fund["symbol"] = "NIFTYBEES"
    bars = pd.concat([bars, fund], ignore_index=True)
    monkeypatch.setattr(m, "bars", lambda: bars)
    monkeypatch.setattr(m, "cfg", LIVE_CFG)
    monkeypatch.setattr(m, "refuse_late", lambda s: None)
    return world


def test_the_live_config_is_v4_with_his_words():
    c = LIVE_CFG()
    assert c["version"].startswith("managed-v4") and c["replacement"] == "index_fund" and c["trim_needs_weakness"] is True
    assert "Always the index fund" in c["v4_approved"] and "Hold through" in c["v4_approved"] and c["park_symbol"] == "NIFTYBEES"


def test_a_cut_buys_the_index_fund_for_its_rupees_with_no_stop(v4):
    p = m.run(DAY)["plan"]
    assert {c["symbol"] for c in p["cuts"]} == {"WEAK", "TINY"}
    assert [(b["symbol"], b["kind"], b["for_cut"], b["inr"]) for b in p["buys"]] == [("NIFTYBEES", "INDEX", "WEAK", 5000)]
    assert p["buys"][0]["stop_pct"] is None and "HS1" in p["buys"][0]["why"] and p["rules"].startswith("managed-v4")
    assert "index fund" in p["brief"] and "7% stop" not in p["brief"] and "held without a stop" in p["words"]


def test_a_trim_on_the_grade_alone_is_no_cut(v4):
    view = v4 / "paper" / "allocation_view.json"
    sug = json.loads(view.read_text())["suggestions"]
    for s in sug:
        if s["symbol"] == "FINE":
            s["suggest_inr"] = 9000                                        # big enough to count, but FINE is not weak against the market
    view.write_text(json.dumps({"suggestions": sug}))
    book = m.open_book(DAY) or {}
    c = LIVE_CFG()
    f = m.features(m.bars(), DAY)
    assert "FINE" not in {x["symbol"] for x in m.cut_list(book, DAY, c, f, "above_both")}
    c3 = dict(c)
    c3.pop("trim_needs_weakness")
    assert "FINE" in {x["symbol"] for x in m.cut_list(book, DAY, c3, f, "above_both")}   # v3 cut it on the grade


def test_the_fund_fills_as_a_held_replacement(v4, monkeypatch):
    m.run(DAY)
    bars = m.bars()
    nxt = pd.Timestamp("2026-11-02")
    last = bars[bars["date"] == pd.Timestamp(DAY)].set_index("symbol")
    add = [{"symbol": s, "date": nxt, "open": float(last.loc[s, "close"]), "high": float(last.loc[s, "close"]) * 1.01,
            "low": float(last.loc[s, "close"]) * 0.99, "close": float(last.loc[s, "close"]), "volume": 1e6, "turnover": 2e8} for s in last.index]
    bars2 = pd.concat([bars, pd.DataFrame(add)], ignore_index=True)
    monkeypatch.setattr(m, "bars", lambda: bars2)
    v = m.run("2026-11-02")
    f = {t["symbol"]: t for t in v["filled_today"]}
    assert f["NIFTYBEES"]["filled"] and f["NIFTYBEES"]["kind"] == "INDEX" and f["NIFTYBEES"].get("stop") is None
    pos = json.loads((v4 / "paper" / "managed" / "state.json").read_text())["positions"]["NIFTYBEES"]
    assert pos["source"] == "park" and pos["index_qty"] == pos["qty"] == f["NIFTYBEES"]["qty"] and "stop" not in pos


def _feats():
    return pd.DataFrame({"symbol": ["NIFTYBEES"], "close": [100.0]})


C = {"park_symbol": "NIFTYBEES", "park_after_sessions": 5, "park_reserve_pct": 5, "park_min_inr": 3000}


def test_a_broken_trend_sells_only_the_parked_units():
    book = {"positions": {"NIFTYBEES": {"qty": 100, "index_qty": 60, "last": 250.0, "source": "park"}}, "cash_inr": 0.0, "trades": []}
    cuts = []
    m.park(book, DAY, _feats(), cuts, [], "below_both", C)
    assert len(cuts) == 1 and cuts[0]["kind"] == "UNPARK" and not cuts[0]["all"] and cuts[0]["share"] == 0.4 and cuts[0]["inr"] == 10000
    book["positions"]["NIFTYBEES"]["index_qty"] = 100                  # all units bought for cuts: held through
    cuts = []
    m.park(book, DAY, _feats(), cuts, [], "below_both", C)
    assert cuts == []
    book["positions"]["NIFTYBEES"].pop("index_qty")                    # all parked (v2/v3): sold whole, as before
    m.park(book, DAY, _feats(), cuts, [], "below_both", C)
    assert cuts[0]["all"] and "share" not in cuts[0]


def test_no_bar_for_the_fund_keeps_the_money_in_cash_and_small_cuts_pool():
    c = {"park_symbol": "NIFTYBEES", "min_buy_inr": 3000}
    buys, notes = [], []
    m.index_buys([{"symbol": "A", "inr": 8000}], buys, notes, pd.DataFrame({"symbol": ["X"]}), c)
    assert buys == [] and "stays in cash" in notes[0]
    buys, notes = [], []
    m.index_buys([{"symbol": "A", "inr": 2000}, {"symbol": "B", "inr": 1500}, {"symbol": "NIFTYBEES", "inr": 9000}], buys, notes, _feats(), c)
    assert [(b["for_cut"], b["inr"]) for b in buys] == [("A+B", 3500)]   # selling the fund itself buys no fund
