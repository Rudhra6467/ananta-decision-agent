"""23 Dec 2026 (flag 572). With the backstop set from the option valued at the stop, the storm drives on 0ca61a0d found one night in 2,240
that ended with the lot held and no stop at Zerodha: the sign-in died at 13:10 IST, the backstop fired and its sell was ended at the close,
no next-open exit could be placed, and the next morning the stop's put-back (556) met a 40-second Wi-Fi drop and was not tried again.
The put-back is now sent again after an absent send, as the backstop after the fill is. The stand-in also gives a GTT's condition back
as Kite does (trigger and price at placing), so the storms see a trigger at the price floor."""
import pytest

import storm_drives as S
from india import orders
from india.live import reconcile


@pytest.fixture(autouse=True)
def back(monkeypatch, tmp_path):
    for mod, name in ((S.switches, "LIVE_ORDERS"), (S.switches, "ENFORCE"), (S.orders, "enforce_block"), (S.orders, "capital_money"),
                      (S.orders, "HELD_PAUSE_S"), (S.orders, "ASK_POLL_S"), (S.orders, "_watch"), (S.switches, "_tell_phone"),
                      (S.switches, "PRESENCE"), (S.orders, "PAUSE"), (S.runner, "keep_stopped"), (S.orders, "GTT_TRIES")):
        monkeypatch.setattr(mod, name, getattr(mod, name))
    monkeypatch.setenv("INDIA_LIVE_DIR", "unused")
    monkeypatch.setenv("INDIA_DATA_DIR", "unused")
    S.drive_all(seeds=0, only=[])
    S._fresh(tmp_path)


NIGHT = ([S.signin_dies, S.drop_at_send], 2054014)


def test_572_the_night_that_failed_now_keeps_all_four_truths():
    d = S.night(*NIGHT)
    assert d["ok"], d["bad"]


# 24 Dec 2026 (flag 578): with the backstop 1.25 stops away (no longer widened on the rupee loss) the night above fires its backstop
# earlier and no longer needs the put-back; this night of the same pair does (found by ~/ananta_runs/prelive/seek_578.py), so the
# deliberate break still has a night to turn red, and the night itself passes with the tries as they are.
NIGHT_BREAK = ([S.signin_dies, S.drop_at_send], 2054189)


def test_572_the_break_night_keeps_all_four_truths_as_it_is():
    d = S.night(*NIGHT_BREAK)
    assert d["ok"], d["bad"]


def test_572_deliberate_break_one_try_only_and_the_night_fails(monkeypatch):
    monkeypatch.setattr(S.orders, "GTT_TRIES", 1)
    d = S.night(*NIGHT_BREAK)
    assert not d["ok"] and "no stop at Zerodha" in d["bad"][0]


def test_572_the_stand_in_gives_the_trigger_back_and_a_floor_trigger_is_no_stop():
    p = S.plan("NEXTOPEN")
    z = S.Zerodha(S.DAY, lambda m: 63400.0, S.NXT)
    z.tick(S.ist_at(15))
    req = orders.gtt_request(p, 0.05, 900.0)
    z.request("POST", "https://api.kite.trade/gtt/triggers", req["data"])
    g = z.get("/gtt/triggers")[0]
    assert g["condition"]["trigger_values"] == [0.05] and g["condition"]["last_price"] == 900.0
    led = [{"what": "entry", "sent": True, "ok": True, "step": "after", "decision": {"tradingsymbol": p.tradingsymbol}}]
    assert reconcile.unguarded(led, {"net": [{"tradingsymbol": p.tradingsymbol, "quantity": 30}]}, [g], [])
