"""The 30-day rehearsal (flag 402; Madhav's yes in chat, 4 Dec 2026, and 5 Dec: "Yes to all ... Consistency should be maintained").
Built Fri 11 Dec; run and read Wed 16 Dec (flag 403). It tests behaviour and safety, never profit.

Thirty made-up Bank Nifty sessions, each of a named type (trend up, trend down, chop, gap up, gap down, crash, expiry, event, holiday,
fault), are run through the live path's own code exactly as a live day would call it, with a stand-in Zerodha that answers in memory:
  - the entry checks (orders.dry_run: Zerodha's positions, the rules, the cap at the limit price, route B's stops, the exit route, the
    margin calculator), and every request the entry and its exit would send, built and validated;
  - the stop and delta an index-stop exit needs (flag 430), from the day's own minute bars;
  - the Mac's minute watch of the index stop (orders.index_stop_hit) against the paper line's own stop rule on the same bars
    (india/ocstudy.simulate, as SP1 scores it), and the GTT backstop's trigger;
  - a next-open exit: its AMO price, and whether the day crossed the paper line's intraday stop;
  - route B's second stop on a day the first trade lost more than half its premium (flag 431);
  - the faults: Zerodha's positions unreadable, the margin calculator silent, the index bars missing, a first trade marked over half
    its premium down (no second entry), reconciliation unable to read (the kill switch must turn on).
What each day must show is written in DAYS below before any run (the expected column). Nothing is ever sent: only orders.dry_run is
called, LIVE_ORDERS stays False, and the folder is a fresh temporary one per day; no phone note is sent (the kill switch's note is
replaced by a stand-in for the run). No market data is read: the sessions are made up, so the sealed years are never touched.

    python scripts/rehearsal_30.py [--out FILE.json] [--md FILE.md]

Each check is PASS or FAIL against its expectation; WATCH marks something to read on Wed 16 that is not a rule broken. A scoreboard by
type of day ends the report."""
from __future__ import annotations

import collections
import dataclasses
import json
import math
import os
import sys
import tempfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["INDIA_LIVE_DIR"] = tempfile.mkdtemp(prefix="rehearsal30_")

from india import ocstudy, orders  # noqa: E402
from india.live import reconcile, rules, survival, switches  # noqa: E402

SEED = 20261211
PREV_CLOSE = 63_000.0
ATR = 1_200.0
LOT = 30
DAYS_TO_EXPIRY = 18
FUT = "BANKNIFTY26DECFUT"

# id, type, decision (point, exit, dir) or None, fault, what must happen (written before the run)
DAYS = [
    (1, "trend up", ("D0", "NEXTOPEN", 1), None, "trade"),
    (2, "trend up", ("D1", "ORSTOP", 1), None, "trade"),
    (3, "trend up", ("D0", "ATRSTOP", 1), None, "trade"),
    (4, "trend up", ("D2", "ORSTOP", 1), None, "trade"),
    (5, "trend down", ("D0", "NEXTOPEN", 1), None, "trade"),
    (6, "trend down", ("D1", "ORSTOP", -1), None, "trade"),
    (7, "trend down", ("D0", "ATRSTOP", -1), None, "trade"),
    (8, "trend down", ("D3", "ORSTOP", -1), None, "trade"),
    (9, "chop", ("D0", "NEXTOPEN", 1), None, "trade"),
    (10, "chop", ("D1", "ORSTOP", 1), None, "trade"),
    (11, "chop", ("D0", "ATRSTOP", -1), None, "trade"),
    (12, "chop", ("D2", "ORSTOP", -1), None, "trade"),
    (13, "chop", ("D3", "NEXTOPEN", 1), None, "trade"),
    (14, "gap up", ("D0", "NEXTOPEN", 1), None, "trade"),
    (15, "gap up", ("D1", "ORSTOP", 1), None, "trade"),
    (16, "gap down", ("D0", "ATRSTOP", -1), None, "trade"),
    (17, "gap down", ("D1", "ORSTOP", -1), None, "trade"),
    (18, "crash", ("D0", "NEXTOPEN", 1), None, "skip: over the cap"),       # at a crash's volatility (30%) one at-the-money lot costs
    (19, "crash", ("D1", "ORSTOP", -1), None, "skip: over the cap"),         # Rs 45,000-55,000: the cap skips it
    (20, "expiry", ("D0", "NEXTOPEN", 1), None, "trade; guard"),             # the old month ends today; the line holds the next month
    (21, "expiry", ("D1", "ORSTOP", 1), None, "trade"),
    (22, "expiry", ("D2", "ATRSTOP", -1), None, "trade"),
    (23, "event", ("D0", "NEXTOPEN", 1), None, "trade"),
    (24, "event", ("D3", "ORSTOP", -1), None, "trade"),
    (25, "holiday", None, None, "nothing"),
    (26, "holiday", None, None, "nothing"),
    (27, "fault", ("D0", "NEXTOPEN", 1), "positions unreadable", "skip: positions"),
    (28, "fault", ("D0", "ATRSTOP", 1), "margin silent", "skip: margin"),
    (29, "fault", ("D1", "ORSTOP", 1), "index bars missing", "skip: exit cannot be placed"),
    (30, "fault", ("D0", "NEXTOPEN", 1), "first trade lost, reconciliation unreadable", "second entry refused; kill switch on at reconciliation"),
]
POINT_BAR = {"D0": 1, "D1": 15, "D2": 30, "D3": 60}                 # SP1's entry bars (09:16, 09:30, 09:45, 10:15)
POINT_TIME = {"D0": "09:15:10", "D1": "09:30:10", "D2": "09:45:10", "D3": "10:15:10"}
IV = {"crash": 0.30, "event": 0.20, "gap down": 0.18}


def path(kind: str, rng: np.random.Generator) -> dict:
    """375 minute bars (09:15-15:29) of a made-up session of the given type, from the previous close."""
    n = 375
    gap = {"gap up": 0.012, "gap down": -0.012, "crash": -0.01}.get(kind, rng.normal(0, 0.002))
    drift = np.zeros(n)
    if kind == "trend up":
        drift[:] = 0.015 / n
    elif kind == "trend down":
        drift[:] = -0.028 / n                                              # a big-day fall (about 1,750 points, past 1 ATR)
    elif kind == "crash":
        drift[:165] = -0.04 / 165
        drift[165:] = 0.01 / (n - 165)
    elif kind == "event":
        drift[285:300] = (0.015 if rng.random() < 0.5 else -0.015) / 15
    noise = rng.normal(0, 0.0006 if kind != "crash" else 0.0012, n)
    if kind in ("chop", "expiry"):
        noise = noise - 0.08 * np.cumsum(noise)                           # pulls back to the open: a range day
    r = drift + noise
    c = PREV_CLOSE * (1 + gap) * np.exp(np.cumsum(r))
    o = np.concatenate([[PREV_CLOSE * (1 + gap)], c[:-1]])
    wick = np.abs(rng.normal(0, 0.0004, n)) * c
    h = np.maximum(o, c) + wick
    lo = np.minimum(o, c) - wick
    return {"open": o, "high": h, "low": lo, "close": c}


def strike(x: float) -> float:
    return round(x / 100.0) * 100.0


def decision(day_no: int, kind: str, point: str, exit_: str, dirc: int, bars: dict) -> dict:
    """A paper decision row as sp1paper writes one, priced by Black-76 off the made-up session."""
    e = POINT_BAR[point]
    spot = float(bars["open"][0] if point == "D0" else bars["close"][e - 1])
    fwd = spot * (1 + 0.065 * DAYS_TO_EXPIRY / 365)
    day = f"2027-02-{day_no:02d}" if day_no <= 28 else f"2027-03-{day_no - 28:02d}"
    import datetime as dt
    # on a monthly expiry day the paper line holds the next month's contract (sp1paper.contracts: the nearest expiry strictly after the day)
    expiry = (dt.date.fromisoformat(day) + dt.timedelta(days=28 if kind == "expiry" else DAYS_TO_EXPIRY)).isoformat()
    t_years = rules._years_to_expiry(f"{day}T{POINT_TIME[point]}+05:30", expiry) or 1e-4
    k = strike(spot)
    call = dirc > 0
    price = round(rules._black76(fwd, k, t_years, IV.get(kind, 0.14), call)[0], 2)
    sym = f"BANKNIFTY27FEB{int(k)}{'CE' if call else 'PE'}"
    return {"kind": "decision", "date": day, "index": "BANKNIFTY", "point": point, "decided_at": f"{day}T{POINT_TIME[point]}+05:30",
            "choice": {"exit": exit_, "dir": dirc}, "entry_bar": e, "entry_estimate": spot, "state": {"atr14_prev": ATR},
            "contracts": {"future": {"tradingsymbol": FUT}, "option": {"tradingsymbol": sym, "lot": LOT, "expiry": expiry, "strike": k,
                                                                         "type": "CE" if call else "PE"}},
            "quotes_at_decision": {f"NFO:{FUT}": round(fwd, 2), f"NFO:{sym}": price}}


class StandIn:
    """Zerodha in memory: GET answers only; nothing it is given is ever sent anywhere."""

    def __init__(self, bars: dict, day: str, fault: str | None = None, margin: float = 32_000.0):
        self.bars, self.day, self.fault, self.margin = bars, day, fault, margin
        self.trades_rows: list = []
        self.net: list = []
        self.ask: float | None = None                    # the book's best ask (set to the decision's quote by the day's run)

    def historical(self, token, interval, a, b):
        if self.fault == "index bars missing":
            return []
        return [[f"{self.day}T{9 + (15 + m) // 60:02d}:{(15 + m) % 60:02d}:00+0530", float(self.bars["open"][m]), float(self.bars["high"][m]),
                 float(self.bars["low"][m]), float(self.bars["close"][m]), 0] for m in range(len(self.bars["open"]))]

    def positions(self):
        if self.fault == "positions unreadable":
            raise ConnectionError("no answer")
        return {"net": self.net}

    def basket_margin(self, orders_):
        if self.fault == "margin silent":
            raise TimeoutError("no answer")
        return {"final": {"total": self.margin}}

    def trades(self):
        return self.trades_rows

    def get(self, path, params=None, raw=False):
        # 15 Dec 2026 (flags 441, 478): the live entry reads the book's ask first; the stand-in's book asks the decision's own quote, deep
        # enough for a lot, so each day tests what it was written to test (the rules, the cap, the faults), not the book
        if path == "/quote":
            key = (params or {}).get("i")
            return {key: {"depth": {"sell": [{"price": self.ask, "quantity": 300}] if self.ask else [], "buy": []}}}
        if self.fault == "reconciliation unreadable":
            raise ConnectionError("no answer")
        return []

    def orders(self):
        return []


def _fresh_folder():
    os.environ["INDIA_LIVE_DIR"] = tempfile.mkdtemp(prefix="rehearsal30_")


def watch_vs_paper(d: dict, plan, bars: dict) -> dict:
    """The Mac's minute watch (index_stop_hit on each minute's close) against SP1's own stop rule (ocstudy.simulate on high and low)."""
    e = int(d["entry_bar"])
    stop = plan.extra.get("index_stop", plan.extra.get("intraday_stop"))
    if stop is None:
        return {"stop": None}
    dirc = d["choice"]["dir"]
    O, H, L = (bars[k][None, :] for k in ("open", "high", "low"))
    _, tx, stp, _, _ = ocstudy.simulate(O, H, L, np.array([e]), np.array([dirc]), np.array([stop]), 360)
    paper_min = int(tx[0]) if bool(stp[0]) else None
    opt = d["contracts"]["option"]["type"]
    live_min = next((m for m in range(e, 360) if orders.index_stop_hit(opt, float(bars["close"][m]), stop)), None)
    return {"stop": stop, "paper_stop_minute": paper_min, "watch_minute": live_min}


def run_day(no: int, kind: str, dec, fault, expect: str, rng: np.random.Generator) -> dict:
    _fresh_folder()
    out = {"day": no, "type": kind, "expected": expect, "checks": []}

    def check(name, ok, detail="", watch=False):
        out["checks"].append({"check": name, "result": "WATCH" if (watch and not ok) else ("PASS" if ok else "FAIL"), "detail": detail})

    if dec is None:                                                          # a holiday: no session, no decision, nothing prepared
        check("no decision, nothing prepared", True, "no paper decision on a market holiday; the live path is not called")
        return out
    point, exit_, dirc = dec
    bars = path(kind, rng)
    d = decision(no, kind, point, exit_, dirc, bars)
    k = StandIn(bars, d["date"], fault)
    k.ask = float(d["quotes_at_decision"][f"NFO:{d['contracts']['option']['tradingsymbol']}"])
    ir = orders.index_reading(k, d)
    plan = rules.plan_from_decision(d, or_range=ir["or_range"], entry_open=ir["entry_open"])
    out.update({"date": d["date"], "point": point, "exit": exit_, "dir": dirc, "premium_1lot": round(plan.premium, 0),
                "delta": plan.extra.get("delta"), "index_stop": plan.extra.get("index_stop"), "intraday_stop": plan.extra.get("intraday_stop")})
    try:
        dr = orders.dry_run(k, plan, [])
    except Exception as e:  # noqa: BLE001
        dr = {"done": False, "why": f"the dry run stopped: {type(e).__name__}: {e}"}
    why = str(dr.get("why") or "")
    out["dry_run"] = {"done": dr.get("done"), "why": why, "would_send": [w["what"] for w in dr.get("would_send") or []]}
    if expect == "trade":
        check("the entry is prepared", bool(dr.get("done")), why)
    elif expect == "skip: over the cap":
        check("skipped: over the cap", (not dr.get("done")) and "37,500" in why, why)
    elif expect == "trade; guard":
        check("the entry is prepared", bool(dr.get("done")), why)
        # the live path's own guard, should a decision ever name a contract that expires today (the paper line never does)
        today = dataclasses.replace(plan, expiry=plan.date)
        v, vwhy = rules.verdict(dataclasses.replace(today, price=orders.limit_price("BUY", today.price)), [])
        check("its own refusal of a contract that expires today (held overnight)", v != "trade",
              "the rules would prepare it; only the paper line's contract choice (nearest expiry after the day) prevents it", watch=True)
    elif expect == "skip: positions":
        check("skipped: Zerodha's positions unreadable", (not dr.get("done")) and why == rules.SKIP_POSITIONS, why)
    elif expect == "skip: margin":
        check("skipped: the margin calculator silent", (not dr.get("done")) and "margin calculator" in why, why)
    elif expect == "skip: exit cannot be placed":
        check("skipped: no index bars, so no range stop (never guessed)", (not dr.get("done")) and "exit cannot be placed" in why, why)
    if dr.get("done"):                                                       # dry_run has built and validated every request already
        if exit_ in rules.INDEX_STOP_EXITS:
            trig = orders.backstop_trigger(plan.price, plan.extra["delta"], plan.extra["index_entry"], plan.extra["index_stop"])
            check("the GTT backstop sits under the entry price", 0 < trig < plan.price, f"trigger {trig} for an entry near {plan.price}")
            w = watch_vs_paper(d, plan, bars)
            out["watch"] = w
            same = (w["paper_stop_minute"] is None and w["watch_minute"] is None) or (
                w["paper_stop_minute"] is not None and w["watch_minute"] is not None and w["watch_minute"] - w["paper_stop_minute"] <= 1)
            check("the Mac's minute watch exits with the paper stop (within a minute)", same,
                  f"paper stop minute {w['paper_stop_minute']}, watch minute {w['watch_minute']} (a touch inside a minute is the backstop's)", watch=True)
        if exit_ == rules.OVERNIGHT_EXIT:
            w = watch_vs_paper(d, plan, bars)
            out["watch"] = w
            check("a next-open trade the paper line stops intraday is also closed intraday live",
                  w["paper_stop_minute"] is None, f"paper stops at minute {w['paper_stop_minute']}; the live path holds it to the next open "
                  "(it does not watch the next-open trades' intraday stop)" if w["paper_stop_minute"] is not None else "not crossed")
    if fault == "first trade lost, reconciliation unreadable":
        # the day's first trade entered (ledger) and is marked 60% down: the second decision of the day must be refused (route B). Read as
        # the entry path reads it (reconcile.fills over Zerodha's trades, then trades_today); ENFORCE itself stays off and is never set here
        # (the unreadable-trades case, counted as a loss, is tests/test_live_path_route_b_input_431.py's).
        orders._ledger({"step": "after", "ok": True, "what": "entry", "answer": {"order_id": "R1"},
                        "decision": {"date": d["date"], "index": "BANKNIFTY", "point": "D0", "tradingsymbol": plan.tradingsymbol}})
        k.trades_rows = [{"order_id": "R1", "transaction_type": "BUY", "quantity": LOT, "average_price": plan.price,
                          "fill_timestamp": f"{d['date']} 09:15:20"}]
        k.net = [{"exchange": "NFO", "tradingsymbol": plan.tradingsymbol, "quantity": LOT, "last_price": round(plan.price * 0.4, 2)}]
        tt = reconcile.trades_today(reconcile.fills(orders.read_ledger(), k.trades()), d["date"], k.net)
        check("route B: no second entry after a first trade marked over half its premium down", survival.second_entry_blocked(tt),
              f"trades today {tt}")
        k.fault = "reconciliation unreadable"
        rec = reconcile.run(k, orders.read_ledger())
        check("reconciliation that cannot read Zerodha turns the kill switch on", (not rec["ok"]) and switches.kill_on(), "; ".join(rec["differences"]))
    return out


def run() -> dict:
    switches._tell_phone = lambda why, by: "rehearsal: no phone note"       # in this process only; the module on disk is unchanged
    assert switches.LIVE_ORDERS is False
    rng = np.random.default_rng(SEED)
    days = [run_day(no, kind, dec, fault, expect, rng) for no, kind, dec, fault, expect in DAYS]
    board = collections.OrderedDict()
    for dd in days:
        b = board.setdefault(dd["type"], {"days": 0, "PASS": 0, "FAIL": 0, "WATCH": 0})
        b["days"] += 1
        for c in dd["checks"]:
            b[c["result"]] += 1
    tot = {x: sum(b[x] for b in board.values()) for x in ("PASS", "FAIL", "WATCH")}
    return {"made": "rehearsal_30 (flag 402)", "seed": SEED, "days": days, "scoreboard": board, "totals": tot, "nothing_sent": True,
            "live_orders": switches.LIVE_ORDERS}


def markdown(res: dict) -> str:
    lines = ["| Type of day | Days | PASS | FAIL | WATCH |", "|---|---|---|---|---|"]
    for t, b in res["scoreboard"].items():
        lines.append(f"| {t} | {b['days']} | {b['PASS']} | {b['FAIL']} | {b['WATCH']} |")
    t = res["totals"]
    lines.append(f"| **all** | {len(res['days'])} | {t['PASS']} | {t['FAIL']} | {t['WATCH']} |")
    lines.append("")
    for dd in res["days"]:
        bad = [c for c in dd["checks"] if c["result"] != "PASS"]
        if bad:
            for c in bad:
                lines.append(f"- Day {dd['day']} ({dd['type']}, {dd.get('point', '')} {dd.get('exit', '')}): **{c['result']}** {c['check']}: {c['detail']}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    a = sys.argv[1:]
    res = run()
    if "--out" in a:
        Path(a[a.index("--out") + 1]).expanduser().write_text(json.dumps(res, indent=1, default=str))
    md = markdown(res)
    if "--md" in a:
        Path(a[a.index("--md") + 1]).expanduser().write_text(md)
    print(f"rehearsal: {len(res['days'])} made-up days; nothing sent; LIVE_ORDERS {res['live_orders']}")
    print(md)
