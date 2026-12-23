"""A stand-in Zerodha for the runner's storm drives (flag 510; live_path_design_v1.md part 8). Built 21 Dec 2026.

It keeps what the real one keeps, so a whole made-up night can be driven through the real runner: orders (LIMIT, TTL entries, AMOs sent
at 09:15 IST, changes in place, cancels), positions, trades, GTT triggers that fire on the option's own last price and sell without asking
what is held (as Zerodha's do), the option's book and Bank Nifty's minute candles. Time is a made-up clock that the runner's sleeps move on;
the market moves each made-up minute. Troubles are put in by switches on the object. It never reaches the network.

The four truths the storms check after each night (truths()): never short; never more than one lot; never an open lot without a stop at
Zerodha or a page to Madhav; the record (the orders ledger) equal to Zerodha (india.live.reconcile.differences)."""
from __future__ import annotations

import datetime as dt
import math

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SYM = "BANKNIFTY26DEC63400CE"
LOT = 30
TICK = 0.05


def _tick(x: float) -> float:
    return round(max(TICK, math.floor(round(x / TICK, 6)) * TICK), 2)


class Clock:
    """The made-up clock. now() is aware UTC; sleep(s) moves it on minute by minute, letting Zerodha's side act at each step. naps: a list of
    (start, minutes): the first sleep that reaches `start` loses `minutes` more (the Mac asleep), while the market and Zerodha go on."""

    def __init__(self, start: dt.datetime, z: "Zerodha"):
        self.t, self.z, self.naps, self.back = start, z, [], []

    def now(self) -> dt.datetime:
        return self.t

    def sleep(self, s: float) -> None:
        end = self.t + dt.timedelta(seconds=max(0.0, float(s)))
        for i, (start, minutes) in enumerate(list(self.naps)):
            if start <= end:
                end = max(end, start) + dt.timedelta(minutes=minutes)
                self.naps.pop(i)
                break
        while self.t < end:
            self.t = min(end, self.t + dt.timedelta(seconds=30))
            self.z.tick(self.t)


class Zerodha:
    def __init__(self, day: str, path, nxt: str, gap: float = 0.0, delta: float = 0.5, entry_index: float = 63400.0, base: float = 900.0):
        """path(m) -> Bank Nifty's level at minute m from 09:15 IST of `day` (0..374); the next session `nxt` opens at the last level
        plus `gap` and stays there. The option is priced off the index by `delta` around (entry_index, base)."""
        self.day, self.nxt, self.path, self.gap = day, nxt, path, gap
        self.delta, self.entry_index, self.base = delta, entry_index, base
        self.book: dict[str, dict] = {}       # the order book, by order id
        self.trade_rows: list[dict] = []
        self.gtt: dict[int, dict] = {}
        self.pos = 0
        self.n = 0
        self.now = dt.datetime.combine(dt.date.fromisoformat(day), dt.time(9, 0), tzinfo=IST)
        self.sent: list[tuple] = []
        self.s = self
        self.page_count = 0
        # troubles
        self.lose_answers = 0          # the next n sends reach Zerodha but their answers are lost
        self.reads_down: list[tuple] = []  # (from, to) aware times when every read fails
        self.missing_minutes: set = set()  # minutes Kite's candles leave out
        self.no_bid_until: dt.datetime | None = None   # the option's book has no bid (an exit cannot fill) until then
        self.part_fill = False         # the next sell fills half, then the rest a look later
        self.signin_dead_from: dt.datetime | None = None
        self.max_held = 0

    # ---------------------------------------------------------------- the market
    def minute(self, t: dt.datetime) -> int:
        ti = t.astimezone(IST)
        return (ti.date() - dt.date.fromisoformat(self.day)).days * 10_000 + ti.hour * 60 + ti.minute - 555

    def index(self, t: dt.datetime) -> float:
        ti = t.astimezone(IST)
        if ti.date().isoformat() >= self.nxt:
            return float(self.path(374)) + self.gap
        m = max(0, min(374, ti.hour * 60 + ti.minute - 555))
        return float(self.path(m))

    def option(self, t: dt.datetime) -> float:
        return _tick(self.base + self.delta * (self.index(t) - self.entry_index))

    def session_open(self, t: dt.datetime) -> bool:
        ti = t.astimezone(IST)
        return ti.date().isoformat() in (self.day, self.nxt) and dt.time(9, 15) <= ti.time() < dt.time(15, 30)

    def bid(self, t: dt.datetime) -> float | None:
        if self.no_bid_until is not None and t < self.no_bid_until:
            return None
        return _tick(self.option(t) - 0.5)

    def ask(self, t: dt.datetime) -> float:
        return _tick(self.option(t) + 0.5)

    # ---------------------------------------------------------------- Zerodha's side, each made-up step
    def _fill(self, o: dict, t: dt.datetime, qty: int, price: float) -> None:
        o["filled_quantity"] += qty
        o["average_price"] = price
        self.pos += qty if o["transaction_type"] == "BUY" else -qty
        self.max_held = max(self.max_held, self.pos)
        self.trade_rows.append({"order_id": o["order_id"], "tradingsymbol": o["tradingsymbol"], "transaction_type": o["transaction_type"],
                                "quantity": qty, "average_price": price, "fill_timestamp": t.isoformat()})
        if o["filled_quantity"] >= o["quantity"]:
            o["status"] = "COMPLETE"

    def _try(self, o: dict, t: dt.datetime) -> None:
        if o["status"] not in ("OPEN",) or not self.session_open(t):
            return
        if o["transaction_type"] == "BUY":
            if self.ask(t) <= o["price"]:
                self._fill(o, t, o["quantity"] - o["filled_quantity"], self.ask(t))
            return
        b = self.bid(t)
        if b is None or b < o["price"]:
            return
        left = o["quantity"] - o["filled_quantity"]
        if self.part_fill and left > 1:
            self.part_fill = False
            self._fill(o, t, left // 2, b)
            return
        self._fill(o, t, left, b)

    def tick(self, t: dt.datetime) -> None:
        self.now = t
        ti = t.astimezone(IST)
        for o in self.book.values():
            if o["status"] == "AMO REQ RECEIVED" and ti.date().isoformat() >= self.nxt and ti.time() >= dt.time(9, 15):
                o["status"] = "OPEN"
            if o["status"] == "OPEN" and o.get("ttl_until") and t >= o["ttl_until"] and o["filled_quantity"] < o["quantity"]:
                o["status"] = "CANCELLED"
            # 22 Dec 2026 (flag 556): as Zerodha does, an open DAY order (a resting exit, a fired backstop's sell) ends at the close
            if o["status"] == "OPEN" and o.get("validity", "DAY") == "DAY" and ti.time() >= dt.time(15, 30) and o["filled_quantity"] < o["quantity"]:
                o["status"] = "CANCELLED"
            self._try(o, t)
        last = self.option(t)
        for g in self.gtt.values():
            if g["status"] == "active" and self.session_open(t) and last <= g["trigger"]:
                g["status"] = "triggered"
                oid = self._new_order({"transaction_type": "SELL", "quantity": g["quantity"], "price": g["price"], "tradingsymbol": SYM,
                                       "order_type": "LIMIT", "tag": None}, t, variety="regular")
                g["orders"] = [{"result": {"order_result": {"order_id": oid}}}]
                self._try(self.book[oid], t)

    def _new_order(self, d: dict, t: dt.datetime, variety: str) -> str:
        self.n += 1
        oid = f"Z{self.n}"
        o = {"order_id": oid, "status": "AMO REQ RECEIVED" if variety == "amo" else "OPEN", "filled_quantity": 0, "average_price": 0.0,
             "quantity": int(d.get("quantity")), "price": float(d.get("price")), "transaction_type": d.get("transaction_type"),
             "tradingsymbol": d.get("tradingsymbol"), "tag": d.get("tag"), "variety": variety, "validity": d.get("validity") or "DAY"}
        if d.get("validity") == "TTL":
            o["ttl_until"] = t + dt.timedelta(minutes=int(d.get("validity_ttl") or 1))
        self.book[oid] = o
        return oid

    # ---------------------------------------------------------------- the API the live path uses
    def _down(self) -> bool:
        if self.signin_dead_from is not None and self.now >= self.signin_dead_from:
            return True
        return any(a <= self.now < b for a, b in self.reads_down)

    def request(self, method, url, data=None, timeout=None):
        method = method.upper()
        path = url.split("api.kite.trade", 1)[-1]
        self.sent.append((method, path, dict(data or {}), self.now))
        if self._down():
            raise ConnectionError("no answer")
        t = self.now
        if method == "POST" and path.startswith("/orders/"):
            oid = self._new_order(data, t, path.rsplit("/", 1)[-1])
            self._try(self.book[oid], t)
            ans = {"order_id": oid}
        elif method == "PUT" and path.startswith("/orders/"):
            o = self.book.get(path.rsplit("/", 1)[-1])
            if o is None or o["status"] not in ("OPEN", "AMO REQ RECEIVED"):
                return _Resp({}, 400)
            o["price"] = float(data["price"])
            self._try(o, t)
            ans = {"order_id": o["order_id"]}
        elif method == "DELETE" and path.startswith("/orders/"):
            o = self.book.get(path.rsplit("/", 1)[-1])
            if o is None or o["status"] not in ("OPEN", "AMO REQ RECEIVED"):
                return _Resp({}, 400)
            o["status"] = "CANCELLED"
            ans = {"order_id": o["order_id"]}
        elif method == "POST" and path == "/gtt/triggers":
            import json
            cond, ords = json.loads(data["condition"]), json.loads(data["orders"])
            self.n += 1
            self.gtt[self.n] = {"id": self.n, "status": "active", "trigger": float(cond["trigger_values"][0]), "price": float(ords[0]["price"]),
                                "quantity": int(ords[0]["quantity"]),
                                # 23 Dec 2026 (flag 572): the condition as Kite gives it back, trigger and price at placing included
                                "condition": {"tradingsymbol": cond["tradingsymbol"], "trigger_values": list(cond.get("trigger_values") or []),
                                              "last_price": cond.get("last_price")}}
            ans = {"trigger_id": self.n}
        elif method == "DELETE" and path.startswith("/gtt/triggers/"):
            g = self.gtt.get(int(path.rsplit("/", 1)[-1]))
            if g is None or g["status"] != "active":
                return _Resp({}, 400)
            g["status"] = "deleted"
            ans = {"trigger_id": g["id"]}
        else:
            return _Resp({}, 400)
        if self.lose_answers:
            self.lose_answers -= 1
            raise TimeoutError("read timed out")
        return _Resp(ans)

    def get(self, path, params=None, raw=False):
        if self._down():
            raise ConnectionError("no answer")
        if path == "/gtt/triggers":
            return [dict(g) for g in self.gtt.values()]
        if path.startswith("/orders/"):
            o = self.book.get(path.rsplit("/", 1)[-1])
            return [dict(o)] if o else []
        if path == "/quote":
            key = (params or {}).get("i")
            b = self.bid(self.now)
            return {key: {"last_price": self.option(self.now), "depth": {"buy": [{"price": b, "quantity": 300}] if b else [],
                                                                         "sell": [{"price": self.ask(self.now), "quantity": 300}]}}}
        return []

    def historical(self, token, interval, a, b):
        if self._down():
            raise ConnectionError("no answer")
        rows = []
        ti = self.now.astimezone(IST)
        if a.isoformat() != self.day:
            return rows
        upto = 375 if ti.date().isoformat() > self.day else ti.hour * 60 + ti.minute - 555
        for m in range(0, max(0, min(375, upto))):
            if m in self.missing_minutes:
                continue
            lv = float(self.path(m))
            hh, mm = divmod(555 + m, 60)
            rows.append([f"{self.day} {hh:02d}:{mm:02d}:00+05:30", lv, lv + 5, lv - 5, lv, 0])
        return rows

    def orders(self):
        if self._down():
            raise ConnectionError("no answer")
        return [dict(o) for o in self.book.values()]

    def positions(self):
        if self._down():
            raise ConnectionError("no answer")
        return {"net": [{"tradingsymbol": SYM, "quantity": self.pos, "exchange": "NFO"}] if self.pos else []}

    def trades(self):
        if self._down():
            raise ConnectionError("no answer")
        return list(self.trade_rows)

    def basket_margin(self, orders):
        return {"initial": {"total": 30_000.0}, "final": {"total": 30_000.0}}


class _Resp:
    def __init__(self, data, status=200):
        self._data, self.status_code = data, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return {"status": "success", "data": self._data}
