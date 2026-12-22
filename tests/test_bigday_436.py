"""BD1, big-day odds (flag 436): the study's own pieces, on made-up rows (no data read)."""
import datetime as dt

import numpy as np
import pandas as pd

from india import bigday


def test_auc_perfect_random_and_ties():
    assert bigday.auc([1, 2, 3, 4], [0, 0, 1, 1]) == 1.0
    assert bigday.auc([4, 3, 2, 1], [0, 0, 1, 1]) == 0.0
    assert bigday.auc([1, 1, 1, 1], [0, 1, 0, 1]) == 0.5


def test_logit_finds_the_signal_and_leaves_the_intercept_free():
    rng = np.random.default_rng(0)
    x = rng.normal(size=2000)
    y = (rng.random(2000) < 1 / (1 + np.exp(-(-2 + 1.5 * x)))).astype(float)
    w = bigday.fit_logit(np.column_stack([np.ones(2000), x]), y)
    assert 1.0 < w[1] < 2.0 and -2.6 < w[0] < -1.5


def test_research_years_only():
    assert bigday.END == dt.date(2023, 12, 31) and max(bigday.YEARS) == 2023


def test_gate_keeps_only_points_above_their_cut():
    d1, d2 = dt.date(2020, 1, 2), dt.date(2020, 1, 3)
    pr = pd.DataFrame({"date": [d1, d1, d2, d2], "point": ["D0", "D1", "D0", "D1"]})
    s0, s1 = pd.Series({d1: 0.5, d2: -1.0}), pd.Series({d1: -1.0, d2: 2.0})
    kept = bigday.gate_by_score(pr, s0, s1, {2020: 0.0}, {2020: 0.0})
    assert list(zip(kept["date"], kept["point"])) == [(d1, "D0"), (d2, "D1")]


def test_hold_overnight_only_a_profitable_same_day_long_on_a_big_up_day():
    d = dt.date(2020, 3, 2)
    trades = pd.DataFrame({"date": [d], "point": ["D0"], "dir": [1], "exit": ["T1515"], "net_bps": [50.0], "opt_ret": [0.4]})
    o_sym = pd.DataFrame({"date": [d], "point": ["D0"], "dir": [1], "exit": ["NEXTOPEN"], "gross_bps": [90.0], "cost_bps": [5.0], "opt_ret": [0.6]})
    t, rows = bigday.hold_overnight(trades, o_sym, {d})
    assert t["net_bps"].iloc[0] == 85.0 and t["opt_ret"].iloc[0] == 0.6 and rows["opt_next"].iloc[0] == 6000.0
    t2, rows2 = bigday.hold_overnight(trades, o_sym, set())
    assert t2["net_bps"].iloc[0] == 50.0 and rows2.empty
    losing = trades.assign(net_bps=-1.0)
    assert bigday.hold_overnight(losing, o_sym, {d})[1].empty
