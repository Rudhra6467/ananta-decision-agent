"""Flag 578 (24 Dec 2026, found reading the second rehearsal night, 522): the fix of 23 Dec (572) valued the option at the stop, then
widened the rupee loss 1.25 times. On the night of Thu 24 Dec a Rs 368.55 put, worth about Rs 80 with the index at its stop, had its
backstop at Rs 7.25: near its value at two stops. 36 of 37 past paper decisions sat under their value at 1.25 stops. The widening is now
on the index: the backstop sits at the option's value 1.25 stops away (about Rs 50 that night)."""
import storm_drives as S
from india import orders
from india.live import rules

# the decision of Thu 24 Dec 2026 as the paper line recorded it (BANKNIFTY26DEC62900PE, D3, NEXTOPEN, 1 x ATR intraday stop)
THU = {"choice": {"exit": "NEXTOPEN", "dir": -1}, "decided_at": "2026-12-24T10:15:00+05:30"}


def _thu():
    """The real row, read from the paper line's own file, so the test holds the night it came from."""
    import json
    from pathlib import Path
    f = Path.home() / "ananta_data/india/paper/sp1/decisions.jsonl"
    for line in f.read_text().splitlines() if f.exists() else []:
        d = json.loads(line)
        opt = ((d.get("contracts") or {}).get("option") or {}).get("tradingsymbol")
        if opt == "BANKNIFTY26DEC62900PE" and str(d.get("decided_at", "")).startswith("2026-12-24"):
            return d
    return None


def _plan(extra, price):
    return rules.Plan(date="2026-12-24", index="BANKNIFTY", point="D3", tradingsymbol="BANKNIFTY26DEC62900PE",
                      exit="NEXTOPEN", lot=30, price=price, expiry="2026-12-29", extra=extra)


def _shares(price=500.0, F=62800.0, K=62600.0, T=6 / 365, call=True, move=-900.0):
    return (rules.stop_share(price, F, K, T, call, move), rules.stop_share(price, F, K, T, call, move * 1.25),
            rules.stop_share(price, F, K, T, call, move * 1.5), rules.stop_share(price, F, K, T, call, move * 2.0))


def test_the_backstop_sits_at_the_value_one_and_a_quarter_stops_away():
    at1, at125, at15, _ = _shares()
    extra = {"delta": 0.5, "index_entry": 62800.0, "intraday_stop": 61900.0, "stop_share": at1, "backstop_share": at125}
    trig = orders.backstop_for(_plan(extra, 500.0), 500.0)
    assert abs(trig - 500.0 * at125) <= orders.TICK
    assert 500.0 * at15 < trig < 500.0 * at1                   # between the value at 1.5 stops and the value at the stop
    assert not S.too_far(trig, 500.0, at125)


def test_the_way_of_23_dec_was_too_far():
    """Widening the rupee loss put the trigger under the value at 1.5 stops: the case stays written down."""
    at1, at125, _, _ = _shares()
    old = orders.backstop_at_share(500.0, at1)
    assert S.too_far(old, 500.0, at125)
    # and on a deep option that loses little at its stop (the storms' own, 900 rupees), where a look at 1.5 stops saw nothing
    s1 = rules.stop_share(900.0, 63450.0, 63400.0, 6 / 365, True, -400.0)
    s125 = rules.stop_share(900.0, 63450.0, 63400.0, 6 / 365, True, -500.0)
    assert S.too_far(orders.backstop_at_share(900.0, s1), 900.0, s125)
    assert not S.too_far(orders.backstop_at_value(900.0, s125), 900.0, s125)


def test_thursday_night_from_its_own_row():
    d = _thu()
    if d is None:                                               # a copy of the records without the data folder
        return
    si = rules.stop_inputs(d)
    price = d["quotes_at_decision"]["NFO:BANKNIFTY26DEC62900PE"]
    trig = orders.backstop_for(_plan(si, price), price)
    at_stop = price * si["stop_share"]
    assert 40.0 < trig < at_stop, (trig, at_stop)               # was 7.4 at this price (7.25 at the fill of Rs 368.55)
    assert orders.backstop_at_share(price, si["stop_share"]) < 10.0


def test_one_widening_number():
    assert rules.BACKSTOP_WIDEN_INDEX == orders.BACKSTOP_WIDEN


def test_stop_inputs_give_both_shares_and_the_wide_one_is_lower():
    d = _thu()
    if d is None:
        return
    si = rules.stop_inputs(d)
    assert 0.0 < si["backstop_share"] < si["stop_share"] < 1.0
