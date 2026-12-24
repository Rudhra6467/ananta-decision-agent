"""The live options rules in code (design part 2; INDIA_LOCK.md, decisions of 25 Nov; pass_marks_v1.md go-live item 6).

Live only: the paper line (SP1 v2) stays exactly as frozen and keeps running beside it. The live path follows the paper line's decisions
and never makes its own; these rules only decide whether a paper decision is also traded with real money.
  - Rs 75,000 of options money.
  - The 1-lot premium at the decision must be Rs 37,500 or less, or the trade is skipped ("over the cap").
  - At most one options position held overnight: a second decision that would also be held overnight is skipped while one is held.
    As in pre-live test T1: a position held overnight is one entered today whose exit is the next open (NEXTOPEN); a position from
    yesterday leaves at today's open and does not block today's decisions.
  - Exactly 1 lot.
  - Before every entry, Kite's margin calculator (a calculation, never an order) must confirm the money covers it.
Pure functions, except margin_check, which asks the calculator through india/kite.py's own basket_margin.
"""
from __future__ import annotations

from dataclasses import dataclass, field

OPTIONS_MONEY = 75_000
PREMIUM_CAP = 37_500
LOTS = 1
OVERNIGHT_EXIT = "NEXTOPEN"
INDEX_STOP_EXITS = ("ATRSTOP", "ORSTOP")
SKIP_CAP = "skip: premium over Rs 37,500"
SKIP_OVERNIGHT = "skip: one overnight position already held"
SKIP_MONEY = "skip: the options money does not cover it"
SKIP_NO_CONTRACT = "skip: no option contract recorded"
# Flag 308 (Madhav, in the app, Fri 27 Nov 20:20 Toronto: yes): live options start with Bank Nifty only. Nifty failed its 20-session read
# (records india/registrations/reads/options_line_read_2026-11-27.md) and stays on paper, unchanged, to be read again at 40 sessions.
LIVE_INDEXES = ("BANKNIFTY",)
ALL_INDEXES = ("NIFTY", "BANKNIFTY")
SKIP_INDEX = "skip: this index stays on paper"
# 17 Dec 2026 (flag 450; Madhav in chat, 15 Dec: "Yes to all your recommendations"): the live code itself refuses to hold overnight
# an option that expires that day. Today only the paper line's contract choice (the nearest expiry strictly after the day) prevents it.
SKIP_EXPIRES_TODAY = "skip: the option expires today and would be held overnight"
# 17 Dec 2026 (flag 480): a time exit (T1130, T1515) has no stop on paper; its GTT backstop, there only for a Mac that misses the time,
# is set from the index level 1 x ATR(14) against the entry (the paper line's own next-open intraday stop distance), placed
# orders.BACKSTOP_WIDEN (1.25) times further away on the option, as the index-stop exits' backstops are.
TIME_BACKSTOP_ATR = 1.0
# 24 Dec 2026 (flag 578, found reading the second rehearsal night): the backstop sits where the option is worth its value with the index
# BACKSTOP_WIDEN_INDEX times as far as its stop (1.25 stops), widened on the index. The fix of 23 Dec (572) widened the rupee loss
# instead: 1.25 x a loss of 79% of the premium put the trigger near the value at two stops (Rs 7.25 under a Rs 368.55 put).
# orders.BACKSTOP_WIDEN is the same number (a test holds them together).
BACKSTOP_WIDEN_INDEX = 1.25
TIME_EXITS = ("T1130", "T1515")


@dataclass(frozen=True)
class Plan:
    """One paper decision, as the live path reads it."""
    date: str
    index: str
    point: str
    exit: str
    tradingsymbol: str
    lot: int
    price: float                      # the option's quote at the decision (rupees per unit)
    expiry: str | None = None
    extra: dict = field(default_factory=dict, compare=False, hash=False)

    @property
    def premium(self) -> float:
        return float(self.price) * int(self.lot) * LOTS

    @property
    def overnight(self) -> bool:
        return self.exit == OVERNIGHT_EXIT


def plan_from_decision(d: dict, or_range: tuple[float, float] | None = None, entry_open: float | None = None) -> Plan | None:
    """A paper decision row (paper/sp1/decisions.jsonl, kind 'decision' with a choice) as a Plan; None when it chose nothing.
    11 Dec 2026 (flag 430): the plan also carries what an index-stop exit needs (stop_inputs: the index entry, the index stop SP1 uses,
    the option's delta at the decision), so its GTT backstop can be set. or_range: the index's 09:15-09:29 low and high (ORSTOP only)."""
    c = d.get("choice") or {}
    if d.get("kind") != "decision" or not c:
        return None
    opt = (d.get("contracts") or {}).get("option") or {}
    sym, lot = opt.get("tradingsymbol"), opt.get("lot")
    q = (d.get("quotes_at_decision") or {}).get(f"NFO:{sym}") if sym else None
    return Plan(date=d["date"], index=d["index"], point=d["point"], exit=c.get("exit") or "", tradingsymbol=sym or "",
                lot=int(lot or 0), price=float(q or 0), expiry=opt.get("expiry"), extra=stop_inputs(d, or_range, entry_open))


# ---------------------------------------------------------------- flag 430: the stop and delta an index-stop exit needs
# 11 Dec 2026. The live path never learned the index stop or the option's delta, so it skipped every index-stop trade (9 of 28 Bank Nifty
# decisions since 26 Oct, the back-run of 10 Dec). They are read from the decision row itself, exactly as SP1 sets them (india/sp1.py
# outcomes): ATRSTOP at the entry -/+ 0.5 x the previous ATR(14); ORSTOP at the 09:15-09:29 range's low (long) or high (short); NEXTOPEN's
# intraday stop at the entry -/+ 1 x ATR. The entry is the open of the decision's entry bar, as the paper line scores it (the decision's
# own estimate only until that bar opens). The paper line is not touched: nothing it records or decides changes. The delta is Black-76
# on the decision's own quotes (the same-expiry future as the forward, as india/greeks.py does), from the option's quote; with any input
# missing it is left out and the exit stays "cannot be placed".
RATE = 0.065
IST_CLOSE = "15:30:00+05:30"


def _ncdf(x: float) -> float:
    import math
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def _black76(F: float, K: float, T: float, sig: float, call: bool) -> tuple[float, float]:
    """(price, delta) of a European option on a future (discounted at RATE)."""
    import math
    sd = sig * math.sqrt(T)
    d1 = (math.log(F / K) + 0.5 * sd * sd) / sd
    d2 = d1 - sd
    df = math.exp(-RATE * T)
    if call:
        return df * (F * _ncdf(d1) - K * _ncdf(d2)), df * _ncdf(d1)
    return df * (K * _ncdf(-d2) - F * _ncdf(-d1)), df * (_ncdf(d1) - 1.0)


def _implied_vol(price: float, F: float, K: float, T: float, call: bool) -> float | None:
    """The volatility implied by the option's own quote (bisection, as india/greeks.py); None when it cannot be solved."""
    try:
        price, F, K, T = float(price), float(F), float(K), float(T)
    except (TypeError, ValueError):
        return None
    if not (price > 0 and F > 0 and K > 0 and T > 0):
        return None
    lo, hi = 1e-4, 5.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if _black76(F, K, T, mid, call)[0] < price:
            lo = mid
        else:
            hi = mid
    iv = 0.5 * (lo + hi)
    if abs(_black76(F, K, T, iv, call)[0] - price) > max(0.05, 0.01 * price) or iv > 4.99 or iv < 1.1e-4:
        return None
    return iv


def option_delta(price: float, F: float, K: float, T: float, call: bool) -> float | None:
    """The delta implied by the option's own quote (bisection on the volatility, as india/greeks.py); None when it cannot be solved."""
    iv = _implied_vol(price, F, K, T, call)
    if iv is None:
        return None
    return round(_black76(float(F), float(K), float(T), iv, call)[1], 4)


STOP_WINDOW_YEARS = 6.25 / 24.0 / 365.0      # a stop or backstop lives at most one session: the option is valued a whole session later


def stop_share(price: float, F: float, K: float, T: float, call: bool, index_move: float) -> float | None:
    """23 Dec 2026 (flag 572, found reading the first rehearsal night): the option's value with the index at its stop, as a share of its
    value at the decision: the same implied volatility, the future moved by the index's move to the stop, and a whole session of time gone
    (so the estimate is never above what the option is worth there). The delta alone is a straight line: for an at-the-money option with a
    stop one ATR away it ran past zero, and the backstop fell to one price step (0.05) on 9 of 36 past paper trades, where it never fires.
    None when the volatility cannot be solved."""
    iv = _implied_vol(price, F, K, T, call)
    if iv is None:
        return None
    F2 = float(F) + float(index_move)
    if F2 <= 0:
        return None
    T2 = max(float(T) - STOP_WINDOW_YEARS, 0.5 / 24.0 / 365.0)
    return round(max(0.0, _black76(F2, float(K), T2, iv, call)[0]) / float(price), 4)


def _years_to_expiry(decided_at: str | None, expiry: str | None) -> float | None:
    import datetime as dt
    try:
        a = dt.datetime.fromisoformat(str(decided_at))
        b = dt.datetime.fromisoformat(f"{expiry}T{IST_CLOSE}")
    except (TypeError, ValueError):
        return None
    t = (b - a).total_seconds() / (365.0 * 86400.0)
    return t if t > 0 else None


def stop_inputs(d: dict, or_range: tuple[float, float] | None = None, entry_open: float | None = None) -> dict:
    """{'index_entry', 'entry_source', 'index_stop' (ATRSTOP, ORSTOP), 'intraday_stop' (NEXTOPEN), 'time_backstop_index' (T1130, T1515;
    flag 480), 'delta', 'stop_rule'} from a decision
    row; a key whose inputs are missing is left out, so orders.exit_route still says 'cannot be placed' rather than guess.
    SP1 measures its ATR stops from the open of the entry bar (D0: 09:16; D1: 09:30; D2: 09:45; D3: 10:15), which the paper scorer uses:
    entry_open is that open, read from the index's bars (orders.index_reading). Before that bar opens, the decision's own estimate stands
    in, and the plan says so ('entry_source'): the stop is read again once the entry bar has opened (the live day's sheet)."""
    c = d.get("choice") or {}
    x, dirc = c.get("exit"), c.get("dir")
    out: dict = {}
    try:
        entry = float(entry_open) if entry_open else float(d.get("entry_estimate"))
    except (TypeError, ValueError):
        entry = None
    try:
        atr = float((d.get("state") or {}).get("atr14_prev"))
        atr = atr if atr == atr and atr > 0 else None
    except (TypeError, ValueError):
        atr = None
    if dirc not in (1, -1) or not entry:
        return out
    out["index_entry"] = entry
    out["entry_source"] = "the entry bar's open, as SP1" if entry_open else "the decision's estimate (the entry bar not yet open)"
    if x == "ATRSTOP" and atr:
        out["index_stop"], out["stop_rule"] = round(entry - dirc * 0.5 * atr, 2), "entry -/+ 0.5 x ATR(14), as SP1"
    elif x == "ORSTOP" and or_range and all(v is not None for v in or_range):
        lo, hi = float(or_range[0]), float(or_range[1])
        out["index_stop"], out["stop_rule"] = (lo if dirc > 0 else hi), "the 09:15-09:29 range's low (long) or high (short), as SP1"
    elif x == OVERNIGHT_EXIT and atr:
        out["intraday_stop"], out["stop_rule"] = round(entry - dirc * 1.0 * atr, 2), "intraday: entry -/+ 1 x ATR(14), as SP1"
    elif x in TIME_EXITS and atr:
        out["time_backstop_index"] = round(entry - dirc * TIME_BACKSTOP_ATR * atr, 2)
        out["stop_rule"] = "no stop on paper (held to the time); the backstop only for a Mac that misses it: entry -/+ 1 x ATR(14) (flag 480)"
    opt = (d.get("contracts") or {}).get("option") or {}
    fut = ((d.get("contracts") or {}).get("future") or {}).get("tradingsymbol")
    quotes = d.get("quotes_at_decision") or {}
    F = quotes.get(f"NFO:{fut}") if fut else None
    p = quotes.get(f"NFO:{opt.get('tradingsymbol')}") if opt.get("tradingsymbol") else None
    T = _years_to_expiry(d.get("decided_at"), opt.get("expiry"))
    if opt.get("strike") and opt.get("type") in ("CE", "PE") and F and p and T:
        dl = option_delta(p, F, opt["strike"], T, opt["type"] == "CE")
        if dl is not None:
            out["delta"] = dl
        lvl = out.get("index_stop", out.get("intraday_stop", out.get("time_backstop_index")))
        if lvl is not None:                                # flag 572: the option valued at the stop, not a straight line from the delta
            sh = stop_share(p, F, opt["strike"], T, opt["type"] == "CE", float(lvl) - entry)
            if sh is not None:
                out["stop_share"] = sh
                wide = stop_share(p, F, opt["strike"], T, opt["type"] == "CE", (float(lvl) - entry) * BACKSTOP_WIDEN_INDEX)
                if wide is not None:                       # flag 578: the value 1.25 stops away, widened on the index
                    out["backstop_share"] = wide
    return out


def held_overnight(plan: Plan, held: list[Plan]) -> bool:
    """Is a position already going to be held overnight tonight? (entered today, exit at the next open)"""
    return any(h.overnight and h.date == plan.date for h in held)


def committed(plan: Plan, held: list[Plan]) -> float:
    """Premium already in open positions on the plan's day (yesterday's next-open position has left at today's open)."""
    return sum(h.premium for h in held if h.date == plan.date or not h.overnight)


SKIP_POSITIONS = "skip: Zerodha's positions could not be read"
HELD_POINT = "HELD"


def _index_of(sym: str) -> str:
    s = str(sym or "").upper()
    return "BANKNIFTY" if s.startswith("BANKNIFTY") else "NIFTY" if s.startswith("NIFTY") else s[:12] or "UNKNOWN"


def held_now(day: str, known: list[Plan], net: list[dict]) -> list[Plan]:
    """3 Dec 2026 (live-path review M5, flag 375): what is held is what Zerodha shows, not what the decision dates say.
    `known` is the live path's own entries; `net` is Zerodha's positions ('net', read by GET). The answer, for verdict() and margin_check():
      - every known entry of `day` is kept (held, or its order may still be working);
      - every option Zerodha shows held that no entry of `day` accounts for is added as held tonight, at its own quantity: a next-open sell
        that did not fill, or a 15:15 exit that failed, is still a position, so it blocks a second overnight position and uses money;
      - its premium is its average price times its units; with no price known it counts as all the options money (any doubt is a no);
      - a known entry of an earlier day that Zerodha no longer shows has left, and counts for nothing."""
    out = [h for h in known if h.date == day]
    mine = {h.tradingsymbol for h in out}
    by_sym = {}
    for r in net or []:
        if str(r.get("exchange") or "NFO").upper() != "NFO":
            continue
        q = int(r.get("quantity") or 0)
        if q:
            by_sym.setdefault(r.get("tradingsymbol"), {"qty": 0, "price": 0.0})
            by_sym[r.get("tradingsymbol")]["qty"] += abs(q)
            by_sym[r.get("tradingsymbol")]["price"] = max(by_sym[r.get("tradingsymbol")]["price"],
                                                          float(r.get("average_price") or r.get("buy_price") or 0))
    for sym, v in by_sym.items():
        if sym in mine:
            continue
        older = next((h for h in reversed(known) if h.tradingsymbol == sym), None)
        price = v["price"] or (older.price if older else 0.0)
        if not price:
            price = OPTIONS_MONEY / v["qty"]
        out.append(Plan(date=day, index=older.index if older else _index_of(sym), point=HELD_POINT, exit=OVERNIGHT_EXIT,
                        tradingsymbol=sym, lot=v["qty"], price=float(price), expiry=older.expiry if older else None))
    return out


def verdict(plan: Plan, held: list[Plan], money: float = OPTIONS_MONEY, indexes: tuple = LIVE_INDEXES) -> tuple[str, str]:
    """('trade', '') or ('skip', reason). First the index (flag 308), then T1's order: the contract, the cap, the overnight rule, the money.
    17 Dec 2026 (flag 450): before the cap, an option that expires today is never held overnight."""
    if plan.index not in indexes:
        return "skip", SKIP_INDEX
    if not plan.tradingsymbol or not plan.lot or not plan.price:
        return "skip", SKIP_NO_CONTRACT
    if plan.overnight and plan.expiry and str(plan.expiry)[:10] <= str(plan.date)[:10]:          # flag 450
        return "skip", SKIP_EXPIRES_TODAY
    if plan.premium > PREMIUM_CAP:
        return "skip", SKIP_CAP
    if plan.overnight and held_overnight(plan, held):
        return "skip", SKIP_OVERNIGHT
    if plan.premium + committed(plan, held) > money:
        return "skip", SKIP_MONEY
    return "trade", ""


def walk(plans: list[Plan], money: float = OPTIONS_MONEY, indexes: tuple = LIVE_INDEXES) -> list[tuple[Plan, str, str]]:
    """The rules over a run of decisions in time order; a skipped decision holds nothing. (T1's table, from code, with indexes=ALL_INDEXES.)"""
    held: list[Plan] = []
    out = []
    for p in plans:
        held = [h for h in held if h.date == p.date]          # earlier days' positions have left by this day's decisions
        v, why = verdict(p, held, money, indexes)
        if v == "trade":
            held.append(p)
        out.append((p, v, why))
    return out


def margin_order(plan: Plan) -> dict:
    """The one order the margin calculator is asked about: 1 lot, buy, NRML, LIMIT at the decision's quote."""
    return {"exchange": "NFO", "tradingsymbol": plan.tradingsymbol, "transaction_type": "BUY", "variety": "regular",
            "product": "NRML", "order_type": "LIMIT", "quantity": int(plan.lot) * LOTS, "price": float(plan.price)}


def margin_check(kite, plan: Plan, held: list[Plan], money: float = OPTIONS_MONEY) -> tuple[bool, str, float | None]:
    """Kite's margin calculator (india/kite.py basket_margin, a calculation) must say the money left covers the lot. Any doubt is a no."""
    try:
        d = kite.basket_margin([margin_order(plan)])
    except Exception as e:  # noqa: BLE001  no answer is a no
        return False, f"the margin calculator did not answer ({type(e).__name__})", None
    need = ((d or {}).get("final") or {}).get("total")
    if need is None:
        need = ((d or {}).get("initial") or {}).get("total")
    if need is None:
        return False, "the margin calculator gave no total", None
    left = money - committed(plan, held)
    if float(need) > left:
        return False, f"needs Rs {float(need):,.0f}, Rs {left:,.0f} left", float(need)
    return True, "covered", float(need)
