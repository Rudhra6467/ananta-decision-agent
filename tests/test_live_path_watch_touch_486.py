"""16 Dec 2026, flag 486 (found by the 30-day rehearsal's read, flag 403): the Mac's minute watch of an index stop judges each completed
minute's low (a bought call) or high (a bought put), as the paper line's own stop rule does, not the minute's close."""
import numpy as np

from india import ocstudy, orders


def test_a_call_is_stopped_on_the_minutes_low_and_a_put_on_its_high():
    bar = (63_100.0, 63_150.0, 62_990.0)                       # open, high, low: the low touched 63,000; the close may sit above it
    assert orders.index_stop_touched("CE", bar, 63_000.0) is True
    assert orders.index_stop_touched("CE", (63_100.0, 63_150.0, 63_000.01), 63_000.0) is False
    assert orders.index_stop_touched("PE", (62_900.0, 63_000.0, 62_850.0), 63_000.0) is True
    assert orders.index_stop_touched("PE", (62_900.0, 62_999.9, 62_850.0), 63_000.0) is False


def test_the_watch_stops_in_the_same_minute_as_the_paper_rule():
    rng = np.random.default_rng(486)
    for dirc, opt in ((1, "CE"), (-1, "PE")):
        for _ in range(200):
            c = 63_000.0 + np.cumsum(rng.normal(0, 25, 120))
            o = np.r_[63_000.0, c[:-1]]
            h = np.maximum(o, c) + rng.uniform(0, 40, 120)
            lo = np.minimum(o, c) - rng.uniform(0, 40, 120)
            stop = 63_000.0 - dirc * 150.0
            _, tx, stp, _, _ = ocstudy.simulate(o[None, :], h[None, :], lo[None, :], np.array([1]), np.array([dirc]), np.array([stop]), 119)
            paper = int(tx[0]) if bool(stp[0]) else None
            watch = next((m for m in range(1, 119) if orders.index_stop_touched(opt, (o[m], h[m], lo[m]), stop)), None)
            assert watch == paper, (dirc, paper, watch)
