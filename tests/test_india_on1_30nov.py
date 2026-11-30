"""ON1 (flag 309; design frozen 28 Nov 2026 as india/registrations/on1_v1.md): the structures' legs, the sizing rules, the simulator's
22% stop and 5% day limit, and the frozen design's checksum."""
import hashlib

import numpy as np
import pandas as pd

from india import on1


def test_the_design_file_is_the_frozen_one():
    assert hashlib.sha256(on1.SPEC.read_bytes()).hexdigest() == on1.SPEC_SHA


def test_variants_are_the_registered_14():
    assert len(on1.variants()) == 14 and "B|naked" in on1.variants()


def test_structures_for_an_up_and_a_down_view():
    assert on1.structure("buy", 1, 100, 10) == [(100, 1, "CE")]
    assert on1.structure("debit", -1, 100, 10) == [(100, 1, "PE"), (90, -1, "PE")]
    assert on1.structure("credit", 1, 100, 10) == [(100, -1, "PE"), (90, 1, "PE")]       # up view: sell the put, buy one further down
    assert on1.structure("credit", -1, 100, 10) == [(100, -1, "CE"), (110, 1, "CE")]     # down view: sell the call, buy one further up
    assert on1.structure("naked", -1, 100, 10) == [(100, -1, "CE")]


def test_lots_never_exceed_what_the_money_can_lose():
    eq, peak = np.array([75000.0]), np.array([75000.0])
    one = lambda r, loss, prem=0.0, hot=False, k=0.0: on1._lots(r, eq, peak, np.array([loss]), np.array([prem]), np.array([hot]), np.array([k]))[0]
    assert one("one_lot", 20000) == 1 and one("one_lot", 90000) == 0
    assert one("risk_2", 1000) == 1 and one("risk_5", 1000) == 3
    assert one("risk_vix", 700, hot=True) == 1 and one("risk_vix", 700) == 2
    assert one("share_20", 5000, prem=5000) == 3


def test_the_run_stops_at_a_22_percent_fall_and_a_day_stops_at_5():
    days = pd.to_datetime(["2020-01-01", "2020-01-02", "2020-01-03", "2020-01-03"]).to_numpy()
    A = {"net": np.array([-10000.0, -10000.0, -5000.0, -5000.0]), "loss": np.full(4, 20000.0), "prem": np.zeros(4), "hot": np.zeros(4, bool),
         "kelly": np.zeros(4), "day": days}
    s = on1.simulate(A, "one_lot", start=75000.0)
    # 65,000 then 55,000 (26.7% under the peak: stopped); nothing after
    assert s["end"][0] == 55000.0 and s["paused"][0] == "2020-01-02" and s["taken"][0] == 2
    A2 = {**A, "net": np.array([1000.0, 1000.0, -4000.0, -4000.0])}
    s2 = on1.simulate(A2, "one_lot", start=75000.0)
    assert s2["taken"][0] == 3                                  # the third day's first loss (4,000 > 5% of 77,000) stops that day
