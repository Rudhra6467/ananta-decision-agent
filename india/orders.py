"""The order module (design part 1 and part 3; flag 239). Used only from the live day; built switched off on the live-path branch.

This is the ONE file that may build requests for Kite's order and GTT endpoints. Everything else keeps using india/kite.py, which stays
GET plus the margin calculator, and which this file does not change. Nothing running imports this file.

What it can do (each through send(), the one gate):
  - a LIMIT buy for the paper line's chosen contract: 1 lot, NRML, valid for 1 minute (TTL), cancelled by us too if unfilled after 60 s
  - the exit: a LIMIT sell now, or an after-market order (AMO, LIMIT) for the next open, so Zerodha sends it at 09:15 IST without the Mac
  - one GTT per position (the broker-side backstop under an index-level stop), and its deletion
What it refuses (each is a test): a MARKET order, more than 1 lot, a contract the paper decision did not choose, a premium over the cap,
a second overnight position, an entry the margin calculator does not cover, an entry whose exit cannot be placed, and any send while
switches.LIVE_ORDERS is off or the kill switch is on. It never chases: an unfilled entry is cancelled and logged "not filled live".
Every send writes one line first (what, why, which paper decision) and one line after (Kite's answer) to live/orders.jsonl in the live
folder (switches.live_dir()), apart from the paper records.
Zerodha facts this relies on (india/live/README.md, read from Zerodha's own pages on 27 Nov 2026): F&O AMOs are taken 15:45-09:11 IST
and sent to the exchange at 09:15; no AMO can be placed, changed or cancelled 01:00-05:30 IST; GTTs work on F&O contracts, trigger on
the contract's own last price, take LIMIT orders only, and expire with the contract.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import time

from india.live import rules, switches
from india.live.rules import Plan

BASE = "https://api.kite.trade"
EXCHANGE = "NFO"
PRODUCT = "NRML"
TICK = 0.05
BAND_TICKS = 2
BAND_PCT = 0.005
FILL_WAIT_S = 60
ENTRY_PATH = "/orders/regular"
AMO_PATH = "/orders/amo"
GTT_PATH = "/gtt/triggers"
AMO_FNO_FROM = dt.time(15, 45)
AMO_FNO_UNTIL = dt.time(9, 11)
AMO_SHUT = (dt.time(1, 0), dt.time(5, 30))
TIME_EXITS = {"T1130": dt.time(11, 30), "T1515": dt.time(15, 15)}
BACKSTOP_WIDEN = 1.25
# 29 Nov 2026 (pre-live T13, flags 336 and 338; Madhav's yes in chat): the next-open AMO sell is priced well under its reference so it fills
# on a gap down (a sell limit still fills at the best bid above it). 30% is proposed; the exchange's price band for each contract is checked
# on the live day's dry run before it is used; the price never falls under one price step.
AMO_FLOOR_PCT = 0.30
# by this IST time on the evening after an overnight entry, the next-open AMO must be at Zerodha, or Madhav is told while he can still act
AMO_DEADLINE_IST = dt.time(18, 0)


class Refused(ValueError):
    """A request this module will not build or send, whatever the switches say."""


def _tick_up(x: float) -> float:
    return round(math.ceil(round(x / TICK, 6)) * TICK, 2)


def _tick_down(x: float) -> float:
    return round(max(1, math.floor(round(x / TICK, 6))) * TICK, 2)


def limit_price(side: str, ref: float) -> float:
    """The paper decision's price plus the band (2 ticks and 0.5%, the realistic-fill rule's slippage), on the price step."""
    if ref <= 0:
        raise Refused("no reference price")
    if side == "BUY":
        return _tick_up(ref * (1 + BAND_PCT) + BAND_TICKS * TICK)
    return _tick_down(ref * (1 - BAND_PCT) - BAND_TICKS * TICK)


# 8 Dec 2026 (live-path review M8, flag 378): the exchange and the product come from the instrument, so the stocks step (a week after options)
# can use this code: an option on NFO is NRML; a stock on NSE is held as delivery, CNC. Anything else is refused. The options line's plans
# carry no exchange and stay NFO / NRML, as before.
INSTRUMENTS = {"NFO": "NRML", "NSE": "CNC"}


def instrument(plan: Plan) -> tuple[str, str]:
    exch = str((plan.extra or {}).get("exchange") or EXCHANGE).upper()
    if exch not in INSTRUMENTS:
        raise Refused(f"exchange {exch} is not one this module trades ({', '.join(INSTRUMENTS)})")
    return exch, INSTRUMENTS[exch]


def _order(plan: Plan, side: str, price: float) -> dict:
    exch, product = instrument(plan)
    return {"exchange": exch, "tradingsymbol": plan.tradingsymbol, "transaction_type": side, "order_type": "LIMIT",
            "quantity": int(plan.lot) * rules.LOTS, "product": product, "price": price}


def entry_request(plan: Plan) -> dict:
    data = {**_order(plan, "BUY", limit_price("BUY", plan.price)), "validity": "TTL", "validity_ttl": 1, "tag": "ananta-live"}
    return {"what": "entry", "method": "POST", "path": ENTRY_PATH, "data": data}


def amo_sell_price(ref: float) -> float:
    """The next-open AMO's limit (29 Nov, T13): AMO_FLOOR_PCT under the reference, on the price step."""
    if ref <= 0:
        raise Refused("no reference price")
    return _tick_down(ref * (1 - AMO_FLOOR_PCT))


def entry_reference(plan: Plan) -> Plan:
    """29 Nov 2026 (flag 305's measure, flags 340; Madhav's yes in chat): a 09:15 (D0) decision logs a quote from before the open, and the
    first asks sat 3-10% above it, so its live limit is priced off the 09:15 book's ask (plan.extra['ask_0915']) when it is there. The
    premium cap and the margin check then see that price too.
    15 Dec 2026 (flags 441 and 478; Madhav in chat: "I will go with your recommendations", choice B): every entry, D0 to D3, is priced off
    the book's best ask read when the order is about to be sent (plan.extra['ask_now'], read by _prepare through book_ask). Read inside the
    order's minute, the decision's own quote took its lot on only 10 of 14 past D1-D3 entries; the ask takes all 14, for Rs 549 more in all
    (records india/registrations/prelive/entry_fill_441_2026-12-15.md)."""
    import dataclasses

    ask = plan.extra.get("ask_now") or (plan.extra.get("ask_0915") if plan.point == "D0" else None)
    if ask and float(ask) > 0:
        return dataclasses.replace(plan, price=float(ask), extra={**plan.extra, "decision_quote": plan.price})
    return plan


# 15 Dec 2026 (flags 441, 478): the book's ask is read by GET /quote just before an entry. When the book shows no ask (5 Nov's 09:15 book had
# none), it is read again every ASK_POLL_S seconds for up to ASK_WAIT_S; if none comes, or the book cannot be read, the entry is skipped
# and says so: it is never priced blind off the decision's quote.
ASK_WAIT_S = 60
ASK_POLL_S = 5
SKIP_NO_ASK = "skip: no asks in Zerodha's book within a minute of the decision"
SKIP_BOOK_UNREAD = "skip: Zerodha's book could not be read, so the entry is not priced blind"


def best_ask(depth: dict | None) -> float | None:
    """The lowest ask with a price in a Kite depth ({'sell': [{'price', 'quantity'}...]})."""
    prices = [float(a.get("price") or 0) for a in ((depth or {}).get("sell") or [])]
    prices = [p for p in prices if p > 0]
    return min(prices) if prices else None


def book_ask(kite, plan: Plan, wait_s: float | None = None, poll_s: float | None = None, sleep=time.sleep) -> tuple[float | None, str | None]:
    """(the book's best ask, None), or (None, why not). GET only, through the given Kite."""
    wait_s = ASK_WAIT_S if wait_s is None else wait_s
    poll_s = ASK_POLL_S if poll_s is None else poll_s
    key = f"{instrument(plan)[0]}:{plan.tradingsymbol}"
    waited = 0.0
    while True:
        try:
            q = kite.get("/quote", {"i": key})
            q = q.get(key) if isinstance(q, dict) else None
        except Exception:  # noqa: BLE001  a read that fails is a no
            return None, SKIP_BOOK_UNREAD
        if not isinstance(q, dict):
            return None, SKIP_BOOK_UNREAD
        a = best_ask(q.get("depth"))
        if a:
            return a, None
        if waited >= wait_s:
            return None, SKIP_NO_ASK
        sleep(poll_s)
        waited += poll_s


def exit_request(plan: Plan, ref_price: float, next_open: bool = False) -> dict:
    price = amo_sell_price(ref_price) if next_open else limit_price("SELL", ref_price)
    data = {**_order(plan, "SELL", price), "validity": "DAY", "tag": "ananta-live"}
    return {"what": "exit_amo" if next_open else "exit", "method": "POST", "path": AMO_PATH if next_open else ENTRY_PATH, "data": data}


def gtt_request(plan: Plan, trigger: float, last_price: float, what: str = "gtt") -> dict:
    """One single-leg GTT: when the option's own last price falls to `trigger`, a LIMIT sell of the 1 lot (a band under the trigger).
    what is 'gtt' (the backstop after the fill, sent once) or 'gtt_again' (flag 556: the backstop put back on a lot that could not be sold)."""
    if what not in GTT_KINDS:
        raise Refused(f"unknown GTT kind {what!r}")
    trig = _tick_down(trigger)
    if not 0 < trig < last_price:
        raise Refused(f"a sell backstop must sit under the last price (trigger {trig}, last {last_price})")
    order = _order(plan, "SELL", limit_price("SELL", trig))
    cond = {"exchange": instrument(plan)[0], "tradingsymbol": plan.tradingsymbol, "trigger_values": [trig], "last_price": last_price}
    return {"what": what, "method": "POST", "path": GTT_PATH, "data": {"type": "single", "condition": json.dumps(cond), "orders": json.dumps([order])},
            "order": order}


GTT_KINDS = ("gtt", "gtt_again")


def cancel_request(order_id: str, variety: str = "regular") -> dict:
    if variety not in ("regular", "amo"):
        raise Refused(f"unknown variety {variety!r}")
    return {"what": "cancel", "method": "DELETE", "path": f"/orders/{variety}/{order_id}", "data": {}}


def gtt_delete_request(trigger_id: int) -> dict:
    return {"what": "gtt_delete", "method": "DELETE", "path": f"{GTT_PATH}/{int(trigger_id)}", "data": {}}


def reprice_request(plan: Plan, order_id: str, price: float, pending: int, variety: str = "regular") -> dict:
    """21 Dec 2026 (flag 520): the exit that has not filled is changed in place to a lower LIMIT price (PUT /orders/<variety>/<id>), the
    same order and the same quantity, never a second order. `pending` is the units still to sell (the held check reads that many)."""
    if variety not in ("regular", "amo"):
        raise Refused(f"unknown variety {variety!r}")
    o = _order(plan, "SELL", price)
    data = {"order_type": "LIMIT", "price": price, "quantity": o["quantity"], "validity": "DAY"}
    return {"what": "modify", "method": "PUT", "path": f"/orders/{variety}/{order_id}", "data": data, "order": o, "pending": int(pending)}


def validate(req: dict, plan: Plan) -> None:
    """The refusals that hold whatever the switches say. Raises Refused."""
    p = str(req.get("path") or "")
    if not (p in (ENTRY_PATH, AMO_PATH, GTT_PATH) or p.startswith(("/orders/regular/", "/orders/amo/", GTT_PATH + "/"))):
        raise Refused(f"not an order path this module may use: {p}")
    if req.get("method") not in ("POST", "DELETE", "PUT"):
        raise Refused(f"method {req.get('method')} is not used by this module")
    if (req["method"] == "PUT") != (req.get("what") == "modify"):              # 21 Dec (flag 520): PUT is only the exit's re-price
        raise Refused("PUT is used only to re-price an exit, and an exit is re-priced only by PUT")
    if req["method"] == "PUT" and not p.startswith(("/orders/regular/", "/orders/amo/")):
        raise Refused(f"a re-price must name its order: {p}")
    if req["method"] == "DELETE":
        return
    o = req.get("order") or req.get("data") or {}
    if o.get("order_type") != "LIMIT":
        raise Refused(f"only LIMIT orders (asked {o.get('order_type')!r}); never a market order on options")
    if int(o.get("quantity") or 0) != int(plan.lot) * rules.LOTS or not plan.lot:
        raise Refused(f"exactly 1 lot ({plan.lot}); asked {o.get('quantity')}")
    exch, product = instrument(plan)
    if o.get("tradingsymbol") != plan.tradingsymbol or not plan.tradingsymbol or o.get("exchange") != exch:
        raise Refused(f"{o.get('tradingsymbol')} is not the contract the paper decision chose ({plan.tradingsymbol})")
    if o.get("product") != product:
        raise Refused(f"{product} only for {exch}")
    price = float(o.get("price") or 0)
    if price <= 0 or abs(round(price / TICK) * TICK - price) > 1e-6:
        raise Refused(f"price {price} is not on the 0.05 step")
    want = "BUY" if req["what"] == "entry" else "SELL"             # an exit, a next-open exit, a GTT's sell and a re-price (520)
    if o.get("transaction_type") != want:
        raise Refused(f"{req['what']} must be a {want}")


# ---------------------------------------------------------------- the ledger and the one gate
def ledger_path():
    return switches.live_dir() / "live" / "orders.jsonl"


def _ledger(line: dict) -> None:
    f = ledger_path()
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a") as fh:
        fh.write(json.dumps({"t": round(time.time(), 3), **line}, sort_keys=True, default=str) + "\n")


def read_ledger() -> list[dict]:
    try:
        return [json.loads(x) for x in ledger_path().read_text().splitlines() if x.strip()]
    except FileNotFoundError:
        return []


def _ref(plan: Plan) -> dict:
    return {"date": plan.date, "index": plan.index, "point": plan.point, "tradingsymbol": plan.tradingsymbol}


def note(plan: Plan, what: str, why: str, **extra) -> None:
    """A line in the ledger for a decision that sent nothing (a skip, not filled live, a dry run)."""
    _ledger({"step": "note", "what": what, "why": why, "decision": _ref(plan), **extra})


class Unknown(RuntimeError):
    """2 Dec 2026 (live-path review H2, flag 369): a send failed and Zerodha could not be read to settle whether it took the order.
    The kill switch is on; Madhav gets the step; the same step is never sent again for that decision."""


# 2 Dec 2026 (review H2): each of these is sent at most once per paper decision (a successful or unsettled send blocks a second one)
SEND_ONCE = ("entry", "exit", "exit_amo", "gtt")
_TAG_WHAT = {"entry": "EN", "exit": "EX", "exit_amo": "AM"}


def order_tag(what: str, plan: Plan) -> str:
    """One tag per decision and step (Kite: letters and digits, at most 20), so a send whose answer was lost can be found at Zerodha."""
    return ("an" + str(plan.date).replace("-", "")[2:] + str(plan.index)[:2] + str(plan.point) + _TAG_WHAT.get(what, "XX"))[:20]


def _prior(req: dict, plan: Plan) -> dict | None:
    ref = _ref(plan)
    led = read_ledger()
    gone = {str(r.get("order_id")) for r in led if r.get("step") == "note" and r.get("what") == "rejected"}   # a rejected order did not happen
    for r in led:
        if r.get("step") == "after" and r.get("what") == req["what"] and r.get("decision") == ref and (r.get("ok") or r.get("unknown")):
            a = r.get("answer")
            if isinstance(a, dict) and str(a.get("order_id")) in gone:
                continue
            return r
    return None


def _ours(req: dict) -> bool:
    """7 Dec 2026 (live-path review LOW, flag 379): the order id (cancel) or trigger id (GTT delete) at the end of the request's path is one
    this ledger's own sends got back (an ok or settled 'after' line), so the live path never cancels or deletes what it did not place."""
    target = str(req["path"]).rstrip("/").rsplit("/", 1)[-1]
    key = "trigger_id" if req["what"] == "gtt_delete" else "order_id"
    for r in read_ledger():
        a = r.get("answer")
        if r.get("step") == "after" and r.get("ok") and isinstance(a, dict) and str(a.get(key)) == target:
            return True
    return False


def _our_exit(req: dict, kite=None) -> bool:
    """21 Dec 2026 (flag 520): the order id at the end of a re-price's path came back from an ok exit or next-open exit of this ledger, or
    is the sell one of this ledger's own GTT backstops made when it fired (read from Zerodha's triggers, as reconciliation reads them)."""
    target = str(req["path"]).rstrip("/").rsplit("/", 1)[-1]
    if kite is not None:
        from india.live import reconcile
        try:
            if target in reconcile.fired(read_ledger(), kite.get(GTT_PATH) or []):
                return True
        except Exception:  # noqa: BLE001  unreadable: only the ledger's own exits count
            pass
    for r in read_ledger():
        a = r.get("answer")
        if r.get("step") == "after" and r.get("ok") and r.get("what") in ("exit", "exit_amo") and isinstance(a, dict) \
                and str(a.get("order_id")) == target:
            return True
    return False


REDUCING = ("exit", "exit_amo", "modify")                 # 21 Dec (flag 520): a re-price only lowers an exit's price
# 22 Dec 2026 (flag 556; Madhav's yes of 21 Dec: "put the backup stop back whenever a lot could not be sold"): a backstop put back is a sell
# that can only shrink a lot Zerodha shows held and no working sell covers (the same checks as an exit, below), so it passes the kill switch
# as an exit does (flag 381); otherwise the very fault that turns the kill switch on (a lot with no stop) could never be mended
REDUCING = REDUCING + ("gtt_again",)
SKIP_STOPS_OFF = "refused: the money stops are off (ENFORCE), so no live buy is sent"
SKIP_NOT_HELD = "refused: Zerodha does not show that many units held, so nothing is sold"
SKIP_HELD_UNREAD = "refused: what is held could not be read, so nothing is sold blind; the backstop at Zerodha stands"
SKIP_SELL_WORKING = "refused: a sell of this contract is already working at Zerodha; it is lowered instead of a second sell"
HELD_TRIES = 3
HELD_PAUSE_S = 2


class NotHeld(Refused):
    """The lot is no longer held (its backstop fired, or Madhav sold it): there is nothing to sell."""


class SellWorking(Refused):
    """21 Dec 2026: a sell of this contract is already working at Zerodha (most often the fired backstop's own LIMIT sell, resting above the
    bid). A second sell beside it could sell the lot twice (a naked short) once both fill. The caller lowers that order instead."""

    def __init__(self, why: str, order_ids: list[str]):
        super().__init__(why)
        self.order_ids = order_ids


class HeldUnread(Refused):
    """Zerodha's positions could not be read three times in a row: Madhav gets the step."""


def _stops_on() -> bool:
    """The money stops act only while ENFORCE is on (enforce_block, capital_money). Read at call time."""
    return bool(switches.ENFORCE)


def _held_for_sell(kite, tradingsymbol: str, sleep=time.sleep) -> int | None:
    """The units Zerodha shows held now, read up to HELD_TRIES times; None when it cannot be read (held_units' 0 cannot say which)."""
    for i in range(HELD_TRIES):
        net = positions_net(kite)
        if net is not None:
            return max(0, sum(int(p.get("quantity") or 0) for p in net if p.get("tradingsymbol") == tradingsymbol))
        if i + 1 < HELD_TRIES:
            sleep(HELD_PAUSE_S)
    return None


WORKING_DONE = ("COMPLETE", "CANCELLED", "REJECTED")


def working_sells(kite, tradingsymbol: str, except_id: str | None = None) -> tuple[int, list[str]] | None:
    """21 Dec 2026: the units of this contract that working SELL orders at Zerodha still have to sell (GET /orders), and their order ids,
    leaving out `except_id` (the order being re-priced); None when the order book cannot be read."""
    try:
        book = kite.orders() or []
    except Exception:  # noqa: BLE001
        return None
    units, ids = 0, []
    for o in book:
        if o.get("tradingsymbol") != tradingsymbol or str(o.get("transaction_type") or "").upper() != "SELL":
            continue
        if str(o.get("status") or "").upper() in WORKING_DONE or (except_id is not None and str(o.get("order_id")) == str(except_id)):
            continue
        left = int(o.get("quantity") or 0) - int(o.get("filled_quantity") or 0)
        if left > 0:
            units += left
            ids.append(str(o.get("order_id")))
    return units, ids


def held_units(kite, tradingsymbol: str) -> int:
    """The units of this contract Zerodha shows held now (net, by GET). 0 when it cannot be read, so an unread position never passes."""
    try:
        pos = kite.positions() or {}
        net = pos.get("net", []) if isinstance(pos, dict) else pos
        return max(0, sum(int(p.get("quantity") or 0) for p in net if p.get("tradingsymbol") == tradingsymbol))
    except Exception:  # noqa: BLE001
        return 0


def positions_net(kite) -> list[dict] | None:
    """Zerodha's positions ('net', GET /portfolio/positions); None when they cannot be read, so the caller says no (flag 375)."""
    try:
        pos = kite.positions()
        if pos is None:
            return None
        return list(pos.get("net", []) if isinstance(pos, dict) else pos)
    except Exception:  # noqa: BLE001
        return None


def order_status(kite, order_id: str) -> dict:
    """The order's last state from its history (GET /orders/<id>): status and filled quantity; UNKNOWN when it cannot be read."""
    try:
        hist = kite.get(f"/orders/{order_id}") or []
        last = hist[-1] if hist else {}
        return {"status": str(last.get("status") or "UNKNOWN").upper(), "filled": int(last.get("filled_quantity") or 0)}
    except Exception as e:  # noqa: BLE001
        return {"status": "UNKNOWN", "filled": 0, "why": type(e).__name__}


# 21 Dec 2026 (found by the runner's storm drives): the Wi-Fi went for about 40 seconds every 11 minutes (15 to 20 Dec). A send whose answer
# was lost in such a drop was settled by one read made in the same drop: 'unknown', so the kill switch went on and the night stopped with a
# lot held. Zerodha is now read again for up to two minutes before the outcome is called unknown.
SETTLE_TRIES = 12
SETTLE_PAUSE_S = 10.0
PAUSE = time.sleep            # the runner sets its own clock's sleep here for the night (the same time.sleep on the real Mac)


def settle(kite, req: dict, plan: Plan) -> tuple[str, dict | None]:
    """After a send that raised (a timeout, a dropped line, an error status): did Zerodha take it anyway? Read by GET only, again for up to
    SETTLE_TRIES x SETTLE_PAUSE_S while Zerodha cannot be read. Returns ('placed', answer), ('absent', None) or ('unknown', None)."""
    for i in range(SETTLE_TRIES):
        state, found = _settle_once(kite, req, plan)
        if state != "unknown":
            return state, found
        if i + 1 < SETTLE_TRIES:
            PAUSE(SETTLE_PAUSE_S)
    return "unknown", None


def _settle_once(kite, req: dict, plan: Plan) -> tuple[str, dict | None]:
    try:
        if req["what"] in GTT_KINDS:
            known = {int((r.get("answer") or {}).get("trigger_id")) for r in read_ledger()
                     if r.get("step") == "after" and r.get("what") in GTT_KINDS and r.get("ok") and (r.get("answer") or {}).get("trigger_id") is not None}
            for g in kite.get(GTT_PATH) or []:
                cond = g.get("condition") or {}
                if str(g.get("status", "active")) == "active" and cond.get("tradingsymbol") == plan.tradingsymbol and int(g["id"]) not in known:
                    return "placed", {"trigger_id": int(g["id"])}
            return "absent", None
        if req["what"] == "gtt_delete":
            tid = int(str(req["path"]).rsplit("/", 1)[-1])
            live = {int(g["id"]) for g in kite.get(GTT_PATH) or [] if str(g.get("status", "active")) == "active"}
            return ("absent", None) if tid in live else ("placed", {"trigger_id": tid})
        if req["what"] == "modify":                         # 21 Dec (flag 520): did the order take the new price?
            hist = kite.get(f"/orders/{str(req['path']).rsplit('/', 1)[-1]}") or []
            last = hist[-1] if hist else {}
            if not last:
                return "unknown", None
            took = abs(float(last.get("price") or 0) - float(req["data"]["price"])) < 1e-6 or str(last.get("status", "")).upper() == "COMPLETE"
            return ("placed", {"order_id": str(req["path"]).rsplit("/", 1)[-1]}) if took else ("absent", None)
        if req["what"] == "cancel":
            st = order_status(kite, str(req["path"]).rsplit("/", 1)[-1])
            if st["status"] == "UNKNOWN":
                return "unknown", None
            return ("placed", st) if st["status"] == "CANCELLED" else ("absent", None)
        tag = (req.get("data") or {}).get("tag")
        for o in kite.orders() or []:
            if tag and (o.get("tag") == tag or tag in (o.get("tags") or [])):
                return "placed", {"order_id": o.get("order_id"), "settled_status": o.get("status")}
        return "absent", None
    except Exception:  # noqa: BLE001
        return "unknown", None


def send(kite, req: dict, plan: Plan, why: str) -> dict:
    """The one gate. Validate, write the line before, ask the switches, send, write the line after. Nothing else in the live path
    reaches Kite's order or GTT endpoints.
    2 Dec 2026 (live-path review H1 and H2, flags 368 and 369): each line carries the path and quantity; an order carries a tag for its
    decision and step; a step already sent (or unsettled) for the decision is refused; a send that raises is settled by reading Zerodha
    before anything else: placed counts as sent, absent as a failure, and unknown turns the kill switch on and raises Unknown."""
    validate(req, plan)
    if req["what"] in _TAG_WHAT:
        req = {**req, "data": {**req["data"], "tag": order_tag(req["what"], plan)}}
    if req["what"] in SEND_ONCE and _prior(req, plan) is not None:
        note(plan, "refused_twice", f"{req['what']} was already sent (or is unsettled) for this decision; never twice")
        raise Refused(f"{req['what']} was already sent for this decision; never twice")
    o = req.get("order") or req.get("data") or {}
    line = {"what": req["what"], "path": req["path"], "qty": int(req.get("pending", o.get("quantity")) or 0), "decision": _ref(plan)}
    _ledger({"step": "before", "method": req["method"], "data": req["data"], "why": why, **line})
    # 2 Dec 2026 (Madhav: 'Yes to all', flag 381 (1)): while the kill switch is on, an exit may still go if it only shrinks a position:
    # a LIMIT sell (validate() has checked that) of no more than the units Zerodha shows held now. Nothing else passes.
    if switches.LIVE_ORDERS and switches.kill_on() and req["what"] in REDUCING and line["qty"] <= held_units(kite, plan.tradingsymbol):
        req = {**req, "reduce_only": True}
        line = {**line, "reduce_only": True}
    try:
        switches.require_send(reduce_only=bool(req.get("reduce_only")))
    except switches.OrdersOff as e:
        _ledger({"step": "after", "ok": False, "sent": False, "answer": f"refused at the gate: {e}", **line})
        raise
    # 20 Dec 2026 (flag 511; Madhav in chat: "Yes, stops on"): no live buy while the money stops are off. The 40% stop, the second-entry stop
    # and the Rs 40,000 stop act only while switches.ENFORCE is on, and the written join turned it on only with live stocks.
    if req["what"] == "entry" and switches.LIVE_ORDERS and not _stops_on():
        _ledger({"step": "after", "ok": False, "sent": False, "answer": SKIP_STOPS_OFF, **line})
        raise switches.OrdersOff(SKIP_STOPS_OFF)
    # 20 Dec 2026 (flag 518, found by reading this path again): a sell goes only for units Zerodha shows held now, kill switch or not. The
    # GTT backstop may already have sold the lot (the Mac asleep or blind for a while); the watch's own exit or the evening's next-open
    # sell would then have sold it a second time, a naked short option.
    if req["what"] in REDUCING and switches.LIVE_ORDERS:
        held = _held_for_sell(kite, plan.tradingsymbol)
        if held is None or held < line["qty"]:
            why_not = (SKIP_HELD_UNREAD if held is None else f"{SKIP_NOT_HELD} (held {held}, asked {line['qty']})")
            _ledger({"step": "after", "ok": False, "sent": False, "answer": why_not, **line})
            raise (HeldUnread if held is None else NotHeld)(why_not)
        # 21 Dec 2026 (found by the runner's first storm drive): what is held may already be on sale. A fired backstop's own LIMIT sell can
        # rest above the bid; a second sell beside it would sell the lot twice once both fill. Only units no working sell covers may go.
        own = str(req["path"]).rstrip("/").rsplit("/", 1)[-1] if req["what"] == "modify" else None
        work = working_sells(kite, plan.tradingsymbol, except_id=own)
        if work is None:
            _ledger({"step": "after", "ok": False, "sent": False, "answer": SKIP_HELD_UNREAD + " (the order book)", **line})
            raise HeldUnread(SKIP_HELD_UNREAD + " (the order book)")
        if held - work[0] < line["qty"]:
            why_not = f"{SKIP_SELL_WORKING} ({', '.join(work[1])}: {work[0]} units still to sell, held {held})"
            _ledger({"step": "after", "ok": False, "sent": False, "answer": why_not, "working": work[1], **line})
            raise SellWorking(why_not, work[1])
    if req["what"] == "modify" and not _our_exit(req, kite):
        # 21 Dec 2026 (flag 520): only an exit (now or next open) this ledger sent may be re-priced
        _ledger({"step": "after", "ok": False, "sent": False, "answer": "refused: not an exit this ledger sent", **line})
        raise Refused(f"modify {req['path']}: not an exit this ledger sent")
    if req["what"] in ("cancel", "gtt_delete") and not _ours(req):
        # 7 Dec 2026 (live-path review LOW, flag 379): a cancel or a GTT delete goes only for an order or trigger this ledger sent
        _ledger({"step": "after", "ok": False, "sent": False, "answer": "refused: not an order or trigger this ledger sent", **line})
        raise Refused(f"{req['what']} {req['path']}: not an order or trigger this ledger sent")
    try:
        ans = _http(kite, req)
    except switches.OrdersOff as e:                     # 7 Dec (review LOW, flag 379): refused inside _http is not sent, and says so
        _ledger({"step": "after", "ok": False, "sent": False, "answer": f"refused at the gate: {e}", **line})
        raise
    except Exception as e:  # noqa: BLE001  settled, logged, counted
        err = f"{type(e).__name__}: {e}"[:300]
        state, found = settle(kite, req, plan)
        if state == "placed":
            _ledger({"step": "after", "ok": True, "sent": True, "settled": True, "answer": found, "error": err, **line})
            switches.note_success()
            return found or {}
        if state == "unknown":
            _ledger({"step": "after", "ok": False, "sent": True, "unknown": True, "answer": err, **line})
            switches.turn_on(f"the outcome of {req['what']} {plan.tradingsymbol} is unknown ({type(e).__name__}) and Zerodha could not be read")
            raise Unknown(f"{req['what']} {plan.tradingsymbol}: outcome unknown") from e
        _ledger({"step": "after", "ok": False, "sent": True, "answer": err, **line})
        switches.note_failure(f"{req['what']} {plan.tradingsymbol}: {type(e).__name__}")
        raise
    _ledger({"step": "after", "ok": True, "sent": True, "answer": ans, **line})
    switches.note_success()
    return ans or {}


def _http(kite, req: dict) -> dict:
    """The only network call to an order or GTT endpoint. Reached only from send(), after switches.require_send()."""
    switches.require_send(reduce_only=bool(req.get("reduce_only")))
    fresh = getattr(kite, "fresh", None)
    if callable(fresh):            # 22 Dec 2026 (flag 522): past 6 am IST a send carries the token stored since, never the one it was made with
        fresh()
    r = kite.s.request(req["method"], BASE + req["path"], data=req["data"] or None, timeout=20)
    r.raise_for_status()
    return r.json().get("data") or {}


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def ist_clock(now: dt.datetime | None = None) -> dt.time:
    """7 Dec 2026 (live-path review LOW, flag 379): the India time every t_ist in this module means, from an aware clock (the Mac runs on
    Toronto time, which moves an hour in March and November; India does not). A naive time is refused: it is the Toronto-for-IST mistake."""
    now = dt.datetime.now(dt.timezone.utc) if now is None else now
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("a naive time cannot say the India time; pass an aware one")
    return now.astimezone(IST).time().replace(tzinfo=None)


# ---------------------------------------------------------------- the exits (design part 3)
def amo_window_open(t_ist: dt.time) -> bool:
    """May an F&O after-market order be placed at this India time? 15:45-09:11 IST, never 01:00-05:30 IST (Zerodha's maintenance)."""
    if AMO_SHUT[0] <= t_ist < AMO_SHUT[1]:
        return False
    return t_ist >= AMO_FNO_FROM or t_ist <= AMO_FNO_UNTIL


def backstop_trigger(option_price: float, delta: float, index_entry: float, index_stop: float, widen: float = BACKSTOP_WIDEN) -> float:
    """The option price that matches the index stop (from the option's delta at entry), placed `widen` times further away, so the
    broker's GTT fires only if the Mac has missed the index stop. Never under one price step."""
    move = abs(float(delta)) * abs(float(index_entry) - float(index_stop)) * float(widen)
    return _tick_down(max(TICK, float(option_price) - move))


def index_stop_hit(option_type: str, index_level: float, index_stop: float) -> bool:
    """A bought call (CE) is stopped when the index falls to its stop; a bought put (PE) when it rises to it."""
    return index_level <= index_stop if option_type == "CE" else index_level >= index_stop


def index_stop_touched(option_type: str, bar, index_stop: float) -> bool:
    """16 Dec 2026 (flag 486, found by the 30-day rehearsal's read): the Mac's minute watch judges each completed minute as the paper line
    does. SP1 stops on the touch (india/ocstudy.simulate on the minute's high and low), so a watch on the minute's close exits minutes
    late, or not at all on a day the index only touches the stop inside a minute (rehearsal days 2, 6 and 16). bar is one completed
    minute, (open, high, low) as index_minutes gives it: a bought call is stopped when the minute's low reaches the stop, a bought put
    when its high does."""
    hi, lo = float(bar[1]), float(bar[2])
    return index_stop_hit(option_type, lo if option_type == "CE" else hi, index_stop)


BANKNIFTY_INDEX_TOKEN = 260105      # NSE:NIFTY BANK; the paper line's own day plan (paper/sp1/plans/<day>.json, index_tokens) is read first


def index_token(day: str, name: str = "NIFTY BANK", data=None) -> int:
    """The index's instrument token as the paper line recorded it that day; the known NSE token if the day's plan is not on file."""
    import json as _json
    import os as _os
    from pathlib import Path as _P
    base = _P(data) if data else _P(_os.path.expanduser(_os.getenv("INDIA_DATA_DIR", "~/ananta_data/india")))
    try:
        return int(_json.loads((base / "paper" / "sp1" / "plans" / f"{day}.json").read_text())["index_tokens"][name])
    except Exception:  # noqa: BLE001
        return BANKNIFTY_INDEX_TOKEN if name == "NIFTY BANK" else 256265


def index_minutes(kite, day: str, token: int | None = None) -> dict:
    """The index's minute bars of one day by GET (Kite's historical candles): {minute from 09:15: (open, high, low)}; {} if unreadable."""
    import datetime as _dt
    try:
        d = _dt.date.fromisoformat(str(day))
        rows = kite.historical(int(token or index_token(day)), "minute", d, d)
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for r in rows or []:
        ts = str(r[0])
        if ts[:10] != str(day):
            continue
        m = int(ts[11:13]) * 60 + int(ts[14:16]) - 555
        if m >= 0:
            out[m] = (float(r[1]), float(r[2]), float(r[3]))
    return out


def opening_range(kite, day: str, token: int | None = None, bars: dict | None = None) -> tuple[float, float] | None:
    """11 Dec 2026 (flag 430): the index's 09:15-09:29 low and high (SP1's range stop: its first 15 minute bars), read by GET from Kite's
    minute bars. None until all 15 bars have closed, or when they cannot be read: then an ORSTOP exit stays 'cannot be placed'."""
    b = bars if bars is not None else index_minutes(kite, day, token)
    first = [b[m] for m in range(15) if m in b]
    if len(first) < 15:
        return None
    return min(x[2] for x in first), max(x[1] for x in first)


def index_reading(kite, d: dict, token: int | None = None) -> dict:
    """What the stop of one decision needs from the index's own bars (flag 430): the 09:15-09:29 range (ORSTOP) and the open of the
    decision's entry bar (SP1's entry: its ATR and next-open stops are measured from it, not from the decision's estimate). A part not
    yet there (the entry bar has not opened) is None, and the plan falls back or says it cannot place the exit."""
    b = index_minutes(kite, d.get("date"), token or index_token(d.get("date")))
    e = d.get("entry_bar")
    return {"or_range": opening_range(kite, d.get("date"), bars=b),
            "entry_open": (b[int(e)][0] if e is not None and int(e) in b else None)}


def exit_route(plan: Plan) -> tuple[bool, str]:
    """Can this decision's exit be placed? Asked before the entry: the module never enters a trade whose exit it cannot place."""
    x = plan.exit
    if x == rules.OVERNIGHT_EXIT:
        # 17 Dec 2026 (flag 449): the paper line also stops a next-open trade during the day at its entry -/+ 1 ATR (SP1, to the close). The
        # live path watches that level each minute (watch) with a GTT backstop on the option, as it does an index stop; without the level
        # or the delta the same-day stop could be neither watched nor backstopped, so the trade is not entered.
        if all(plan.extra.get(k) is not None for k in ("delta", "index_entry", "intraday_stop")):
            return True, ("the Mac watches the index each minute for the same-day stop, with a GTT backstop on the option; from 15:45 IST an "
                          "AMO at Zerodha, sent at the next 09:15 without the Mac, and the backstop deleted")
        return False, "a next-open trade with no same-day stop level or delta: its same-day stop can be neither watched nor backstopped"
    if x in rules.INDEX_STOP_EXITS:
        need = ("delta", "index_entry", "index_stop")
        if all(plan.extra.get(k) is not None for k in need):
            return True, "the Mac watches the index each minute; a GTT backstop on the option at Zerodha; else a LIMIT sell at 15:15 IST"
        return False, "an index-level stop with no delta or stop level: its GTT backstop cannot be set"
    if x in TIME_EXITS:
        # 17 Dec 2026 (flag 480): the backstop's price comes from the decision itself (rules.stop_inputs: 1 x ATR against the entry, set
        # BACKSTOP_WIDEN further on the option by its delta), as an index stop's does; before, no plan ever carried one, so every time exit
        # was skipped live (14 Dec's T1515 trade, the first since 26 Oct)
        if plan.extra.get("option_backstop") or all(plan.extra.get(k) is not None for k in ("delta", "index_entry", "time_backstop_index")):
            return True, f"the Mac sells at {TIME_EXITS[x]:%H:%M} IST (a LIMIT sell); a GTT backstop on the option until it fills"
        return False, "a time exit with no backstop price: if the Mac misses the time, nothing at Zerodha closes it"
    return False, f"unknown exit {x!r}"


# 17 Dec 2026 (flags 449, 480): what the Mac's minute watch judges, and until when. SP1's entry bars; a stop is judged from the entry bar
# (ocstudy.simulate: the entry bar itself counts) to the minute before the exit time; the next-open trade's same-day stop runs to the close.
ENTRY_BAR = {"D0": 1, "D1": 15, "D2": 30, "D3": 60}
WATCH_END = {"ATRSTOP": 360, "ORSTOP": 360, "T1130": 135, "T1515": 360, rules.OVERNIGHT_EXIT: 375}
WATCH_POLL_S = 10
WATCH_BLIND_MIN = 3


def watch_stop(plan: Plan) -> float | None:
    """The index level the Mac's minute watch judges: an index stop (ATRSTOP, ORSTOP), a next-open trade's same-day stop (flag 449), or
    none (a time exit has no stop on paper)."""
    if plan.exit in rules.INDEX_STOP_EXITS:
        return plan.extra.get("index_stop")
    if plan.exit == rules.OVERNIGHT_EXIT:
        return plan.extra.get("intraday_stop")
    return None


def backstop_index(plan: Plan) -> float | None:
    """The index level the GTT backstop is set from: the watched stop, or for a time exit the level of flag 480."""
    lvl = watch_stop(plan)
    return lvl if lvl is not None else plan.extra.get("time_backstop_index")


def backstop_for(plan: Plan, option_price: float) -> float | None:
    """The GTT backstop's trigger for this plan at this option price (backstop_trigger), or None when its inputs are missing."""
    if plan.extra.get("option_backstop"):
        return float(plan.extra["option_backstop"])
    lvl = backstop_index(plan)
    if lvl is None or plan.extra.get("delta") is None or plan.extra.get("index_entry") is None:
        return None
    if plan.extra.get("backstop_share") is not None:      # flag 578: the option valued 1.25 stops away, widened on the index
        return backstop_at_value(option_price, plan.extra["backstop_share"])
    if plan.extra.get("stop_share") is not None:          # flag 572: the option valued at the stop (rules.stop_share)
        return backstop_at_share(option_price, plan.extra["stop_share"])
    return backstop_trigger(option_price, plan.extra["delta"], plan.extra["index_entry"], lvl)


def backstop_at_share(option_price: float, share: float, widen: float = BACKSTOP_WIDEN) -> float:
    """23 Dec 2026 (flag 572): the backstop from the option's own value at the index stop (share of its price, rules.stop_share), placed
    `widen` times further from the fill than that value, so the broker's GTT fires only if the Mac has missed the stop. Never under one
    price step; a backstop at the floor is no stop, and reconcile.unguarded says so."""
    p = float(option_price)
    loss = p * (1.0 - min(1.0, max(0.0, float(share))))
    return _tick_down(max(TICK, p - loss * float(widen)))


def backstop_at_value(option_price: float, share: float) -> float:
    """24 Dec 2026 (flag 578): the backstop at the option's own value with the index BACKSTOP_WIDEN times as far as its stop
    (rules.stop_inputs 'backstop_share'), so the widening is on the index and the GTT fires soon after a stop the Mac missed.
    backstop_at_share widened the rupee loss and put the trigger near the value at two stops. Never under one price step."""
    return _tick_down(max(TICK, float(option_price) * min(1.0, max(0.0, float(share)))))



FLOOR_TRIGGER = 2 * TICK        # flag 572: a trigger at or under two price steps on an option worth more is no stop at all


def floor_trigger(trigger: float, last_price: float) -> bool:
    """Is this GTT trigger at the price floor while the option was worth more when it was placed? Then it never fires: no stop."""
    try:
        return float(trigger) <= FLOOR_TRIGGER < float(last_price)
    except (TypeError, ValueError):
        return False


def alert_step(plan: Plan) -> str:
    """The exact step for Madhav when the Mac cannot act on an open position (sent as a HIGH phone alert by the caller)."""
    return f"Open Kite, Positions, exit {plan.tradingsymbol}, 1 lot ({int(plan.lot) * rules.LOTS} units), as a LIMIT sell near the bid."


def _watch(is_open: bool, plan: Plan) -> str:
    """7 Dec 2026 (flag 337, the off-Mac alarm): the worker Mac is told when a live entry is placed (open, with the exact step) and when
    its exit is done (closed), through india/live_alerts.py (outside this module, as the kill switch's phone note). Reached only after a
    send that passed the gate, so never while LIVE_ORDERS is off. Never raises: a failed write is returned and logged, the path goes on."""
    if not switches.LIVE_ORDERS:
        return "off: no live position while LIVE_ORDERS is off"
    try:
        from india import live_alerts
        return live_alerts.watch(is_open, alert_step(plan) if is_open else None)
    except Exception as e:  # noqa: BLE001
        return f"failed: {type(e).__name__}"


def _refused(plan: Plan, what: str, why: str) -> dict:
    note(plan, what, why)
    return {"done": False, "why": why}


# ---------------------------------------------------------------- the steps the live day would run (none runs today)
def survival_path():
    """The book's daily survival rows, as india.live.daily.record writes them (the same file T15 reads)."""
    from india.live import daily
    return daily.rows_path()


def enforce_block(path=None, book: str = "stocks", trades_today: list[dict] | None = None) -> str | None:
    """8 Dec 2026 (live-path review M8, flag 378): ENFORCE had no hook in enter(). With switches.ENFORCE off (as it is) this returns None and
    changes nothing. On, every entry first reads the book's survival rows (survival.guard: an unreadable or stale check turns the kill switch
    on and refuses), and refuses an entry on a day the 5% day line was crossed, or once the 22% pause line was crossed until Madhav resumes.
    9 Dec 2026 (flag 401, route B, Madhav 4 Dec): the options sleeve's own stops take the place of the 5% and 22% lines for book='options':
    no entry once the sleeve is 40% under its high-water mark (until Madhav says resume), and no second entry on a day the first trade lost
    more than half its premium (trades_today: the day's earlier trades, {'premium_rs', 'net_rs'}). Stocks keep 5% and 22%."""
    if not switches.ENFORCE:
        return None
    from india.live import survival
    g = survival.guard(path or survival_path())
    if not g["ok"]:
        return f"skip: {g['why']}"
    if book == "options":
        if survival.sleeve_stop(g["rows"])[-1]["sleeve_stopped"]:
            return "skip: the options sleeve is 40% or more under its high-water mark; no new entry until Madhav says resume (route B, enforce mode)"
        if survival.second_entry_blocked(trades_today or []):
            return "skip: today's first trade lost more than half its premium; no second entry today (route B, enforce mode)"
        return None
    last = g["rows"][-1]
    if last["day_line"]:
        return "skip: the 5% day line was crossed today; no new entry (survival rules, enforce mode)"
    if last["paused"]:
        return "skip: the book is 22% or more under its high-water mark; no new entry until Madhav resumes (survival rules, enforce mode)"
    return None


def _trades_today(kite, plan: Plan, net: list[dict] | None) -> list[dict] | None:
    """11 Dec 2026 (flag 431): route B's second stop is fed the day's earlier options trades: the ledger's own entries and exits joined to
    Zerodha's trades (GET /trades, as reconciliation's fills), each open one marked at Zerodha's last price. Read only while ENFORCE is on
    (off, as now, nothing is read and nothing changes). A read that fails is a no: the day's first trade is then counted as wholly lost,
    so no second entry is made blind."""
    if not switches.ENFORCE:
        return None
    from india.live import reconcile
    try:
        rows = reconcile.fills(read_ledger(), kite.trades() or [], kite.get(GTT_PATH) or [])
    except Exception:  # noqa: BLE001
        sent = [r for r in read_ledger() if r.get("step") == "after" and r.get("ok") and r.get("what") == "entry"
                and (r.get("decision") or {}).get("date") == plan.date]
        return [{"tradingsymbol": "unreadable", "premium_rs": 1.0, "net_rs": -1.0, "open": True}] if sent else []
    return reconcile.trades_today(rows, plan.date, net)


def capital_money(net: list[dict] | None, kite=None, day: str | None = None) -> tuple[float, str | None]:
    """16 Dec 2026 (flag 461; the capital plan, INDIA_LOCK "Decision of 12 Dec", Madhav 12 Dec: "lock this"). The options money an entry
    may use, and a refusal when the plan says no. With switches.ENFORCE off (as it is) this is the Rs 75,000 and changes nothing. On, the
    sleeve's money is read from Ananta's own live record (capital.read_state: the live fills, each open trade at Zerodha's last price),
    never from the cash Zerodha shows; a record that cannot be read refuses; Rs 40,000 or less left of the Rs 1,00,000 sends live options
    back to paper (the kill switch goes on, and only Madhav turns it off); and the sleeve 40% under its high on the live record (the high
    starting again at the one refill) refuses, until Madhav says resume. Today's fills are read fresh (the ledger's own orders joined to
    Zerodha's trades by GET, as route B's second stop reads them), so a trade earlier today counts before reconciliation has kept it."""
    if not switches.ENFORCE:
        return rules.OPTIONS_MONEY, None
    from india.live import capital, reconcile
    ledger = read_ledger()
    try:
        fresh = reconcile.fills(ledger, kite.trades() or [], kite.get(GTT_PATH) or []) if kite is not None else []
    except Exception:  # noqa: BLE001  what cannot be read is not trusted
        return 0.0, capital.SKIP_UNREAD
    st = capital.read_state(ledger, net, fresh=fresh, today=day)
    if st is None:
        return 0.0, capital.SKIP_UNREAD
    if st["back_to_paper"]:
        switches.turn_on(f"the capital plan's whole-test stop: Rs {st['left_rs']:,.0f} of the Rs 1,00,000 left; live options go back to paper")
        return 0.0, capital.SKIP_FLOOR
    if st["sleeve_stopped"]:
        return 0.0, capital.SKIP_SLEEVE
    return float(st["sleeve_rs"]), None


def _prepare(kite, plan: Plan, held: list[Plan]) -> tuple[Plan, str | None, float | None, str | None]:
    """Every check before an entry, shared by enter() and dry_run(): (plan, exit route, margin, None), or (plan, None, None, why not)."""
    import dataclasses
    # 15 Dec 2026 (flags 441, 478): the entry is priced off the book's ask when it is about to be sent; a caller that has just read the
    # book (the dry run from the recorder, the 09:15 path) passes it as extra['ask_now'] (or a D0's 'ask_0915') and the book is not read again
    if not (plan.extra.get("ask_now") or (plan.point == "D0" and plan.extra.get("ask_0915"))):
        ask, why = book_ask(kite, plan)
        if ask is None:
            return plan, None, None, why
        plan = dataclasses.replace(plan, extra={**plan.extra, "ask_now": ask})
    plan = entry_reference(plan)
    # 2 Dec 2026 (Madhav in chat: 'Yes to all', flag 381 (2); review M6, flag 376): the Rs 37,500 cap, the Rs 75,000 money and the margin
    # calculator all read the 1-lot premium at the limit price actually sent (the reference plus its band), the most the lot can cost.
    priced = dataclasses.replace(plan, price=limit_price("BUY", plan.price)) if plan.price else plan
    # 3 Dec 2026 (live-path review M5, flag 375): the one-overnight rule and the money read what Zerodha shows held, not decision dates.
    net = positions_net(kite)
    if net is None:
        return plan, None, None, rules.SKIP_POSITIONS
    held = rules.held_now(plan.date, held, net)
    book = "stocks" if str((plan.extra or {}).get("exchange") or "NFO").upper() in ("NSE", "BSE") else "options"
    v, why = rules.verdict(priced, held)
    if v != "trade":
        return plan, None, None, why
    blocked = enforce_block(book=book, trades_today=_trades_today(kite, plan, net) if book == "options" else None)   # flags 378, 401, 431
    if blocked:
        return plan, None, None, blocked
    money, refusal = capital_money(net, kite, plan.date) if book == "options" else (rules.OPTIONS_MONEY, None)     # flag 461
    if refusal:
        return plan, None, None, refusal
    if money != rules.OPTIONS_MONEY:
        v, why = rules.verdict(priced, held, money)
        if v != "trade":
            return plan, None, None, why
    ok, route = exit_route(plan)
    if not ok:
        return plan, None, None, f"skip: the exit cannot be placed ({route})"
    ok, mwhy, need = rules.margin_check(kite, priced, held, money)
    if not ok:
        return plan, None, None, f"skip: {mwhy}"
    return plan, route, need, None


def dry_run(kite, plan: Plan, held: list[Plan], exit_ref: float | None = None) -> dict:
    """3 Dec 2026 (live-path review M7, flag 377): the live day's dry run. Every check a real entry makes (Zerodha's positions, the rules,
    the exit route, the margin calculator) and every request the entry and its exit would send, built and validated, with Zerodha read by
    GET only. send() is never called, whatever the switches say. Returns what would be sent, and writes one 'dry_run' note to the ledger
    (a note is never counted as sent, so it cannot block or settle a real step). What Madhav checks by hand from it: the TTL entry, the
    price step, and that the exchange's price band takes the next-open AMO's limit (README, 'To check by hand')."""
    plan, route, need, refusal = _prepare(kite, plan, held)
    if refusal:
        note(plan, "dry_run", refusal, would_send=[])
        return {"done": False, "dry_run": True, "why": refusal, "would_send": []}
    ref = float(exit_ref or plan.price)
    reqs = [entry_request(plan)]
    trig = backstop_for(plan, plan.price)                  # 17 Dec 2026 (flags 449, 480): every exit route has its backstop now
    if trig is not None:
        reqs.append(gtt_request(plan, float(trig), plan.price))
    reqs.append(exit_request(plan, ref, next_open=plan.exit == rules.OVERNIGHT_EXIT))
    for r in reqs:
        validate(r, plan)
    reqs = [{**r, "data": {**r["data"], "tag": order_tag(r["what"], plan)}} if r["what"] in _TAG_WHAT else r for r in reqs]   # as send() would
    seen = [{"what": r["what"], "method": r["method"], "path": r["path"], "data": r["data"]} for r in reqs]
    note(plan, "dry_run", f"would send {', '.join(r['what'] for r in reqs)}; margin Rs {need:,.0f}; exit: {route}", would_send=seen)
    return {"done": True, "dry_run": True, "why": "dry run: nothing sent", "margin": need, "exit_route": route, "would_send": seen}


def enter(kite, plan: Plan, held: list[Plan], why: str = "the paper line's decision") -> dict:
    """The live entry for one paper decision: the rules, the margin calculator, the exit route, then the gate. A 09:15 decision is priced
    off the 09:15 book's ask when it is given (entry_reference)."""
    plan, reason, need, refusal = _prepare(kite, plan, held)
    if refusal:
        return _refused(plan, "skip", refusal)
    try:
        ans = send(kite, entry_request(plan), plan, f"{why}; margin Rs {need:,.0f}; exit: {reason}")
    except switches.OrdersOff as e:
        return {"done": False, "why": f"refused at the gate: {e}"}
    except Refused as e:
        return {"done": False, "why": str(e)}
    except Unknown:                                        # 2 Dec (review H2): it may be bought with no stop; Madhav looks now
        return {"done": False, "why": "the entry's outcome is unknown; the kill switch is on",
                "alert": f"Open Kite, Orders: was a buy of {plan.tradingsymbol} placed? If it filled, " + alert_step(plan)}
    except Exception as e:  # noqa: BLE001  settled as not at Zerodha
        return {"done": False, "why": f"the entry was not placed ({type(e).__name__})"}
    why_rej = rejected(kite, plan, ans.get("order_id"), "entry")
    if why_rej:
        return {"done": False, "why": why_rej}
    return {"done": True, "order_id": ans.get("order_id"), "exit_route": reason, "watch": _watch(True, plan)}


def rejected(kite, plan: Plan, order_id, what: str) -> str | None:
    """2 Dec 2026 (live-path review M2, flag 372): an accepted send is not an accepted order. Zerodha can mark it REJECTED a moment later
    (the price band, funds, the AMO floor). Read once after each send; a rejection is a failure (two in a row turn the kill switch on)."""
    if not order_id:
        return None
    st = order_status(kite, str(order_id))
    if st["status"] != "REJECTED":
        return None
    note(plan, "rejected", f"Zerodha rejected the {what} ({order_id})", order_id=str(order_id))   # frees the step to be sent again
    switches.note_failure(f"{what} {plan.tradingsymbol}: REJECTED")
    return f"Zerodha rejected the {what}"


def cancel_if_unfilled(kite, plan: Plan, order_id: str, placed_t: float, filled: bool, now: float | None = None) -> dict:
    """After 60 seconds an unfilled entry is cancelled and logged 'not filled live'. It never chases.
    2 Dec 2026 (live-path review M3, flag 373): the entry is valid for 1 minute (TTL), so Zerodha has often cancelled it already. The order's
    state is read first: COMPLETE is a fill; CANCELLED or REJECTED needs no cancel (and a part fill is said, with the step); only an
    order still open, or one whose state cannot be read, is cancelled."""
    now = time.time() if now is None else now
    if filled or now - placed_t < FILL_WAIT_S:
        return {"done": False, "why": "filled" if filled else "still inside the 60 seconds"}
    st = order_status(kite, str(order_id))
    if st["status"] == "COMPLETE":
        return {"done": False, "why": "filled", "filled": True}
    if st["status"] in ("CANCELLED", "REJECTED"):
        if st["filled"] > 0:
            note(plan, "part_filled_live", f"{st['filled']} units filled before Zerodha cancelled the rest")
            return {"done": True, "part_filled": st["filled"],
                    "alert": f"Open Kite, Positions: {st['filled']} units of {plan.tradingsymbol} were bought before the rest was cancelled; "
                             f"exit them as a LIMIT sell near the bid."}
        note(plan, "not_filled_live", f"the entry was {st['status'].lower()} at Zerodha within 60 s; nothing to cancel")
        return {"done": True}
    try:
        send(kite, cancel_request(order_id), plan, "unfilled after 60 s: not filled live, never chased")
    except switches.OrdersOff as e:
        return {"done": False, "why": f"refused at the gate: {e}"}
    except Exception as e:  # noqa: BLE001  the cancel failed: the order may still fill; Madhav looks
        return {"done": False, "why": f"the cancel failed ({type(e).__name__})",
                "alert": f"Open Kite, Orders: cancel the open buy of {plan.tradingsymbol}; if it filled, " + alert_step(plan)}
    note(plan, "not_filled_live", "the entry was not filled within 60 s and was cancelled")
    return {"done": True}


def after_fill(kite, plan: Plan, fill_price: float) -> dict:
    """Right after an entry fills: an index-stop exit gets its GTT backstop at once. If the backstop cannot be placed, the position is
    exited now and Madhav gets the exact step."""
    trig = backstop_for(plan, fill_price)                  # 17 Dec 2026: also the next-open same-day stop (449) and the time exits (480)
    if trig is None:
        return {"done": False, "why": "no backstop for this exit: its inputs are missing"}
    # 21 Dec 2026 (found by the storm drives): a backstop whose send did not reach Zerodha (settled as absent: a 40-second Wi-Fi drop) is
    # sent again, up to GTT_TRIES times GTT_RETRY_S apart, before the position is sold for want of it; an unknown outcome is not retried.
    ans, err = None, None
    for attempt in range(GTT_TRIES):
        try:
            ans = send(kite, gtt_request(plan, trig, fill_price), plan, f"GTT backstop at {trig} under the index level {backstop_index(plan)}")
            break
        except switches.OrdersOff as e:
            if err is None:
                return {"done": False, "why": f"refused at the gate: {e}"}
            break                                          # two failed tries turned the kill switch on: the exit below still goes (381)
        except Refused as e:
            return {"done": False, "why": str(e)}
        except Exception as e:  # noqa: BLE001  absent: tried again after a pause; unknown, or the last try: handled below
            err = e
            if isinstance(e, Unknown) or attempt + 1 >= GTT_TRIES:
                break
            PAUSE(GTT_RETRY_S)
    if ans is None:
        e = err
        # the backstop failed (settled as absent every time, or unknown): get out, and tell Madhav
        out = exit_now(kite, plan, fill_price, f"the GTT backstop failed ({type(e).__name__})")
        alert = alert_step(plan)
        if isinstance(e, Unknown):                         # 2 Dec (review H2): a GTT may exist after all; it must not outlive the exit
            alert += f" Then open Kite, GTT, and delete any trigger on {plan.tradingsymbol}."
        return {"done": False, "why": "the backstop failed; exited now", "exit": out, "alert": alert}
    return {"done": True, "trigger_id": ans.get("trigger_id"), "trigger": trig}


GTT_TRIES = 4
GTT_RETRY_S = 15.0
EXIT_TRIES = 4
EXIT_RETRY_S = 15.0


def exit_now(kite, plan: Plan, ref_price: float, why: str, trigger_id: int | None = None) -> dict:
    """A LIMIT sell now (an index stop the Mac saw, a time exit, a failed backstop). 29 Nov 2026 (the T13 walk): once the exit is sent,
    the position's GTT backstop is deleted, or a later trigger would sell an option Ananta no longer holds (a short position). If the
    delete fails, Madhav is told to delete it by hand; the exit stands.
    21 Dec 2026 (found by the storm drives): a sell that did not reach Zerodha (settled as absent: a short Wi-Fi drop) is sent again, up to
    EXIT_TRIES times EXIT_RETRY_S apart, before Madhav is given the step; a refusal or an unknown outcome is never sent again."""
    ans, err = None, None
    for attempt in range(EXIT_TRIES):
        try:
            ans = send(kite, exit_request(plan, ref_price), plan, why)
            break
        except switches.OrdersOff as e:
            return {"done": False, "why": f"refused at the gate: {e}", "alert": alert_step(plan)}
        except NotHeld as e:                               # 20 Dec 2026 (flag 518): nothing is held any more; a backstop left must go too
            return {"done": False, "closed": True, "why": str(e), "watch": _watch(False, plan),
                    **({"backstop": delete_backstop(kite, plan, trigger_id)} if trigger_id is not None else {})}
        except SellWorking as e:                           # 21 Dec 2026: the backstop fired and its sell rests: that order is lowered instead
            return {"done": False, "working": e.order_ids, "why": str(e)}
        except (Refused, Unknown) as e:                    # never tried again
            err = e
            break
        except Exception as e:  # noqa: BLE001  absent: tried again after a pause
            err = e
            if attempt + 1 >= EXIT_TRIES:
                break
            PAUSE(EXIT_RETRY_S)
    if ans is None:
        return {"done": False, "why": f"the exit failed ({type(err).__name__})", "alert": alert_step(plan)}
    why_rej = rejected(kite, plan, ans.get("order_id"), "exit")          # 2 Dec (review M2): a rejected exit leaves the position open
    if why_rej:
        out = {"done": False, "why": why_rej, "alert": alert_step(plan)}
        if trigger_id is not None:
            out["backstop"] = {"done": False, "why": "kept: the exit was rejected, so the position still needs its backstop"}
        return out
    out = {"done": True, "order_id": ans.get("order_id")}
    if ans.get("order_id") and order_status(kite, str(ans["order_id"]))["status"] == "COMPLETE":
        out["watch"] = _watch(False, plan)             # flag 337: closed only once Zerodha shows the exit filled; until then the alarm stays armed
    if trigger_id is not None:
        out["backstop"] = delete_backstop(kite, plan, trigger_id)
    return out


def delete_backstop(kite, plan: Plan, trigger_id: int) -> dict:
    """Delete a position's GTT backstop after its exit (or when the position is closed some other way)."""
    try:
        send(kite, gtt_delete_request(trigger_id), plan, "the position's exit was sent: its backstop goes")
    except Exception as e:  # noqa: BLE001  the exit stands; the backstop must not
        return {"done": False, "why": f"the backstop delete failed ({type(e).__name__})",
                "alert": f"Open Kite, GTT, delete the trigger on {plan.tradingsymbol} (the position is already being closed)."}
    return {"done": True}


def _our_gtts(ledger: list[dict]) -> set[int]:
    """The trigger ids this ledger placed (a backstop after the fill, or one put back) and has not deleted."""
    placed = {int((r.get("answer") or {}).get("trigger_id")) for r in ledger if r.get("step") == "after" and r.get("ok")
              and r.get("what") in GTT_KINDS and isinstance(r.get("answer"), dict) and (r.get("answer") or {}).get("trigger_id") is not None}
    gone = {int(str(r.get("path")).rsplit("/", 1)[-1]) for r in ledger if r.get("step") == "after" and r.get("ok")
            and r.get("what") == "gtt_delete" and r.get("path")}
    return placed - gone


STOP_AGAIN_UNREAD = "Zerodha could not be read, so whether the lot still has its stop is not known"
STOP_AGAIN_PART = "part of the lot is held with no stop: a backstop is only ever for the whole lot, so Madhav sells the rest"


def backstop_again(kite, plan: Plan, why: str = "the lot could not be sold: its backstop is put back (flag 556)") -> dict:
    """22 Dec 2026 (flag 556; Madhav's yes of 21 Dec). The four truths say a lot held is never without a stop at Zerodha. A lot can lose
    its stop when it could not be sold: the backstop is deleted once an exit is sent (exit_now), or it fires and its own sell rests above the
    bid, and then the exit ends unfilled (the close cancels a DAY order; Zerodha cancels or rejects it). The storm drives of 21 Dec found
    31 such nights in 2,240, each with Madhav paged and the lot open with no stop. Asked by the runner whenever a decision's night ends, and
    at every start. Read first, by GET: nothing held, and a backstop of ours still active on the contract, is deleted (it would sell what is
    not held); the whole lot held with no working sell and no active trigger on the contract gets one new GTT backstop, set from the
    option's price now as after the fill, through send (the held and working-sell checks of an exit). A part held is given to Madhav."""
    held = _held_for_sell(kite, plan.tradingsymbol)
    work = working_sells(kite, plan.tradingsymbol) if held is not None else None
    gtts = None
    if work is not None:
        try:
            gtts = list(kite.get(GTT_PATH) or [])
        except Exception:  # noqa: BLE001
            gtts = None
    if held is None or work is None or gtts is None:
        return {"done": False, "why": STOP_AGAIN_UNREAD}
    active = [g for g in gtts if str(g.get("status", "active")) == "active"
              and (g.get("condition") or {}).get("tradingsymbol") == plan.tradingsymbol]
    if held == 0:
        ours = _our_gtts(read_ledger())
        out = {"done": True, "held": 0}
        for g in active:
            if int(g["id"]) in ours:
                out.setdefault("deleted", []).append(delete_backstop(kite, plan, int(g["id"])))
        return out
    if work[0] >= held:
        return {"done": True, "covered": "a sell is working at Zerodha", "orders": work[1]}
    if active:
        return {"done": True, "covered": "a trigger is active at Zerodha", "triggers": [int(g["id"]) for g in active]}
    lot = int(plan.lot) * rules.LOTS
    if held != lot or work[0] > 0:
        note(plan, "stop_again_part", STOP_AGAIN_PART, held=held, working=work[0])
        return {"done": False, "why": STOP_AGAIN_PART,
                "alert": f"Open Kite, Positions: {held - work[0]} units of {plan.tradingsymbol} are held with no stop; sell them as a LIMIT near the bid."}
    ref = option_ref(kite, plan)
    trig = backstop_for(plan, ref) if ref else None
    if ref is None or trig is None or not 0 < _tick_down(trig) < ref:
        note(plan, "stop_again_unpriced", "the lot is held with no stop and its backstop could not be priced", held=held)
        return {"done": False, "why": "the backstop could not be priced", "alert": alert_step(plan)}
    # 23 Dec 2026 (flag 572, found by the storm drives on 0ca61a0d: the sign-in dead in the day, then the Wi-Fi gone 40 s at the morning's
    # put-back): a put-back that did not reach Zerodha (absent) is sent again, as after_fill does, up to GTT_TRIES times GTT_RETRY_S apart;
    # refused or unknown is not retried. Before, one lost send left the lot with no stop until the night's end.
    for attempt in range(GTT_TRIES):
        try:
            ans = send(kite, gtt_request(plan, trig, ref, what="gtt_again"), plan, why)
            break
        except NotHeld:
            return {"done": True, "held": 0}
        except SellWorking as e:
            return {"done": True, "covered": "a sell is working at Zerodha", "orders": e.order_ids}
        except Exception as e:  # noqa: BLE001  absent: tried again after a pause; refused, unknown or the last try: Madhav has the step
            if isinstance(e, (Unknown, Refused, switches.OrdersOff)) or attempt + 1 >= GTT_TRIES:
                return {"done": False, "why": f"the backstop could not be put back ({type(e).__name__})",
                        "alert": alert_step(plan)}
            PAUSE(GTT_RETRY_S)
    return {"done": True, "again": True, "trigger_id": ans.get("trigger_id"), "trigger": _tick_down(trig)}


# 21 Dec 2026 (flag 520; live_path_design_v1.md part 8, step 4): an exit that does not fill at once is lowered until it sells. The GTT backstop
# is gone once the exit is sent (exit_now), so an exit left resting above the bid would leave the lot with no stop at all.
REPRICE_EVERY_S = 10          # how often the order is looked at and, if still open, lowered
EXIT_PAGE_S = 60              # not filled in a minute: Madhav is paged once, with the step; the lowering goes on
EXIT_FLOOR_PCT = AMO_FLOOR_PCT  # 30% under the first limit: Madhav is told once (a crash); the lowering goes on, as flag 520 says, until it sells
SKIP_EXIT_GONE = "the exit order is no longer open at Zerodha and units are still held: Madhav sells the rest"


def exit_until_filled(kite, plan: Plan, order_id: str, first_price: float, now=time.time, sleep=time.sleep,
                      every_s: float | None = None, page_s: float | None = None, give_up_s: float | None = None,
                      variety: str = "regular", price_now: float | None = None) -> dict:
    """21 Dec 2026 (flag 520): watch one exit order until Zerodha shows it COMPLETE. While it is open it is lowered, every REPRICE_EVERY_S
    seconds, to the band under the option's bid now (at least two price steps each time), by changing the same order
    (reprice_request through send, which checks the units held). Never a second order. A part fill keeps the same order working for the rest.
    Not filled in EXIT_PAGE_S: one page to Madhav, and the lowering goes on; past 30% under the first limit he is told once more (a crash),
    and it still goes on: a stop that does not sell is no stop. Cancelled or rejected with units still held: Madhav gets the step
    for the rest. Nothing held any more (the backstop or Madhav sold it): closed. give_up_s bounds the loop (the runner calls it again)."""
    every_s = REPRICE_EVERY_S if every_s is None else every_s
    page_s = EXIT_PAGE_S if page_s is None else page_s
    # the floor is set from the exit's first limit once; a caller that looks again (the runner, every five minutes) passes the order's
    # price now, so the floor never drifts lower with each look and the price is never raised
    price, t0, alerts, modifies = float(price_now or first_price), now(), [], 0
    deep = _tick_down(float(first_price) * (1 - EXIT_FLOOR_PCT))
    qty = int(plan.lot) * rules.LOTS
    at_floor_said = False
    while True:
        st = order_status(kite, str(order_id))
        if st["status"] == "COMPLETE":
            note(plan, "exit_filled", f"the exit filled at Zerodha after {modifies} re-price(s); last limit {price}", order_id=str(order_id))
            return {"done": True, "filled": True, "price": price, "modifies": modifies, "alerts": alerts, "watch": _watch(False, plan)}
        if st["status"] in ("CANCELLED", "REJECTED"):
            held = _held_for_sell(kite, plan.tradingsymbol, sleep)
            if held == 0:
                note(plan, "exit_closed_otherwise", f"the exit is {st['status'].lower()} and nothing is held", order_id=str(order_id))
                return {"done": True, "closed": True, "price": price, "modifies": modifies, "alerts": alerts, "watch": _watch(False, plan)}
            left = held if held is not None else qty - st["filled"]
            step = (f"Open Kite, Positions: {left} units of {plan.tradingsymbol} are still held and the exit order is {st['status'].lower()}; "
                    f"sell them as a LIMIT near the bid.")
            note(plan, "exit_gone_held", SKIP_EXIT_GONE, order_id=str(order_id), held=held)
            return {"done": False, "why": SKIP_EXIT_GONE, "alert": step, "price": price, "modifies": modifies, "alerts": alerts}
        waited = now() - t0
        if waited >= page_s and not any("has not filled" in a for a in alerts):
            alerts.append(f"The exit of {plan.tradingsymbol} has not filled in {int(page_s)} seconds; it is being lowered until it sells. "
                          + alert_step(plan))
            note(plan, "exit_unfilled_page", alerts[-1], order_id=str(order_id))
        if give_up_s is not None and waited >= give_up_s:
            return {"done": False, "pending": True, "why": "the exit is still open; the runner goes on lowering it", "price": price,
                    "modifies": modifies, "alerts": alerts}
        if st["status"] not in ("UNKNOWN", "MODIFY PENDING", "MODIFY VALIDATION PENDING", "PUT ORDER REQ RECEIVED"):
            bid = option_ref(kite, plan)
            target = limit_price("SELL", bid) if bid else price
            new = max(TICK, min(target, _tick_down(price - BAND_TICKS * TICK)))
            if new < price:
                try:
                    send(kite, reprice_request(plan, str(order_id), new, qty - st["filled"], variety),
                         plan, f"the exit had not filled: lowered from {price} to {new} (flag 520)")
                    price, modifies = new, modifies + 1
                except NotHeld as e:                     # the lot went some other way (its backstop, Madhav): nothing left to sell
                    return {"done": True, "closed": True, "why": str(e), "price": price, "modifies": modifies, "alerts": alerts,
                            "watch": _watch(False, plan)}
                except Unknown:
                    return {"done": False, "why": "the re-price's outcome is unknown; the kill switch is on", "alert": alert_step(plan),
                            "price": price, "modifies": modifies, "alerts": alerts}
                except (switches.OrdersOff, Refused) as e:
                    return {"done": False, "why": f"the re-price was refused: {e}", "alert": alert_step(plan), "price": price,
                            "modifies": modifies, "alerts": alerts}
                except Exception:  # noqa: BLE001  settled as not taken: looked at again next time
                    pass
            if not at_floor_said and price <= deep:
                at_floor_said = True
                alerts.append(f"The exit of {plan.tradingsymbol} is now more than 30% under its first price ({first_price}) and has not "
                              f"filled; it goes on being lowered until it sells. " + alert_step(plan))
                note(plan, "exit_deep", alerts[-1], order_id=str(order_id))
        sleep(every_s)


def amo_deadline(plan: Plan, amo_placed: bool, t_ist: dt.time) -> dict:
    """29 Nov 2026 (T13): the evening after an overnight entry, the next-open AMO must be at Zerodha by AMO_DEADLINE_IST (about 07:30
    Toronto in winter), while Madhav can still act; if it is not, he gets the exact step. Asked by the Mac's evening check."""
    late = t_ist >= AMO_DEADLINE_IST or t_ist <= AMO_FNO_UNTIL       # from 18:00 IST until the AMO window shuts at 09:11
    if amo_placed or not late:
        return {"alert": None}
    return {"alert": f"The next-open exit for {plan.tradingsymbol} is not at Zerodha yet. " + alert_step(plan)
                     + " Or place it as an after-market order before 09:11 IST."}


def exit_next_open(kite, plan: Plan, ref_price: float, t_ist: dt.time, trigger_id: int | None = None) -> dict:
    """After the close (from 15:45 IST): the next-open exit as an AMO, so Zerodha sends it at 09:15 IST without the Mac.
    17 Dec 2026 (flag 449): the same-day stop's GTT backstop is deleted once the AMO is at Zerodha, so the two can never both sell the lot
    (the reason an overnight backstop was held back on 29 Nov). If the AMO fails, the backstop stays; if the delete fails, Madhav is told."""
    if not amo_window_open(t_ist):
        return {"done": False, "why": f"outside the F&O AMO window at {t_ist:%H:%M} IST", "alert": alert_step(plan)}
    try:
        ans = send(kite, exit_request(plan, ref_price, next_open=True), plan, "the next-open exit, as an AMO")
    except switches.OrdersOff as e:
        return {"done": False, "why": f"refused at the gate: {e}", "alert": alert_step(plan)}
    except NotHeld as e:                                   # 20 Dec 2026 (flag 518): its backstop sold it during the day; nothing to sell tomorrow
        return {"done": False, "closed": True, "why": str(e), "watch": _watch(False, plan),
                **({"backstop": delete_backstop(kite, plan, trigger_id)} if trigger_id is not None else {})}
    except SellWorking as e:                               # 21 Dec 2026: its backstop fired and its sell still rests: lowered instead
        return {"done": False, "working": e.order_ids, "why": str(e)}
    except Exception as e:  # noqa: BLE001
        return {"done": False, "why": f"the AMO failed ({type(e).__name__})", "alert": alert_step(plan)}
    why_rej = rejected(kite, plan, ans.get("order_id"), "next-open exit")  # 2 Dec (review M2): e.g. the 30% floor outside the price band
    if why_rej:
        return {"done": False, "why": why_rej, "alert": alert_step(plan) + " Or place it as an after-market order before 09:11 IST."}
    out = {"done": True, "order_id": ans.get("order_id")}
    if trigger_id is not None:
        out["backstop"] = delete_backstop(kite, plan, trigger_id)
    return out


def morning_check(kite, plan: Plan, amo_order_id: str, filled: bool, t_ist: dt.time, new_ref: float | None = None,
                  repriced: bool = False) -> dict:
    """The 09:15 job: the AMO filled, or by 09:20 IST it is re-priced once (cancel, then a LIMIT sell at the new price); then an alert."""
    if filled:
        return {"done": True, "why": "the next-open exit filled", "watch": _watch(False, plan)}
    if t_ist < dt.time(9, 20):
        return {"done": False, "why": "waiting until 09:20 IST"}
    if repriced:
        return {"done": False, "why": "not filled after one re-price", "alert": alert_step(plan)}
    if new_ref is None:                                    # 29 Nov (T13): said as it is; no re-price was tried
        return {"done": False, "why": "not filled, and no new price to re-price with", "alert": alert_step(plan)}
    try:
        send(kite, cancel_request(amo_order_id, "amo"), plan, "the AMO did not fill by 09:20 IST: re-priced once")
    except switches.OrdersOff as e:
        return {"done": False, "why": f"refused at the gate: {e}", "alert": alert_step(plan)}
    except Exception as e:  # noqa: BLE001
        if order_status(kite, amo_order_id)["status"] == "COMPLETE":
            return {"done": True, "why": "the next-open exit had filled before the cancel"}
        return {"done": False, "why": f"the cancel failed ({type(e).__name__})", "alert": alert_step(plan)}
    # 2 Dec 2026 (live-path review H3, flag 370): a cancel that was accepted is not a cancel that happened. The AMO may have filled
    # between 09:15 and the cancel; re-selling then would open a short. Re-sell only when Zerodha shows it CANCELLED with nothing filled.
    st = order_status(kite, amo_order_id)
    if st["status"] == "COMPLETE":
        return {"done": True, "why": "the next-open exit had filled before the cancel"}
    if st["status"] != "CANCELLED" or st["filled"] > 0:
        return {"done": False, "why": f"the AMO is {st['status']} with {st['filled']} filled after the cancel: no re-sell",
                "alert": f"Open Kite, Orders and Positions: check {plan.tradingsymbol}; sell only the units still held, as a LIMIT near the bid."}
    return exit_now(kite, plan, new_ref, "the re-price of the next-open exit (once)")


# ---------------------------------------------------------------- 17 Dec 2026: the watch's loop (flag 449) and the time exit (flag 480)
def option_ref(kite, plan: Plan) -> float | None:
    """The price a sell now is banded from: the option's best bid in Zerodha's book (else its last price), by GET /quote; None when it
    cannot be read (then the watch gives Madhav the step; the GTT backstop stands)."""
    key = f"{instrument(plan)[0]}:{plan.tradingsymbol}"
    try:
        q = kite.get("/quote", {"i": key})
        q = q.get(key) if isinstance(q, dict) else None
    except Exception:  # noqa: BLE001
        return None
    if not isinstance(q, dict):
        return None
    bids = [float(b.get("price") or 0) for b in ((q.get("depth") or {}).get("buy") or [])]
    bids = [b for b in bids if b > 0]
    if bids:
        return max(bids)
    last = float(q.get("last_price") or 0)
    return last if last > 0 else None


# 21 Dec 2026 (found by the storm drives): with the Wi-Fi gone 40 s every 10 minutes, a time exit that fell inside a drop could not read the
# option's price, and Madhav was paged though a minute later all was well. The price is read again for up to a minute before he is.
REF_TRIES = 6
REF_PAUSE_S = 10.0


def option_ref_patient(kite, plan: Plan, sleep=None) -> float | None:
    """option_ref, read again up to REF_TRIES times REF_PAUSE_S apart while it cannot be read (sleep: the watch's own)."""
    sleep = sleep or PAUSE
    for i in range(REF_TRIES):
        ref = option_ref(kite, plan)
        if ref is not None:
            return ref
        if i + 1 < REF_TRIES:
            sleep(REF_PAUSE_S)
    return None


def _minute(t_ist: dt.time) -> int:
    return t_ist.hour * 60 + t_ist.minute - 555            # minutes from 09:15 IST, as index_minutes counts them


def watch(kite, plan: Plan, trigger_id: int | None = None, now=None, sleep=time.sleep, poll_s: float | None = None,
          max_polls: int | None = None, dry: bool = False) -> dict:
    """17 Dec 2026 (flags 449, 480): the Mac's minute watch of one open position, as the paper line exits it.
      - Each completed index minute from the entry bar is judged on the touch (index_stop_touched, flag 486) against watch_stop: the index
        stop (ATRSTOP, ORSTOP) or the next-open trade's same-day stop (NEXTOPEN, entry -/+ 1 ATR, to the close). Touched: a LIMIT sell now
        off the option's bid (exit_now, which deletes the GTT backstop).
      - At the time (11:30 for T1130; 15:15 for T1515 and the index stops) a position not stopped is sold now. A next-open trade is handed
        on at the close: its AMO from 15:45 IST (exit_next_open, which deletes the backstop).
      - Minutes it cannot read for WATCH_BLIND_MIN are said once with Madhav's step; the GTT backstop at Zerodha still stands.
    now: a callable giving an aware time (the India clock, ist_clock); max_polls bounds the loop for tests and dry runs. Everything it
    sends goes through send(), so with LIVE_ORDERS off nothing is sent. dry: the minute and the reason it would act, and no step that
    sends is reached at all (the rehearsal's reading)."""
    now = now or (lambda: dt.datetime.now(dt.timezone.utc))
    poll_s = WATCH_POLL_S if poll_s is None else poll_s
    start, end, stop = ENTRY_BAR.get(plan.point, 1), WATCH_END.get(plan.exit, 360), watch_stop(plan)
    judged, polls, alerts = set(), 0, []
    while True:
        m_now = _minute(ist_clock(now()))
        upto = min(m_now, end)
        # 20 Dec 2026 (flag 512): every completed minute that is there is judged. Before, the first minute missing from Kite's candles stopped
        # the judging for the rest of the day. A missing minute is asked for again at every look and judged when it comes.
        if stop is not None and any(m not in judged for m in range(start, upto)):
            bars = index_minutes(kite, plan.date)
            for nxt in (m for m in range(start, upto) if m in bars and m not in judged):
                if index_stop_touched(plan.tradingsymbol[-2:], bars[nxt], stop):
                    why = f"the index touched {stop} in minute {nxt} (paper's stop)"
                    if dry:
                        return {"done": True, "dry_run": True, "minute": nxt, "why": why, "would": "sell now", "alerts": alerts}
                    ref = option_ref_patient(kite, plan, sleep)
                    if ref is None:
                        return {"done": False, "minute": nxt, "why": why + "; the option's price could not be read",
                                "alert": alert_step(plan), "alerts": alerts}
                    return {"done": True, "minute": nxt, "why": why, "exit": exit_now(kite, plan, ref, why, trigger_id), "alerts": alerts}
                judged.add(nxt)
            seen_to = max(judged, default=start - 1) + 1                       # the first minute after the newest one judged
            if upto - seen_to >= WATCH_BLIND_MIN and not alerts:
                alerts.append(f"The Mac cannot read Bank Nifty's minutes since minute {seen_to}; the GTT backstop at Zerodha stands. " + alert_step(plan))
                note(plan, "watch_blind", alerts[-1])
        if m_now >= end:
            if plan.exit == rules.OVERNIGHT_EXIT:
                return {"done": False, "minute": end, "next_open": True, "alerts": alerts,
                        "why": "the close: the same-day stop was not touched; the next-open AMO from 15:45 IST deletes the backstop"}
            why = f"the time exit ({plan.exit}, minute {end})"
            if dry:
                return {"done": True, "dry_run": True, "minute": end, "why": why, "would": "sell now", "alerts": alerts}
            ref = option_ref_patient(kite, plan, sleep)
            if ref is None:
                return {"done": False, "minute": end, "why": why + "; the option's price could not be read", "alert": alert_step(plan),
                        "alerts": alerts}
            return {"done": True, "minute": end, "why": why, "exit": exit_now(kite, plan, ref, why, trigger_id), "alerts": alerts}
        polls += 1
        if max_polls is not None and polls >= max_polls:
            return {"done": False, "minute": None, "why": "the watch stopped after its polls", "alerts": alerts}
        sleep(poll_s)
