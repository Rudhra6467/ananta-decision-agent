"""The seven Indian indices on Markets, and the numbers behind an index page (flag 460; Madhav in chat, Sat 12 Dec 2026: "Instead of zerodha
holdings, we show top Indian indices here. And these indices should be added to the top boxes as well"; ~13:50 Toronto, his answer: the four
boxes are Nifty 50, Sensex, Bank Nifty, India VIX; the list of seven adds Fin Nifty, Nifty IT and Nifty Midcap 100).

Read-only. The levels come from Kite's quote route and its daily candles, through jarvis/india/livesession.py's GET-only client; nothing is
written, and nothing goes into technicals.json (the live session reads that file). The four new indices were checked on Mon 14 Dec with one
read-only call each: the quote route and the daily candles answered for all four (NSE: NIFTY FIN SERVICE, NIFTY IT, NIFTY MIDCAP 100; BSE:
SENSEX). Their instrument tokens are Kite's (NSE INDICES rows of the day's instruments file; Sensex, BSE, has no file on the Mac and its
token answered the candle call).

  INDICES            slug, Kite key, name on the screen, quote symbol, instrument token
  quotes()           slug -> {last, prev_close, change_pct, live}; nothing for an index Kite did not answer for
  closes(slug)       the daily closes up to yesterday, [(day, close)], for the small line on a row
  levels(slug)       the 52-week high and low, the 50- and 200-day averages and the 14-day RSI, worked out from the daily candles
"""
from __future__ import annotations

import datetime as dt

INDICES = [
    ("nifty", "NIFTY 50", "Nifty 50", "NSE:NIFTY 50", 256265),
    ("sensex", "SENSEX", "Sensex", "BSE:SENSEX", 265),
    ("banknifty", "NIFTY BANK", "Bank Nifty", "NSE:NIFTY BANK", 260105),
    # plain words on every screen (jarvis/india/plain.py, Madhav 23 Oct) turn "India VIX" into "the fear gauge"; the box keeps that name
    ("vix", "INDIA VIX", "Fear gauge", "NSE:INDIA VIX", 264969),
    ("finnifty", "NIFTY FIN SERVICE", "Fin Nifty", "NSE:NIFTY FIN SERVICE", 257801),
    ("niftyit", "NIFTY IT", "Nifty IT", "NSE:NIFTY IT", 259849),
    ("midcap100", "NIFTY MIDCAP 100", "Nifty Midcap 100", "NSE:NIFTY MIDCAP 100", 256777),
]
BY = {s: {"slug": s, "key": k, "name": n, "sym": q, "token": t} for s, k, n, q, t in INDICES}
BY_KEY = {v["key"]: v for v in BY.values()}
BOXES = ("nifty", "sensex", "banknifty", "vix")          # Madhav's four boxes, in his order
NEW = ("sensex", "finnifty", "niftyit", "midcap100")        # read for the first time on 14 Dec
NOTE = "Levels from Zerodha's feed, read-only. A description, never a rule."


def register() -> None:
    """The candle route finds an index by its Kite key (livesession.INDEX_TOKENS); the three it had are unchanged."""
    from jarvis.india import livesession as L
    for v in BY.values():
        L.INDEX_TOKENS.setdefault(v["key"], v["token"])


def quotes(fetch=None) -> dict:
    """One quote call for the seven: slug -> {last, prev_close, change_pct, live}. An index Kite did not answer for is left out."""
    from jarvis.india import livesession as L
    q = L.quotes([v["sym"] for v in BY.values()], fetch)
    rows = q.get("rows") or {}
    out = {}
    for s, v in BY.items():
        r = rows.get(v["sym"]) or {}
        last, pc = r.get("last"), r.get("prev_close")
        if isinstance(last, (int, float)) and last:
            out[s] = {"last": float(last), "prev_close": pc, "change_pct": round(100 * (last / pc - 1), 2) if isinstance(pc, (int, float)) and pc else None,
                      "live": True}
    return out


def _bars(slug: str, days: int, upto: dt.date, fetch=None) -> list[list]:
    from jarvis.india import livesession as L
    register()
    return L.index_bars(BY[slug]["key"], "day", upto - dt.timedelta(days=days), upto, fetch=fetch)


def _day(b) -> str:
    from jarvis.india import livesession as L
    return dt.datetime.fromtimestamp(b[0], L.IST).date().isoformat()


def closes(slug: str, n: int = 30, fetch=None, today: dt.date | None = None) -> list[tuple[str, float]]:
    """The last n daily closes before today (kept an hour by the candle cache), oldest first."""
    from jarvis.india import livesession as L
    today = today or dt.datetime.now(L.IST).date()
    try:
        bars = _bars(slug, int(n * 1.6) + 10, today - dt.timedelta(days=1), fetch)
    except Exception:  # noqa: BLE001  no line is drawn, nothing is made up
        return []
    return [(_day(b), b[4]) for b in bars][-n:]


def day_change(slug: str, fetch=None) -> tuple[float | None, float | None, str | None]:
    """(last close, its change in %, its day) from the daily candles up to today: the day's move when the quote has rolled over and says 0."""
    from jarvis.india import livesession as L
    try:
        bars = _bars(slug, 12, dt.datetime.now(L.IST).date(), fetch)
    except Exception:  # noqa: BLE001
        return None, None, None
    if len(bars) < 2 or not bars[-2][4]:
        return None, None, None
    return bars[-1][4], round(100 * (bars[-1][4] / bars[-2][4] - 1), 2), _day(bars[-1])


def rsi(cl: list[float], n: int = 14) -> float | None:
    """Wilder's 14-day RSI on daily closes."""
    if len(cl) <= n:
        return None
    ch = [b - a for a, b in zip(cl, cl[1:])]
    up = sum(max(c, 0) for c in ch[:n]) / n
    dn = sum(max(-c, 0) for c in ch[:n]) / n
    for c in ch[n:]:
        up = (up * (n - 1) + max(c, 0)) / n
        dn = (dn * (n - 1) + max(-c, 0)) / n
    if dn == 0:
        return 100.0
    return round(100 - 100 / (1 + up / dn), 1)


def levels(slug: str, fetch=None, bars: list[list] | None = None) -> dict:
    """The index page's numbers from about 400 days of daily candles: last close and its day, the 52-week high and low (250 sessions), the
    50- and 200-day averages and the 14-day RSI. A number with too few candles behind it is left out."""
    from jarvis.india import livesession as L
    if bars is None:
        try:
            bars = _bars(slug, 400, dt.datetime.now(L.IST).date(), fetch)
        except Exception:  # noqa: BLE001
            return {}
    if not bars:
        return {}
    cl = [b[4] for b in bars]
    yr = bars[-250:]
    out = {"close": cl[-1], "as_of": _day(bars[-1]), "sessions": len(bars)}
    if len(bars) >= 240:
        out["high_52w"], out["low_52w"] = max(b[2] for b in yr), min(b[3] for b in yr)
    for k in (50, 200):
        if len(cl) >= k:
            out[f"sma{k}"] = round(sum(cl[-k:]) / k, 2)
    r = rsi(cl)
    if r is not None:
        out["rsi14"] = r
    return out
