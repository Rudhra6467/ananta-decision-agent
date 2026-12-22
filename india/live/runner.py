"""The runner (flag 510; india/registrations/live_path_design_v1.md part 8, written 20 Dec 2026, built from 21 Dec). Switched off.

One program for one live night. It makes no decision of its own: it follows the paper line's decisions, and calls the live path's steps
(india/orders.py) in their order:
  1. before the open, the preflight: a session today, the kill switch off, the money stops on, the survival rows there for the last
     session, Zerodha's positions, orders and triggers read and equal to the record, the old MacBook answering. Any no: no entry tonight,
     and Madhav is told once;
  2. each decision, within its 180 seconds: the entry, its fill watched for 60 seconds (a part fill handled), then the backup stop;
  3. the watch to the exit, every minute that is there judged;
  4. the exit until it is filled (flag 520): one sell order, lowered in place until it sells; not filled in a minute pages Madhav;
  5. after the close: the next-open order from 15:45 IST, the 18:00 IST deadline, the 09:15 check and one re-price at 09:20;
  6. every night: the comparison with Zerodha.
It can be stopped at any point and started again: at each start it reads its own journal, the orders ledger and Zerodha, and goes on from
the step that is really next. A step already sent is never sent again (the ledger's send-once rule in orders.send; the runner first looks
for a step already sent before it calls a step that sends). Only one runner runs at a time (a lock file in the live folder).
Everything it sends goes through orders.send, so with switches.LIVE_ORDERS off (as in code) nothing is sent.
The clock is passed in (now() an aware time, sleep(s)), so the storm drives run whole nights in a moment; nothing here reads the wall clock
but the default clock."""
from __future__ import annotations

import datetime as dt
import fcntl
import json
import time

from india import orders
from india.live import reconcile, rules, survival, switches
from india.live.rules import Plan

DECIDE_WINDOW_S = 180         # a decision older than this when the runner sees it is refused as late (the paper line's 180 seconds)
FILL_POLL_S = 5               # how often an entry's fill is looked at inside its 60 seconds
ENTRY_RETRY_S = 15            # an entry that did not reach Zerodha is sent again this often, inside the decision's 180 seconds
EXIT_SLICE_S = 300            # the exit loop is looked at again every five minutes (orders.exit_until_filled's give_up_s)
WATCH_RETRY_S = 60            # the watch could not price its sell: the backstop stands, it looks again a minute later
NEXT_OPEN_FROM = orders.AMO_FNO_FROM
MORNING_AT, REPRICE_AT = dt.time(9, 15), dt.time(9, 20)
IST = orders.IST
LATE = "refused: the decision is older than its 180 seconds"
NOT_TONIGHT = "no entry tonight"
BUSY = "refused: another runner is already running"
CLOCK_BACK = "refused: the clock went back"
TOLD_HOURS = 20               # a page given within this many hours is not given again by a later start (flag 556)


class Busy(RuntimeError):
    """Another runner holds the lock."""


class RealClock:
    def now(self) -> dt.datetime:
        return dt.datetime.now(dt.timezone.utc)

    def sleep(self, s: float) -> None:
        time.sleep(s)


# ---------------------------------------------------------------- its own journal, beside the orders ledger
def journal_path():
    return switches.live_dir() / "live" / "runner.jsonl"


def read_journal() -> list[dict]:
    try:
        return [json.loads(x) for x in journal_path().read_text().splitlines() if x.strip()]
    except FileNotFoundError:
        return []


def _key(plan: Plan) -> str:
    return json.dumps(orders._ref(plan), sort_keys=True)


def _write(clock, plan: Plan | None, step: str, out: dict) -> dict:
    f = journal_path()
    f.parent.mkdir(parents=True, exist_ok=True)
    line = {"at": clock.now().isoformat(), "key": _key(plan) if plan else None, "step": step, "out": out}
    with f.open("a") as fh:
        fh.write(json.dumps(line, sort_keys=True, default=str) + "\n")
    return out


def _done(plan: Plan) -> dict[str, dict]:
    """The steps this runner finished for a decision, each with its last outcome."""
    k = _key(plan)
    return {r["step"]: r["out"] for r in read_journal() if r.get("key") == k}


class Lock:
    """Only one runner at a time: an exclusive lock on live/runner.lock, held for the night, released when the process ends."""

    def __enter__(self):
        p = switches.live_dir() / "live" / "runner.lock"
        p.parent.mkdir(parents=True, exist_ok=True)
        self.fh = p.open("a")
        try:
            fcntl.flock(self.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            self.fh.close()
            raise Busy(BUSY) from e
        return self

    def __exit__(self, *a):
        fcntl.flock(self.fh, fcntl.LOCK_UN)
        self.fh.close()


# ---------------------------------------------------------------- what was already sent, read from the orders ledger
def sent(plan: Plan, what: str) -> dict | None:
    """The ok (or unsettled) 'after' line of a send-once step for this decision, or None (orders._prior)."""
    return orders._prior({"what": what}, plan)


def answer(r: dict | None) -> dict:
    """The answer of a ledger line as a dict (a failed or unsettled send keeps its error words there: never a dict)."""
    a = (r or {}).get("answer")
    return a if isinstance(a, dict) else {}


def _sent_price(plan: Plan, what: str) -> float | None:
    ref = orders._ref(plan)
    for r in reversed(orders.read_ledger()):
        if r.get("step") == "before" and r.get("what") == what and r.get("decision") == ref:
            try:
                return float((r.get("data") or {}).get("price"))
            except (TypeError, ValueError):
                return None
    return None


def order_fill(kite, order_id: str) -> dict:
    """The order's last state with its average price (GET /orders/<id>); UNKNOWN when it cannot be read."""
    try:
        hist = kite.get(f"/orders/{order_id}") or []
        last = hist[-1] if hist else {}
        return {"status": str(last.get("status") or "UNKNOWN").upper(), "filled": int(last.get("filled_quantity") or 0),
                "price": float(last.get("average_price") or last.get("price") or 0)}
    except Exception as e:  # noqa: BLE001
        return {"status": "UNKNOWN", "filled": 0, "price": 0.0, "why": type(e).__name__}


def ist(clock) -> dt.datetime:
    return clock.now().astimezone(IST)


def _wait_until(clock, day: str, t_ist: dt.time) -> None:
    """Sleep until t_ist on the IST date `day` (no sleep if it has passed)."""
    target = dt.datetime.combine(dt.date.fromisoformat(day), t_ist, tzinfo=IST)
    left = (target - clock.now()).total_seconds()
    if left > 0:
        clock.sleep(left)


def settle_unfinished(kite) -> list[dict]:
    """A send the runner was stopped in the middle of: the ledger has its 'before' line and no 'after' line (the process ended between the
    two, perhaps after Zerodha took it). At each start each one is settled by reading Zerodha (orders.settle: by the order's tag, the
    trigger's contract, the order's own state) and its 'after' line written: placed counts as sent, absent as not sent, and unreadable
    turns the kill switch on (nothing more is sent until Madhav looks). Never sent again."""
    led = orders.read_ledger()
    seen: dict[str, list[dict]] = {}
    for r in led:
        if r.get("step") not in ("before", "after"):
            continue
        k = json.dumps([r.get("what"), r.get("path"), r.get("decision")], sort_keys=True, default=str)
        seen.setdefault(k, []).append(r)
    out = []
    for rows in seen.values():
        befores = [r for r in rows if r["step"] == "before"]
        afters = [r for r in rows if r["step"] == "after"]
        if len(befores) <= len(afters):
            continue
        b = befores[-1]
        d = b.get("decision") or {}
        plan = Plan(date=str(d.get("date")), index=str(d.get("index")), point=str(d.get("point")), exit="", tradingsymbol=str(d.get("tradingsymbol")),
                    lot=int(b.get("qty") or 0), price=0.0)
        req = {"what": b.get("what"), "method": b.get("method"), "path": b.get("path"), "data": b.get("data") or {}}
        state, found = orders.settle(kite, req, plan)
        line = {"what": b.get("what"), "path": b.get("path"), "qty": b.get("qty"), "decision": d, "settled": True, "on_restart": True}
        if state == "placed":
            orders._ledger({"step": "after", "ok": True, "sent": True, "answer": found, **line})
        elif state == "absent":
            orders._ledger({"step": "after", "ok": False, "sent": True, "answer": "settled on restart: not at Zerodha", **line})
        else:
            orders._ledger({"step": "after", "ok": False, "sent": True, "unknown": True, "answer": "settled on restart: Zerodha unreadable", **line})
            switches.turn_on(f"the runner restarted in the middle of {b.get('what')} {d.get('tradingsymbol')} and Zerodha could not be read")
        out.append({"what": b.get("what"), "state": state})
    return out


# ---------------------------------------------------------------- 1. before the open
PREFLIGHT_TRIES = 6           # 21 Dec (the storm drives): a preflight inside a 40-second Wi-Fi drop reads again, 10 seconds apart
PREFLIGHT_PAUSE_S = 10
UNREAD = "could not be read"


def preflight(kite, day: str, clock, survival_file=None, last_session: str | None = None, is_session=None, macbook=None) -> dict:
    """Every 'no' that means no entry tonight, each with its reason. Reads only. A 'no' that is only Zerodha unreadable is read again, up to
    PREFLIGHT_TRIES times PREFLIGHT_PAUSE_S apart (found 21 Dec: a preflight inside a short Wi-Fi drop cost the whole night)."""
    for i in range(PREFLIGHT_TRIES):
        out = _preflight_once(kite, day, clock, survival_file, last_session, is_session, macbook)
        if out["ok"] or not all(UNREAD in w for w in out["why"]) or i + 1 == PREFLIGHT_TRIES:
            return out
        clock.sleep(PREFLIGHT_PAUSE_S)
    return out


def _preflight_once(kite, day: str, clock, survival_file=None, last_session: str | None = None, is_session=None, macbook=None) -> dict:
    why = []
    try:
        if is_session is not None and not is_session(dt.date.fromisoformat(day)):
            why.append(f"{day} is not a session (a holiday or a weekend)")
    except Exception:  # noqa: BLE001
        why.append("the calendar could not be read")
    if switches.kill_on():
        why.append("the kill switch is on")
    if not switches.ENFORCE:
        why.append("the money stops are off")
    if survival_file is not None:
        g = survival.guard(survival_file, expect=last_session)
        if not g["ok"]:
            why.append(g["why"])
    net = orders.positions_net(kite)
    if net is None:
        why.append("Zerodha's positions could not be read")
    try:
        book, gtts, trades = kite.orders(), kite.get(orders.GTT_PATH), kite.trades()
    except Exception as e:  # noqa: BLE001
        why.append(f"Zerodha's orders, triggers or trades could not be read ({type(e).__name__})")
    else:
        if net is not None:
            diffs = reconcile.differences(orders.read_ledger(), trades or [], {"net": net}, gtts or [], book or [])
            why += [f"Zerodha differs from the record: {d}" for d in diffs]
            why += reconcile.unguarded(orders.read_ledger(), {"net": net}, gtts or [], book or [])      # 22 Dec 2026 (flag 556)
    if macbook is not None:
        try:
            ok = bool(macbook())
        except Exception:  # noqa: BLE001
            ok = False
        if not ok:
            why.append("the old MacBook is not answering")
    return {"ok": not why, "why": why}


# ---------------------------------------------------------------- 2 to 5. one decision, from its entry to its exit
def next_session(day: str, is_session=None) -> str:
    """The session after `day` by the calendar given (india.morning.is_session in the night job), else the next weekday."""
    d = dt.date.fromisoformat(day) + dt.timedelta(days=1)
    for _ in range(15):
        if (is_session(d) if is_session is not None else d.weekday() < 5):
            return d.isoformat()
        d += dt.timedelta(days=1)
    return d.isoformat()


CLOSE_SETTLE_UNTIL = dt.time(16, 0)  # an exit still open at the close: Zerodha ends a DAY order after 15:30 IST; looked at until 16:00
CLOSE_SETTLE_S = 60


def keep_stopped(kite, plan: Plan, clock, page) -> dict | None:
    """22 Dec 2026 (flag 556; Madhav's yes of 21 Dec): whenever a decision's night ends, and at every start, a lot still held gets its stop
    back (orders.backstop_again), and a backstop left on a lot no longer held goes. Only for a decision whose entry filled. An exit still
    open just after the close is waited for (until 16:00 IST), since Zerodha ends it then and the lot would be left with nothing."""
    if not (_done(plan).get("fill") or {}).get("filled"):
        return None
    while True:
        out = orders.backstop_again(kite, plan)
        t = ist(clock).time()
        if not (out.get("covered", "").startswith("a sell") and dt.time(15, 30) <= t < CLOSE_SETTLE_UNTIL):
            break
        clock.sleep(CLOSE_SETTLE_S)
    if out.get("alert"):
        page(out["alert"])
    if out.get("again") or out.get("deleted") or not out.get("done"):
        _write(clock, plan, "keep_stopped", out)
    return out


def run_decision(kite, plan: Plan, decided_at: dt.datetime, clock, held: list[Plan] | None = None, page=None, is_session=None) -> dict:
    """The live night of one paper decision, from the step that is really next. Returns its end state; every alert goes to page(text).
    22 Dec 2026 (flag 556): whatever it ends with, a lot still held is left with a stop at Zerodha (keep_stopped)."""
    page = page or (lambda text: None)
    out = _run_decision(kite, plan, decided_at, clock, held, page, is_session)
    keep_stopped(kite, plan, clock, page)
    return out


def _run_decision(kite, plan: Plan, decided_at: dt.datetime, clock, held: list[Plan] | None = None, page=None, is_session=None) -> dict:
    page = page or (lambda text: None)
    done = _done(plan)
    if "closed" in done:
        return done["closed"]
    # 2. the entry, once
    ent = sent(plan, "entry")
    if ent is None:
        if "entry" in done:                                # skipped, refused or late before: never tried again
            return done["entry"]
        age = (clock.now() - decided_at).total_seconds()
        if age < 0:
            return _write(clock, plan, "entry", {"done": False, "why": CLOCK_BACK})
        if age > DECIDE_WINDOW_S:
            return _write(clock, plan, "entry", {"done": False, "why": LATE})
        out = orders.enter(kite, plan, held or [])
        # 21 Dec 2026 (found by the storm drives): an entry whose send did not reach Zerodha (settled as absent: a short Wi-Fi drop) is sent
        # again while the decision's 180 seconds last; the ledger refuses it if the first one turns out to be at Zerodha after all
        while (not out.get("done") and str(out.get("why", "")).startswith("the entry was not placed")
               and (clock.now() - decided_at).total_seconds() + ENTRY_RETRY_S <= DECIDE_WINDOW_S):
            clock.sleep(ENTRY_RETRY_S)
            out = orders.enter(kite, plan, held or [])
        _write(clock, plan, "entry", {**out, "placed_at": clock.now().isoformat()})
        if out.get("alert"):
            page(out["alert"])
        if not out.get("done"):
            return out
        order_id = out["order_id"]
        placed = clock.now()
    else:
        order_id = answer(ent).get("order_id")
        p = done.get("entry", {}).get("placed_at")
        placed = dt.datetime.fromisoformat(p) if p else clock.now() - dt.timedelta(seconds=orders.FILL_WAIT_S)
        if order_id is None:                               # sent, but its outcome is unknown: the kill switch is on; Madhav has the step
            return _write(clock, plan, "closed", {"done": False, "why": "the entry's outcome is unknown; Madhav has the step"})
    # the fill, inside its 60 seconds
    fill = done.get("fill")
    if fill is None:
        while True:
            st = order_fill(kite, str(order_id))
            if st["status"] == "COMPLETE":
                fill = {"filled": True, "price": st["price"] or plan.price, "units": st["filled"]}
                break
            if (clock.now() - placed).total_seconds() >= orders.FILL_WAIT_S or st["status"] in ("CANCELLED", "REJECTED"):
                out = orders.cancel_if_unfilled(kite, plan, str(order_id), placed.timestamp(), False, now=clock.now().timestamp())
                if out.get("filled"):
                    st = order_fill(kite, str(order_id))
                    fill = {"filled": True, "price": st["price"] or plan.price, "units": st["filled"]}
                    break
                if out.get("alert"):
                    page(out["alert"])
                fill = {"filled": False, **out}
                break
            clock.sleep(FILL_POLL_S)
        _write(clock, plan, "fill", fill)
    if not fill.get("filled"):
        return _write(clock, plan, "closed", {"done": True, "why": "not filled live", **({"part_filled": fill["part_filled"]} if fill.get("part_filled") else {})})
    # the backup stop, once
    trig = done.get("backstop")
    if trig is None:
        g = sent(plan, "gtt")
        if g is not None:
            trig = {"done": True, "trigger_id": answer(g).get("trigger_id")}
        else:
            trig = orders.after_fill(kite, plan, float(fill["price"]))
            if trig.get("alert"):
                page(trig["alert"])
        _write(clock, plan, "backstop", trig)
    trigger_id = trig.get("trigger_id")
    # 3. the watch, unless an exit was already sent
    if sent(plan, "exit") is None and sent(plan, "exit_amo") is None and not trig.get("exit"):
        while True:
            w = orders.watch(kite, plan, trigger_id, now=clock.now, sleep=clock.sleep)
            for a in w.get("alerts") or []:
                page(a)
            if w.get("next_open"):
                break
            ex = w.get("exit") or {}
            if ex.get("working"):                          # the backstop fired and its sell rests above the bid: lower that order
                return _write(clock, plan, "closed", _until_filled(kite, plan, str(ex["working"][0]), None, clock, page))
            if ex.get("closed"):
                return _write(clock, plan, "closed", {"done": True, "why": "nothing was held any more: its backstop or Madhav sold it"})
            if ex.get("alert"):
                page(ex["alert"])
            if ex.get("done") or ex.get("order_id"):
                break
            if w.get("alert"):
                page(w["alert"])
            if (ex and not ex.get("done")) and sent(plan, "exit") is not None:
                break
            clock.sleep(WATCH_RETRY_S)                     # the backstop stands; the watch looks again
            if ist(clock).time() >= dt.time(15, 30) and plan.exit != rules.OVERNIGHT_EXIT:
                page(orders.alert_step(plan))
                return _write(clock, plan, "closed", {"done": False, "why": "the session ended with the exit not sent; Madhav has the step"})
    # 4. the exit until it is filled
    ex = sent(plan, "exit")
    if ex is not None and answer(ex).get("order_id"):
        backstop_gone(kite, plan, trigger_id, page)
        return _write(clock, plan, "closed", _until_filled(kite, plan, str(answer(ex)["order_id"]), _sent_price(plan, "exit"), clock, page))
    # 5. the next open
    return _next_open(kite, plan, trigger_id, clock, page, is_session)


def backstop_gone(kite, plan: Plan, trigger_id, page) -> None:
    """Once an exit is at Zerodha, the position's GTT backstop must not stay: if it fired later it would sell a lot no longer held (a short).
    exit_now and exit_next_open delete it right after their send; a runner stopped between the two leaves it, so every start makes sure.
    A delete that fails gives Madhav the step."""
    if trigger_id is None:
        return
    tid = int(trigger_id)
    for r in orders.read_ledger():
        if r.get("step") == "after" and r.get("what") == "gtt_delete" and r.get("ok") and str(r.get("path", "")).endswith(f"/{tid}"):
            return
    try:
        live = {int(g["id"]) for g in kite.get(orders.GTT_PATH) or [] if str(g.get("status", "active")) == "active"}
    except Exception:  # noqa: BLE001
        live = {tid}
    if tid not in live:
        return
    out = orders.delete_backstop(kite, plan, tid)
    if out.get("alert"):
        page(out["alert"])


def _until_filled(kite, plan: Plan, order_id: str, first: float | None, clock, page, variety: str = "regular") -> dict:
    told = set()
    if first is None:                                      # a backstop's own order: its price is read from Zerodha
        first = order_fill(kite, order_id).get("price") or None
    price_now = None
    while True:
        out = orders.exit_until_filled(kite, plan, order_id, first or plan.price, now=lambda: clock.now().timestamp(), sleep=clock.sleep,
                                       give_up_s=EXIT_SLICE_S, variety=variety, price_now=price_now)
        for a in (out.get("alerts") or []) + ([out["alert"]] if out.get("alert") else []):
            if a not in told:
                told.add(a)
                page(a)
        if not out.get("pending"):
            return out
        price_now = out.get("price") or price_now
        if ist(clock).time() >= dt.time(15, 30):
            return {**out, "why": "the session ended with the exit still open; Madhav has the step"}


def _next_open(kite, plan: Plan, trigger_id, clock, page, is_session=None) -> dict:
    day = plan.date
    amo = sent(plan, "exit_amo")
    if amo is None:
        _wait_until(clock, day, NEXT_OPEN_FROM)
        while True:
            ref = orders.option_ref(kite, plan)
            if ref is not None:
                out = orders.exit_next_open(kite, plan, ref, ist(clock).time(), trigger_id)
                if out.get("working"):                     # its backstop fired in the day and its sell still rests: lower that order
                    return _write(clock, plan, "closed", _until_filled(kite, plan, str(out["working"][0]), None, clock, page))
                if out.get("closed"):
                    return _write(clock, plan, "closed", {"done": True, "why": "nothing was held any more: its backstop sold it in the day"})
                if out.get("done"):
                    break
                if sent(plan, "exit_amo") is not None:      # sent, then rejected or unsettled: Madhav has the step
                    page(out.get("alert") or orders.alert_step(plan))
                    return _write(clock, plan, "closed", {"done": False, **out})
            d = orders.amo_deadline(plan, False, ist(clock).time())
            if d["alert"]:
                page(d["alert"])
                return _write(clock, plan, "closed", {"done": False, "why": "the next-open exit was not at Zerodha by 18:00 IST"})
            clock.sleep(60)
        amo = sent(plan, "exit_amo")
    backstop_gone(kite, plan, trigger_id, page)
    order_id = str(answer(amo).get("order_id"))
    # the next session's morning: the 09:15 check and one re-price at 09:20
    nxt = plan.extra.get("next_session") or next_session(day, is_session)
    _wait_until(clock, nxt, MORNING_AT)
    while True:
        st = order_fill(kite, order_id)
        t = ist(clock).time()
        if st["status"] == "COMPLETE" or t >= REPRICE_AT:
            break
        clock.sleep(15)
    if st["status"] == "COMPLETE":
        return _write(clock, plan, "closed", {"done": True, "why": "the next-open exit filled"})
    out = orders.morning_check(kite, plan, order_id, False, ist(clock).time(), new_ref=orders.option_ref(kite, plan))
    if out.get("alert"):
        page(out["alert"])
    ex = sent(plan, "exit")
    if ex is not None and answer(ex).get("order_id"):
        return _write(clock, plan, "closed", _until_filled(kite, plan, str(answer(ex)["order_id"]), _sent_price(plan, "exit"), clock, page))
    return _write(clock, plan, "closed", out)


# ---------------------------------------------------------------- the whole night
def night(kite, day: str, decisions, clock=None, page=None, survival_file=None, last_session: str | None = None,
          is_session=None, macbook=None) -> dict:
    """One live night. decisions: (decided_at, Plan) pairs in their order, as the paper line writes them. Returns what each became."""
    clock = clock or RealClock()
    # 22 Dec 2026 (flag 556, the strict storms): Madhav is told each thing once, across starts too: a page the runner gave in the last
    # TOLD_HOURS (kept in its journal) is not given again by the start that follows (the morning after repeated the night's pages)
    told: set[str] = set()
    for r in read_journal():
        try:
            if r.get("step") == "told" and (clock.now() - dt.datetime.fromisoformat(r["at"])).total_seconds() < TOLD_HOURS * 3600:
                told.add(str((r.get("out") or {}).get("text")))
        except (KeyError, ValueError, TypeError):
            continue
    orders.PAUSE = clock.sleep                             # a send settled after a lost answer waits on this night's clock

    def tell(text: str) -> None:                           # Madhav is told each thing once
        if text and text not in told:
            told.add(text)
            _write(clock, None, "told", {"text": text})
            (page or (lambda t: None))(text)
    try:
        with Lock():
            settled = settle_unfinished(kite)
            if settled:
                _write(clock, None, "settled_on_start", {"settled": settled})
            pre = preflight(kite, day, clock, survival_file, last_session, is_session, macbook)
            _write(clock, None, "preflight", pre)
            results = []
            if not pre["ok"]:
                tell(f"{NOT_TONIGHT}: " + "; ".join(pre["why"]))
            last_seen = clock.now()
            for decided_at, plan in decisions:
                # a 'no' before the open stops new entries only: a decision whose entry was already sent (a restart in the night) is
                # carried on to its exit, whatever the preflight says, so an open lot is never left without its runner
                if not pre["ok"] and sent(plan, "entry") is None:
                    if "entry" not in _done(plan):
                        _write(clock, plan, "entry", {"done": False, "why": f"{NOT_TONIGHT}: " + "; ".join(pre["why"])})
                    results.append(_done(plan)["entry"])
                    continue
                if clock.now() < last_seen:
                    results.append(_write(clock, plan, "entry", {"done": False, "why": CLOCK_BACK}))
                    continue
                last_seen = clock.now()
                held = [p for _, p in decisions if p is not plan and "fill" in _done(p) and "closed" not in _done(p)]
                results.append(run_decision(kite, plan, decided_at, clock, held, tell, is_session))
            rec = reconcile.run(kite, orders.read_ledger())
            _write(clock, None, "reconcile", rec)
            if not rec["ok"]:
                tell("Zerodha differs from the record: " + "; ".join(rec["differences"])[:400])
            return {"preflight": pre, "results": results, "reconcile": rec, "told": sorted(told)}
    except Busy:
        return {"refused": BUSY}
