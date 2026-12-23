"""The runner's rehearsal night (flag 510's dry sessions; flag 522 is the nightly job that starts it; live_path_design_v1.md part 8,
"Then ten sessions dry in real time"). Built 22 Dec 2026. Switched off: nothing is ever sent to Zerodha.

One real session, in real time, through the real runner (india/live/runner.py), following the paper line's own decisions as they are
written (paper/sp1/decisions.jsonl). Zerodha's side is a paper exchange in memory (Exchange below): it keeps the orders, positions,
trades and GTT triggers the runner makes, and fills them against the real market of that minute, read by GET through india/kite.py
(the option's quote and depth, the index's minute candles) and Kite's margin calculator. The real client is held as `real` and is only
ever asked to read: the order road (orders._http, through kite.s.request) reaches the paper exchange's own request(), and a guard
refuses any send whose Kite is not a paper exchange.

What a dry session proves that the storms cannot: the runner on the real clock, the real decisions as and when the paper line writes
them, the real books and minutes. What it cannot prove: Zerodha's own answers to an order (accepted, rejected, the registered address,
flag 540), which only the live day's first small order shows (part 9).

As the storm drives do, it switches LIVE_ORDERS and ENFORCE on in memory only, in this process, against the paper exchange, in a
rehearsal folder of its own (~/ananta_live/india_rehearsal/<day>), never the live folder. It lives with the tests on purpose: the live
path's guards hold that no script sets LIVE_ORDERS or imports the order code to send (tests/test_live_path_never_reaches_orders.py).
The money stops' readers are stood in, as in the storms (they have their own tests, 511, 401, 461): each night starts with the
Rs 75,000 sleeve. Pages go to the night's pages.jsonl, never to the phone.

    python tests/rehearsal_night.py [--day YYYY-MM-DD] [--out DIR] [--until HH:MM]

Writes <out>/<day>/rehearsal.json: each paper decision, what the runner did with it step by step (its journal and the orders ledger),
the paper exchange's fills, the pages, and the night's end state against the four truths. Read the next morning against the paper line.

22 Dec 2026, found before the nightly job was installed (flag 522):
- A night with a lot held to the next open used to go on polling until 15:35 IST of the NEXT day after its exit. A launchd job runs one
  process at a time, so that next night's 09:08 start would have been dropped. Now a night ends once its own Indian day has passed and its
  decisions are done; and the job starts each night with --detach, in a process of its own, so a night still selling at the next open
  never blocks the next one.
- rehearsal.json is written at the start, with "running": true, so a night that dies is seen the next morning; the end writes it whole,
  with "running": false.
- One process per night: a second start of the same night is refused (a lock in the night's folder)."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import fcntl
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from india import orders  # noqa: E402
from india.live import reconcile, rules, runner, switches  # noqa: E402

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
REHEARSAL_ROOT = Path("~/ananta_live/india_rehearsal").expanduser()
DATA = Path(os.path.expanduser(os.getenv("INDIA_DATA_DIR", "~/ananta_data/india")))
CLOSE, END = dt.time(15, 30), dt.time(15, 35)
POLL_S = 5
QUOTE_EVERY_S = 2.0


class NotPaper(RuntimeError):
    """A send reached the order road with a Kite that is not the paper exchange: refused before anything moves."""


class Exchange:
    """Zerodha's side for a rehearsal night, in memory. Prices come from the real market by GET; orders never leave this object."""

    def __init__(self, real, now=None):
        self.real = real                      # india/kite.py's client (GET and the margin calculator), or a stand-in in the tests
        self.now = now or (lambda: dt.datetime.now(dt.timezone.utc))
        self.book: dict[str, dict] = {}
        self.trade_rows: list[dict] = []
        self.gtt: dict[int, dict] = {}
        self.pos: dict[str, int] = {}
        self.n = 0
        self.max_held = 0
        self._q: dict[str, tuple[float, dict]] = {}
        self.sent: list[tuple] = []
        self.s = self                         # orders._http calls kite.s.request: here that is this object's own request()

    # ---------------------------------------------------------------- the real market, read only
    def quote(self, sym: str) -> dict | None:
        t = time.monotonic()
        got = self._q.get(sym)
        if got and t - got[0] < QUOTE_EVERY_S:
            return got[1]
        try:
            q = (self.real.get("/quote", {"i": f"NFO:{sym}"}) or {}).get(f"NFO:{sym}")
        except Exception:  # noqa: BLE001  the market unreadable: nothing fills or fires this look
            return None
        self._q[sym] = (t, q)
        return q

    def _side(self, sym: str, side: str) -> list[tuple[float, int]]:
        q = self.quote(sym) or {}
        return [(float(x.get("price") or 0), int(x.get("quantity") or 0)) for x in ((q.get("depth") or {}).get(side) or [])
                if float(x.get("price") or 0) > 0]

    def last(self, sym: str) -> float | None:
        q = self.quote(sym)
        return float(q["last_price"]) if q and q.get("last_price") else None

    @staticmethod
    def session_open(t: dt.datetime) -> bool:
        ti = t.astimezone(IST)
        return ti.weekday() < 5 and dt.time(9, 15) <= ti.time() < CLOSE

    # ---------------------------------------------------------------- fills and triggers, looked at on every call
    def _fill(self, o: dict, t: dt.datetime, price: float) -> None:
        qty = o["quantity"] - o["filled_quantity"]
        o["filled_quantity"] += qty
        o["average_price"] = price
        o["status"] = "COMPLETE"
        sym = o["tradingsymbol"]
        self.pos[sym] = self.pos.get(sym, 0) + (qty if o["transaction_type"] == "BUY" else -qty)
        self.max_held = max(self.max_held, self.pos[sym])
        self.trade_rows.append({"order_id": o["order_id"], "tradingsymbol": sym, "transaction_type": o["transaction_type"], "quantity": qty,
                                "average_price": price, "fill_timestamp": t.isoformat()})

    def _try(self, o: dict, t: dt.datetime) -> None:
        """A LIMIT order fills whole when the book's other side holds enough units at its price or better, at the best of them."""
        if o["status"] != "OPEN" or not self.session_open(t):
            return
        need = o["quantity"] - o["filled_quantity"]
        if o["transaction_type"] == "BUY":
            levels = [(p, q) for p, q in self._side(o["tradingsymbol"], "sell") if p <= o["price"]]
        else:
            levels = [(p, q) for p, q in self._side(o["tradingsymbol"], "buy") if p >= o["price"]]
        if levels and sum(q for _, q in levels) >= need:
            self._fill(o, t, levels[0][0])

    def tick(self) -> None:
        t = self.now()
        ti = t.astimezone(IST)
        for o in list(self.book.values()):
            if o["status"] == "AMO REQ RECEIVED" and ti.date().isoformat() > o["placed_day"] and ti.time() >= dt.time(9, 15):
                o["status"], o["open_day"] = "OPEN", ti.date().isoformat()
            if o["status"] == "OPEN" and o.get("ttl_until") and t >= o["ttl_until"]:
                o["status"] = "CANCELLED"
            if o["status"] == "OPEN" and (ti.date().isoformat() > o["open_day"] or ti.time() >= CLOSE):
                o["status"] = "CANCELLED"                       # a DAY order ends at the close, as Zerodha ends it
            self._try(o, t)
        for g in self.gtt.values():
            if g["status"] != "active" or not self.session_open(t):
                continue
            lp = self.last(g["tradingsymbol"])
            if lp is not None and lp <= g["trigger"]:
                g["status"] = "triggered"
                oid = self._new({"transaction_type": "SELL", "quantity": g["quantity"], "price": g["price"], "tradingsymbol": g["tradingsymbol"],
                                 "order_type": "LIMIT", "tag": None}, t, "regular")
                g["orders"] = [{"result": {"order_result": {"order_id": oid}}}]
                self._try(self.book[oid], t)

    def _new(self, d: dict, t: dt.datetime, variety: str) -> str:
        self.n += 1
        oid = f"P{self.n}"
        day = t.astimezone(IST).date().isoformat()
        o = {"order_id": oid, "status": "AMO REQ RECEIVED" if variety == "amo" else "OPEN", "filled_quantity": 0, "average_price": 0.0,
             "quantity": int(d.get("quantity")), "price": float(d.get("price")), "transaction_type": d.get("transaction_type"),
             "tradingsymbol": d.get("tradingsymbol"), "tag": d.get("tag"), "variety": variety, "placed_day": day, "open_day": day}
        if d.get("validity") == "TTL":
            o["ttl_until"] = t + dt.timedelta(minutes=int(d.get("validity_ttl") or 1))
        self.book[oid] = o
        return oid

    # ---------------------------------------------------------------- the API the live path uses
    def request(self, method, url, data=None, timeout=None):
        method, path, t = method.upper(), url.split("api.kite.trade", 1)[-1], self.now()
        self.tick()
        self.sent.append((method, path, dict(data or {}), t.isoformat()))
        if method == "POST" and path.startswith("/orders/"):
            oid = self._new(data, t, path.rsplit("/", 1)[-1])
            self._try(self.book[oid], t)
            return _Resp({"order_id": oid})
        if method in ("PUT", "DELETE") and path.startswith("/orders/"):
            o = self.book.get(path.rsplit("/", 1)[-1])
            if o is None or o["status"] not in ("OPEN", "AMO REQ RECEIVED"):
                return _Resp({}, 400)
            if method == "PUT":
                o["price"] = float(data["price"])
                self._try(o, t)
            else:
                o["status"] = "CANCELLED"
            return _Resp({"order_id": o["order_id"]})
        if method == "POST" and path == orders.GTT_PATH:
            cond, ords = json.loads(data["condition"]), json.loads(data["orders"])
            self.n += 1
            self.gtt[self.n] = {"id": self.n, "status": "active", "trigger": float(cond["trigger_values"][0]), "price": float(ords[0]["price"]),
                                "quantity": int(ords[0]["quantity"]), "tradingsymbol": cond["tradingsymbol"],
                                "condition": {"tradingsymbol": cond["tradingsymbol"]}}
            return _Resp({"trigger_id": self.n})
        if method == "DELETE" and path.startswith(orders.GTT_PATH + "/"):
            g = self.gtt.get(int(path.rsplit("/", 1)[-1]))
            if g is None or g["status"] != "active":
                return _Resp({}, 400)
            g["status"] = "deleted"
            return _Resp({"trigger_id": g["id"]})
        return _Resp({}, 400)

    def get(self, path, params=None, raw=False):
        self.tick()
        if path == orders.GTT_PATH:
            return [dict(g) for g in self.gtt.values()]
        if path.startswith("/orders/"):
            o = self.book.get(path.rsplit("/", 1)[-1])
            return [dict(o)] if o else []
        if path == "/quote":
            return self.real.get(path, params)
        raise NotPaper(f"the rehearsal reads only quotes from the real Zerodha, not {path}")

    def historical(self, token, interval, a, b):
        return self.real.historical(token, interval, a, b)

    def basket_margin(self, basket):
        return self.real.basket_margin(basket)

    def orders(self):
        self.tick()
        return [dict(o) for o in self.book.values()]

    def positions(self):
        self.tick()
        return {"net": [{"tradingsymbol": s, "quantity": q, "exchange": "NFO", "last_price": self.last(s)} for s, q in self.pos.items() if q]}

    def trades(self):
        self.tick()
        return list(self.trade_rows)


class _Resp:
    def __init__(self, data, status=200):
        self._data, self.status_code = data, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return {"status": "success", "data": self._data}


# ---------------------------------------------------------------- the night
def _paper_only(http):
    """The order road may carry a send only to a paper exchange."""
    def guarded(kite, req):
        if not isinstance(kite, Exchange) or kite.s is not kite:
            raise NotPaper(f"refused: {req.get('what')} would leave for a Kite that is not the rehearsal's paper exchange")
        return http(kite, req)
    guarded.paper_only = True
    return guarded


def arm(folder: Path) -> None:
    """In memory, in this process only: the switches on against the paper exchange, the stops' readers and the phone stood in."""
    folder, root = folder.expanduser().resolve(), REHEARSAL_ROOT.expanduser().resolve()
    if root not in folder.parents:
        raise NotPaper(f"a rehearsal folder must be under {root}, not {folder}")
    if switches.live_dir().resolve() in (folder, *folder.parents) and switches.live_dir().resolve() != root:
        raise NotPaper("a rehearsal never runs in the live folder")
    folder.mkdir(parents=True, exist_ok=True)
    os.environ["INDIA_LIVE_DIR"] = str(folder)
    if not getattr(orders._http, "paper_only", False):
        orders._http = _paper_only(orders._http)
    switches.PRESENCE = lambda: (True, "the rehearsal's own folder")
    switches._tell_phone = lambda why, by: "rehearsal: no phone"
    orders._watch = lambda is_open, p: "rehearsal: no off-Mac alarm"
    orders.enforce_block = lambda **kw: None
    orders.capital_money = lambda net, kite=None, day=None: (rules.OPTIONS_MONEY, None)
    switches.turn_off(by="Madhav")
    switches.LIVE_ORDERS = True
    switches.ENFORCE = True


def _decisions(day: str, path: Path) -> list[dict]:
    try:
        rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    except FileNotFoundError:
        return []
    return [d for d in rows if d.get("kind") == "decision" and str(d.get("date")) == day and d.get("choice")]


BUSY = "refused: this night's rehearsal is already running in another process"


class NightLock:
    """One process per night: an exclusive lock on <out>/<day>/rehearsal.lock, held for the process's whole night."""

    def __init__(self, folder: Path):
        self.path = folder / "rehearsal.lock"

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = self.path.open("a")
        try:
            fcntl.flock(self.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            self.fh.close()
            return None
        return self

    def __exit__(self, *a):
        if not self.fh.closed:
            fcntl.flock(self.fh, fcntl.LOCK_UN)
            self.fh.close()


def run(day: str, out: Path, real, clock=None, until: dt.time = END, decisions_path: Path | None = None, is_session=None,
        poll_s: float = POLL_S) -> dict:
    lock = NightLock(out / day)
    if lock.__enter__() is None:
        return {"day": day, "refused": BUSY}
    try:
        return _run(day, out, real, clock, until, decisions_path, is_session, poll_s)
    finally:
        lock.__exit__()


def _run(day: str, out: Path, real, clock, until: dt.time, decisions_path: Path | None, is_session, poll_s: float) -> dict:
    clock = clock or runner.RealClock()
    # a live folder of its own for each night, as the paper exchange is the night's own: a lot held to the next open stays with this
    # process until the morning, while the next night's job starts in its own folder. Live has one folder, so there the second runner
    # would be refused until the first ends (runner.Busy); the read says so whenever two nights overlap
    folder = out / day
    folder.mkdir(parents=True, exist_ok=True)
    arm(folder / "live_india")
    started = clock.now().isoformat()
    # 23 Dec 2026 (flag 572): the commit is read once, at the start. Nights overlap (a lot held to the next open), and the worktree may be
    # moved between them (outside 22:40-23:55): read again at the end, a night would name code it did not run
    commit = _commit()
    (folder / "rehearsal.json").write_text(json.dumps({"day": day, "running": True, "started_at": started, "commit": commit,
                                                       "nothing_sent_to_zerodha": True}, indent=1) + "\n")
    decisions_path = decisions_path or DATA / "paper" / "sp1" / "decisions.jsonl"
    ex = Exchange(real, now=clock.now)
    pages: list[dict] = []

    def page(text: str) -> None:
        pages.append({"at": clock.now().isoformat(), "text": text})
        with (folder / "pages.jsonl").open("a") as fh:
            fh.write(json.dumps(pages[-1]) + "\n")

    seen: dict[str, tuple[dt.datetime, rules.Plan, dict]] = {}
    results: list = []
    looked = False                                               # the night's preflight is rehearsed once, even with no decision
    if is_session is not None and not is_session(dt.date.fromisoformat(day)):
        res = {"day": day, "note": f"{day} is not a session: nothing to rehearse"}
    else:
        while (ti := clock.now().astimezone(IST)).date().isoformat() == day and ti.time() < until:
            new = False
            for d in _decisions(day, decisions_path):
                k = f"{d['index']} {d['point']}"
                if k in seen:
                    continue
                try:
                    ir = orders.index_reading(ex, d, orders.index_token(day, "NIFTY BANK" if d["index"] == "BANKNIFTY" else "NIFTY 50"))
                except Exception:  # noqa: BLE001
                    ir = {}
                plan = rules.plan_from_decision(d, or_range=ir.get("or_range"), entry_open=ir.get("entry_open"))
                if plan is None:
                    continue
                seen[k] = (dt.datetime.fromisoformat(d["decided_at"]), plan, d)
                new = True
            if not looked and clock.now().astimezone(IST).time() >= dt.time(9, 10):
                looked = True
                if not seen:
                    runner.night(ex, day, [], clock=clock, page=page, is_session=is_session)
            if new:
                out_n = runner.night(ex, day, [(a, p) for a, p, _ in seen.values()], clock=clock, page=page, is_session=is_session)
                results = out_n.get("results", results)
            clock.sleep(poll_s)
        res = {"day": day}
    res.update({"running": False, "started_at": started, "ended_at": clock.now().isoformat(),
                "made_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "commit": commit,
                "form": "rehearsal: the real runner, the real clock and the paper line's decisions; a paper exchange priced by GET",
                "decisions": [{"index": d["index"], "point": d["point"], "decided_at": d["decided_at"], "tradingsymbol": p.tradingsymbol,
                               "exit": p.exit, "quote": p.price} for _, p, d in seen.values()],
                "results": results, "journal": [r for r in runner.read_journal() if _of_day(r.get("at"), day)],
                "ledger": [r for r in orders.read_ledger() if str((r.get("decision") or {}).get("date") or day) == day], "sent": ex.sent,
                "kill_switch_on": switches.kill_on(),
                "fills": ex.trade_rows, "pages": pages,
                "end": truths(ex, tuple(int(p.lot) * rules.LOTS for _, p, _ in seen.values()) or (0,)), "nothing_sent_to_zerodha": True})
    (folder / "rehearsal.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    return res


def _of_day(at, day: str) -> bool:
    try:
        return dt.datetime.fromisoformat(str(at)).astimezone(IST).date().isoformat() >= day
    except ValueError:
        return False


def truths(ex: Exchange, lots: tuple = (0,)) -> dict:
    """The four truths at the night's end, as the storms read them."""
    led = orders.read_ledger()
    held = {s: q for s, q in ex.pos.items() if q}
    diffs = reconcile.differences(led, ex.trade_rows, {"net": [{"tradingsymbol": s, "quantity": q} for s, q in held.items()]},
                                  ex.get(orders.GTT_PATH), [dict(o) for o in ex.book.values()])
    naked = reconcile.unguarded(led, {"net": [{"tradingsymbol": s, "quantity": q} for s, q in held.items()]}, ex.get(orders.GTT_PATH),
                                [dict(o) for o in ex.book.values()])
    return {"never_short": all(q >= 0 for q in held.values()), "one_lot_at_most": ex.max_held <= max(lots),
            "no_lot_without_a_stop": not naked, "record_equals_paper_exchange": not diffs, "differences": diffs + naked}


def _commit() -> str:
    try:
        import subprocess
        return subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        return ""


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default=None)
    ap.add_argument("--out", default=str(REHEARSAL_ROOT))
    ap.add_argument("--until", default="15:35")
    ap.add_argument("--detach", action="store_true", help="start the night in a process of its own and return at once (the nightly job)")
    a = ap.parse_args(argv)
    day = a.day or dt.datetime.now(IST).date().isoformat()
    if a.detach:
        # its own session and process group: launchd's job ends at once and kills nothing of it, so a night still selling at the next
        # open never stops the next night's start
        child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "--day", day, "--out", a.out, "--until", a.until],
                                 cwd=str(ROOT), stdin=subprocess.DEVNULL, start_new_session=True)
        print(f"rehearsal {day}: started in its own process ({child.pid}); nothing is sent to Zerodha", flush=True)
        return 0
    from india import kite as kite_mod
    from india import morning
    res = run(day, Path(a.out).expanduser(), kite_mod.Kite(), until=dt.time.fromisoformat(a.until), is_session=morning.is_session)
    if res.get("refused"):
        print(f"rehearsal {day}: {res['refused']}", flush=True)
        return 0
    print(f"rehearsal {day}: {len(res.get('decisions', []))} decision(s), {len(res.get('fills', []))} paper fill(s), "
          f"{len(res.get('pages', []))} page(s); end: {json.dumps(res.get('end'))}; nothing sent to Zerodha")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
