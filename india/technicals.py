"""The India technicals panel: the basic indicators, computed from Ananta's own daily data, as of the last close (26 Oct 2026).

Madhav, 26 Oct: "clear gap is moving-average crossovers, like the 50-day crossing the 200-day. If Ananta doesn't know that, it probably has
trouble with other basic technical indicators too, such as RSI, MACD, support and resistance, and volume signals. It may also have no live
price data underneath, so it can't say whether a crossover has actually happened."

  python -m india.technicals run      build manifests/technicals.json (the panel) and print one line per name
  python -m india.technicals show     print the panel as plain lines

For NIFTY 50, NIFTY BANK, every stock in the account (paper/account/view.json) and the next session's picks (paper/decisions/<day>.json), as of
the last daily close it has (the date is always stated; nothing intraday):
  close; the 20-, 50- and 200-day simple averages and the distance from each; the 50/200 and 20/50 cross state with the date of the last cross
  and how many sessions ago (a "golden cross" is the 50-day moving above the 200-day, a "death cross" below); RSI(14) (Wilder) and its zone;
  MACD(12,26,9) line, signal, histogram and the date of the last signal-line cross; the 52-week high and low and the distance; support and
  resistance as the nearest swing low below and swing high above the close (a pivot with 5 sessions each side, last 60 sessions) plus the
  round levels; volume against its 20-day average (stocks; Kite reports 0 volume for indices, so it is not available there).
Data: indices through the logged sealed purpose paper_context (india/sealed.read_index, as the day plan and the daily call read them); stocks
through the paper engine's adjusted loader (india/paper.load_adjusted, purpose paper_lookback). Both cap the window at 460 calendar days, so a
cross older than about 115 sessions (the span on which a 200-day average exists) is reported as "no cross since <date>", never guessed.
knowledge(): what Ananta has TESTED about each indicator family, from the registry's latest verdicts and the teacher cards, read fresh each time.
Description only: nothing here trades, and no indicator below is a rule unless the registry says it passed.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from india import paths

RULES = "technicals-v1-2026-10-26"
INDICES = ["NIFTY 50", "NIFTY BANK"]
LOOKBACK_DAYS = 455            # inside the sealed readers' 460-day cap
PIVOT = 5                      # a swing high/low needs this many sessions on each side
SR_WINDOW = 60                 # swing points are looked for in the last 60 sessions
REFRESH_HOURS = 6


def _out() -> Path:
    return paths.manifest_dir() / "technicals.json"


# ------------------------------------------------------------------------------------------------------------------------------ the maths

def sma(x: pd.Series, n: int) -> pd.Series:
    return x.rolling(n, min_periods=n).mean()


def rsi_wilder(close: pd.Series, n: int = 14) -> pd.Series:
    """Wilder's RSI: the first average gain/loss is the simple mean of the first n changes, then each is (prev * (n-1) + now) / n."""
    c = close.astype(float).values
    out = np.full(len(c), np.nan)
    if len(c) <= n:
        return pd.Series(out, index=close.index)
    d = np.diff(c)
    g, l = np.where(d > 0, d, 0.0), np.where(d < 0, -d, 0.0)
    ag, al = g[:n].mean(), l[:n].mean()
    out[n] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    for i in range(n, len(d)):
        ag = (ag * (n - 1) + g[i]) / n
        al = (al * (n - 1) + l[i]) / n
        out[i + 1] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return pd.Series(out, index=close.index)


def macd(close: pd.Series, fast: int = 12, slow: int = 26, sig: int = 9) -> tuple[pd.Series, pd.Series, pd.Series]:
    c = close.astype(float)
    line = c.ewm(span=fast, adjust=False).mean() - c.ewm(span=slow, adjust=False).mean()
    signal = line.ewm(span=sig, adjust=False).mean()
    line.iloc[: slow - 1] = np.nan                 # not defined before the slow average has its window
    signal.iloc[: slow + sig - 2] = np.nan
    return line, signal, line - signal


def last_cross(a: pd.Series, b: pd.Series, dates: pd.Series) -> dict:
    """Where a stands against b on the last row, and the last day a crossed b (a sign change of a - b) inside the rows where both exist."""
    d = (a - b)
    ok = d.notna().values
    if not ok.any():
        return {"state": None, "last_cross": None, "direction": None, "sessions_ago": None, "searched_from": None}
    idx = np.flatnonzero(ok)
    s = np.sign(d.values[idx])
    state = "above" if s[-1] > 0 else ("below" if s[-1] < 0 else "equal")
    ch = np.flatnonzero((s[1:] != s[:-1]) & (s[1:] != 0))
    first = str(pd.Timestamp(dates.iloc[idx[0]]).date())
    if not len(ch):
        return {"state": state, "last_cross": None, "direction": None, "sessions_ago": None, "searched_from": first}
    k = idx[ch[-1] + 1]
    return {"state": state, "last_cross": str(pd.Timestamp(dates.iloc[k]).date()), "direction": "up" if s[ch[-1] + 1] > 0 else "down",
            "sessions_ago": int(len(d) - 1 - k), "searched_from": first}


def swings(high: pd.Series, low: pd.Series, k: int = PIVOT, window: int = SR_WINDOW) -> tuple[list[tuple[int, float]], list[tuple[int, float]]]:
    """Swing highs and lows: a bar whose high (low) is the highest (lowest) of the k bars on each side, in the last `window` bars."""
    h, l = high.astype(float).values, low.astype(float).values
    n = len(h)
    hi, lo = [], []
    for i in range(max(k, n - window), n - k):
        if h[i] == max(h[i - k:i + k + 1]):
            hi.append((i, float(h[i])))
        if l[i] == min(l[i - k:i + k + 1]):
            lo.append((i, float(l[i])))
    return hi, lo


def round_step(price: float) -> float:
    for lim, step in ((50, 1), (100, 5), (250, 10), (1000, 50), (2500, 100), (10000, 250), (25000, 500), (60000, 1000)):
        if price < lim:
            return float(step)
    return 2000.0


def _rsi_zone(r: float | None) -> str | None:
    if r is None or r != r:
        return None
    return "overbought, over 70" if r > 70 else "oversold, under 30" if r < 30 else "neutral, leaning strong" if r >= 55 else "neutral, leaning weak" if r <= 45 else "neutral"


def _f(x, nd=2):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else round(float(x), nd)


def panel(name: str, df: pd.DataFrame, kind: str) -> dict:
    """One name's panel from daily rows (date, open, high, low, close, volume), oldest first. kind: index | stock."""
    df = df.dropna(subset=["close"]).sort_values("date").reset_index(drop=True)
    if len(df) < 30:
        return {"name": name, "kind": kind, "status": "too_short", "sessions": len(df), "words": f"{name}: only {len(df)} sessions of history, too few for the indicators."}
    c, dates = df["close"].astype(float), pd.to_datetime(df["date"])
    hi = df["high"].astype(float) if kind == "stock" else c
    lo = df["low"].astype(float) if kind == "stock" else c
    s20, s50, s200 = sma(c, 20), sma(c, 50), sma(c, 200)
    last = c.iloc[-1]
    rsi = rsi_wilder(c)
    ml, ms, mh = macd(c)
    x50_200, x20_50 = last_cross(s50, s200, dates), last_cross(s20, s50, dates)
    mx = last_cross(ml, ms, dates)
    w = min(250, len(df))
    h52, l52 = float(hi.tail(w).max()), float(lo.tail(w).min())
    sh, sl = swings(hi, lo)
    res = sorted([(v, i) for i, v in sh if v > last], key=lambda t: t[0])
    sup = sorted([(v, i) for i, v in sl if v < last], key=lambda t: -t[0])
    step = round_step(last)
    vol = None
    if kind == "stock" and "volume" in df and df["volume"].tail(21).gt(0).sum() >= 15:
        v20 = float(df["volume"].iloc[-21:-1].mean())
        vol = {"last": int(df["volume"].iloc[-1]), "avg20": int(v20), "ratio": _f(df["volume"].iloc[-1] / v20) if v20 else None}
    jumps = (c.pct_change().abs() > 0.35)
    jump = [str(pd.Timestamp(dates[i]).date()) for i in np.flatnonzero(jumps.values)][-1:] if kind == "stock" else []
    p = {"name": name, "kind": kind, "status": "ok", "as_of": str(dates.iloc[-1].date()), "sessions": len(df), "close": _f(last),
         "prev_close": _f(c.iloc[-2]), "change_1d": _f(last / c.iloc[-2] - 1, 4),
         "sma": {"20": _f(s20.iloc[-1]), "50": _f(s50.iloc[-1]), "200": _f(s200.iloc[-1])},
         "vs_sma": {k: _f(last / v.iloc[-1] - 1, 4) if v.iloc[-1] == v.iloc[-1] else None for k, v in (("20", s20), ("50", s50), ("200", s200))},
         "cross_50_200": {**x50_200, "name": ("golden cross (50-day above 200-day)" if x50_200["state"] == "above" else "death cross (50-day below 200-day)" if x50_200["state"] == "below" else None)},
         "cross_20_50": x20_50,
         "rsi14": _f(rsi.iloc[-1], 1), "rsi_zone": _rsi_zone(rsi.iloc[-1]),
         "macd": {"line": _f(ml.iloc[-1]), "signal": _f(ms.iloc[-1]), "hist": _f(mh.iloc[-1]), "state": mx["state"], "last_signal_cross": mx["last_cross"],
                  "cross_direction": mx["direction"], "sessions_ago": mx["sessions_ago"]},
         "high_52w": _f(h52), "low_52w": _f(l52), "vs_high_52w": _f(last / h52 - 1, 4), "vs_low_52w": _f(last / l52 - 1, 4), "window_52w_sessions": w,
         "support": {"swing_low": _f(sup[0][0]) if sup else None, "swing_low_date": str(dates[sup[0][1]].date()) if sup else None,
                     "round": _f(math.floor(last / step) * step)},
         "resistance": {"swing_high": _f(res[0][0]) if res else None, "swing_high_date": str(dates[res[0][1]].date()) if res else None,
                        "round": _f(math.ceil(last / step) * step if last % step else last + step)},
         "sr_basis": ("daily closes (index highs and lows are not in the reader)" if kind == "index" else "daily highs and lows") + f", pivots of {PIVOT} sessions each side in the last {SR_WINDOW}",
         "volume": vol if kind == "stock" else {"note": "not available: Kite reports 0 volume for indices"},
         "big_jump": jump[0] if jump else None,
         # 30 Oct (Phase 4.5): the last 120 closes and the swing levels around the price, so the app can draw the chart with its support and
         # resistance zones on request (display only; the same pivots as above)
         "chart": {"dates": [str(d.date()) for d in dates.tail(120)], "closes": [_f(x) for x in c.tail(120)],
                   "sma50": [_f(x) if x == x else None for x in s50.tail(120)], "sma200": [_f(x) if x == x else None for x in s200.tail(120)],
                   "support": [_f(v) for v, _i in sup[:3]], "resistance": [_f(v) for v, _i in res[:3]],
                   "zone_width": _f(step / 2), "basis": "daily closes; a zone is a swing level plus or minus half a round step"}}
    p["words"] = words(p)
    return p


def _dw(d: str | None) -> str:
    try:
        return dt.date.fromisoformat(str(d)[:10]).strftime("%a %-d %b")
    except (TypeError, ValueError):
        return str(d)


def _pc(x) -> str:
    return "n/a" if x is None else f"{x * 100:+.1f}%"


def words(p: dict) -> str:
    """One plain line a person can say aloud."""
    if p.get("status") != "ok":
        return p.get("words", "")
    vs = p["vs_sma"]
    above = [k for k in ("20", "50", "200") if vs.get(k) is not None and vs[k] > 0]
    below = [k for k in ("20", "50", "200") if vs.get(k) is not None and vs[k] < 0]
    pos = ("above its " + ", ".join(above) + "-day averages" if above and not below else "below its " + ", ".join(below) + "-day averages" if below and not above
           else f"above its {', '.join(above)}-day and below its {', '.join(below)}-day averages")
    x = p["cross_50_200"]
    if x["state"] is None:
        xs = "too little history for a 200-day average"
    elif x["last_cross"] and ((x["direction"] == "up" and "200" in below and "50" in below) or (x["direction"] != "up" and "200" in above and "50" in above)):
        # 12 Nov 2026 (the keen outside audit, G-23): "in an uptrend" beside "a death cross" 162 sessions old read as two calls on one index.
        # When the price has gone the other side of both averages, the old cross is said as what is still true, without its name.
        xs = (f"the 50-day is still {'above' if x['direction'] == 'up' else 'below'} the 200-day (it crossed on {_dw(x['last_cross'])}, "
              f"{x['sessions_ago']} sessions ago), though the price is now {'below' if x['direction'] == 'up' else 'above'} both")
    elif x["last_cross"]:
        xs = (f"the 50-day crossed {'above' if x['direction'] == 'up' else 'below'} the 200-day on {_dw(x['last_cross'])} ({x['sessions_ago']} sessions ago: "
              f"a {'golden' if x['direction'] == 'up' else 'death'} cross)")
    else:
        xs = f"the 50-day has been {x['state']} the 200-day with no cross since {_dw(x['searched_from'])}"
    m = p["macd"]
    ms = (f"MACD {'above' if m['state'] == 'above' else 'below'} its signal" + (f" since {_dw(m['last_signal_cross'])}" if m.get("last_signal_cross") else "")) if m.get("state") else "MACD n/a"
    sup, res = p["support"], p["resistance"]
    sr = (f"support near {sup['swing_low']:,.0f}" if sup.get("swing_low") else f"no swing low below; round support {sup['round']:,.0f}") + ", " + \
         (f"resistance near {res['swing_high']:,.0f}" if res.get("swing_high") else f"no swing high above; round resistance {res['round']:,.0f}")
    vol = p.get("volume") or {}
    vw = f"; volume {vol['ratio']:.1f}x its 20-day average" if vol.get("ratio") else ""
    jw = f" (note: a {_dw(p['big_jump'])} price jump over 35% looks like a corporate action, so averages across it are unreliable)" if p.get("big_jump") else ""
    # flag 550: the chart page takes its words from here. A comma, never a semicolon (flag 566, 23 Dec 2026): the app cuts these words into lines at
    # each semicolon (jarvis/india/places.py), and the Nifty page said "Closed at 25,459.95 on Wed 23 Dec (-0.0%" and "Not final yet: ... close)"
    nf = f", {NOT_FINAL}" if p.get("provisional") else ""
    return (f"{p['name']} closed at {p['close']:,.2f} on {_dw(p['as_of'])} ({_pc(p['change_1d'])}{nf}): {pos}; {xs}; RSI {p['rsi14']:.0f} ({p['rsi_zone']}); {ms}; "
            f"{sr}; {_pc(p['vs_high_52w'])} from its 52-week high{vw}.{jw}")


# ------------------------------------------------------------------------------------------------------------------------------ the data

def index_rows(names: list[str] | None = None, since: str | None = None) -> pd.DataFrame:
    """Daily index closes through the logged paper_context purpose (the same reader as the day plan and the daily call)."""
    from india import sealed
    since = since or (dt.date.today() - dt.timedelta(days=LOOKBACK_DAYS)).isoformat()
    df = sealed.read_index("paper_context", since, names or INDICES)
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values(["index_name", "date"]).reset_index(drop=True)


def latest_index(names: list[str] | None = None) -> dict:
    """Each index's newest close with its date, the 1-day change and the distance from its 50- and 200-day averages (the morning view uses it)."""
    names = names or ["NIFTY 50", "NIFTY BANK", "INDIA VIX"]
    out = {}
    df = index_rows(names)
    for nm, g in df.groupby("index_name"):
        c = g["close"].astype(float).reset_index(drop=True)
        if len(c) < 2:
            continue
        out[nm] = {"date": str(g["date"].iloc[-1].date()), "close": float(c.iloc[-1]), "d1": float(c.iloc[-1] / c.iloc[-2] - 1),
                   "vs_sma50": float(c.iloc[-1] / c.tail(50).mean() - 1) if len(c) >= 50 else None,
                   "vs_sma200": float(c.iloc[-1] / c.tail(200).mean() - 1) if len(c) >= 200 else None}
    # 8 Dec 2026 (flag 351): a close fetched the same afternoon is provisional (Kite raised 30 Nov's Nifty close from 25,971.55 to 26,150.55 and
    # 7 Dec's from 25,846 to 25,921 after the 15:50 IST fetch); each reader says so, and a close that changed between two reads is kept.
    for nm, v in out.items():
        v["provisional"] = not is_final(nm, v["date"], v["close"])
    if not os.environ.get("PYTEST_CURRENT_TEST"):     # tests never write the real record
        try:
            watch_closes(df)
        except Exception:  # noqa: BLE001  the watch is a record; a reader never fails on it
            pass
    return out


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
CLOSE_WATCH = "index_close_watch.json"
ANSWERS = "kite_index.jsonl"          # every answer Zerodha gave (india.kite_index), in the same folder
NOT_FINAL = "not final yet: the day's last trade, before Zerodha's official close"      # the words for it, wherever it is said


def _day_file() -> Path:
    return paths.data_dir() / "silver/kite_index/day/day.parquet"          # named as a source by the morning view


SETTLED = dt.time(6, 0)                        # in India, on the NEXT day: at 23:00 the day candle still held the last trade on 16 of 16 evenings
#                                                (30 Nov to 18 Dec 2026), at 06:55 the official close on 16 of 16. No answer before this hour proves a close
LIVE_PROVEN = ("NIFTY 50", "NIFTY BANK")       # their live number equalled the close that stands on 60 of 60 mornings (paper/preopen, 6 Nov to 21 Dec 2026)


def answers(name: str = "NIFTY 50", path: Path | None = None) -> list[dict]:
    """Every answer Zerodha gave for this index's daily candles, oldest first (the record india.kite_index writes): "asked", its time in India; "day" and
    "close", the newest day it held (None on lines from before 22 Dec 2026, which did not keep it); "live", its live number of that minute. A line cut
    short by a crash is passed over."""
    path = path or paths.manifest_dir() / ANSWERS
    try:
        lines = path.read_text(errors="replace").splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        if '"interval": "day"' not in line or f'"symbol": "{name}"' not in line:
            continue
        try:
            r = json.loads(line)
            if r.get("status") != "ok" or not r.get("n"):
                continue
            day, close = r.get("last") or (None, None)
            live = r.get("live")
            out.append({"asked": dt.datetime.fromisoformat(r["fetched_at"]).astimezone(IST), "day": day, "close": float(close) if close is not None else None,
                        "live": float(live) if isinstance(live, (int, float)) else None})
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return out


def settled(day: str) -> dt.datetime:
    """The hour from which Zerodha's answers for this day count."""
    return dt.datetime.combine(dt.date.fromisoformat(str(day)[:10]) + dt.timedelta(days=1), SETTLED, IST)


def is_final(name: str, day: str, close: float, rows: list[dict] | None = None) -> bool:
    """Is this number the exchange's official close of that day? The one place that decides it (flag 550, 22 Dec 2026). Only what is proven counts,
    and everything else is "not final yet":
    - Zerodha gave this very number for this day, asked from 06:00 in India on the next day on. So a file that was written again without asking, or
      not written after an answer, never makes a last trade look final (18 to 21 Dec: 25,808.10 stood all weekend; it was 25,728.55); and
    - its own live number of that minute was the same. Without a live number (and for the fear gauge, whose live number is not proven yet), the
      close must have moved away from the day's last trade, which was read before that hour."""
    rows = answers(name) if rows is None else rows
    from_then = settled(day)
    of_day = [r for r in rows if r["day"] == str(day)[:10] and r["close"] is not None]
    last_trades = [r["close"] for r in of_day if r["asked"] < from_then]
    for r in of_day:
        if r["asked"] < from_then or abs(r["close"] - close) >= 0.005:
            continue
        if r["live"] is not None and abs(r["live"] - close) < 0.01:
            return True
        if (r["live"] is None or name not in LIVE_PROVEN) and any(abs(x - close) >= 0.005 for x in last_trades):
            return True
    return False


def official_first() -> str:
    """For whoever is about to use a close: the scores (20:42 Toronto), the stock book (21:30) and the morning note's facts (22:00). Until 21 Dec 2026 all
    three used the day's last trade. Zerodha is asked only while a close is not official (india.kite_index close); when it can't be had they go on, and
    the mark stays."""
    from india import kite_index
    try:
        got = kite_index.close()
        if got["official"]:
            return "official" + (f" (not read again: {', '.join(got['left'][:5])}{' and others' if len(got['left']) > 5 else ''})" if got.get("left") else "")
        return f"not official yet: {got.get('why')}"
    except Exception as exc:  # noqa: BLE001  nobody waits for this
        return f"could not be read: {type(exc).__name__}: {str(exc)[:80]}"


def closes_came_after(moment: float) -> bool:
    """The file of index closes was written after this moment (seconds since 1970): what was built before it needs its closes again."""
    from india import kite_index
    f = kite_index._day_file()
    return f.exists() and f.stat().st_mtime > moment


def watch_closes(df: pd.DataFrame, now: dt.datetime | None = None, path: Path | None = None) -> list[dict]:
    """Keep the last ten closes of each index as read, and record every close that changed between two reads (flag 351). Returns the changes
    found by this read. The record: manifests/index_close_watch.json {"closes": {index: {date: close}}, "changes": [...] (the last 40),
    "official": {index: {date: when its official close was first on file}}} (flag 550). A read of one index leaves what is kept of the others alone."""
    path = path or paths.manifest_dir() / CLOSE_WATCH
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        rec = json.loads(path.read_text())
    except (OSError, ValueError):
        rec = {}
    closes, changes, found, official = rec.get("closes") or {}, rec.get("changes") or [], [], rec.get("official") or {}
    for nm, g in df.groupby("index_name"):
        g = g.dropna(subset=["close"]).sort_values("date").tail(10)
        have = closes.get(nm) or {}
        new: dict[str, float] = {}
        for d, c in zip(g["date"], g["close"]):
            day, c = str(pd.Timestamp(d).date()), round(float(c), 2)
            was = have.get(day)
            if was is not None and abs(float(was) - c) >= 0.01:
                found.append({"index": nm, "date": day, "was": float(was), "now": c, "seen_at": now.isoformat(timespec="seconds")})
            new[day] = c
        closes[nm] = new
        if new and is_final(nm, newest := max(new), float(g["close"].iloc[-1]), answers(nm, path.with_name(ANSWERS))):
            official.setdefault(nm, {}).setdefault(newest, now.isoformat(timespec="seconds"))
            official[nm] = dict(sorted(official[nm].items())[-10:])
    changes = (changes + found)[-40:]
    path.parent.mkdir(parents=True, exist_ok=True)
    paths.put_whole(path, json.dumps({"closes": closes, "changes": changes, "official": official, "updated": now.isoformat(timespec="seconds"), "flag": 351}, indent=1))
    return found


def close_changes(days: int = 4, now: dt.datetime | None = None, path: Path | None = None) -> list[dict]:
    """The closes Zerodha changed after they had been official, in the last `days` days, each with its words (the morning view names them, flag 351). An
    official close that took the place of the day's last trade is no correction (flag 550): whether the old number had been official is worked out from
    Zerodha's own answers up to that minute, so nothing has to be marked in the record, and nothing is lost when an older code writes it again."""
    path = path or paths.manifest_dir() / CLOSE_WATCH
    now = now or dt.datetime.now(dt.timezone.utc)
    try:
        rec = json.loads(path.read_text())
    except (OSError, ValueError):
        return []
    short = {"NIFTY 50": "Nifty", "NIFTY BANK": "Bank Nifty", "INDIA VIX": "the fear gauge"}
    out: list[dict] = []
    asked: dict[str, list[dict]] = {}
    for ch in rec.get("changes") or []:
        try:
            seen = dt.datetime.fromisoformat(ch["seen_at"])
        except (KeyError, ValueError):
            continue
        if (now - seen).days > days:
            continue
        try:
            before = [r for r in asked.setdefault(ch["index"], answers(ch["index"], path.with_name(ANSWERS))) if r["asked"] <= seen.astimezone(IST)]
            if not is_final(ch["index"], ch["date"], float(ch["was"]), before):
                continue
        except (KeyError, ValueError, TypeError):
            continue
        d = dt.date.fromisoformat(ch["date"])
        out.append({**ch, "words": f"Zerodha revised {short.get(ch['index'], ch['index'])}'s close of {d:%a} {d.day} {d:%b} "
                                   f"from {ch['was']:,.2f} to {ch['now']:,.2f} after it was first read."})
    return out


def names_to_follow() -> dict:
    """The account's holdings and the next session's non-random picks, with where each came from."""
    d = paths.data_dir() / "paper"
    hold, picks = [], []
    try:
        v = json.loads((d / "account" / "view.json").read_text())
        hold = [p["symbol"] for p in v.get("positions") or [] if p.get("symbol")]
    except (OSError, ValueError):
        pass
    days = sorted(p.stem for p in (d / "decisions").glob("????-??-??.json"))
    if days:
        try:
            j = json.loads((d / "decisions" / f"{days[-1]}.json").read_text())
            picks = [x["symbol"] for x in j.get("signals") or [] if x.get("symbol") and x.get("campaign") != "CTL"]
        except (OSError, ValueError):
            pass
    return {"holdings": hold, "picks": picks, "picks_day": days[-1] if days else None}


def stock_rows(symbols: list[str]) -> pd.DataFrame:
    from india import paper
    df = paper.load_adjusted()
    df = df[df["symbol"].isin(symbols)]
    return pd.DataFrame({"symbol": df["symbol"], "date": df["date"], "open": df["adj_open"], "high": df["adj_high"], "low": df["adj_low"],
                         "close": df["adj_close"], "volume": df["volume"]})


def history_crosses(indices: dict) -> None:
    """26 Oct (Madhav said yes): the 460-day paper_context window cannot see a 50/200 cross older than about May, so the panel said "no cross
    since 20 May". The dates come from sealed.index_cross_dates (purpose technicals_history: cross dates only, no price leaves the loader):
    the last cross fills in when the window shows none, and the last three 50/200 crosses are kept for "when did it last cross?"."""
    from india import sealed
    names = [n for n, p in indices.items() if p.get("status") == "ok"]
    if not names:
        return
    ev = sealed.index_cross_dates("technicals_history", names)
    for n in names:
        p = indices[n]
        for pair, key in (("50/200", "cross_50_200"), ("20/50", "cross_20_50")):
            e = [x for x in ev if x["index_name"] == n and x["pair"] == pair and x["date"] <= p["as_of"]]
            x = p[key]
            if pair == "50/200":
                x["history"] = [{"date": q["date"], "direction": q["direction"]} for q in e[-3:]]
            if e and not x.get("last_cross") and x.get("state") in ("above", "below") and (e[-1]["direction"] == "up") == (x["state"] == "above"):
                x.update({"last_cross": e[-1]["date"], "direction": e[-1]["direction"], "sessions_ago": e[-1]["sessions_ago"],
                          "from_history": "cross date from the index history since 2015 (technicals_history)"})
        p["words"] = words(p)


def run() -> dict:
    who = names_to_follow()
    out = {"rules": RULES, "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "basis": "daily closes, as of the date on each row; nothing intraday",
           "indices": {}, "stocks": {}, "holdings": who["holdings"], "picks": who["picks"], "picks_day": who["picks_day"], "errors": []}
    try:
        ix = index_rows(INDICES)
        for nm, g in ix.groupby("index_name"):
            p = out["indices"][nm] = panel(nm, g.assign(open=g["close"], high=g["close"], low=g["close"], volume=0), "index")
            if p.get("status") == "ok":
                p["provisional"] = not is_final(nm, p["as_of"], float(g.sort_values("date")["close"].iloc[-1]))
                p["words"] = words(p)
    except Exception as e:  # noqa: BLE001  the panel says what failed, never guesses
        out["errors"].append(f"indices: {type(e).__name__}: {e}"[:200])
    try:
        history_crosses(out["indices"])
    except Exception as e:  # noqa: BLE001
        out["errors"].append(f"cross history: {type(e).__name__}: {e}"[:200])
    syms = sorted(set(who["holdings"]) | set(who["picks"]))
    if syms:
        try:
            st = stock_rows(syms)
            for s in syms:
                g = st[st["symbol"] == s]
                out["stocks"][s] = panel(s, g, "stock") if len(g) else {"name": s, "kind": "stock", "status": "no_rows", "words": f"{s}: no daily rows in the last {LOOKBACK_DAYS} days."}
                out["stocks"][s]["role"] = ("holding" if s in who["holdings"] else "") + (" and pick" if s in who["holdings"] and s in who["picks"] else "pick" if s in who["picks"] else "")
        except Exception as e:  # noqa: BLE001
            out["errors"].append(f"stocks: {type(e).__name__}: {e}"[:200])
    as_of = sorted({p.get("as_of") for p in list(out["indices"].values()) + list(out["stocks"].values()) if p.get("as_of")})
    out["as_of"] = as_of[-1] if as_of else None
    paths.put_whole(_out(), json.dumps(out, indent=1, default=str))
    return out


def section(refresh: bool = True) -> dict:
    """For the read model: the panel (rebuilt when older than REFRESH_HOURS or the picks day changed), trimmed to what Ask needs."""
    p = _out()
    j = None
    if p.exists():
        try:
            j = json.loads(p.read_text())
        except ValueError:
            j = None
    stale = j is None or (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(j["built_at"])).total_seconds() > REFRESH_HOURS * 3600 \
        or j.get("picks_day") != names_to_follow()["picks_day"]
    if refresh and stale:
        j = run()
    if not j:
        return {"status": "missing", "source": str(p)}
    keep = ("name", "kind", "status", "as_of", "close", "provisional", "change_1d", "sma", "vs_sma", "cross_50_200", "cross_20_50", "rsi14", "rsi_zone", "macd", "high_52w", "low_52w",
            "vs_high_52w", "vs_low_52w", "support", "resistance", "sr_basis", "volume", "big_jump", "role", "words")
    trim = lambda d: {k: d.get(k) for k in keep if k in d}   # noqa: E731
    return {"status": "ok", "source": str(p), "rules": j.get("rules"), "built_at": j.get("built_at"), "as_of": j.get("as_of"), "basis": j.get("basis"),
            "indices": {k: trim(v) for k, v in (j.get("indices") or {}).items()}, "stocks": {k: trim(v) for k, v in (j.get("stocks") or {}).items()},
            "errors": j.get("errors") or [],
            "meaning": "the basic indicators from Ananta's own daily data as of the last close (no intraday); description only, not a rule; "
                       "whether an indicator was ever tested is in indicator_knowledge"}


# ------------------------------------------------------------------------------------------------------------------------------ what was tested

# The registry's condition and exit names in plain words (india/conditions.py, india/exitlab.py)
COND_WORDS = {
    "rsi_gt70": "RSI(14) over 70 when bought", "rsi_lt30": "RSI(14) under 30 when bought", "stoch_lt20": "the stochastic under 20 when bought",
    "wk_outside_up": "a weekly outside-up bar", "ext_sma50_gt20": "bought more than 20% above the 50-day average", "ext_ret20_gt25": "up more than 25% in 20 sessions",
    "ext_ret60_gt50": "up more than 50% in 60 sessions", "decline_ret60_lt_m30": "down more than 30% in 60 sessions", "vol_heat2": "volume over 2x its average",
    "deliv_high": "a high delivery share", "rv20_high": "high 20-day volatility", "vix_gt20": "India VIX over 20", "vix_rising": "India VIX rising",
    "breadth_lt30": "under 30% of stocks above their 200-day", "breadth_lt40": "under 40% of stocks above their 200-day", "breadth_thrust": "a breadth thrust",
    "usdinr_rising": "the rupee weakening (USD/INR rising)", "brent_rising": "crude oil rising", "nasdaq_gt200d": "the Nasdaq above its 200-day",
    "us10y_up_60d": "the US 10-year yield up over 60 days", "fii_long_gt60": "foreign institutions over 60% long in index futures",
    "fii_long_lt40": "foreign institutions under 40% long in index futures", "fii_rising5": "foreign institutions' long share rising for 5 days",
    "client_long_gt60": "retail clients over 60% long in index futures",
}
EXIT_WORDS = {"sma_close_10": "selling on a close below the 10-day average", "sma_close_20": "selling on a close below the 20-day average",
              "sma_close_50": "selling on a close below the 50-day average", "swing_low_5": "selling below the last 5-session swing low",
              "swing_low_10": "selling below the last 10-session swing low", "swing_low_20": "selling below the last 20-session swing low"}
FAMILIES = {
    "moving averages and crossovers": {"conds": ["ext_sma50_gt20"], "exits": ["sma_close_10", "sma_close_20", "sma_close_50"],
                                       "cards": r"moving average|\bdma\b|\bema\b|50-day|200-day|crossover|golden|death cross|stage 2|ichimoku|adx",
                                       "studies": [("XO1", r"\|(?:gc|dc|x2050\w*|state50gt200|converge)\|")]},
    "RSI and stochastic": {"conds": ["rsi_gt70", "rsi_lt30", "stoch_lt20"], "cards": r"\brsi\b|stochastic|divergence|oversold|overbought"},
    "MACD": {"conds": [], "cards": r"\bmacd\b", "studies": [("XO1", r"\|macd(?:up|dn)\|")]},
    "volume": {"conds": ["vol_heat2", "deliv_high"], "cards": r"volume|delivery"},
    "support and resistance": {"conds": [], "exits": ["swing_low_5", "swing_low_10", "swing_low_20"], "cards": r"support|resistance|retest|breakout level|pivot",
                               "studies": [("SR1", None)]},
    "breadth": {"conds": ["breadth_lt30", "breadth_lt40", "breadth_thrust"], "cards": r"breadth"},
    "India VIX (the fear gauge)": {"conds": ["vix_gt20", "vix_rising"], "cards": r"\bvix\b"},
    "FII flows and positioning": {"conds": ["fii_long_gt60", "fii_long_lt40", "fii_rising5", "client_long_gt60"], "cards": r"\bfii\b|foreign|\bfpi\b",
                                  "studies": [("FII1", None), ("DII1", None)],
                                  "untested_note": "insurers', banks' and pension funds' flows (the rest of DII): no free daily history; captured as part of the DII "
                                                   "total each evening from 25 Oct"},
    "USD/INR (the rupee)": {"conds": ["usdinr_rising"], "cards": r"dollar|rupee|usd", "studies": [("FX1", None)]},
}
# The plain words of the 26 Oct studies' versions (india/xstudies.py; registrations xo1/fx1/fii1_v1): who, what event, which outcome.
SUBJ = {"NIFTY": "Nifty", "BANK": "Bank Nifty", "STK": "liquid-250 stocks"}
EVENT = {"gc": "50-day crossing above the 200-day (golden cross)", "dc": "50-day crossing below the 200-day (death cross)",
         "x2050up": "20-day crossing above the 50-day", "x2050dn": "20-day crossing below the 50-day",
         "x2050up_uptrend": "20-day crossing above the 50-day in an uptrend", "x2050up_downtrend": "20-day crossing above the 50-day in a downtrend",
         "macdup": "MACD crossing above its signal line", "macddn": "MACD crossing below its signal line",
         "state50gt200": "holding while the 50-day is above the 200-day", "converge": "the averages bunched together (a bigger move after?)",
         "weak5": "a sharp weak-rupee week", "weak1": "a sharp weak-rupee day", "h42_up5": "a strong-dollar stretch (TWT-H42)",
         "h42_break3y": "the dollar at a 3-year high against the rupee (TWT-H42)", "neg5": "a sharp 5-day foreign outflow",
         "diibuy_fiisell": "mutual funds buying hard while foreigners sell hard", "neg1": "a sharp one-day foreign outflow", "pos5": "a sharp 5-day foreign inflow", "pos1": "a sharp one-day foreign inflow",
         "bounce20": "a bounce off 20-session support (touched it, closed up within 1.5% above)",
         "bounce60": "a bounce off 60-session support (touched it, closed up within 1.5% above)",
         "break20": "a close above 20-session resistance", "break60": "a close above 60-session resistance",
         "breakdown60": "a close below 60-session support"}
OUT = {"fwd60": "next 60 sessions", "fwd20": "next 20 sessions", "net60": "next 60 sessions against ordinary days", "net20": "next 20 sessions against ordinary days",
       "abs20": "size of the move over 20 sessions", "nfwd1": "Nifty next session", "nfwd5": "Nifty next 5 sessions", "nfwd20": "Nifty next 20 sessions",
       "nfwd21": "Nifty next 21 sessions", "nfwd63": "Nifty next 63 sessions", "bankfwd20": "Bank Nifty next 20 sessions",
       "itx20": "IT against the Nifty over 20 sessions", "pharmax20": "pharma against the Nifty over 20 sessions"}
# 26 Oct 2026 (GP1, TS1, HG1: india/gaplab.py; registrations gp1/ts1/hg1_v1): three more families and the plain words of their versions
FAMILIES.update({     # GAPLAB_WORDS
    "gaps": {"conds": [], "cards": r"\bgaps?\b|gap up|gap down|gap-up|gap-down|opening gap|gap fill", "studies": [("GP1", None)],
             "untested_note": "buying after a gap on intraday bars for stocks beyond the 5-minute history (about 360 a year); the sealed 2024+ data was not used"},
    "stops and exits (trailing vs fixed)": {"conds": [], "exits": ["atr_trail_2", "atr_trail_3", "atr_trail_4", "target_1R", "target_2R", "scale_half_then_trail3"],
                                            "cards": r"trailing|trail the stop|fixed stop|stop[- ]loss|\batr\b stop|chandelier|breakeven stop|time stop",
                                            "studies": [("TS1", None)]},
    "hedging": {"conds": [], "cards": r"hedge|hedging|protective put|put protection|collar|portfolio insurance|downside protection",
                "studies": [("HG1", None), ("F06-ANY", None)],
                "untested_note": "hedges on the real 10-slot books with the paper engine's exits (HG1 used a liquid-250 equal-weight basket as a proxy); stock options as a hedge"},
})
SUBJ.update({"ANY": "any liquid-250 entry", "BRK": "breakout entries", "PULL": "pullback entries"})
EVENT.update({
    "gapdown2": "a gap-down of 2% or more at the open", "gapdown1": "a gap-down of 1% or more at the open", "gapup2": "a gap-up of 2% or more at the open",
    "gapup1": "a gap-up of 1% or more at the open",
    "fixed7_vs_hold20": "a fixed 7% stop against selling after 20 sessions", "fixed2atr_vs_hold20": "a fixed 2 ATR stop against selling after 20 sessions",
    "trail2atr_vs_hold20": "a 2 ATR trailing stop against selling after 20 sessions", "trail10_vs_hold20": "a 10% trailing stop against selling after 20 sessions",
    "trail2atr_vs_fixed2atr": "a 2 ATR trailing stop against a fixed 2 ATR stop", "trail10_vs_fixed7": "a 10% trailing stop against a fixed 7% stop",
    "short_futures": "short Nifty futures equal to the basket while the Nifty is below its 200-day",
    "cash20": "holding 20% more cash while the Nifty is below its 200-day", "put5otm": "a monthly Nifty put 5% out of the money",
    "put5otm_50pct": "an always-on monthly Nifty put 5% out of the money on half the book", "put5otm_100pct": "an always-on monthly Nifty put 5% out of the money on the whole book",
    "put10otm_50pct": "an always-on monthly Nifty put 10% out of the money on half the book", "put10otm_100pct": "an always-on monthly Nifty put 10% out of the money on the whole book",
})
OUT.update({"open": "bought at that open", "next": "bought at the next session's open", "wait30": "bought 30 minutes after the open",
            "hold1": "sold at the same close (against ordinary days)", "hold5": "sold after 5 sessions (against ordinary days)",
            "return": "quarterly return against the unhedged basket", "worst20": "worst 20-session loss against the unhedged basket"})
EXIT_WORDS.update({"atr_trail_2": "a trailing stop 2 ATR below the peak", "atr_trail_3": "a trailing stop 3 ATR below the peak", "atr_trail_4": "a trailing stop 4 ATR below the peak",
                   "target_1R": "a profit target at 1R (the stop distance)", "target_2R": "a profit target at 2R", "scale_half_then_trail3": "selling half at 1R, then a 3 ATR trailing stop"})
HEADLINE = {   # the conclusion of each study, shown only once its rows are in the ledger (results pages: india/registrations/*_results_v1.md)
    ("XO1", "moving averages and crossovers"): "Tested 26 Oct (study XO1, 2000-2023): no moving-average crossover is a usable buy or sell signal. On liquid-250 stocks the "
        "golden cross was followed by about 2.7% WORSE returns over 60 sessions than ordinary days and the 20-day crossing above the 50-day by about 0.5-0.7% worse "
        "over 20 (both the reverse of the claim); death crosses rejected; traded after costs about zero; bunched averages were followed by smaller moves, not bigger. "
        "Nifty and Bank Nifty 50/200 crosses are too rare to judge (8 and 5 each way)",
    ("XO1", "MACD"): "Tested 26 Oct (study XO1): MACD crossing its signal line is not a usable signal on Nifty, Bank Nifty or liquid-250 stocks (upward crosses rejected "
        "everywhere; the downward cross on stocks inconclusive)",
    ("FX1", "USD/INR (the rupee)"): "Tested 26 Oct (study FX1, 2010-2023, FRED USD/INR): sharp weak-rupee weeks and days were followed by no weaker Nifty or Bank Nifty "
        "and gave no edge to IT or pharma (all rejected); TWT-H42 (strong dollar hurts the Nifty) inconclusive, and its one strong reading points the other way "
        "(the Nifty about 4% better over 21 sessions after a weak-rupee stretch in 2018-2023)",
    ("SR1", "support and resistance"): "Tested 26 Oct (study SR1, 2000-2023, the panel's own swing levels): support and resistance are not a usable entry "
        "signal. On liquid-250 stocks a close above resistance was followed by about 0.5-1% WORSE returns over 20 sessions than ordinary days (the reverse "
        "of the claim; about zero as a trade after costs); a bounce off support had no edge over ordinary days, and a close below support was not followed "
        "by weaker returns; on the Nifty and Bank Nifty neither the bounce nor the breakout made a difference",
    ("DII1", "FII flows and positioning"): "Tested 26 Oct (study DII1, SEBI mutual fund flows 2007-2023, the largest part of DII): sharp fund outflows or "
        "inflows were followed by no weaker or stronger Nifty over 1, 5 or 20 sessions, and funds buying while foreigners sold was no cushion (all 10 "
        "rejected); fund flows mirror foreign flows (same-session correlation -0.35 to -0.62 since 2016) and carry nothing about the next session",
    ("FII1", "FII flows and positioning"): "Tested 26 Oct (study FII1, NSDL FPI cash flows 2010-2023): sharp foreign outflow or inflow days and weeks were followed by "
        "no weaker or stronger Nifty over 1, 5 or 20 sessions (all 8 rejected); flows follow the market (correlation 0.2-0.46 with the previous session's Nifty move, "
        "about zero with the next) and the same-day link is tiny (TWT-H48)",
}


HEADLINE.update({
    ("GP1", "gaps"): "Tested 26 Oct (study GP1, 2000-2023): there is no usable gap rule. Buying the open after a stock gaps down 2% or more beat ordinary days on paper "
        "(+2.3% in 2000-2017, +0.4% in 2018-2023) but it cannot be traded as defined: the gap is only known after the open, the edge was about +2.6-3.2% a trade in 2002-07 "
        "and zero or negative in 2021-23, and entering at the second five-minute bar (09:20) leaves a trade that lost 0.1% after costs. Gap-ups bought at the open did WORSE "
        "than ordinary days (about -1.0%, OPPOSITE); buying the next open did nothing. Nifty and Bank Nifty gap-downs of 1% or more were followed by slightly better "
        "weeks that are not significant; waiting 30 minutes is inconclusive (the 5-minute history starts in 2015)",
    ("TS1", "stops and exits (trailing vs fixed)"): "Tested 26 Oct (study TS1, 2000-2023, the exit campaign's own entries): a trailing stop is not better than a fixed one, it was "
        "worse in every comparison (OPPOSITE). A 2 ATR trailing stop earned 2.4% less per trade than a fixed 2 ATR stop in 2000-2017 and 1.8% less in 2018-2023 "
        "(pullback entries -2.5% and -3.0%), and a 10% trailing stop 1.6% and 0.9% less than a fixed 7% stop. Trailing stops were hit on 99% of trades after 11 days, "
        "fixed ones on about 64% after 32 days. A fixed stop beat selling after 20 sessions by about 1.2-1.7% a trade but below the strict bar and mostly from longer time "
        "invested (INCONCLUSIVE). The fixed 7% stop kept the worst 5% of trades near -8%, against -12% to -17% for the fixed 2 ATR stop",
    ("HG1", "hedging"): "Tested 26 Oct (study HG1, a liquid-250 equal-weight basket 2003-2023; the Nifty below its 200-day about 22% of sessions): no hedge is free. Holding "
        "20% more cash below the 200-day made the worst 20-session stretch of a quarter 0.7% shallower for 0.2-0.4% a quarter (CONDITIONAL, the only pass; the maximum "
        "drawdown only -74% to -68% and -55% to -53%). Short Nifty futures cut the worst 20 sessions from -44% to -32% (2003-17) and -41% to -16% (2018-23) but cost 1.1-1.7% "
        "a quarter (growth 22.5% to 19.1% and 11.0% to 5.6% a year; return per unit of drawdown worse in 2018-23) and did not reach the bar in 2018-23 (INCONCLUSIVE). A monthly 5%-out-of-the-money "
        "Nifty put protected only in 2018-23 (worst 20 sessions -41% to -15%), not in 2003-17 (REJECTED), as F06 found for always-on puts",
})

# LAB3_WORDS (27 Oct 2026, india/lab3.py: CP1, VL1, BT1, OS1, CA1; Madhav's yes of 27 Oct 09:17 to testing the topics Ananta could only answer from the textbook)
FAMILIES.update({
    "candlestick patterns": {"conds": [], "cards": r"candle|hammer|engulf|doji|shooting star|morning star|evening star|harami|marubozu|pin bar", "studies": [("CP1", None)]},
    "valuation (P/E, P/B)": {"conds": [], "cards": r"\bp/?e\b|price[- ]to[- ]earnings|\bp/?b\b|price[- ]to[- ]book|valuation|dividend yield|earnings yield",
                             "studies": [("VL1", None)],
                             "untested_note": "per-stock P/E and P/B (no free per-stock history); the Nifty's P/E and P/B after March 2021 (consolidated method, too short)"},
    "beta and volatility": {"conds": ["rv20_high"], "cards": r"\bbeta\b|low[- ]vol|volatility|defensive", "studies": [("BT1", None)]},
    "option spreads": {"conds": [], "cards": r"spread|bull call|bear put|iron condor|butterfly|straddle|strangle|calendar", "studies": [("OS1", None)],
                       "untested_note": "spreads held for several days toward a target, credit spreads and other multi-leg structures"},
    "corporate actions": {"conds": [], "cards": r"bonus|split|buyback|buy back|dividend|rights issue|demerger", "studies": [("CA1", None)],
                          "untested_note": "the reaction to the announcement itself (the free history has ex-dates only); rights issues and demergers"},
})
SUBJ.update({"ALL": "intraday index trades (SP1 candidates)", "HIVIX": "intraday index trades when India VIX was above 18"})
EVENT.update({
    "hammer": "a hammer candle after a fall", "bullengulf": "a bullish engulfing candle after a fall", "bearengulf": "a bearish engulfing candle after a rise",
    "doji_rise": "a doji after a rise",
    "pe_top10": "the Nifty's P/E in the top tenth of its history", "pe_bottom10": "the Nifty's P/E in the bottom tenth of its history",
    "pb_top10": "the Nifty's P/B in the top tenth of its history", "dy_top10": "the Nifty's dividend yield in the top tenth (cheap)",
    "dy_bottom10": "the Nifty's dividend yield in the bottom tenth (expensive)",
    "LOWBETA-HIGHBETA": "the lowest-beta fifth against the highest-beta fifth", "LOWBETA-ALL": "the lowest-beta fifth against the whole liquid 250",
    "LOWVOL-HIGHVOL": "the lowest-volatility fifth against the highest", "LOWVOL-ALL": "the lowest-volatility fifth against the whole liquid 250",
    "spread1": "a debit spread selling the next strike out, against the single option", "spread2": "a debit spread selling two strikes out, against the single option",
    "bonus_split": "a bonus issue or split (from the ex-date)", "buyback": "a buyback (from the ex-date)", "dividend_y2": "a dividend of 2% or more of the price (from the ex-date)",
})
OUT.update({"fwd5": "next 5 sessions against ordinary days", "fwd250": "next 250 sessions against other times", "trade20": "as a trade after costs, held 20 sessions",
            "monthly": "monthly net return", "ret": "return per rupee at risk, per trade", "rs": "rupees per lot, per trade"})
HEADLINE.update({
    ("CP1", "candlestick patterns"): "Tested 27 Oct (study CP1, liquid-250 stocks 2000-2023): no candlestick pattern is a usable signal. A hammer after a fall was followed "
        "by +0.6% and +0.3% over 20 sessions against ordinary days (INCONCLUSIVE, fading), a bullish engulfing by +0.3% and +0.6% (REJECTED); a bearish engulfing "
        "after a rise -0.4% and -0.2%, a doji after a rise -0.3% and -0.3% (both INCONCLUSIVE). The directions lean the textbook way but are too small to trade",
    ("VL1", "valuation (P/E, P/B)"): "Tested 27 Oct (study VL1, Nifty 50 P/E, P/B and dividend yield 2003-2023): an expensive Nifty came before weaker returns but it is "
        "NOT proven: with P/E in the top tenth of its history the next 60 sessions were 6.7% weaker than other times in 2003-2017 (t -3.0) and 9.1% weaker in "
        "2018-2021 (only 3 quarters), the next 250 sessions 32% weaker (8 years, mostly the 2008 crash). All six rows INCONCLUSIVE: valuation regimes give too "
        "few independent episodes, and the P/E method changed in March 2021. A cheap Nifty (bottom-tenth P/E, top-tenth yield) did not occur in 2018-2023",
    ("BT1", "beta and volatility"): "Tested 27 Oct (study BT1, liquid 250, monthly baskets 2004-2023, after costs): low-beta and low-volatility stocks did NOT earn more per "
        "month on average (all four rows REJECTED), but they compounded better with about half the swings: the lowest-beta fifth grew 19.0% and 15.7% a year "
        "(2004-17, 2018-23) against 12.3% and 2.3% for the highest-beta fifth, with worst falls of -64% and -21% against -76% and -73% (reported, not tested). "
        "Beta is a risk measure, not a return signal",
    ("OS1", "option spreads"): "Tested 27 Oct (study OS1, SP1's intraday index trades 2015-2023): a debit spread was much WORSE than buying the single option (OPPOSITE). "
        "Selling the next strike out turned +4.1% a trade on the premium into -18.5% on the net debit (two strikes out: -8.6%); in rupees -232 against +172 per "
        "lot; win rate 25% against 44%. The same with India VIX above 18. On a same-day move the sold option takes much of the gain and adds a second set of spreads "
        "and charges; multi-day spreads were not tested",
    ("CA1", "corporate actions"): "Tested 27 Oct (study CA1, NSE ex-dates 2000-2023): after a bonus issue or split, stocks did WORSE than ordinary days from the day after "
        "the ex-date: -3.8% and -6.0% over 20 sessions, -4.1% and -3.3% over 60 (OPPOSITE; they had usually run up into it). Buybacks: too few to judge "
        "(INCONCLUSIVE); a dividend of 2% or more of the price: nothing (REJECTED). The announcement itself is untested (no announcement dates in the free history)",
})

# LAB4_WORDS (27 Oct 2026, india/lab4.py: GK1, IB1, MS1; Madhav's yes of 27 Oct 18:26 to testing the gaps the grader named)
FAMILIES.update({
    "option Greeks and time decay": {"conds": [], "cards": r"\btheta\b|\bdelta\b|\bgamma\b|\bvega\b|greeks|time decay|expiry day|implied vol",
                                     "studies": [("GK1", None)],
                                     "untested_note": "gamma and vega as trading signals; option selling (writing) strategies"},
    "intraday breakouts": {"conds": [], "cards": r"opening range|\borb\b|intraday breakout|\bvwap\b|first hour", "studies": [("IB1", None)],
                           "untested_note": "extra slippage on stop orders in fast breakouts (only the half-spread is charged); stocks beyond the 50 most liquid"},
    "intraday patterns": {"conds": [], "cards": r"first 15 minutes|opening 15|last hour|intraday pattern|time of day|power hour", "studies": [("MS1", None)]},
})
SUBJ.update({"IDX": "Nifty and Bank Nifty", "SP1": "the options line's research trades"})
STUDY_SUBJ = {("GK1", "ALL"): "Nifty and Bank Nifty options", ("IB1", "STK"): "the 50 most liquid stocks", ("MS1", "STK"): "the 50 most liquid stocks"}
EVENT.update({
    "exp0": "an at-the-money straddle bought at the open on expiry day", "exp0_vs_exp3": "the expiry-day straddle against the same straddle three sessions before",
    "next_vs_near": "the next expiry's option against the nearest expiry's", "dte1": "one session before expiry", "dte2_3": "two to three sessions before expiry",
    "dte4_7": "four to seven sessions before expiry",
    "orb15": "trading the break of the first 15 minutes' range", "orb30": "trading the break of the first 30 minutes' range",
    "fh_break": "the break of the first hour's range after 11:00", "vwap_reclaim": "a stock reclaiming its VWAP",
    "first15": "the first 15 minutes' direction", "lasthour": "the last hour", "or15_top": "a wide first 15 minutes",
    "expiry_pm": "expiry-day afternoons",
})
OUT.update({"straddle_oc": "sold at the close, after costs", "realised_vs_implied": "realised move against the move the options implied",
            "net": "after costs, against a random entry", "rest_signed": "carried to the close", "extends": "extending the day's move",
            "dayrange": "the rest of the day's range", "absmove": "size of the move"})
HEADLINE.update({
    ("GK1", "option Greeks and time decay"): "Tested 27 Oct (study GK1, Nifty and Bank Nifty options 2014-2023): time decay hits hardest on expiry day: an at-the-money "
        "straddle bought at the open on expiry day lost about 15% of its premium by the close on average after costs (16-19% in 2018-23, strong; about 8% in 2014-17, "
        "not significant, so not a pass), while the same straddle three sessions earlier was about flat. For the options line's same-day trades the nearest expiry "
        "still beat the next one (+4.1% against +0.8% of premium a trade; the opposite of the claim). Options did not consistently imply bigger moves than the index made",
    ("IB1", "intraday breakouts"): "Tested 27 Oct (study IB1, Nifty, Bank Nifty and the 50 most liquid stocks, 2015-2023): breakouts within the day beat a random entry "
        "on the same days (opening-range breakouts on stocks by about 0.1% a trade, strongly; the Nifty's 30-minute breakout and the first-hour break after 11:00 "
        "too), but they barely make money themselves after costs: stocks still lost about 0.06% a trade, the Nifty about broke even, Bank Nifty's 30-minute "
        "breakout and the first-hour break earned 0.02-0.03% a trade, about the size of the slippage on a stop order. Better timing than random, not a money-maker",
    ("MS1", "intraday patterns"): "Tested 27 Oct (study MS1, Nifty, Bank Nifty and liquid stocks, 2015-2023): the first 15 minutes' direction does not carry to the close "
        "(rejected); the last hour leans slightly toward extending the day's move but below the bar; a wide first 15 minutes came before a wider rest of the day "
        "(1.64% against 0.96%, conditional: it says how much the day moves, not which way); expiry-day afternoons were no wilder than other afternoons. The first 15 "
        "minutes and 15:00-15:15 are the busiest parts of the day, midday the quietest",
})

def _study_spec(s) -> tuple[str, str | None]:
    return s if isinstance(s, tuple) else (s, None)


def _study_rows(res: dict, s: str, vre: str | None) -> list[dict]:
    return [r for (st, v), r in sorted(res.items()) if (st == s or st.startswith(s + "-")) and (not vre or re.search(vre, v + "|"))]


def _study_row_words(r: dict) -> str:
    parts = r["variant"].split("|")
    subj = SUBJ.get(parts[0]) if parts[0] in SUBJ else None
    if (r["study"].split("-")[0], parts[0]) in globals().get("STUDY_SUBJ", {}):      # the same prefix means another set in a later study (27 Oct)
        subj = STUDY_SUBJ[(r["study"].split("-")[0], parts[0])]
    rest = parts[1:] if subj else parts
    ev = EVENT.get(rest[0], rest[0]) if rest else r["variant"]
    if r["study"].split("-")[0] == "DII1":      # DII1 reuses FII1's version names for mutual-fund (SEBI) flows
        ev = ev.replace("foreign outflow", "mutual-fund outflow").replace("foreign inflow", "mutual-fund inflow")
    out = ", ".join(OUT.get(x, x) for x in rest[1:]) if len(rest) > 1 else ""
    trade = " (as a trade after costs)" if "absolute" in parts else ""
    if trade:
        out = out.replace(" against ordinary days", "")
    d, v = (r.get("dev") or [None, None]), (r.get("val") or [None, None])
    num = ""
    if r["verdict"] in ("OPPOSITE", "VALIDATED", "CONDITIONAL") and d[0] is not None and v[0] is not None:
        if parts[-1] == "rs":      # OS1's rupee rows (27 Oct)
            num = f" (Rs {d[0]:+,.0f} and Rs {v[0]:+,.0f} a lot per trade, development and 2018-2023)"
        else:
            first = {"OS1": "2015-2017", "BT1": "2004-2017", "VL1": "2003-2017", "GK1": "2014-2017", "IB1": "2015-2017", "MS1": "2015-2017"}.get(r["study"].split("-")[0], "2000-2017")     # each study's own development years
            num = f" ({_pc(d[0])} in {first}, {_pc(v[0])} in 2018-2023)"
    if r["study"].split("-")[0] == "CA1" and parts[0] == "STK":        # CA1 used every panel stock (liquidity rank 1-500), not only the liquid 250
        subj = "panel stocks (liquidity rank 1-500)"
    return f"{(subj + ', ') if subj else ''}{ev}{', ' + out if out else ''}{trade}: {r['verdict']}{num}"


REF_EXIT = "hold_20d"


def _latest_results() -> dict:
    from india import registry
    out = {}
    for r in registry._rows():
        if r.get("kind") == "result":
            out[(r["study"], r["variant"])] = r
    return out


def _cond_row(res: dict, cond: str) -> dict | None:
    """The cleanest test of one condition: the ANY entry set with the 20-session hold, else any row of that condition (P01/E04/C02/C05/C08/C09; C06 is per-day)."""
    cands = [r for (s, v), r in res.items() if v.split("|")[0] == cond and (v.endswith("|" + REF_EXIT) or "|" not in v)]
    if not cands:
        return None
    cands.sort(key=lambda r: (not r["study"].endswith("-ANY"), r["study"]))
    return cands[0]


def _cond_counts(res: dict, study: str, cond: str) -> dict:
    from collections import Counter
    return dict(Counter(r["verdict"] for (s, v), r in res.items() if s == study and v.split("|")[0] == cond))


def _say_row(r: dict, what: str, counts: dict | None = None) -> str:
    d, v = (r.get("dev") or [None])[0], (r.get("val") or [None])[0]
    allv = (" (across its " + str(sum(counts.values())) + " exit versions: " + ", ".join(f"{n} {k}" for k, n in sorted(counts.items(), key=lambda t: -t[1])) + ")") \
        if counts and sum(counts.values()) > 1 else ""
    opp = " (the reverse of what was claimed)" if r["verdict"] == "OPPOSITE" else ""
    if d is None or d != d:
        return f"{what}: {r['verdict']}{opp} (too few quarters to measure){allv}"
    vv = _pc(v) if v is not None and v == v else "n/a"
    if r["study"] == "C06":      # a per-day study of the index (participant data from 2012)
        return (f"{what}: the Nifty did {'better' if d > 0 else 'worse'} over the next 5 sessions than on other days ({_pc(d)} in 2012-2017, {vv} in 2018-2023): "
                f"{r['verdict']}{opp}")
    return (f"{what}: trades {'earned more' if d > 0 else 'earned less'} over 20 sessions than the rest ({_pc(d)} in 2000-2017, {vv} in 2018-2023, quarter averages): "
            f"{r['verdict']}{opp}{allv}")


def knowledge() -> dict:
    """What Ananta has tested about each indicator family, read fresh from the registry and the teacher cards, in plain words."""
    try:
        res = _latest_results()
    except Exception as e:  # noqa: BLE001
        return {"status": "unavailable", "why": str(e)[:120]}
    cards = []
    try:
        cards = json.loads((paths.gold() / "teachers" / "summary.json").read_text()).get("cards") or []
    except (OSError, ValueError):
        pass
    fams = {}
    for fam, spec in FAMILIES.items():
        tested = []
        for c in spec.get("conds", []):
            r = _cond_row(res, c)
            if r:
                cnt = _cond_counts(res, r["study"], c)
                tested.append({"what": COND_WORDS.get(c, c), "study": r["study"], "variant": r["variant"], "verdict": r["verdict"], "all_exits": cnt,
                               "words": _say_row(r, COND_WORDS.get(c, c), cnt)})
        for e in spec.get("exits", []):
            r = res.get(("E02-ANY", e))
            if r:
                tested.append({"what": EXIT_WORDS.get(e, e), "study": "E02-ANY", "variant": e, "verdict": r["verdict"],
                               "words": f"{EXIT_WORDS.get(e, e)} as an exit (against holding 20 sessions): {r['verdict']}"})
        heads = []
        for spec_s in spec.get("studies", []):
            s, vre = _study_spec(spec_s)
            rows = _study_rows(res, s, vre)
            if rows:
                from collections import Counter
                cnt = dict(Counter(r["verdict"] for r in rows))
                if (s, fam) in HEADLINE:
                    heads.append(HEADLINE[(s, fam)])
                tested.append({"what": f"study {s}", "study": s, "verdict": cnt, "versions": [_study_row_words(r) for r in rows],
                               "words": f"study {s} ({len(rows)} versions): " + ", ".join(f"{n} {k}" for k, n in sorted(cnt.items(), key=lambda t: -t[1]))})
        rx = re.compile(spec["cards"], re.I)
        cs = [{"id": c["id"], "title": c.get("title"), "verdict": c.get("verdict") or c.get("status"), "plain": c.get("plain"), "_t": bool(rx.search(c.get("title") or ""))}
              for c in cards if rx.search(f"{c.get('title', '')} {c.get('rule', '')}") and c.get("status") in ("TEST", "LINKED", "DESCRIPTIVE")]
        cs = [{k: v for k, v in c.items() if k != "_t"} for c in sorted(cs, key=lambda c: not c["_t"])]     # a match in the title first
        being = [_study_spec(x)[0] for x in spec.get("studies", []) if not _study_rows(res, *_study_spec(x))]
        fams[fam] = {"tested": tested, "teacher_cards": cs[:8], "headline": "".join(h + ". " for h in heads).strip() or None,
                     "not_tested": (spec.get("untested_note", "") + (" (being tested: no ledger row yet)" if being else "")) if (spec.get("untested_note") or being) else None,
                     "words": (f"{fam}: " + ("".join(h + ". " for h in heads)) + ("; ".join(t["words"] for t in tested[:3]) if tested else "no registry test") +
                               (f". Teacher cards: " + "; ".join(f"{c['id']} {c['title']} ({c['verdict']})" for c in cs[:3]) if cs else "") +
                               (f". Not tested: {spec['untested_note']}" if spec.get("untested_note") else "") + ".")}
    return {"status": "ok", "rules": RULES, "source": "manifests/test_ledger.jsonl (latest verdict per study and version) and gold/teachers/summary.json",
            "verdict_meaning": "VALIDATED = held in both periods at the strict bar; CONDITIONAL = held, one period below the strict bar; REJECTED = did not hold; "
                               "OPPOSITE = the reverse of the claim showed up; INCONCLUSIVE = too little data to judge",
            "families": fams}


# ------------------------------------------------------------------------------------------------------------------------------ cli

if __name__ == "__main__":
    paths.ensure()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    j = run() if cmd == "run" else json.loads(_out().read_text())
    for p in list(j["indices"].values()) + list(j["stocks"].values()):
        print(p.get("words"))
    if j.get("errors"):
        print("errors:", j["errors"])
