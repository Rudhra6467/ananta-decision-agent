"""Flag 572 (23 Dec 2026, found reading the first rehearsal night, 522): the GTT backstop came from a straight line on the option's delta.
For an at-the-money option with its stop one ATR away the line ran past zero, and the backstop fell to one price step (0.05): on the night
of Wed 23 Dec, a Rs 514.55 call held overnight had its only stop at Zerodha at 5 paise, where it never fires. 9 of 36 past paper trades
had the same. The backstop now comes from the option valued at the stop, and a trigger at the floor counts as no stop."""
from india import orders
from india.live import reconcile, rules

# the decision of Wed 23 Dec 2026 as the paper line recorded it (BANKNIFTY26DEC62600CE, NEXTOPEN, 1 x ATR intraday stop)
WED = {"choice": {"exit": "NEXTOPEN", "dir": 1}, "entry_estimate": 62609.85, "decided_at": "2026-12-23T09:15:10+05:30",
       "state": {"atr14_prev": 940.7607142857133},
       "contracts": {"option": {"tradingsymbol": "BANKNIFTY26DEC62600CE", "strike": 62600, "type": "CE", "expiry": "2026-12-29"},
                     "future": {"tradingsymbol": "BANKNIFTY26DECFUT"}},
       "quotes_at_decision": {"NFO:BANKNIFTY26DEC62600CE": 503.8, "NFO:BANKNIFTY26DECFUT": 62637.6}}


def _plan(extra):
    return rules.Plan(date="2026-12-23", index="BANKNIFTY", point="D0", tradingsymbol="BANKNIFTY26DEC62600CE",
                      exit="NEXTOPEN", lot=30, price=503.8, expiry="2026-12-29", extra=extra)


def test_wednesday_backstop_is_a_real_stop():
    si = rules.stop_inputs(WED)
    assert 0.0 < si["stop_share"] < 1.0
    trig = orders.backstop_for(_plan(si), 514.55)
    assert trig > orders.FLOOR_TRIGGER, trig                  # was 0.05
    at_stop = 514.55 * si["stop_share"]
    assert trig < at_stop < 514.55                            # it fires only once the option is under its value at the stop


def test_the_straight_line_alone_falls_to_the_floor():
    """The old way, kept for a plan without stop_share, is what failed: the case stays written down."""
    si = rules.stop_inputs(WED)
    assert orders.backstop_trigger(514.55, si["delta"], si["index_entry"], si["intraday_stop"]) == orders.TICK


def test_value_at_stop_falls_with_the_move_and_puts_mirror_calls():
    a = rules.stop_share(500.0, 62800, 62600, 6 / 365, True, -300)
    b = rules.stop_share(500.0, 62800, 62600, 6 / 365, True, -900)
    assert 0 < b < a < 1
    p = rules.stop_share(500.0, 62400, 62600, 6 / 365, False, +900)
    assert 0 < p < 1


def test_a_floor_trigger_is_no_stop_at_zerodha():
    led = [{"what": "entry", "sent": True, "ok": True, "step": "after", "answer": {"order_id": "P1"},
            "decision": {"tradingsymbol": "BANKNIFTY26DEC62600CE"}}]
    pos = {"net": [{"tradingsymbol": "BANKNIFTY26DEC62600CE", "quantity": 30}]}
    floor = [{"status": "active", "condition": {"tradingsymbol": "BANKNIFTY26DEC62600CE", "trigger_values": [0.05], "last_price": 514.55}}]
    real = [{"status": "active", "condition": {"tradingsymbol": "BANKNIFTY26DEC62600CE", "trigger_values": [62.95], "last_price": 514.55}}]
    assert reconcile.unguarded(led, pos, floor, []) != []
    assert reconcile.unguarded(led, pos, real, []) == []
    # an option already at its floor when the stop is put back (flag 556): nothing can sit under it, so that one still counts
    cheap = [{"status": "active", "condition": {"tradingsymbol": "BANKNIFTY26DEC62600CE", "trigger_values": [0.05], "last_price": 0.10}}]
    assert reconcile.unguarded(led, pos, cheap, []) == []


def test_floor_lines_agree():
    assert reconcile.FLOOR_TRIGGER == orders.FLOOR_TRIGGER
    assert orders.floor_trigger(0.05, 514.55) and not orders.floor_trigger(62.95, 514.55)


def test_a_whole_session_of_time_is_taken_off():
    """The value at the stop is read a session later, so it is never above what the option is worth there."""
    price, F, K, T = 500.0, 62800.0, 62600.0, 6 / 365
    iv = rules._implied_vol(price, F, K, T, True)
    same_time = rules._black76(F - 900, K, T, iv, True)[0] / price
    later = rules._black76(F - 900, K, T - rules.STOP_WINDOW_YEARS, iv, True)[0] / price
    assert abs(rules.stop_share(price, F, K, T, True, -900) - round(later, 4)) < 1e-4
    assert later < same_time
