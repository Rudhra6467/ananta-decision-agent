"""Flags 365, 345, 413: the three abilities tests' filters, Holm's bars and the pass rule, on small made-up frames (no data read)."""
import datetime as dt
import math

import pandas as pd

from india import abilities_tests as at

D = [dt.date(2020, 1, d) for d in (2, 3, 6, 7)]


def _states():
    return pd.DataFrame({"index": ["BANKNIFTY"] * 4, "date": D, "trend": ["up", "down", "up", "mixed"],
                         "vix_prev": [10.0, 10.0, 11.6, 11.0], "us_qqq_ret": [0.0, -0.025, 0.01, 0.019],
                         "event_scheduled": [False, False, False, True]})


def test_stay_out_parts_known_before_the_open():
    s = at.stay_out_days(_states()).set_index("date")
    assert list(s["so_qqq"]) == [False, True, False, False]      # 2% either way, 1.9% is not enough
    assert list(s["so_vix"]) == [False, False, True, False]      # 11.6 / 10.0 = +16%; the first day has no earlier close
    assert list(s["so_event"]) == [False, False, False, True]
    assert list(s["stay_out"]) == [False, True, True, True]


def test_shorts_dropped_only_on_up_days():
    st = at.stay_out_days(_states())
    pred = pd.DataFrame({"date": [D[0], D[0], D[1], D[2]], "dir": [-1, 1, -1, 1]})
    kept = at.drop_shorts_in_uptrend(pred, st)
    assert list(zip(kept["date"], kept["dir"])) == [(D[0], 1), (D[1], -1), (D[2], 1)]


def test_holm_step_down():
    h = at.holm({"a": 0.01, "b": 0.03, "c": 0.04})
    assert h["a"]["ok"] and abs(h["a"]["bar"] - 0.05 / 3) < 1e-12
    assert not h["b"]["ok"] and abs(h["b"]["bar"] - 0.025) < 1e-12
    assert not h["c"]["ok"]                                       # once one fails, the rest fail


def test_one_sided_p_and_drop():
    assert abs(at.one_sided_p(1.6449) - 0.05) < 1e-3
    assert math.isnan(at.one_sided_p(float("nan")))
    assert at.max_drop(pd.Series([5.0, -3.0, -4.0, 10.0])) == -7.0


def test_results_written_and_all_three_read():
    import json
    r = json.loads(at.OUT_JSON.read_text())
    assert set(r["verdicts"]) == {"1a", "1b", "4"}
    assert all(v["verdict"] in ("PASS", "FAIL") for v in r["verdicts"].values())
    assert all("7 of 7" in v for v in r["reproduction"].values())
