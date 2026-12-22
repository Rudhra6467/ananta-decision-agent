"""10 Dec 2026, flag 389: OHL1 as registered on 7 Dec (india/registrations/ohl1_v1.md). The trade rules on made-up bars: open-high is a
short, the stop fills at a bar's open when it gaps beyond, a bar touching both stop and target counts as stopped, else out at 15:15."""
import numpy as np
import pandas as pd

from india import ohl1


def _day(open_=100.0, hi_add=0.0, path=None):
    O = np.full((1, ohl1.NBARS), open_)
    H, L = O + hi_add, O - 0.3
    for j, (o, h, lo) in (path or {}).items():
        O[0, j], H[0, j], L[0, j] = o, h, lo
    return O, H, L


def test_a_bar_touching_both_is_stopped_and_a_gap_fills_at_its_open():
    O, H, L = _day()
    c = ohl1.CHECKS["10:05"]
    side, S, T = np.array([-1.0]), np.array([100.2]), np.array([99.0])
    O[0, c + 3], H[0, c + 3], L[0, c + 3] = 100.0, 100.3, 98.9          # touches both: stopped
    r = ohl1.simulate(O, H, L, c, side, S, T)
    assert r["how"][0] == "stop" and r["X"][0] == 100.2
    O, H, L = _day()
    O[0, c + 2], H[0, c + 2], L[0, c + 2] = 101.0, 101.2, 100.9          # opens beyond the stop: fills at its open
    r = ohl1.simulate(O, H, L, c, side, S, T)
    assert r["how"][0] == "stop" and r["X"][0] == 101.0 and r["stop_slip"][0] < 0


def test_no_touch_exits_at_the_1515_open_and_a_target_is_taken():
    O, H, L = _day()
    c = ohl1.CHECKS["10:15"]
    O[0, ohl1.EXIT_BAR] = 99.5
    r = ohl1.simulate(O, H, L, c, np.array([-1.0]), np.array([101.0]), np.array([98.0]))
    assert r["how"][0] == "time" and abs(r["gross"][0] - 0.005) < 1e-9
    L[0, c + 5] = 97.9
    r = ohl1.simulate(O, H, L, c, np.array([-1.0]), np.array([101.0]), np.array([98.0]))
    assert r["how"][0] == "target" and r["X"][0] == 98.0


def test_open_high_is_a_short_with_its_stop_just_past_the_band():
    O, H, L = _day(hi_add=0.04)                                         # every high within 0.05% of the open; lows 0.3% under
    A = {"O": O, "H": H, "L": L, "year": 2019,
         "keys": pd.DataFrame({"date": [pd.Timestamp("2019-03-01")], "symbol": ["X"], "rank": [40.0]})}
    s = ohl1.signals(A, {"band": 0.0005, "check": "10:05", "target": ("pct", 0.005)})
    assert len(s) == 1 and s["side"].iloc[0] == -1 and abs(s["S"].iloc[0] - 100 * (1 + 0.001)) < 1e-9
    assert s["cost"].iloc[0] > 0 and s["net"].iloc[0] < s["gross"].iloc[0]


def test_thirty_variants_and_the_costs_come_from_the_cost_model():
    assert len(ohl1.variants()) == 30
    c = ohl1.cost_frac(2019, np.array([40.0, 600.0]), np.array([0.0, 0.0]))
    assert c[1] > c[0] > 0                                               # a less traded stock pays a wider spread
