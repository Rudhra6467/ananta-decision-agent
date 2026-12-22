"""HS1 (flag 292; design frozen 27 Nov 2026 as india/registrations/hs1_v1.md): the strongest-minus-weakest spread, the hold with its 7% stop,
the ranker picks, and the frozen design's checksum."""
import hashlib

import numpy as np
import pandas as pd

from india import hs1


def test_the_design_file_is_the_frozen_one():
    assert hashlib.sha256(hs1.SPEC.read_bytes()).hexdigest() == hs1.SPEC_SHA


def test_variants_are_the_registered_26():
    v = hs1.variants()
    assert len(v) == 26 and "A|outlook|60" in v and "B|bestA" in v


def test_spread_is_strongest_fifth_minus_weakest():
    day = pd.Timestamp("2010-03-31")
    x = pd.DataFrame({"date": day, "m": np.arange(100), "ex_60": np.arange(100) / 1000.0, "trend": "mixed"})
    s = hs1.spreads(x, "m", 60)
    # strongest fifth = ranks 81-100 (values 80..99), weakest = 0..19: means 0.0895 and 0.0095
    assert len(s) == 1 and abs(s["spread"].iloc[0] - 0.08) < 1e-9


def test_hold_exits_at_the_stop_close_and_takes_costs():
    d = pd.bdate_range("2010-01-04", periods=60)
    path = pd.DataFrame({"date": d, "o": 100.0, "c": [100.0] * 5 + [92.0] + [120.0] * 54})
    n50 = pd.Series(1000.0, index=pd.bdate_range("2009-12-31", periods=61))
    t = hs1.hold(path, n50)
    assert t["stopped"] and t["exit_day"] == d[5]
    assert abs(t["ret"] - (0.92 - 1 - hs1.COST_RT)) < 1e-12 and abs(t["index"] - (-hs1.FUND_COST)) < 1e-12


def test_hold_needs_a_full_window():
    d = pd.bdate_range("2010-01-04", periods=30)
    assert hs1.hold(pd.DataFrame({"date": d, "o": 100.0, "c": 100.0}), pd.Series(1000.0, index=d)) is None


def test_pick_by_ranker():
    c = {"max_rsi14": 70, "max_dist_sma50_pct": 8.0, "max_ret_20_pct": 25.0, "min_price_inr": 10, "min_turnover_cr": 5.0}
    g = pd.DataFrame({"sid": [1, 2, 3, 4], "c": 100.0, "sma50": 97.0, "sma200": 90.0, "rsi14": 55.0, "ret_20": 0.02, "offhigh": -0.05,
                      "med60": 1e9, "vol60": [0.10, 0.20, 0.30, 0.40], "rs120": [0.01, 0.05, 0.30, 0.20]})
    assert hs1.pick(g, "calm", c) == 1
    assert hs1.pick(g, "strength", c) == 3
    assert hs1.pick(g, "current", c) in (1, 2)          # the calm half only, then calm + strength ranks
    g2 = g.assign(rsi14=[80.0, 55.0, 55.0, 55.0])        # the calmest is stretched (RSI 80): filtered out
    assert hs1.pick(g2, "calm", c) == 2
