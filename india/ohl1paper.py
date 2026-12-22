"""OHL1 paper: Madhav's open-high / open-low setup measured at real Kite prices from Tue 15 Dec 2026 (flag 443).

Madhav, 10 Dec 2026, after OHL1 failed its history test: "Ok, going forward we will add it to our paper and see how it goes. Make sure we had
the best plan around that idea with the research we had." On the plan (claude/plan-2026-12-10-ohl1-paper-line.md): "I agree with All, let's
get this done." The rules are india/registrations/ohl1_paper_v1.md (registered and pushed before any session, c269340b); this module does
what it says and nothing it does not. The trade rules are india/ohl1.py's (band 0.05%, 10:15 IST, stop open x (1 +/- 0.10%), target 1.5R,
out at the 15:15 bar's open; a bar touching both counts as stopped; a bar opening beyond the stop fills at its open): simulate() and the
cost model are imported from it, never copied.

A MEASURING line only: Rs 1 lakh notional per trade, never in the paper account, the allocation, the live-ready plan or any live rule.
Kite is read with GET only (india/kite.py has no order method; this module calls /quote and the historical candles). Files stay under
paper/ohl1/ on the Mac.

  python -m india.ohl1paper signal [date]   launchd, 23:44 Toronto Sunday to Friday nights (Indian Monday to Friday mornings): the session
                                             must be an NSE trading day (else nothing is written); the day's F&O list (the latest F&O day file
                                             before the session, names only, through sealed.read_fo_names) and its turnover ranks (the 60-session
                                             median up to the previous session, through the paper_lookback reader, as SP1 paper does); waits for
                                             10:15:05 IST; ONE GET /quote for the list (up to 500 a call); Line A, Line B and the yardstick picks
                                             (seed = the date as YYYYMMDD); writes paper/ohl1/<date>_signals.json and its sha256 before 10:20 IST.
                                             Nothing is added later.
  python -m india.ohl1paper score [date]    launchd, 06:20 Toronto Monday to Saturday (after the Indian close): every signal file of a closed
                                             session without a score; the day's 5-minute bars for the whole list (GET, at most 2 a second); exits
                                             as registered; the model cost (v1.2) and the measured cost -> paper/ohl1/<date>_scored.json
  python -m india.ohl1paper summary         sessions so far, by line, at both costs, against random, with everything the registration reports
                                             beside the pass mark -> paper/ohl1/summary.json. No verdict before 40 sessions.
  python -m india.ohl1paper dry             a DRY check, never a session (files under paper/ohl1/dry/): signal's logic on the current quote without
                                             waiting, score on the last full session's bars, and the signals that session's bars give at 10:15

Readings of the registration, stated so they can be checked:
  - Line B's "50 most-traded stocks of the day's F&O list": the turnover rank is taken within the day's F&O list (the study ranked every stock
    with 5-minute bars, about 610 a day, from the bars' turnover; here the cash file's turnover). The model cost reads the same rank.
  - Corporate-action days "where known": a split, bonus, consolidation or demerger with that ex-date in silver/corporate_actions/factors.parquet.
  - Measured cost, as written: the exchange and broker fees of india/costs.py (both legs, the session's rates, no modelled spread), plus the
    entry's quoted spread (ask - bid, as a share of the entry price) for the entry leg and the same again for the exit leg. The entry price is
    already the bid (short) or the ask (buy).
  - The yardstick's picks come from the list's stocks with a two-sided book at the read, with replacement, 20 per entered signal in the
    order of the signals' symbols. One set of picks serves a signal in both lines (Line B's signals are Line A's top-50 shorts).
  - Special sessions (manifests/special_sessions.json) are skipped, as SP1 paper skips them: the 15:15 exit does not exist on them.
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import json
import sys
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from india import costs, kite, ohl1, paths, sealed

IST = ZoneInfo("Asia/Kolkata")
REGISTRATION = "india/registrations/ohl1_paper_v1.md"
FIRST_SESSION = dt.date(2026, 12, 15)
BAND = 0.0005                      # registered: band 0.05%
STOP_PAD = ohl1.STOP_PAD           # stop = open x (1 +/- (band + 0.05%))
R_MULT = 1.5                       # target 1.5R from the entry
CHECK = ohl1.CHECKS["10:15"]       # the 10:15 bar (index 12 from 09:15)
EXIT_BAR = ohl1.EXIT_BAR           # the 15:15 bar
NBARS = ohl1.NBARS
NOTIONAL = ohl1.NOTIONAL
DRAWS = 20
TOP_B = 50
READ_AT = dt.time(10, 15, 5)
LATE_READ = dt.time(10, 18)        # a read after this is not a session (written down as a fault)
WRITE_BY = dt.time(10, 20)
CLOSED_AT = dt.time(15, 45)        # bars of a session are asked for only after this
RANK_SESSIONS, RANK_MIN = 60, 20   # the study's turnover rank: 60-session median, at least 20 sessions
RANK_LOOK_DAYS = 130               # calendar days read for 60 sessions
QUOTE_MAX = 500
VERDICT_SESSIONS, MIN_TRADES, BOOT_DRAWS, BOOT_SEED = 40, 150, 2000, 7
ROOT = paths.data_dir() / "paper" / "ohl1"
DRY_ROOT = ROOT / "dry"


def _ist_now() -> dt.datetime:
    return dt.datetime.now(IST)


def _fault(root: Path, day: dt.date, what: str) -> dict:
    root.mkdir(parents=True, exist_ok=True)
    row = {"date": day.isoformat(), "at": _ist_now().isoformat(timespec="seconds"), "fault": what}
    with (root / "faults.jsonl").open("a") as fh:
        fh.write(json.dumps(row) + "\n")
    return {"fault": what, "date": day.isoformat()}


# ------------------------------------------------------------------------------------------------------------- the calendar and the list

def specials() -> set[dt.date]:
    try:
        return {dt.date.fromisoformat(x) for x in json.loads((paths.manifest_dir() / "special_sessions.json").read_text())["dates"]}
    except (OSError, ValueError, KeyError):
        return set()


def is_session(day: dt.date, hol: set[dt.date], special: set[dt.date] | None = None) -> bool:
    """An NSE trading day (the holiday master the other live jobs use, india/dayplan.py), not a weekend and not a special session."""
    return day.weekday() < 5 and day not in hol and day not in (special or set())


def ca_names(day: dt.date) -> set[str]:
    """Stocks with a price-changing corporate action (split, bonus, consolidation, demerger) going ex on the day, where known."""
    p = paths.data_dir() / "silver" / "corporate_actions" / "factors.parquet"
    if not p.exists():
        return set()
    f = pd.read_parquet(p, columns=["symbol", "ex_date"])
    return {str(s) for s in f.loc[pd.to_datetime(f["ex_date"], errors="coerce").dt.date == day, "symbol"]}


def turnover_ranks(day: dt.date, names: list[str], cm: pd.DataFrame | None = None) -> dict[str, int]:
    """Rank within the day's F&O list (1 = most traded) by the median daily turnover of the last 60 sessions before the day (at least 20)."""
    if cm is None:
        cm = sealed.read_cm("paper_lookback", (day - dt.timedelta(days=RANK_LOOK_DAYS)).isoformat())
    c = cm[["date", "symbol", "turnover"]].copy()
    c["date"] = pd.to_datetime(c["date"]).dt.date
    c = c[(c["date"] < day) & c["symbol"].isin(set(names))]
    tv = c.groupby(["symbol", "date"])["turnover"].sum().reset_index().sort_values(["symbol", "date"])
    med = tv.groupby("symbol")["turnover"].apply(lambda s: float(s.tail(RANK_SESSIONS).median()) if len(s) >= RANK_MIN else np.nan).dropna()
    order = med.sort_values(ascending=False, kind="mergesort")
    return {str(s): i + 1 for i, s in enumerate(order.index)}


def day_list(day: dt.date) -> dict:
    fo = sealed.read_fo_names("ohl1_paper", day.isoformat())
    drop = ca_names(day)
    names = [s for s in fo["symbols"] if s not in drop]
    return {"fo_file_date": fo["file_date"], "names": names, "dropped_ca": sorted(set(fo["symbols"]) & drop),
            "ranks": turnover_ranks(day, names) if names else {}}


# ------------------------------------------------------------------------------------------------------------- the decision (pure)

def classify(o: float | None, h: float | None, l: float | None, band: float = BAND) -> str | None:
    """'short' (open-high: the high so far within the band above the open), 'buy' (open-low, the mirror), 'both' (no trade) or None."""
    if not o or o <= 0 or h is None or l is None:
        return None
    hi_ok, lo_ok = h <= o * (1 + band), l >= o * (1 - band)
    return "both" if hi_ok and lo_ok else ("short" if hi_ok else ("buy" if lo_ok else None))


def best_book(q: dict) -> tuple[float | None, float | None]:
    d = q.get("depth") or {}
    def first(xs):
        xs = [x for x in xs or [] if (x.get("price") or 0) > 0 and (x.get("quantity") or 0) > 0]
        return float(xs[0]["price"]) if xs else None
    return first(d.get("buy")), first(d.get("sell"))


def levels(side: int, open_: float, entry: float) -> tuple[float, float]:
    stop = open_ * (1 - side * (BAND + STOP_PAD))
    return stop, entry + side * R_MULT * abs(entry - stop)


def beyond_stop(side: int, entry: float, stop: float) -> bool:
    return entry >= stop if side < 0 else entry <= stop


def quote_rows(names: list[str], quotes: dict, ranks: dict, dry_last: bool = False) -> dict:
    rows = {}
    for s in names:
        q = quotes.get(f"NSE:{s}")
        if not q:
            continue
        o = (q.get("ohlc") or {})
        bid, ask = best_book(q)
        r = {"token": q.get("instrument_token"), "open": o.get("open"), "high": o.get("high"), "low": o.get("low"), "last": q.get("last_price"),
             "bid": bid, "ask": ask, "ts": q.get("timestamp"), "rank": ranks.get(s)}
        if dry_last and (bid is None or ask is None) and q.get("last_price"):
            r.update(bid=float(q["last_price"]), ask=float(q["last_price"]), dry_last_price=True)
        rows[s] = r
    return rows


def decide(day: dt.date, rows: dict) -> dict:
    """Line A (both sides, every name), Line B (shorts among the 50 most traded), the entries at the best bid or ask, and the yardstick."""
    counts = {"names_quoted": len(rows), "short": 0, "buy": 0, "two_way": 0, "missed": 0, "no_book": 0}
    sigs = []
    for s in sorted(rows):
        r = rows[s]
        kind = classify(r["open"], r["high"], r["low"])
        if kind == "both":
            counts["two_way"] += 1
            continue
        if kind is None:
            continue
        counts[kind] += 1
        side = -1 if kind == "short" else 1
        rk = r.get("rank")
        rec = {"symbol": s, "side": side, "kind": "open-high" if side < 0 else "open-low", "rank": rk, "open": r["open"], "high": r["high"],
               "low": r["low"], "bid": r["bid"], "ask": r["ask"], "line_a": True, "line_b": bool(side < 0 and rk is not None and rk <= TOP_B)}
        if r["bid"] is None or r["ask"] is None:
            rec["status"] = "no_book"
            counts["no_book"] += 1
        else:
            entry = r["bid"] if side < 0 else r["ask"]
            stop, target = levels(side, float(r["open"]), entry)
            rec.update(entry=entry, stop=stop, spread_frac=(r["ask"] - r["bid"]) / entry)
            if beyond_stop(side, entry, stop):
                rec["status"] = "missed"
                counts["missed"] += 1
            else:
                rec.update(status="entered", target=target)
        sigs.append(rec)
    counts["line_a_entered"] = sum(1 for x in sigs if x["status"] == "entered")
    counts["line_b_entered"] = sum(1 for x in sigs if x["status"] == "entered" and x["line_b"])
    return {"signals": sigs, "yardstick": yardstick(day, [x for x in sigs if x["status"] == "entered"], rows), "counts": counts}


def yardstick(day: dt.date, entered: list[dict], rows: dict) -> dict:
    """Per entered signal, 20 random names of the day's list (seed: the date as YYYYMMDD), same direction and signed stop distance from their
    own entry (their quoted bid or ask at the same read), the same 1.5R target."""
    rng = np.random.default_rng(int(day.strftime("%Y%m%d")))
    pool = sorted(s for s, r in rows.items() if r["bid"] is not None and r["ask"] is not None)
    out = {}
    if not pool:
        return out
    for sig in sorted(entered, key=lambda x: x["symbol"]):
        side, dist = sig["side"], (sig["stop"] - sig["entry"]) / sig["entry"]
        picks = []
        for i in rng.choice(len(pool), DRAWS, replace=True):
            p = pool[int(i)]
            r = rows[p]
            e = r["bid"] if side < 0 else r["ask"]
            stop = e * (1 + dist)
            picks.append({"symbol": p, "entry": e, "stop": stop, "target": e + side * R_MULT * abs(e - stop),
                          "spread_frac": (r["ask"] - r["bid"]) / e, "rank": r.get("rank")})
        out[sig["symbol"]] = picks
    return out


# ------------------------------------------------------------------------------------------------------------- the signal (10:15:05 IST)

def write_hashed(path: Path, payload: dict) -> str:
    """Write the file once and its sha256 beside it and in the hash ledger; returns the sha256."""
    path.parent.mkdir(parents=True, exist_ok=True)
    body = json.dumps(payload, indent=1, sort_keys=True, default=str).encode()
    sha = hashlib.sha256(body).hexdigest()
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(body)
    tmp.replace(path)
    path.with_suffix(".sha256").write_text(sha + "\n")
    with (path.parent / "hashes.jsonl").open("a") as fh:
        fh.write(json.dumps({"file": path.name, "sha256": sha, "written_at": _ist_now().isoformat(timespec="seconds")}) + "\n")
    return sha


def check_hash(path: Path) -> bool:
    try:
        want = path.with_suffix(".sha256").read_text().strip()
    except OSError:
        return False
    return hashlib.sha256(path.read_bytes()).hexdigest() == want


def read_quotes(k, names: list[str]) -> dict:
    out: dict = {}
    for i in range(0, len(names), QUOTE_MAX):
        out.update(k.get("/quote", params=[("i", f"NSE:{s}") for s in names[i:i + QUOTE_MAX]]) or {})
    return out


def signal(day: dt.date | None = None, *, dry: bool = False, now_fn=_ist_now, kite_factory=None, hol: set | None = None, lst: dict | None = None,
           sleep=time.sleep, log=print) -> dict:
    """The live read. DRY (never a session): no waiting, the current quote, files under paper/ohl1/dry/, an empty book after the close is
    replaced by the last price (labelled)."""
    root = DRY_ROOT if dry else ROOT
    started = now_fn()
    day = day or started.date()
    if not dry and day < FIRST_SESSION:
        return {"skipped": f"the line starts {FIRST_SESSION}"}
    if hol is None:
        from india import dayplan
        hol = dayplan.holidays()
    if not is_session(day, hol, specials()):
        log(f"{day} is not an NSE trading day: nothing is written")
        return {"skipped": f"{day} is not an NSE trading day"}
    out = root / f"{day}_signals.json"
    if out.exists() and not dry:
        return {"skipped": f"{out.name} is already written; nothing is added later"}
    lst = lst or day_list(day)
    if not lst["names"]:
        return _fault(root, day, f"no F&O list before {day} (latest file {lst['fo_file_date']})")
    log(f"{day}: {len(lst['names'])} names from the F&O file of {lst['fo_file_date']}, {len(lst['ranks'])} ranked, {len(lst['dropped_ca'])} dropped for a corporate action")
    kite_factory = kite_factory or (lambda: kite.Kite(rate_per_s=2.0))
    k = None
    while k is None:
        try:
            k = kite_factory()
        except kite.NeedLogin as e:
            if dry or now_fn().time() >= LATE_READ:
                return _fault(root, day, f"no Kite sign-in for the 10:15 read: {e}")
            log(f"waiting for the Kite sign-in: {e}")
            sleep(60)
    if not dry:
        at = dt.datetime.combine(day, READ_AT, IST)
        while (w := (at - now_fn()).total_seconds()) > 0:
            sleep(min(w, 30))
        if now_fn().time() >= LATE_READ:
            return _fault(root, day, f"the read would be late ({now_fn():%H:%M:%S} IST, after {LATE_READ}): not a session")
    read_started = now_fn()
    quotes = read_quotes(k, lst["names"])
    read_at = now_fn()
    rows = quote_rows(lst["names"], quotes, lst["ranks"], dry_last=dry)
    d = decide(day, rows)
    payload = {"line": "OHL1 paper (flag 443)", "registration": REGISTRATION, "date": day.isoformat(), "dry": dry,
               "job_started": started.isoformat(timespec="seconds"), "read_started": read_started.isoformat(timespec="milliseconds"),
               "read_at": read_at.isoformat(timespec="milliseconds"), "fo_file_date": lst["fo_file_date"], "names": len(lst["names"]),
               "dropped_ca": lst["dropped_ca"], "quote_calls": -(-len(lst["names"]) // QUOTE_MAX), "quotes": rows, **d}
    if dry:
        payload["dry_note"] = ("DRY CHECK, not a session: the quote was read with the market shut, so the day's open, high and low are the whole "
                               "last session's and the book is the after-close book")
        payload["dry_last_price_used"] = sum(1 for r in rows.values() if r.get("dry_last_price"))
    if not dry and now_fn().time() >= WRITE_BY:
        return _fault(root, day, f"the signal file would be written after {WRITE_BY} IST: not a session")
    sha = write_hashed(out, payload)
    log(f"{out.name} written, sha256 {sha[:16]}; Line A {d['counts']['line_a_entered']} entered, Line B {d['counts']['line_b_entered']}")
    return {"date": day.isoformat(), "file": str(out), "sha256": sha, "counts": d["counts"]}


# ------------------------------------------------------------------------------------------------------------- the score (after the close)

def bar_arrays(candles: list[list]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Kite 5-minute candles [ts, o, h, l, c, v] of one session -> open, high, low arrays of 75 bars from 09:15 (NaN where a bar is missing)."""
    O, H, L = (np.full(NBARS, np.nan) for _ in range(3))
    for c in candles:
        ts = str(c[0])
        j = (int(ts[11:13]) * 60 + int(ts[14:16]) - 555) // 5
        if 0 <= j < NBARS:
            O[j], H[j], L[j] = float(c[1]), float(c[2]), float(c[3])
    return O, H, L


def exits(items: list[dict], bars: dict) -> list[dict]:
    """items: symbol, side, entry, stop, target. The entry replaces the 10:15 bar's open (the study's price, kept as bar_open_1015), then
    india.ohl1.simulate: stop first when a bar touches both, a bar opening beyond the stop fills at its open, else the 15:15 bar's open."""
    out = [dict() for _ in items]
    ok = [i for i, it in enumerate(items) if it["symbol"] in bars and not np.isnan(bars[it["symbol"]][0][CHECK])
          and not np.isnan(bars[it["symbol"]][0][EXIT_BAR])]
    oks = set(ok)
    for i, it in enumerate(items):
        if i not in oks:
            out[i] = {"scored": False, "why": "no 10:15 or 15:15 bar"}
    if not ok:
        return out
    O = np.stack([bars[items[i]["symbol"]][0] for i in ok])
    H = np.stack([bars[items[i]["symbol"]][1] for i in ok])
    L = np.stack([bars[items[i]["symbol"]][2] for i in ok])
    bar_open = O[:, CHECK].copy()
    O[:, CHECK] = [items[i]["entry"] for i in ok]
    side = np.array([float(items[i]["side"]) for i in ok])
    sim = ohl1.simulate(O, H, L, CHECK, side, np.array([items[i]["stop"] for i in ok]), np.array([items[i]["target"] for i in ok]))
    for n, i in enumerate(ok):
        e = items[i]["entry"]
        out[i] = {"scored": True, "exit": float(sim["X"][n]), "how": str(sim["how"][n]), "gross": float(sim["gross"][n]),
                  "stop_slip": None if np.isnan(sim["stop_slip"][n]) else float(sim["stop_slip"][n]), "bar_open_1015": float(bar_open[n]),
                  # positive: the paper entry was better than the study's price (the 10:15 bar's open)
                  "entry_vs_study": float(-side[n] * (e / bar_open[n] - 1))}
    return out


def fees_frac(side: int, entry: float, exit_: float, day: dt.date) -> float:
    """india/costs.py's exchange and broker fees for both legs of an intraday trade of Rs 1 lakh at entry, the session's rates; no spread."""
    v_in, v_out = NOTIONAL, NOTIONAL * exit_ / entry
    buy, sell = (v_in, v_out) if side > 0 else (v_out, v_in)
    return (costs.cost("intraday", "buy", buy, day.year, when=day) + costs.cost("intraday", "sell", sell, day.year, when=day)) / NOTIONAL


def measured_cost(side: int, entry: float, exit_: float, spread_frac: float, day: dt.date) -> float:
    """Registered: the fees plus the entry's quoted spread for the entry leg and the same spread again for the exit leg."""
    return fees_frac(side, entry, exit_, day) + 2.0 * spread_frac


def model_cost(rank, gross: float, day: dt.date) -> float:
    """india/costs.py v1.2 exactly as the study took it (india.ohl1.cost_frac: the year's fees, the half-spread by rank plus half again)."""
    return float(ohl1.cost_frac(day.year, np.array([np.nan if rank is None else float(rank)]), np.array([gross]))[0])


def costed(it: dict, ex: dict, day: dt.date) -> dict:
    if not ex.get("scored"):
        return ex
    cm, cs = model_cost(it.get("rank"), ex["gross"], day), measured_cost(it["side"], it["entry"], ex["exit"], it["spread_frac"], day)
    return {**ex, "cost_model": cm, "cost_measured": cs, "net_model": ex["gross"] - cm, "net_measured": ex["gross"] - cs,
            "fees": fees_frac(it["side"], it["entry"], ex["exit"], day)}


def market_state(day: dt.date) -> dict:
    """The Nifty's trend state as the study read it (the previous close against its 50- and 200-day averages) and India VIX's previous
    close, through the paper_context reader; the VIX band uses the study's build-year cut-offs (ohl1_results_v1.json)."""
    try:
        d = sealed.read_index("paper_context", (day - dt.timedelta(days=420)).isoformat(), ["NIFTY 50", "INDIA VIX"])
        d["date"] = pd.to_datetime(d["date"]).dt.date
        d = d[d["date"] < day].sort_values("date")
        n = d[d["index_name"] == "NIFTY 50"]["close"].astype(float).to_numpy()
        v = d[d["index_name"] == "INDIA VIX"]["close"].astype(float).to_numpy()
        trend = "missing"
        if len(n) >= 200:
            c, s50, s200 = n[-1], n[-50:].mean(), n[-200:].mean()
            trend = "up" if c > s50 and c > s200 else ("down" if c < s50 and c < s200 else "mixed")
        vix = float(v[-1]) if len(v) else None
        cut = json.loads((ohl1.REG / "ohl1_results_v1.json").read_text())["check"]["vix_cutoffs_build"]
        band = None if vix is None else ("low" if vix <= cut[0] else ("mid" if vix <= cut[1] else "high"))
        return {"trend": trend, "vix_prev": vix, "vix_band": band, "vix_cutoffs_build": cut}
    except Exception as e:  # noqa: BLE001 - context is reported beside the line, never part of the pass
        return {"trend": "missing", "vix_prev": None, "vix_band": None, "error": f"{type(e).__name__}: {str(e)[:120]}"}


def fetch_bars(k, rows: dict, day: dt.date, log=print) -> dict:
    bars, missing = {}, []
    for s in sorted(rows):
        tok = rows[s].get("token")
        if not tok:
            missing.append(s)
            continue
        try:
            bars[s] = bar_arrays(k.historical(int(tok), "5minute", day, day))
        except kite.NeedLogin:
            raise
        except Exception as e:  # noqa: BLE001 - one stock's bars failing leaves its trades unscored (counted), not the session
            missing.append(s)
            log(f"bars for {s} failed: {type(e).__name__}")
    return {"bars": bars, "missing": missing}


def score_day(day: dt.date, *, root: Path = ROOT, k=None, bars: dict | None = None, state: dict | None = None, log=print) -> dict:
    src = root / f"{day}_signals.json"
    if not check_hash(src):
        return _fault(root, day, f"{src.name}: missing, or its sha256 does not match: not scored")
    sig = json.loads(src.read_text())
    missing = []
    if bars is None:
        k = k or kite.Kite(rate_per_s=2.0)
        got = fetch_bars(k, sig["quotes"], day, log)
        bars, missing = got["bars"], got["missing"]
        _save_bars(root, day, bars)
    entered = [s for s in sig["signals"] if s["status"] == "entered"]
    trades = []
    for s, ex in zip(entered, exits(entered, bars)):
        t = {**{x: s[x] for x in ("symbol", "side", "kind", "rank", "line_a", "line_b", "entry", "stop", "target", "spread_frac", "bid", "ask")},
             **costed(s, ex, day)}
        picks = sig["yardstick"].get(s["symbol"], [])
        pr = [costed(p, e, day) for p, e in zip([{**p, "side": s["side"]} for p in picks], exits([{**p, "side": s["side"]} for p in picks], bars))]
        pr = [p for p in pr if p.get("scored")]
        t["yard_n"] = len(pr)
        t["yard_measured"] = float(np.mean([p["net_measured"] for p in pr])) if pr else None
        t["yard_model"] = float(np.mean([p["net_model"] for p in pr])) if pr else None
        trades.append(t)
    payload = {"line": "OHL1 paper (flag 443)", "registration": REGISTRATION, "date": day.isoformat(), "dry": sig.get("dry", False),
               "signals_sha256": src.with_suffix(".sha256").read_text().strip(), "scored_at": _ist_now().isoformat(timespec="seconds"),
               "counts": {**sig["counts"], "scored": sum(1 for t in trades if t.get("scored")), "unscored": sum(1 for t in trades if not t.get("scored")),
                          "bars_missing": len(missing)},
               "market": state if state is not None else market_state(day), "trades": trades,
               "not_entered": [{x: s.get(x) for x in ("symbol", "side", "status", "rank", "line_b", "bid", "ask", "open")} for s in sig["signals"] if s["status"] != "entered"]}
    sha = write_hashed(root / f"{day}_scored.json", payload)
    log(f"{day}_scored.json written ({payload['counts']['scored']} scored), sha256 {sha[:16]}")
    return payload


def _save_bars(root: Path, day: dt.date, bars: dict) -> None:
    p = root / "bars" / f"{day}.json.gz"
    p.parent.mkdir(parents=True, exist_ok=True)
    body = {s: [[None if np.isnan(x) else float(x) for x in a] for a in v] for s, v in bars.items()}
    p.write_bytes(gzip.compress(json.dumps(body).encode()))


def score(day: dt.date | None = None, *, root: Path = ROOT, now_fn=_ist_now, log=print) -> dict:
    """The launchd entry: every signal file of a closed session with no score yet (or the one day asked for)."""
    now = now_fn()
    if day is not None:
        days = [day]
    else:
        days = sorted(dt.date.fromisoformat(p.name[:10]) for p in root.glob("*_signals.json") if not (root / f"{p.name[:10]}_scored.json").exists())
    done, k = {}, None
    for d in days:
        if (d, CLOSED_AT) > (now.date(), now.time()):
            done[d.isoformat()] = "the session has not closed yet"
            continue
        k = k or kite.Kite(rate_per_s=2.0)
        r = score_day(d, root=root, k=k, log=log)
        done[d.isoformat()] = r.get("fault") or r["counts"]
    return {"scored": done} if done else {"scored": "nothing waiting"}


# ------------------------------------------------------------------------------------------------------------- the summary

def _frame(root: Path) -> tuple[pd.DataFrame, list[dict]]:
    rows, days = [], []
    for p in sorted(root.glob("*_scored.json")):
        if not check_hash(p):
            continue
        s = json.loads(p.read_text())
        if s.get("dry"):
            continue
        days.append({"date": s["date"], "counts": s["counts"], "market": s.get("market", {})})
        for t in s["trades"]:
            if t.get("scored"):
                rows.append({**t, "date": pd.Timestamp(s["date"]), "trend": s.get("market", {}).get("trend"), "vix_band": s.get("market", {}).get("vix_band")})
    df = pd.DataFrame(rows)
    if len(df):
        for c in ("stop_slip", "yard_measured", "yard_model", "rank"):
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df, days


def _line(t: pd.DataFrame) -> dict:
    if t.empty:
        return {"trades": 0}
    rng = np.random.default_rng(BOOT_SEED)
    days = t["date"].to_numpy()
    ym = t["yard_measured"].astype(float)
    diff = (t["net_measured"] - ym).to_numpy()
    ok = ~np.isnan(diff)
    p1 = ohl1.boot_p(t["net_measured"].to_numpy(), days, rng, BOOT_DRAWS)
    p2 = ohl1.boot_p(diff[ok], days[ok], rng, BOOT_DRAWS)
    d = ohl1.describe(t.assign(net=t["net_measured"]))
    return {**d, "mean_net_measured_pct": round(100 * float(t["net_measured"].mean()), 4), "mean_net_model_pct": round(100 * float(t["net_model"].mean()), 4),
            "mean_gross_pct": round(100 * float(t["gross"].mean()), 4), "random_measured_pct": round(100 * float(ym.mean()), 4),
            "random_model_pct": round(100 * float(t["yard_model"].astype(float).mean()), 4), "vs_random_measured_pct": round(100 * float(np.nanmean(diff)), 4),
            "p_mean_above_0": round(p1, 4), "p_vs_random": round(p2, 4), "expectancy_rs_per_lakh": round(float(t["net_measured"].mean()) * NOTIONAL, 1),
            "measured_cost_pct": round(100 * float(t["cost_measured"].mean()), 4), "model_cost_pct": round(100 * float(t["cost_model"].mean()), 4),
            "entry_vs_study_pct": round(100 * float(t["entry_vs_study"].mean()), 4)}


def _liq(rank) -> str:
    return "unranked" if rank is None or rank != rank else ("top 50" if rank <= 50 else ("51-100" if rank <= 100 else "101+"))


def summary(root: Path = ROOT, write: bool = True) -> dict:
    df, days = _frame(root)
    n = len(days)
    res = {"line": "OHL1 paper (flag 443)", "registration": REGISTRATION, "sessions": n, "first": days[0]["date"] if days else None,
           "last": days[-1]["date"] if days else None, "made_at": _ist_now().isoformat(timespec="seconds"), "lines": {}}
    for name, col in (("A", "line_a"), ("B", "line_b")):
        t = df[df[col].astype(bool)] if len(df) else df
        res["lines"][name] = _line(t)
        if len(t):
            res["lines"][name]["by_liquidity"] = {k: {"trades": int(len(g)), "measured_cost_pct": round(100 * float(g["cost_measured"].mean()), 4),
                                                      "model_cost_pct": round(100 * float(g["cost_model"].mean()), 4),
                                                      "spread_pct": round(100 * float(g["spread_frac"].mean()), 4)}
                                                  for k, g in t.groupby(t["rank"].map(_liq))}
            res["lines"][name]["by_trend"] = {k: ohl1.describe(g.assign(net=g["net_measured"])) for k, g in t.groupby(t["trend"].fillna("missing"))}
            res["lines"][name]["by_vix_band"] = {k: ohl1.describe(g.assign(net=g["net_measured"])) for k, g in t.groupby(t["vix_band"].fillna("missing"))}
    res["counts"] = {k: int(sum(d["counts"].get(k, 0) for d in days)) for k in ("short", "buy", "two_way", "missed", "no_book", "unscored")}
    faults = []
    if (root / "faults.jsonl").exists():
        faults = [json.loads(x) for x in (root / "faults.jsonl").read_text().splitlines() if x.strip()]
    res["faults"] = faults[-10:]
    if n < VERDICT_SESSIONS:
        res["verdict"] = f"no verdict: {n} of {VERDICT_SESSIONS} sessions (numbers only{'; the 20-session report' if n >= 20 else ''})"
    else:
        res["verdict"] = verdict(res["lines"])
    if write:
        root.mkdir(parents=True, exist_ok=True)
        (root / "summary.json").write_text(json.dumps(res, indent=1, default=str))
    return res


def verdict(lines: dict) -> dict:
    """The registered pass mark, per line: 1 mean net after measured costs above 0, 2 beats random, 3 at least 150 trades; Holm across the two
    lines (each line's p is the larger of its two): the smaller under 0.025, then the other under 0.05."""
    p = {k: max(v.get("p_mean_above_0", 1.0), v.get("p_vs_random", 1.0)) if v.get("trades") else 1.0 for k, v in lines.items()}
    order = sorted(p, key=p.get)
    out, still = {}, True
    for i, k in enumerate(order):
        v = lines[k]
        marks = v.get("trades", 0) >= MIN_TRADES and v.get("mean_net_measured_pct", -1) > 0 and v.get("vs_random_measured_pct", -1) > 0
        ok = still and marks and p[k] < (0.025 if i == 0 else 0.05)
        out[k] = {"pass": bool(ok), "p": p[k], "threshold": 0.025 if i == 0 else 0.05}
        still = still and ok
    return out


# ------------------------------------------------------------------------------------------------------------- the dry check

def bar_replay(bars: dict, ranks: dict) -> dict:
    """The signals the session's own bars give at 10:15 (the study's reading: every bar before 10:15 within the band of the 09:15 open)."""
    c = {"short": 0, "buy": 0, "two_way": 0, "line_b": 0, "names": 0}
    for s, (O, H, L) in bars.items():
        if np.isnan(O[0]) or np.isnan(O[CHECK]):
            continue
        c["names"] += 1
        k = classify(O[0], np.nanmax(H[:CHECK]), np.nanmin(L[:CHECK]))
        if k == "both":
            c["two_way"] += 1
        elif k:
            c[k] += 1
            if k == "short" and (ranks.get(s) or 10**9) <= TOP_B:
                c["line_b"] += 1
    return c


def dry(log=print) -> dict:
    from india import dayplan
    now = _ist_now()
    hol = dayplan.holidays()
    day = now.date() if now.time() >= CLOSED_AT else now.date() - dt.timedelta(days=1)
    while not is_session(day, hol, specials()):
        day -= dt.timedelta(days=1)
    lst = day_list(day)
    s = signal(day, dry=True, hol=hol, lst=lst, log=log)
    if "file" not in s:
        return {"dry": True, "signal": s}
    sc = score_day(day, root=DRY_ROOT, log=log)
    bars = {}
    raw = json.loads(gzip.decompress((DRY_ROOT / "bars" / f"{day}.json.gz").read_bytes()))
    for sym, arrs in raw.items():
        bars[sym] = tuple(np.array([np.nan if x is None else x for x in a], dtype=float) for a in arrs)
    sig = json.loads((DRY_ROOT / f"{day}_signals.json").read_text())
    top = [r for r in sig["quotes"].values() if (r.get("rank") or 10**9) <= TOP_B and r.get("bid") and r.get("ask") and not r.get("dry_last_price")]
    spreads = sorted((r["ask"] - r["bid"]) / ((r["ask"] + r["bid"]) / 2) for r in top)
    res = {"dry": True, "session": day.isoformat(), "signal_file_sha256": s["sha256"], "names": sig["names"], "fo_file_date": sig["fo_file_date"],
           "signals_from_the_whole_day_quote": s["counts"], "signals_from_the_bars_at_1015": bar_replay(bars, lst["ranks"]),
           "after_close_book_top50": {"with_book": len(top), "median_spread_pct": round(100 * float(np.median(spreads)), 4) if spreads else None},
           "model_round_trip_top50_pct": round(100 * model_cost(1, 0.0, day), 4),
           "scored": sc.get("counts"), "dry_last_price_used": sig.get("dry_last_price_used")}
    (DRY_ROOT / f"{day}_dry_check.json").write_text(json.dumps(res, indent=1, default=str))
    return res


if __name__ == "__main__":
    paths.ensure()
    cmd = sys.argv[1] if len(sys.argv) > 1 else "signal"
    arg = sys.argv[2:]
    lg = lambda s: print(f"[{dt.datetime.now(IST):%Y-%m-%d %H:%M:%S} IST] {s}", flush=True)  # noqa: E731
    if cmd == "signal":
        print(json.dumps(signal(dt.date.fromisoformat(arg[0]) if arg else None, log=lg), indent=1, default=str))
    elif cmd == "score":
        print(json.dumps(score(dt.date.fromisoformat(arg[0]) if arg else None, log=lg), indent=1, default=str))
    elif cmd == "summary":
        r = summary()
        print(json.dumps({k: r[k] for k in ("sessions", "first", "last", "verdict", "counts")}, indent=1, default=str))
    elif cmd == "dry":
        print(json.dumps(dry(lg), indent=1, default=str))
    else:
        raise SystemExit(__doc__)
