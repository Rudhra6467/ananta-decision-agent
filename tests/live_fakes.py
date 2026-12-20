"""A fake Kite for the live path's tests: it records every request and never reaches the network."""


class _Resp:
    def __init__(self, data, status=200):
        self._data, self.status_code = data, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return {"status": "success", "data": self._data}


class FakeSession:
    def __init__(self, kite):
        self.k = kite

    def request(self, method, url, **kw):
        self.k.sent.append((method.upper(), url, kw.get("data")))
        n = len(self.k.sent)
        if self.k.lose_answers:                            # 2 Dec (review H2): Zerodha takes it, but the answer is lost
            self.k.lose_answers -= 1
            if "/gtt" in url and method.upper() == "POST":
                self.k._gtts.append({"id": 900 + n, "status": "active", "condition": {"tradingsymbol": "BANKNIFTY26DEC63400CE"}})
            elif method.upper() == "POST":
                self.k._orders.append({"order_id": f"O{n}", "tag": (kw.get("data") or {}).get("tag"), "status": "OPEN"})
            raise TimeoutError("read timed out")
        if self.k.fail_sends:
            self.k.fail_sends -= 1
            return _Resp({}, 500)
        return _Resp({"trigger_id": 900 + n} if "/gtt" in url else {"order_id": f"O{n}"})

    def _refuse(self, *a, **k):
        raise AssertionError(f"the live path used the session directly: {a}")

    get = post = put = delete = patch = _refuse


class FakeKite:
    def __init__(self, margin=30_000.0, fail_sends=0, lose_answers=0, held=0):
        self.sent, self.calc, self.gets = [], [], []
        self.margin, self.fail_sends, self.lose_answers = margin, fail_sends, lose_answers
        self.s = FakeSession(self)
        self._trades, self._positions, self._gtts, self._orders = [], {"net": []}, [], []
        if held:                                           # 20 Dec (flag 518): a test of an exit starts from a lot Zerodha shows held
            self._positions = {"net": [{"tradingsymbol": "BANKNIFTY26DEC63400CE", "quantity": held, "exchange": "NFO"}]}
        self._history = {}                                 # order id -> its history; a cancelled AMO unless a test says otherwise
        self.reads_fail = False
        self.ask = 1000.0                                  # the book's best ask (the tests' plans are priced at 1000); None: an empty book

    def basket_margin(self, orders):
        self.calc.append(orders)
        return {"initial": {"total": self.margin}, "final": {"total": self.margin}}

    def get(self, path, params=None, raw=False):
        self.gets.append(path)
        if self.reads_fail:
            raise ConnectionError("no answer")
        if path == "/gtt/triggers":
            return self._gtts
        if path.startswith("/orders/"):
            return self._history.get(path.rsplit("/", 1)[-1], [{"status": "CANCELLED", "filled_quantity": 0}])
        if path == "/quote":                               # 15 Dec (flags 441, 478): the book's ask read before an entry
            key = (params or {}).get("i")
            return {key: {"depth": {"sell": [{"price": self.ask, "quantity": 300}] if self.ask else [], "buy": []}}}
        return []

    def trades(self):
        self.gets.append("/trades")
        return self._trades

    def positions(self):
        self.gets.append("/portfolio/positions")
        return self._positions

    def orders(self):
        self.gets.append("/orders")
        if self.reads_fail:
            raise ConnectionError("no answer")
        return self._orders


def sent_by_us(order_ids=(), trigger_ids=()):
    """7 Dec 2026 (flag 379): the live path cancels or deletes only what its own ledger sent. A test that starts from an order or a
    trigger placed earlier writes that earlier send's 'after' line first, as the real day would have."""
    from india import orders
    for o in order_ids:
        orders._ledger({"step": "after", "ok": True, "sent": True, "what": "earlier", "answer": {"order_id": str(o)}})
    for g in trigger_ids:
        orders._ledger({"step": "after", "ok": True, "sent": True, "what": "earlier", "answer": {"trigger_id": int(g)}})
