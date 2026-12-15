"""Flag 453 (15 Dec 2026; Madhav's "Yes to all" of 11 Dec, flag 452): the morning view says today's kind of market, read exactly as the regime
map's method (regime_map_v1.md), and the options line's 2017-2023 history in that kind of market, background only. Made-up inputs throughout."""
from __future__ import annotations

import pytest

from india import morningview as mv

SESSION = "2026-12-16"


def _cell(days, vs, p_worse, line=1.0, rnd=-1.0, band="less"):
    return {"days": days, "line": line, "random": rnd, "vs_random": vs, "p_worse": p_worse, "band": band, "trades": days}


RMAP = {"map": "regime_map_v1", "made_at": "2026-12-11T18:47:55+00:00",
        "lines": {"SP1 options line: Nifty": {"unit": "bp of the index per trade, after futures costs", "years": "2017-2023",
                                              "cells": {"up | low | middle": _cell(203, 1.4569, 0.7871, 0.2959, -1.161, "full size"),
                                                        "up | low | strong": _cell(289, -0.3081, 0.4993),
                                                        "mixed | high | weak": _cell(39, 16.21, 0.9965),
                                                        "down | high | weak": _cell(112, -9.0, 0.01),
                                                        "up | mid | middle": _cell(114, 9.3, 0.9975)}},
                  "SP1 options line: Bank Nifty": {"unit": "bp of the index per trade, after futures costs", "years": "2017-2023",
                                                   "cells": {"up | low | middle": _cell(138, -2.03, 0.3773),
                                                             "up | low | strong": _cell(276, 2.97, 0.7181),
                                                             "mixed | high | weak": _cell(28, 32.97, 1.0),
                                                             "down | high | weak": _cell(105, 4.54, 0.7111),
                                                             "up | mid | middle": _cell(88, 12.04, 0.97)}}}}


def _ov(vs50=0.065, vs200=0.078, vix=14.2, date="2026-12-15", fresh=True):
    n = {"date": date, "close": 25939.25, "d1": 0.0003, "vs_sma50": vs50, "vs_sma200": vs200, "provisional": False}
    v = {"date": date, "close": vix, "d1": -0.05, "vs_sma50": -0.04, "vs_sma200": None, "provisional": False}
    if fresh:
        n, v = {**n, "plan_close": None, "plan_date": None}, {**v, "plan_close": None, "plan_date": None}
    return {"india": {"Nifty": n, "fear gauge": v}}


def _km(ov=None, breadth=0.628, through="2026-12-15", rmap=RMAP):
    return mv.kind_of_market(ov if ov is not None else _ov(), {"breadth_200d": breadth}, through, SESSION, rmap)


@pytest.mark.parametrize("vs50,vs200,want", [(0.01, 0.01, "up"), (-0.01, -0.01, "down"), (0.01, -0.01, "mixed"), (-0.01, 0.01, "mixed"),
                                              (0.0, 0.01, "mixed"), (0.0, -0.01, "mixed"), (None, 0.01, None)])
def test_trend_both_sides_of_each_average(vs50, vs200, want):
    assert mv.km_trend(vs50, vs200) == want


@pytest.mark.parametrize("vix,want", [(15.49, "low"), (15.5, "mid"), (20.0, "mid"), (20.01, "high"), (None, None)])
def test_vix_band_both_sides_of_each_cut(vix, want):
    assert mv.km_vix(vix) == want


@pytest.mark.parametrize("share,want", [(0.4899, "weak"), (0.49, "middle"), (0.76, "middle"), (0.7601, "strong"), (None, None)])
def test_breadth_both_sides_of_each_cut(share, want):
    assert mv.km_breadth(share) == want


def test_the_state_string_and_each_input_with_value_and_source():
    k = _km()
    assert k["state"] == "up | low | middle" and k["status"] == "ok" and k["as_of"] == "2026-12-15" and not k["missing"]
    assert k["trend"]["value"] == "up" and k["vix"]["value"] == "low" and k["breadth"]["value"] == "middle"
    assert k["vix"]["close"] == 14.2 and k["breadth"]["share"] == 0.628 and k["trend"]["vs_sma50"] == 0.065
    assert "day.parquet" in k["trend"]["source"] and "day.parquet" in k["vix"]["source"] and "2026-12-15.json" in k["breadth"]["source"]
    assert "dayplans" in _km(_ov(fresh=False))["trend"]["source"]        # a row from the day plan names the day plan
    assert "15.5" in k["rule"] and "49%" in k["rule"] and k["history"]["note"] == "2017-2023 history, background only, changes no size, pause or call"


def test_the_history_lookup_and_the_sentence():
    k = _km()
    h = {r["index"]: r for r in k["history"]["lines"]}
    assert h["Nifty"]["days"] == 203 and h["Nifty"]["line_bp"] == 0.2959 and h["Nifty"]["random_bp"] == -1.161
    assert h["Nifty"]["vs_random_bp"] == 1.4569 and h["Nifty"]["band"] == "full size"
    assert h["Bank Nifty"]["days"] == 138 and h["Bank Nifty"]["vs_random_bp"] == -2.03
    assert h["Nifty"]["read"] == h["Bank Nifty"]["read"] == "about level with random"
    assert k["words"] == ("Today's market: uptrend, calm, middling breadth (at the 15 Dec close). On 2017-2023 history the options line was about "
                          "level with random in this kind of market (Nifty +1.5 bp a trade against random over 203 days; Bank Nifty -2.0 bp a trade "
                          "against random over 138 days). Background only: it changes no size, pause or call.")


def test_ahead_behind_and_mixed_reads():
    up_mid = _km(_ov(vix=17.0), breadth=0.70)
    assert up_mid["state"] == "up | mid | middle"
    assert [r["read"] for r in up_mid["history"]["lines"]] == ["ahead of random", "ahead of random"]
    down = _km(_ov(vs50=-0.05, vs200=-0.02, vix=25.0), breadth=0.30)
    assert down["state"] == "down | high | weak"
    assert [r["read"] for r in down["history"]["lines"]] == ["behind random", "about level with random"]
    assert "behind random on the Nifty" in down["words"] and "about level with random on Bank Nifty" in down["words"]


def test_a_state_with_too_few_days():
    k = _km(_ov(vs50=0.01, vs200=-0.01, vix=22.0), breadth=0.40)
    assert k["state"] == "mixed | high | weak"
    assert [r["read"] for r in k["history"]["lines"]] == ["too few days to say", "too few days to say"]
    assert "too few days to say on the Nifty (39 days)" in k["words"] and "bp" not in k["words"]
    none = _km(_ov(vs50=-0.01, vs200=-0.01, vix=12.0), breadth=0.80)       # a state the map never saw: 0 days, never filled in
    assert none["state"] == "down | low | strong" and all(r["days"] == 0 and r["read"] == "too few days to say" for r in none["history"]["lines"])


def test_a_missing_input_says_missing_and_is_never_filled():
    k = _km(breadth=None)
    assert k["state"] is None and k["status"] == "missing" and k["history"]["lines"] == []
    assert k["breadth"]["value"] is None and any(m.startswith("breadth") for m in k["missing"])
    assert k["words"].startswith("Today's market: uptrend, calm, breadth missing (no share on file).") and "No history is looked up" in k["words"]
    no_vix = _km({"india": {"Nifty": _ov()["india"]["Nifty"]}})
    assert no_vix["state"] is None and "fear gauge missing" in no_vix["words"]
    no_avg = _km(_ov(vs200=None))
    assert no_avg["state"] is None and "trend missing" in no_avg["words"]


def test_an_input_from_another_close_or_the_session_itself_is_missing():
    old = _km(through="2026-12-14")                     # the breadth on file is a session older than the Nifty close
    assert old["state"] is None and "breadth: on file for the 2026-12-14 close, not the 2026-12-15 close" in old["missing"]
    assert "breadth missing (on file for the 2026-12-14 close, not the 2026-12-15 close)" in old["words"]
    same = _km(_ov(date=SESSION), through=SESSION)       # never the session's own close
    assert same["state"] is None and any("not before the session" in m for m in same["missing"])


def test_no_map_says_so():
    k = _km(rmap={})
    assert k["state"] == "up | low | middle" and k["status"] == "missing" and "could not be read" in k["words"]


def test_the_real_map_file_holds_the_cells_the_block_reads():
    m = mv._load(mv.KM_MAP, {})
    assert m.get("cuts") == {"vix": [15.5, 20.0], "breadth": [0.49, 0.76]}
    for key, _ in mv.KM_LINES:
        assert m["lines"][key]["years"] == "2017-2023" and "up | low | middle" in m["lines"][key]["cells"]


def test_the_sentence_is_a_line_of_the_view():
    f = {"session": SESSION, "overnight": {}, "setup": {}, "plan": {}, "scorecard": {"words": "x"}, "yesterday": {},
         "kind_of_market": {"words": "Today's market: uptrend, calm, broad."}}
    assert "Today's market: uptrend, calm, broad." in mv.lines(f)["view"]
