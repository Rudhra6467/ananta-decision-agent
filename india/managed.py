"""The managed paper book (Madhav, 30 Oct 2026: "Your duty is to do paper ... pick the replacements and you have to trade the replacements in
paper so you know how your reasoning was"; "yes, sounds reasonable. lets do it" to the plan in
claude/review-2026-10-30-outsider-conversation-and-managed-book-plan.md).

A fourth paper book that starts from the account twin's holdings and ACTS on the evening cut list: each cut frees rupees, and those rupees buy a
replacement chosen by the rules that proved themselves (not losing), on paper, tracked against the twin, the frozen portfolio and the Nifty 500.

  python -m india.managed run [day]      evening: fill the plan written for the session that just closed, mark, apply exits, write tomorrow's plan
  python -m india.managed score          +5 / +20 sessions after each plan: was the cut right, did the replacement rise (the replacement ledger)
  python -m india.managed show

The daily cycle (all paper; nothing is placed, india/leakcheck.py holds)
  evening (Toronto; before the next Indian open)
    1. fill: the plan written yesterday evening for today's session fills at today's OFFICIAL OPEN from the exchange's own bhavcopy, plus 0.1%
       slippage and india/costs.py delivery costs. A buy whose open gapped more than max_gap_pct above the previous close is skipped and said so
       (the no-chase rule, E04/P01). Sells fill at the open less 0.1%.
    2. mark: every position at today's close.
    3. exits for replacements: a close at or under the fixed stop (stop_pct below entry) -> sold at the next open; after min_hold_sessions, a close
       under its 200-day average -> sold at the next open. The twin's original holdings leave only through the cut list.
    4. plan for the next session: the cuts (the allocator's REDUCE / TRIM / TIDY suggestions on names this book holds, plus the exits above; a
       name is not cut twice inside reentry_sessions), the rupees they free, and for each cut a replacement from the Nifty 500 passing every
       filter (above its 50- and 200-day averages, not stretched: RSI under 70 and under max_dist_sma50 above the 50-day, not up more than
       max_ret_20 in 20 sessions, not a 40%-down name, calm: its 60-day volatility in the lower half of the survivors, liquid, a sector not over
       max_sector_pct of the stock book after the buy), ranked by calm then by strength against the Nifty 500; at most max_new_per_week new
       names a week. "No change" is a valid plan. The plan is written to paper/managed/plans.jsonl with a sha chain (each row carries the sha of
       the row before it) and is refused on or after 09:15 IST of the session it is for, so it is a forecast, never hindsight.
  nightly: score() grades every plan at +5 and +20 sessions (did the cut name fall, did the replacement rise, replacement minus cut).
  benchmark: india/account.py adds this book to paper/account/benchmark.jsonl (managed_ret_pct); nothing is read into any gap before 60 sessions.
Every row records the sha of india/paper_config.json (pinned; the books.managed section was added on Madhav's yes of 30 Oct 2026).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import sys
from pathlib import Path

import pandas as pd

from india import allocator, costs, paths

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
CFG_FILE = Path(__file__).with_name("paper_config.json")


def _dir() -> Path:
    d = paths.data_dir() / "paper" / "managed"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _load(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    except OSError:
        return []


def _write_jsonl(p: Path, rows: list[dict]) -> None:
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))


def cfg() -> dict:
    c = json.loads(CFG_FILE.read_text())
    m = dict(c["books"]["managed"])
    m["config_sha"] = hashlib.sha256(CFG_FILE.read_bytes()).hexdigest()[:16]
    return m


# ------------------------------------------------------------------------------------------------------------------------ calendar

def holidays() -> set:
    try:
        from india import dayplan
        return dayplan.holidays(refresh=False)
    except Exception:  # noqa: BLE001
        return set()


def next_session(after: dt.date) -> dt.date:
    hol = holidays()
    d = after + dt.timedelta(days=1)
    while d.weekday() >= 5 or d in hol:
        d += dt.timedelta(days=1)
    return d


def sessions_between(a: str, b: str) -> int:
    """Trading sessions after day a up to and including day b (a < b)."""
    hol = holidays()
    da, db = dt.date.fromisoformat(a), dt.date.fromisoformat(b)
    n, d = 0, da
    while d < db:
        d += dt.timedelta(days=1)
        if d.weekday() < 5 and d not in hol:
            n += 1
    return n


# ------------------------------------------------------------------------------------------------------------------------ bars and features

def bars() -> pd.DataFrame:
    """Adjusted daily bars for the lookback (the paper book's own reader; live data, the research is untouched)."""
    from india import paper
    df = paper.load_adjusted()
    keep = ["symbol", "date", "adj_open", "adj_high", "adj_low", "adj_close", "volume"]
    if "turnover" in df:
        keep.append("turnover")
    df = df[keep].rename(columns={"adj_open": "open", "adj_high": "high", "adj_low": "low", "adj_close": "close"})
    df["date"] = pd.to_datetime(df["date"])
    return df.sort_values(["symbol", "date"]).reset_index(drop=True)


def nifty500() -> dict:
    """symbol -> industry from the newest Nifty 500 constituent list NSE published (bronze/indices/nifty500_<date>.csv)."""
    fs = sorted((paths.data_dir() / "bronze" / "indices").glob("nifty500_*.csv"))
    if not fs:
        return {}
    df = pd.read_csv(fs[-1])
    cols = {c.strip().lower(): c for c in df.columns}
    sym, ind = cols.get("symbol"), cols.get("industry")
    return {str(r[sym]).strip(): str(r[ind]).strip() if ind else "unknown" for _, r in df.iterrows() if sym}


def features(df: pd.DataFrame, day: str) -> pd.DataFrame:
    """One row per symbol as of `day`: close, sma50, sma200, rsi14, ret_20, ret_120, dist from the 250-day high, 60-day volatility, median turnover."""
    d = df[df["date"] <= pd.Timestamp(day)]
    out = []
    for sym, g in d.groupby("symbol"):
        c = g["close"].astype(float).reset_index(drop=True)
        if len(c) < 210:
            continue
        delta = c.diff()
        up, dn = delta.clip(lower=0), -delta.clip(upper=0)
        au, ad = up.ewm(alpha=1 / 14, adjust=False).mean(), dn.ewm(alpha=1 / 14, adjust=False).mean()
        rsi = float((100 - 100 / (1 + (au.iloc[-1] / ad.iloc[-1]))) if ad.iloc[-1] > 0 else 100.0)
        rets = c.pct_change().dropna()
        turn = float(g["turnover"].tail(60).median()) if "turnover" in g else None
        atr = None                                       # 21 Nov 2026 (managed-v3): the 14-day average true range as a share of the close
        if "high" in g and "low" in g:
            h, lo = g["high"].astype(float).reset_index(drop=True), g["low"].astype(float).reset_index(drop=True)
            tr = pd.concat([h - lo, (h - c.shift()).abs(), (lo - c.shift()).abs()], axis=1).max(axis=1)
            atr = float(tr.tail(14).mean() / c.iloc[-1]) if c.iloc[-1] > 0 else None
        out.append({"symbol": sym, "date": str(g["date"].iloc[-1].date()), "close": float(c.iloc[-1]), "sma50": float(c.tail(50).mean()), "sma200": float(c.tail(200).mean()),
                    "rsi14": rsi, "ret_20": float(c.iloc[-1] / c.iloc[-21] - 1), "ret_120": float(c.iloc[-1] / c.iloc[-121] - 1) if len(c) > 121 else None, "ret_60": float(c.iloc[-1] / c.iloc[-61] - 1),
                    "off_high_250": float(c.iloc[-1] / c.tail(250).max() - 1), "vol60": float(rets.tail(60).std() * math.sqrt(250)), "turnover_med60": turn,
                    "prev_close": float(c.iloc[-2]), "atr14_pct": atr})
    return pd.DataFrame(out)


# ------------------------------------------------------------------------------------------------------------------------ the book

def open_book(day: str) -> dict | None:
    """Starts from the account twin as it stands: the same positions, cash and options sleeve, so the four books are comparable from one start."""
    twin = _load(paths.data_dir() / "paper" / "account" / "state.json")
    if not twin:
        return None
    pos = {s: {"qty": int(v["qty"]), "avg": float(v["avg"]), "last": float(v["last"]), "source": "twin", "entered": twin.get("snapshot_day")} for s, v in twin["positions"].items() if v["qty"] > 0}
    value = sum(v["qty"] * v["last"] for v in pos.values()) + float(twin["cash_inr"]) + float(twin["options_inr"])
    return {"opened_at": _now(), "opened_from": "paper/account/state.json (the account twin)", "start_day": day, "start_inr": round(value, 2),
            "positions": pos, "cash_inr": round(float(twin["cash_inr"]), 2), "options_inr": float(twin["options_inr"]), "trades": [], "costs_inr": 0.0,
            "filled_plans": [], "cut_days": {}, "sessions": []}


def value_of(book: dict) -> float:
    return sum(v["qty"] * v["last"] for v in book["positions"].values()) + book["cash_inr"] + book["options_inr"]


def _known_day(r: dict) -> str:
    """The Indian day a scored trade's result became known: the day its row was scored (the scorer runs after each close, so for a trade
    scored on time it is its exit day; a late row is known the day it is scored)."""
    return str(r.get("scored_at") or "")[:10] or str(r.get("exit_day") or "")[:10] or str(r.get("date") or "")


def _exit_day(r: dict) -> str:
    """The day a scored trade closed: its own field (written from 12 Nov), else, for an older row scored on time, the day it was scored."""
    return str(r.get("exit_day") or "")[:10] or ("" if r.get("scored_late") else str(r.get("scored_at") or "")[:10]) or str(r.get("date") or "")


def options_line(start_day: str, upto_day: str | None = None) -> dict:
    """The options line's paper result as the account counts it. 12 Nov 2026 (the keen outside audit, G-11; Madhav's yes of 12 Nov 01:52):
    the account counted the options money at the flat amount set aside, so the line's result was in no account figure; it now counts the
    line at its own value, with a sentence. One row per trade (a late score follows its note in the append-only ledger, G-01), realistic
    fills. A trade counts when it closed after the book's start day: an open lot counts at its cost (inside the money set aside) until it is
    scored, so the lot open at the book's first close (30 Oct, sold at the 2 Nov open) counts whole, and the 4 trades closed before the book
    existed do not. Up to `upto_day`, a trade counts from the day its result was known, as a row written that day counts it (the outside
    check of 12 Nov, N5 and N7: a trade counted on its decision day put the next session's open into a row written before it). A trade
    noted with no result is named in left_out (G-01: every total says it leaves it out)."""
    rows: dict = {}
    noted: dict = {}
    for r in _jsonl(paths.data_dir() / "paper" / "sp1" / "outcomes.jsonl"):
        if r.get("kind") == "outcome":
            k = (str(r.get("date")), str(r.get("index")))
            if "index_proxy" in r:
                rows[k] = r
            else:
                noted[k] = r
    nets, no_price = [], []
    for k, r in rows.items():
        if not (_exit_day(r) > start_day and (upto_day is None or _known_day(r) <= upto_day)):
            continue
        opt = (r.get("legs") or {}).get("option")
        net = (opt or {}).get("net_rs_realistic")
        if isinstance(net, (int, float)):
            nets.append(net)
        elif isinstance(opt, dict):
            # 12 Nov 2026 (the confirm check of repair 4, C1): a trade scored with no price for its option (Kite had no candles at the exit
            # minute) was in no total and named by none; it is left out, and said so, as the screens' own count already did
            no_price.append(k)
    left = [{"date": d, "index": i} for (d, i) in sorted(noted) if (d, i) not in rows and d >= start_day and (upto_day is None or d <= upto_day)]
    left = sorted(left + [{"date": d, "index": i, "why": "no option price"} for (d, i) in no_price], key=lambda x: (x["date"], x["index"]))
    exp, today = _option_expiries(), _today_ist()
    for x in left:                                                   # C4: once its option has expired, a left-out trade is never scored
        e = exp.get((x["date"], x["index"]))
        if e:
            x["expiry"], x["never"] = e, today > e
    return {"result_inr": round(sum(nets), 2), "trades": len(nets), "left_out": left}


def _today_ist() -> str:
    return dt.datetime.now(IST).date().isoformat()


def _option_expiries() -> dict:
    """(date, index) -> the option contract's expiry day of each decided trade, from the options line's decisions ledger."""
    out: dict = {}
    for r in _jsonl(paths.data_dir() / "paper" / "sp1" / "decisions.jsonl"):
        e = str(((r.get("contracts") or {}).get("option") or {}).get("expiry") or "")[:10]
        if r.get("kind") == "decision" and e:
            out[(str(r.get("date")), str(r.get("index")))] = e
    return out


def options_words(set_aside: float, ol: dict, start_day: str) -> str:
    """The sentence every account total carries (G-11), short enough for a screen's line (22 words at most). 12 Nov (the outside check
    of repair 4, N4 and N5): it names its own window (the book's start), since the Options page's own figure counts from the line's start,
    and it says a trade it leaves out. An open lot counts at its cost until it is scored (OPEN_LOT, for the voice)."""
    res = float(ol.get("result_inr") or 0)
    n = int(ol.get("trades") or 0)
    lo = len(ol.get("left_out") or [])
    try:
        d = dt.date.fromisoformat(str(start_day)[:10])
        began = f" ({d.day} {d:%b})"
    except ValueError:
        began = ""
    return (f"Options count at ₹{set_aside:,.0f} set aside and {'+' if res >= 0 else '−'}₹{abs(res):,.0f} from {n} trade{'s' if n != 1 else ''} "
            f"since the book began{began}" + (f"; {lo} trade{'s' if lo != 1 else ''} left out." if lo else "."))


OPEN_LOT = "An open options lot counts at its cost until it is scored at its exit."

# 12 Nov 2026 (audit repair 4; the outside check of 12 Nov, N9): the two cuts the old rules made on 2 Nov stay in the ledger as they
# happened (it is never rewritten); their marks are written beside it, once, by the code that writes the view, not by a hand step.
OLD_RULE_MARKS = (
    {"plan": "mp-2026-11-02", "for_session": "2026-11-02", "symbol": "JIOFIN", "side": "SELL", "qty": 59, "by": "G-07",
     "mark": "This sale was sized from your real account's 119 shares, not the book's 73: it sold 59 (81%) under halving it. "
             "Cuts are now sized from the book's own shares."},
    {"plan": "mp-2026-11-02", "for_session": "2026-11-02", "symbol": "KARURVYSYA", "side": "SELL", "qty": 6, "by": "G-17",
     "mark": "This sale halved a holding Ananta has no price study on, 'to limit the damage if the slide continues', with no slide "
             "measured. Such a holding is now not graded and never cut."},
)


def ensure_marks() -> int:
    """Writes each of OLD_RULE_MARKS once to paper/managed/marks.jsonl (append-only), when its ledger row is there; returns how many it
    wrote. Run before every view is written, so the view carries them from its first run after go-live."""
    p = _dir() / "marks.jsonl"
    have = {(m.get("plan"), m.get("symbol"), m.get("side")) for m in _jsonl(p)}
    led = {(r.get("plan"), r.get("symbol"), r.get("side"), int(r.get("qty") or 0)) for r in _jsonl(_dir() / "ledger.jsonl") if r.get("filled")}
    n = 0
    for m in OLD_RULE_MARKS:
        if (m["plan"], m["symbol"], m["side"]) in have or (m["plan"], m["symbol"], m["side"], m["qty"]) not in led:
            continue
        with p.open("a") as f:
            f.write(json.dumps({**m, "at": _now()}) + "\n")
        n += 1
    return n


def _plans() -> list[dict]:
    return _jsonl(_dir() / "plans.jsonl")


def _sha(row: dict) -> str:
    return hashlib.sha256(json.dumps({k: v for k, v in row.items() if k != "sha"}, sort_keys=True).encode()).hexdigest()


def chain_ok() -> tuple[bool, str]:
    prev = ""
    for i, r in enumerate(_plans()):
        if r.get("prev_sha", "") != prev or _sha(r) != r.get("sha"):
            return False, f"plan {i} ({r.get('for_session')}) breaks the chain"
        prev = r["sha"]
    return True, "chain intact"


# ------------------------------------------------------------------------------------------------------------------------ fill, mark, exits

def fill(book: dict, day: str, df: pd.DataFrame, c: dict) -> list[dict]:
    """Fill the plan written for `day` at the day's official open (bhavcopy), with slippage and costs; the no-chase check on every buy."""
    plan = next((p for p in _plans() if p.get("for_session") == day), None)
    if not plan or plan["id"] in book["filled_plans"]:
        return []
    today = df[df["date"] == pd.Timestamp(day)].set_index("symbol")
    prev = df[df["date"] < pd.Timestamp(day)].groupby("symbol").tail(1).set_index("symbol")
    slip = c["slippage_pct"] / 100
    done = []
    freed: dict[str, float] = {}                                       # 13 Nov: what each cut really brought in today, after its cost
    for cut in plan.get("cuts") or []:
        sym, p = cut["symbol"], book["positions"].get(cut["symbol"])
        t = {"plan": plan["id"], "day": day, "side": "SELL", "symbol": sym, "why": cut.get("why"), "kind": cut.get("kind")}
        if not p or sym not in today.index:
            t["skipped"] = "not held" if not p else "no bar for the day (not traded or suspended): tried again tomorrow"
            done.append(t)
            continue
        price = float(today.loc[sym, "open"]) * (1 - slip)
        # 13 Nov 2026 (Madhav's yes, 13:16): a cut is a SHARE of this book's own shares, taken at the fill. Sized in rupees at the last
        # price the book had, a halving sold more than half when the stock opened lower (sized at 50, opening at 40: about 62%), and a
        # holding left at an older price made that likelier. A plan written before this day carries no share: it fills in rupees, as written.
        # Its outside check the same day: the nearest whole share, a tie going down (rounded down, "half" of 100 was 49 as often as 50,
        # because the allocator rounds its rupees to 100); and every sale row says how it was sized, so results can be counted apart.
        if cut.get("all"):
            qty, sized = p["qty"], "all"
        elif cut.get("share") is not None:
            qty, sized = min(p["qty"], max(1, math.ceil(p["qty"] * float(cut["share"]) - 0.5 - 1e-9))), "share"
        else:
            qty, sized = min(p["qty"], max(1, math.floor(float(cut["inr"]) / price))), "rupees"
        value = qty * price
        k = costs.cost("delivery", "sell", value)
        p["qty"] -= qty
        if p.get("index_qty"):                                         # managed-v4: never more cut-units than units held
            p["index_qty"] = min(int(p["index_qty"]), p["qty"])
        book["cash_inr"] += value - k
        book["costs_inr"] += k
        freed[sym] = freed.get(sym, 0.0) + value - k
        book["cut_days"][sym] = day
        t.update({"qty": qty, "price": round(price, 2), "value_inr": round(value, 2), "cost_inr": round(k, 2), "pnl_inr": round(qty * (price - p["avg"]) - k, 2), "filled": True,
                  "sized": sized, **({"share": cut["share"]} if sized == "share" else {})})
        if p["qty"] <= 0:
            del book["positions"][sym]
        done.append(t)
    for buy in plan.get("buys") or []:
        sym = buy["symbol"]
        t = {"plan": plan["id"], "day": day, "side": "BUY", "symbol": sym, "for_cut": buy.get("for_cut"), "why": buy.get("why")}
        # 13 Nov 2026 (Madhav's yes, 19:41): a replacement spends at most what its own cut freed today, and waits when its cut was not
        # sold. It was sized from the cut's planned rupees: with spare cash it could spend more than the sale brought in, and a cut
        # skipped for the day (no bar) still had its replacement bought.
        its_cuts = list(dict.fromkeys(x for x in str(buy.get("for_cut") or "").split("+") if x))   # each cut once (its check, F2)
        if its_cuts and not any(x in freed for x in its_cuts):
            t["skipped"] = "its cut was not sold today"
            done.append(t)
            continue
        if sym not in today.index:
            t["skipped"] = "no bar for the day"
            done.append(t)
            continue
        o, pc = float(today.loc[sym, "open"]), float(prev.loc[sym, "close"]) if sym in prev.index else None
        gap = (o / pc - 1) if pc else 0.0
        if gap > c["max_gap_pct"] / 100:
            t.update({"skipped": f"opened {100 * gap:+.1f}% above the previous close: more than {c['max_gap_pct']}%, so not chased", "gap_pct": round(100 * gap, 2)})
            done.append(t)
            continue
        price = o * (1 + slip)
        got = sum(freed.get(x, 0.0) for x in its_cuts) if its_cuts else float(buy["inr"])
        inr = min(float(buy["inr"]), book["cash_inr"], got)
        qty = math.floor(inr / price)
        while qty >= 1 and qty * price + costs.cost("delivery", "buy", qty * price) > inr + 1e-9:    # the buy's own cost fits inside it
            qty -= 1
        if qty < 1:
            t["skipped"] = "its cut freed less than one share" if got < min(float(buy["inr"]), book["cash_inr"]) else "not enough cash for one share"
            done.append(t)
            continue
        value = qty * price
        k = costs.cost("delivery", "buy", value)
        p = book["positions"].setdefault(sym, {"qty": 0, "avg": price, "last": price, "source": buy.get("source") or "replacement", "entered": day})
        p["avg"] = (p["avg"] * p["qty"] + value) / (p["qty"] + qty)
        p["qty"] += qty
        if p.get("source") != "park":
            p.update({"stop": round(p["avg"] * (1 - c["stop_pct"] / 100), 2), "min_exit_after": c["min_hold_sessions"], "plan": plan["id"], "for_cut": buy.get("for_cut")})
        if buy.get("kind") == "INDEX":                                 # managed-v4: these units are a cut's replacement, held through
            p["index_qty"] = int(p.get("index_qty") or 0) + qty
        if buy.get("kind"):
            t["kind"] = buy["kind"]
        book["cash_inr"] -= value + k
        book["costs_inr"] += k
        left = value + k                                               # 14 Nov: spent once; a second buy naming the same cut gets what is left
        for x in its_cuts:
            if x not in freed:                                             # an unsold cut stays unsold (its check, F4)
                continue
            take = min(freed[x], left)
            freed[x] -= take
            left -= take
        t.update({"qty": qty, "price": round(price, 2), "value_inr": round(value, 2), "cost_inr": round(k, 2), "gap_pct": round(100 * gap, 2), "stop": p.get("stop"), "filled": True,
                  **({"capped_at_freed_inr": round(got, 2), "planned_inr": round(float(buy["inr"]), 2)} if its_cuts and got < float(buy["inr"]) else {})})
        done.append(t)
    book["filled_plans"].append(plan["id"])
    book["trades"] += done
    led = _jsonl(_dir() / "ledger.jsonl")
    for t in done:
        led.append({"plan": plan["id"], "for_session": day, "written_at": plan.get("written_at"), **{k: v for k, v in t.items() if k not in ("plan", "day")}, "scored": {}})
    _write_jsonl(_dir() / "ledger.jsonl", led)
    return done


def mark(book: dict, day: str, df: pd.DataFrame) -> None:
    """12 Nov 2026 evening (repair 2's outside check, N7): a holding with no bar that day (a suspended stock, say) kept its old price without a
    word, in the book behind Home's big number. Each holding now carries the day it was last marked (last_on), and the book names the ones
    left at an older price (kept_old_price: symbol -> that day, or None when it was last marked before last_on was kept); the view says so."""
    today = df[df["date"] == pd.Timestamp(day)].set_index("symbol")["close"]
    kept = {}
    for sym, p in book["positions"].items():
        if sym in today.index and float(today[sym]) > 0:
            p["last"] = float(today[sym])
            p["last_on"] = day
        else:
            kept[sym] = p.get("last_on")
    book["kept_old_price"] = kept
    if day not in book["sessions"]:
        book["sessions"].append(day)


def exits(book: dict, day: str, feats: pd.DataFrame, c: dict) -> list[dict]:
    """Replacements only: the fixed stop on the close; after the minimum hold, a close under the 200-day average."""
    f = feats.set_index("symbol")
    out = []
    for sym, p in book["positions"].items():
        if p.get("source") != "replacement":
            continue
        held = sessions_between(p["entered"], day) if p.get("entered") and p["entered"] < day else 0
        if p["last"] <= p.get("stop", 0):
            out.append({"symbol": sym, "kind": "stop", "all": True, "inr": round(p["qty"] * p["last"]), "why": f"closed at ₹{p['last']:,.2f}, at or under its {c['stop_pct']}% stop of ₹{p['stop']:,.2f}"})
        elif held >= c["min_hold_sessions"] and sym in f.index and p["last"] < float(f.loc[sym, "sma200"]):
            out.append({"symbol": sym, "kind": "weak", "all": True, "inr": round(p["qty"] * p["last"]), "why": f"after {held} sessions it closed under its 200-day average (₹{float(f.loc[sym, 'sma200']):,.0f})"})
    return out


# ------------------------------------------------------------------------------------------------------------------------ the plan

def trend_now() -> str:
    """The market state the allocator read this evening (Nifty against its 50- and 200-day averages)."""
    v = _load(paths.data_dir() / "paper" / "allocation_view.json", {}) or {}
    return str(((v.get("regime") or {}).get("regime")) or "unknown")


def weak_vs_market(feats: pd.DataFrame | None, c: dict) -> set:
    """17 Nov 2026 (managed-v2; india/cutstudy.py): the weakest fifth of the 250 most-traded Nifty 500 names over 60 sessions that also close
    under their own 200-day average. On 2007-2023 this was right 56% / 55% (a random stock 54% / 53%); today's grade alone was 53% / 52%."""
    if feats is None or not len(feats) or "ret_60" not in feats:
        return set()
    f = feats.dropna(subset=["ret_60"])
    if "turnover_med60" in f and f["turnover_med60"].notna().any():
        f = f.sort_values("turnover_med60", ascending=False).head(250)
    r = f["ret_60"].rank(pct=True)
    return set(f.loc[(r <= c.get("weak_fifth", 0.2)) & (f["close"] < f["sma200"]), "symbol"])


def cut_list(book: dict, day: str, c: dict, feats: pd.DataFrame | None = None, trend: str | None = None) -> list[dict]:
    """The allocator's REDUCE / TRIM / TIDY suggestions on names this book holds, not cut again inside reentry_sessions.
    managed-v2 (Madhav's yes, 17 Nov 2026 18:54): a REDUCE needs the stock weak against the market (weak_vs_market), no REDUCE while the
    Nifty is below both its averages, and at most max_cuts_per_week cuts in five sessions (stops do not count)."""
    v = _load(paths.data_dir() / "paper" / "allocation_view.json", {}) or {}
    v2 = "max_cuts_per_week" in c
    weak = weak_vs_market(feats, c) if v2 else set()
    trend = trend or trend_now()
    out = []
    for s in v.get("suggestions") or []:
        sym, act = s.get("symbol"), s.get("action")
        p = book["positions"].get(sym)
        if not p or act not in ("REDUCE", "TRIM", "TIDY") or p.get("source") == "replacement":
            continue
        last_cut = book["cut_days"].get(sym)
        if last_cut and sessions_between(last_cut, day) < c["reentry_sessions"]:
            continue
        # 12 Nov 2026 (audit repair 4, G-07): the allocator sizes its suggestion on the REAL holding (Jio Financial: half of 119 shares,
        # in rupees), and taken in rupees it sold 59 of this book's 73 shares (81%) under "halving it". A cut is now the same share of
        # this book's own position; a suggestion that does not say the real holding's value gives no share, so no cut.
        mine, real = p["qty"] * p["last"], float(s.get("value_inr") or 0)
        if act == "TIDY":
            inr, share = mine, 1.0
        elif real > 0:
            share = min(1.0, float(s.get("suggest_inr") or 0) / real)
            if share > 0 and abs(float(s.get("suggest_inr") or 0) - real / 2) <= 50:   # 14 Nov: a halving is exactly half (the allocator
                share = 0.5                # rounds its rupees to 100); the tie goes down, so of 2 shares or more it never sells more than half
            inr = mine * share                                            # the plan's estimate in rupees; the fill takes the share (13 Nov)
        else:
            continue
        if inr < 1 or (act != "TIDY" and inr < c["min_cut_inr"]):          # a ₹500 trim is noise, not a decision
            continue
        # managed-v4 (13 Dec 2026, flag 342; Madhav in chat: TRIM too): HS1 found the grade has no edge, so a TRIM needs the same weakness
        # against the market as a REDUCE, and neither happens in a downtrend; TIDY (closing a tiny leftover stake) is housekeeping and stays
        needs_weak = act == "REDUCE" or (act == "TRIM" and c.get("trim_needs_weakness"))
        if v2 and needs_weak and (trend == "below_both" or sym not in weak):
            continue
        out.append({"symbol": sym, "kind": act, "all": act == "TIDY", "inr": round(inr), "share": round(share, 4), "grade": s.get("grade"), "why": s.get("why"),
                    "wrong_if": s.get("wrong_if")})
    if v2:
        done = sum(1 for t in book["trades"] if t.get("side") == "SELL" and t.get("filled") and t.get("kind") not in ("stop", "weak", "UNPARK")
                   and sessions_between(t["day"], day) < 5)
        out = sorted(out, key=lambda x: -float(x["inr"]))[: max(0, int(c["max_cuts_per_week"]) - done)]
    return out


def candidates(book: dict, feats: pd.DataFrame, sectors: dict, n500_ret120: float | None, exclude: set, day: str, c: dict) -> pd.DataFrame:
    f = feats[feats["symbol"].isin(sectors)].copy()
    f = f[~f["symbol"].isin(exclude)]
    f["industry"] = f["symbol"].map(sectors)
    f["why_out"] = ""
    rules = [
        ("under its 50-day average", f["close"] <= f["sma50"]),
        ("under its 200-day average", f["close"] <= f["sma200"]),
        (f"stretched: RSI {c['max_rsi14']} or more", f["rsi14"] >= c["max_rsi14"]),
        (f"stretched: more than {c['max_dist_sma50_pct']}% above its 50-day", f["close"] / f["sma50"] - 1 > c["max_dist_sma50_pct"] / 100),
        (f"up more than {c['max_ret_20_pct']}% in 20 sessions", f["ret_20"] > c["max_ret_20_pct"] / 100),
        ("40% or more under its one-year high", f["off_high_250"] <= -0.40),
        (f"under ₹{c['min_price_inr']}", f["close"] < c["min_price_inr"]),
    ]
    if "turnover_med60" in f and f["turnover_med60"].notna().any():
        rules.append((f"thin: under ₹{c['min_turnover_cr']} crore a day", f["turnover_med60"].fillna(0) < c["min_turnover_cr"] * 1e7))
    for why, bad in rules:
        f.loc[bad & (f["why_out"] == ""), "why_out"] = why
    ok = f[f["why_out"] == ""].copy()
    if len(ok) >= 4:
        med = ok["vol60"].median()
        f.loc[(f["why_out"] == "") & (f["vol60"] > med), "why_out"] = f"not calm: swings more than the median survivor ({100 * med:.0f}% a year)"
        ok = f[f["why_out"] == ""].copy()
    stock_val = sum(v["qty"] * v["last"] for v in book["positions"].values())
    by_sector = {}
    for s, p in book["positions"].items():
        by_sector[sectors.get(s, "unknown")] = by_sector.get(sectors.get(s, "unknown"), 0) + p["qty"] * p["last"]
    ok["sector_pct_now"] = ok["industry"].map(lambda i: 100 * by_sector.get(i, 0) / stock_val if stock_val else 0)
    ok["rs_120"] = ok["ret_120"] - (n500_ret120 or 0)
    ok["rank_calm"] = ok["vol60"].rank()
    ok["rank_rs"] = (-ok["rs_120"].fillna(-9)).rank()
    ok["score"] = ok["rank_calm"] + ok["rank_rs"]
    return ok.sort_values("score")


def reasons(r: pd.Series, n500_ret120: float | None) -> list[str]:
    out = [f"above its 50-day (₹{r['sma50']:,.0f}) and 200-day (₹{r['sma200']:,.0f}) averages at ₹{r['close']:,.2f}",
           f"calm: swings about {100 * r['vol60']:.0f}% a year", f"RSI {r['rsi14']:.0f}, {100 * (r['close'] / r['sma50'] - 1):+.1f}% from its 50-day: not stretched"]
    if r.get("ret_120") is not None and not pd.isna(r.get("ret_120")):
        out.append(f"{100 * r['ret_120']:+.0f}% in 6 months" + (f" against the Nifty 500's {100 * n500_ret120:+.0f}%" if n500_ret120 is not None else ""))
    return out


def size_for(book: dict, pick, want: float, c: dict) -> tuple[float, str]:
    """managed-v3 (Madhav's yes, 21 Nov 2026 07:43 Toronto: "Yes let's do the sizing changes"): fixed-risk sizing. A new name may lose at
    most size_risk_pct of the stocks-and-cash book if it falls size_atr_mult of its daily ranges (ATR 14), and holds at most max_name_pct
    of it; a wild name gets fewer rupees than its cut freed, a calm one never more. The rest stays in cash, where the park rule takes it
    into the index fund in an uptrend. On 2007-2023 (india/sizingstudy.py, 20 Nov) this with the 7% stop cut the deepest fall from about
    -77% to -40% (2007-2017) and -62% to -38% (2018-2023) with no loss of return per unit of fall. Before 21 Nov a replacement got its
    cut's rupees in full (managed-v1/v2)."""
    r = c.get("size_risk_pct")
    atr = pick.get("atr14_pct") if hasattr(pick, "get") else None
    if not r or atr is None or pd.isna(atr) or atr <= 0:
        return want, "the cut's rupees (no daily range on file)" if r else "the cut's rupees"
    base = sum(v["qty"] * v["last"] for v in book["positions"].values()) + book["cash_inr"]
    cap = min(base * r / 100 / (c["size_atr_mult"] * atr), base * c["max_name_pct"] / 100)
    if cap >= want:
        return want, f"the cut's rupees (the risk cap ₹{cap:,.0f} is higher)"
    return cap, (f"₹{cap:,.0f}, not the cut's ₹{want:,.0f}: it swings about {100 * atr:.1f}% a day, so {c['size_atr_mult']:g} days' swing "
                 f"risks {r:g}% of the book; the rest stays in cash")


def make_plan(book: dict, day: str, feats: pd.DataFrame, exit_rows: list[dict], c: dict) -> dict:
    for_session = next_session(dt.date.fromisoformat(day)).isoformat()
    trend = trend_now()
    cuts = exit_rows + cut_list(book, day, c, feats, trend)
    cuts.sort(key=lambda x: (x.get("kind") not in ("stop", "weak"), -float(x.get("inr") or 0)))   # 31 Oct: exits first, then the biggest cut gets the first replacement
    sectors = nifty500()
    n500 = None
    try:
        from india import sealed
        ix = sealed.read_index("paper_context", (dt.date.fromisoformat(day) - dt.timedelta(days=200)).isoformat(), ["NIFTY 500"]).sort_values("date")
        ix = ix[ix["date"].astype(str) <= day]
        if len(ix) > 121:
            n500 = float(ix.iloc[-1]["close"]) / float(ix.iloc[-121]["close"]) - 1
    except Exception:  # noqa: BLE001
        pass
    recent = {t["symbol"] for t in book["trades"] if t.get("side") == "SELL" and t.get("filled") and sessions_between(t["day"], day) < c["reentry_sessions"]}
    exclude = set(book["positions"]) | recent | {x["symbol"] for x in cuts}
    index_fund = c.get("replacement") == "index_fund"
    cands = candidates(book, feats, sectors, n500, exclude, day, c) if cuts and not index_fund else feats.iloc[0:0]
    week_buys = sum(1 for t in book["trades"] if t.get("side") == "BUY" and t.get("filled") and t.get("kind") not in ("PARK", "INDEX")
                    and sessions_between(t["day"], day) < 5)
    room = max(0, c["max_new_per_week"] - week_buys)
    buys, notes, used = [], [], set()
    pool_small = 0.0
    stock_val = sum(v["qty"] * v["last"] for v in book["positions"].values()) or 1.0
    if index_fund:
        index_buys(cuts, buys, notes, feats, c)
        cuts_left = []
    else:
        cuts_left = cuts
    for cut in cuts_left:
        inr = float(cut["inr"])
        if inr < c["min_buy_inr"]:
            pool_small += inr
            continue
        pick, size, sized = None, inr, ""
        for _, r in cands.iterrows():
            size, sized = size_for(book, r, inr, c)
            if r["symbol"] in used or r["close"] * c["min_shares"] > size or size < c["min_buy_inr"]:
                continue
            if r["sector_pct_now"] + 100 * size / stock_val > c["max_sector_pct"]:
                continue
            pick = r
            break
        if pick is None or room <= 0:
            notes.append(f"{cut['symbol']}: the money stays in cash" + (" (this week's new names are used up)" if pick is not None else " (no name passed every filter at that size)"))
            continue
        used.add(pick["symbol"])
        room -= 1
        if size < inr - 1:
            notes.append(f"{pick['symbol']}: sized at ₹{size:,.0f} of {cut['symbol']}'s ₹{inr:,.0f}; ₹{inr - size:,.0f} stays in cash (fixed-risk sizing)")
        alts = [a["symbol"] for _, a in cands.iterrows() if a["symbol"] not in used and a["close"] * c["min_shares"] <= size][:2]
        buys.append({"symbol": pick["symbol"], "inr": round(size), "cut_inr": round(inr), "sized": sized, "for_cut": cut["symbol"], "industry": pick["industry"],
                     "reasons": reasons(pick, n500), "also_considered": alts,
                     "why": f"replaces {cut['symbol']}: " + "; ".join(reasons(pick, n500)[:2]), "stop_pct": c["stop_pct"], "min_hold_sessions": c["min_hold_sessions"]})
    if not index_fund and pool_small >= c["min_buy_inr"] and room > 0:
        pick = next((r for _, r in cands.iterrows() if r["symbol"] not in used and r["close"] * c["min_shares"] <= size_for(book, r, pool_small, c)[0]
                     and size_for(book, r, pool_small, c)[0] >= c["min_buy_inr"]
                     and r["sector_pct_now"] + 100 * size_for(book, r, pool_small, c)[0] / stock_val <= c["max_sector_pct"]), None)
        if pick is not None:
            small = [x["symbol"] for x in cuts if float(x["inr"]) < c["min_buy_inr"]]
            size, sized = size_for(book, pick, pool_small, c)
            buys.append({"symbol": pick["symbol"], "inr": round(size), "cut_inr": round(pool_small), "sized": sized, "for_cut": "+".join(small), "industry": pick["industry"], "reasons": reasons(pick, n500), "also_considered": [],
                         "why": f"replaces the small stakes {', '.join(small)} together: " + "; ".join(reasons(pick, n500)[:2]), "stop_pct": c["stop_pct"], "min_hold_sessions": c["min_hold_sessions"]})
    park(book, day, feats, cuts, buys, trend, c)
    plans = _plans()
    row = {"id": f"mp-{for_session}", "written_at": _now(), "written_day": day, "for_session": for_session, "config_sha": c["config_sha"], "rules": c["version"],
           "cuts": cuts, "buys": buys, "no_change": not cuts and not buys, "notes": notes, "freed_inr": round(sum(float(x["inr"]) for x in cuts)),
           "universe": {"nifty500": len(sectors), "with_bars": int(feats["symbol"].isin(sectors).sum()), "passed_filters": int(len(cands))},
           "prev_sha": plans[-1]["sha"] if plans else ""}
    row["words"] = plan_words(row)
    row["brief"] = plan_brief(row)
    row["sha"] = _sha(row)
    return row


INDEX_WHY = "HS1 (29 Nov): no stock ranker beat the Nifty index fund as the replacement for a cut"


def index_buys(cuts: list, buys: list, notes: list, feats: pd.DataFrame, c: dict) -> None:
    """managed-v4 (13 Dec 2026, flag 342; Madhav in chat 1 Dec 'Yes to all recommendations', 13 Dec 'Yes to all recommendations', and his
    answers of 13 Dec: 'Always the index fund', 'Hold through'): each cut's rupees buy the Nifty index fund (park_symbol), whatever the
    trend, for the rupees the cut freed. These units are held as a replacement (kind INDEX): no stop, no 200-day exit, and the parked-cash
    rule never sells them when the trend breaks; they leave only through the cut list. Small cuts are pooled as before."""
    sym = c["park_symbol"]
    have = sym in set(feats["symbol"])
    small, pool = [], 0.0
    for cut in cuts:
        if cut["symbol"] == sym:                                       # selling the fund itself buys no fund
            continue
        inr = float(cut["inr"])
        if inr < c["min_buy_inr"]:
            small.append(cut["symbol"])
            pool += inr
            continue
        if not have:
            notes.append(f"{cut['symbol']}: the money stays in cash (no bar for {sym} today)")
            continue
        buys.append({"symbol": sym, "inr": round(inr), "cut_inr": round(inr), "for_cut": cut["symbol"], "kind": "INDEX", "source": "park",
                     "industry": "index fund", "reasons": [INDEX_WHY], "also_considered": [],
                     "why": f"replaces {cut['symbol']} with the Nifty index fund: {INDEX_WHY}", "stop_pct": None, "min_hold_sessions": 0})
    if pool >= c["min_buy_inr"] and have:
        buys.append({"symbol": sym, "inr": round(pool), "cut_inr": round(pool), "for_cut": "+".join(small), "kind": "INDEX", "source": "park",
                     "industry": "index fund", "reasons": [INDEX_WHY], "also_considered": [],
                     "why": f"replaces the small stakes {', '.join(small)} together with the Nifty index fund: {INDEX_WHY}", "stop_pct": None, "min_hold_sessions": 0})


def park(book: dict, day: str, feats: pd.DataFrame, cuts: list, buys: list, trend: str, c: dict) -> None:
    """managed-v2 (Madhav's yes, 17 Nov 2026): cash that no replacement used for park_after_sessions sessions goes into the Nifty index fund
    (park_symbol) while the Nifty is above both its averages, keeping park_reserve_pct of stocks and cash as cash; the fund is sold whole
    when the trend breaks. On 2007-2023 the Nifty 500 rose 61-65% of 20-session spans in an uptrend (about +1%), worst 1 in 20 a 7-10% dip."""
    sym = c.get("park_symbol")
    if not sym:
        return
    held = book["positions"].get(sym)
    parked = (held["qty"] - min(held["qty"], int(held.get("index_qty") or 0))) if held else 0   # managed-v4: a cut's fund units stay
    if parked > 0 and trend != "above_both":
        whole = parked == held["qty"]
        cuts.append({"symbol": sym, "kind": "UNPARK", "all": whole, "inr": round(parked * held["last"]),
                     **({} if whole else {"share": round(parked / held["qty"], 6)}),
                     "why": "the Nifty is no longer above both its averages, so the parked cash leaves the index fund"
                            + ("" if whole else f" ({parked} parked units; the units bought for cuts stay)")})
        return
    if trend != "above_both" or cuts or buys:
        return
    last = max((t["day"] for t in book["trades"] if t.get("filled") and t.get("kind") != "PARK"), default=book.get("start_day"))
    if last and sessions_between(last, day) < c["park_after_sessions"]:
        return
    stocks = sum(v["qty"] * v["last"] for v in book["positions"].values())
    spare = book["cash_inr"] - c["park_reserve_pct"] / 100 * (stocks + book["cash_inr"])
    if spare < c["park_min_inr"] or sym not in set(feats["symbol"]):
        return
    buys.append({"symbol": sym, "inr": round(spare), "for_cut": "", "kind": "PARK", "source": "park", "industry": "index fund", "reasons": [],
                 "also_considered": [], "why": f"parks ₹{spare:,.0f} of idle cash in the Nifty index fund while the market is in an uptrend",
                 "stop_pct": None, "min_hold_sessions": 0})


def plan_brief(p: dict) -> str:
    """One or two sentences for the voice; the full words are in the view."""
    if p.get("no_change"):
        return f"No change for {_dw(p['for_session'])}: the managed book has nothing new to cut or buy (the cut list's names it already cut stay cut)."   # 3 Nov: 'nothing is on the cut list' contradicted the cut list
    cuts, buys = p.get("cuts") or [], p.get("buys") or []
    pk = [b for b in buys if b.get("kind") == "PARK"]
    if pk and not cuts and len(buys) == 1:
        return f"For {_dw(p['for_session'])}: {pk[0]['why']}."
    buys = [b for b in buys if b.get("kind") != "PARK"]
    w = f"For {_dw(p['for_session'])}: {len(cuts)} cut{'s' if len(cuts) != 1 else ''} ({', '.join(x['symbol'] for x in cuts)}) freeing about ₹{float(p.get('freed_inr') or 0):,.0f}"
    idx = [b for b in buys if b.get("kind") == "INDEX"]
    if idx and len(idx) == len(buys):                                  # managed-v4: the index fund, held through, no stop
        w += "; the money goes into the Nifty index fund (" + ", ".join(f"for {b['for_cut']}" for b in idx) + "), held without a stop"
    elif buys:
        w += "; " + ", ".join(f"{b['symbol']} replaces {b['for_cut']}" for b in buys) + ", each with a 7% stop"
    else:
        w += "; the money stays in cash"
    return w + "."


def plan_words(p: dict) -> str:
    if p.get("no_change"):
        return f"No change for {_dw(p['for_session'])}: nothing on the cut list for the managed book, so it holds what it has."
    parts = []
    for cut in p.get("cuts") or []:
        what = "sells all of" if cut.get("all") else "sells about ₹{:,.0f} of".format(float(cut["inr"]))
        parts.append(f"{what} {cut['symbol']} ({cut.get('kind', '').lower()}: {str(cut.get('why') or '').split('. ')[0].rstrip('.')})")
    for b in p.get("buys") or []:
        if b.get("kind") == "PARK":
            parts.append(b["why"])
            continue
        if b.get("kind") == "INDEX":                                   # managed-v4
            parts.append(f"buys about ₹{float(b['inr']):,.0f} of the Nifty index fund ({b['symbol']}) to replace {b['for_cut']}, held without a stop "
                         f"({INDEX_WHY})")
            continue
        parts.append(f"buys about ₹{float(b['inr']):,.0f} of {b['symbol']} to replace {b['for_cut']} ({'; '.join(b['reasons'][:2])}), with a {b['stop_pct']}% stop and a {b['min_hold_sessions']}-session minimum hold")
    w = f"For {_dw(p['for_session'])} the managed book " + "; ".join(parts) + ". Fills at the open; a buy that opens more than the gap limit above the last close is skipped."
    if p.get("notes"):
        w += " " + " ".join(p["notes"]) + "."
    return w


def _dw(d: str) -> str:
    try:
        x = dt.date.fromisoformat(d)
        return x.strftime("%A %-d %b")
    except ValueError:
        return d


def refuse_late(for_session: str) -> None:
    now = dt.datetime.now(IST)
    if now.date() > dt.date.fromisoformat(for_session) or (now.date() == dt.date.fromisoformat(for_session) and now.time() >= dt.time(9, 15)):
        raise RuntimeError(f"the plan for {for_session} cannot be written at {now.strftime('%H:%M')} IST on {now.date()}: the session has opened")


# ------------------------------------------------------------------------------------------------------------------------ run, score, view

class _Kept(Exception):
    pass


def run(day: str | None = None, replan: bool = False) -> dict:
    c = cfg()
    df = bars()
    last = str(df["date"].max().date())
    day = day or last
    st = _dir() / "state.json"
    book = _load(st)
    opened = False
    if not book:
        book = open_book(day)
        opened = True
        if not book:
            return {"status": "missing", "words": "the account twin has not opened yet, so the managed book cannot start"}
    filled = fill(book, day, df, c) if day in set(df["date"].dt.strftime("%Y-%m-%d")) else []
    before = _load(_dir() / "view.json", {}) or {}
    if not filled and before.get("day") == day and before.get("filled_today"):
        filled = before["filled_today"]                # 12 Nov (G-03): the nightly job filled them; the view still says what the day did
    mark(book, day, df)
    _options_one_amount(book, day)
    feats = features(df, day)
    ex = exits(book, day, feats, c)
    plan = None
    try:
        # 31 Oct: a plan for a session is written ONCE. Saturday's evening run re-rated the holdings and silently replaced Monday's plan, so the
        # voice had told Madhav one set of replacements on Friday and another on Saturday. An existing plan without an error is kept; a
        # re-plan is explicit (`python -m india.managed run --replan`).
        nxt = next_session(dt.date.fromisoformat(day)).isoformat()
        kept = next((r for r in _plans() if r.get("for_session") == nxt and not r.get("error") and not replan), None)
        if kept:
            plan = dict(kept, kept=True)
            raise _Kept()
        p = make_plan(book, day, feats, ex, c)
        refuse_late(p["for_session"])
        rows = [r for r in _plans() if r.get("for_session") != p["for_session"]]
        want = rows[-1]["sha"] if rows else ""
        if p["prev_sha"] != want:                      # a replaced row is not a link: the chain continues from the row before it
            p["prev_sha"] = want
            p["sha"] = _sha(p)
        _write_jsonl(_dir() / "plans.jsonl", rows + [p])
        plan = p
    except _Kept:
        pass
    except Exception as e:  # noqa: BLE001
        plan = {"error": f"{type(e).__name__}: {str(e)[:160]}", "for_session": next_session(dt.date.fromisoformat(day)).isoformat()}
    st.write_text(json.dumps(book, indent=1))
    ensure_marks()                                     # 12 Nov (N9): the two old cuts' marks, once, before the view that shows them
    v = view(book, day, plan, filled, c, opened)
    (_dir() / "view.json").write_text(json.dumps(v, indent=1))
    return v


def mark_after_close(day: str | None = None) -> dict:
    """12 Nov 2026, the keen outside audit (G-03; open-list flag 118): for about 15 hours after each Indian close the account's value was the
    session before's, because the only run that marks this book is the evening run (06:50 IST the next morning), which also writes the next
    plan. This runs in the nightly job as soon as the official day file and the corporate-action factors are in (23:15 IST): it fills the
    session's plan at its open and marks the book at its close, exactly as the evening run would, and writes no plan (the next plan's inputs
    land later, and a plan is written once). The evening run then finds the fills done (filled_plans) and the marks the same. It does nothing
    when the book is already marked at that close (the nightly's 02:30 Toronto catch-up falls in the next session)."""
    c = cfg()
    df = bars()
    day = day or str(df["date"].max().date())
    st = _dir() / "state.json"
    book = _load(st)
    if not book:
        return {"status": "missing", "words": "the managed book has not started"}
    old = _load(_dir() / "view.json", {}) or {}
    if str(old.get("day") or "") >= day:
        return {"status": "already marked", "day": old.get("day")}
    filled = fill(book, day, df, c) if day in set(df["date"].dt.strftime("%Y-%m-%d")) else []
    mark(book, day, df)
    _options_one_amount(book, day)
    st.write_text(json.dumps(book, indent=1))
    ensure_marks()                                     # 12 Nov (N9)
    v = view(book, day, old.get("plan"), filled, c)
    v["marked_by"] = "the nightly job, at the close (the next plan comes with the evening run)"
    (_dir() / "view.json").write_text(json.dumps(v, indent=1))
    return {"status": "marked", "day": day, "value_inr": v["value_inr"], "fills": sum(1 for t in filled if t.get("filled"))}


def _options_one_amount(book: dict, day: str) -> None:
    """Madhav, 2 Nov 2026: "50k. only one amount. no 2-3 setups." The managed book opened with the twin's options money (Rs 34,000 after the
    22 Oct move); when the allocation rule fixes options, the book's options are set to that one amount from its own cash, once, and the move is
    recorded in sleeve_moves (it is not a fill and buys or sells nothing)."""
    try:
        r = allocator.rule()
    except Exception:  # noqa: BLE001
        return
    if not r.get("options_fixed"):
        return
    want = float(r["options_inr"])
    diff = round(want - float(book["options_inr"]), 2)
    if abs(diff) < 1 or (diff > 0 and book["cash_inr"] < diff):
        return
    book["cash_inr"] = round(book["cash_inr"] - diff, 2)
    book["options_inr"] = want
    book.setdefault("sleeve_moves", []).append({"day": day, "from": "cash" if diff > 0 else "options", "to": "options" if diff > 0 else "cash",
                                                "inr": abs(diff), "why": f"options are one fixed Rs {want:,.0f} (Madhav, 2 Nov)", "at": _now()})


def view(book: dict, day: str, plan: dict | None, filled: list[dict], c: dict, opened: bool = False) -> dict:
    ol = options_line(book["start_day"], day)                 # 12 Nov 2026 (G-11): the options money at the line's own value
    value = value_of(book) + ol["result_inr"]
    start = float(book["start_inr"])
    n = sessions_between(book["start_day"], day) if day > book["start_day"] else 0      # 31 Oct: session 1 is the first session the book trades (its first plan's day), not the evening it opened
    reps = [{"symbol": s, **{k: round(v, 2) if isinstance(v, float) else v for k, v in p.items()}, "value_inr": round(p["qty"] * p["last"]),
             "pnl_pct": round(100 * (p["last"] / p["avg"] - 1), 1), "held_sessions": sessions_between(p["entered"], day) if p.get("entered") and p["entered"] < day else 0}
            for s, p in book["positions"].items() if p.get("source") == "replacement"]
    ok, chain = chain_ok()
    clock = {"sessions": n, "of": c["judge_after_sessions"], "left": max(0, c["judge_after_sessions"] - n), "start_day": book["start_day"],
             "words": (f"Session {n} of {c['judge_after_sessions']} for the managed book; nothing is read into its result before session {c['judge_after_sessions']}." if n
                       else f"The managed book has not traded a session yet: session 1 of {c['judge_after_sessions']} is {_dw(next_session(dt.date.fromisoformat(day)).isoformat())}, its first plan's day.")}
    words = (f"The managed book (paper): ₹{value:,.0f}, {100 * (value / start - 1):+.2f}% since {book['start_day']}; "
             f"{len(reps)} replacement{'s' if len(reps) != 1 else ''} held, {sum(1 for t in book['trades'] if t.get('filled'))} fills so far. ")
    if filled:
        words += "Today it " + "; ".join(f"{'bought' if t['side'] == 'BUY' else 'sold'} {t.get('qty')} {t['symbol']} at ₹{t.get('price'):,.2f}" if t.get("filled") else f"skipped {t['symbol']} ({t['skipped']})" for t in filled) + ". "
    kept = book.get("kept_old_price") or {}
    if kept:                                                          # 12 Nov evening (N7): never an old price without a word
        # 13 Nov (the outside read of repair 4's replay): "stays" for one, and "; " between two (a comma already sits inside each)
        words += (f"{len(kept)} holding{'s' if len(kept) != 1 else ''} had no close on {day} and stay{'s' if len(kept) == 1 else ''} at an older price ("
                  + "; ".join(f"{s}, last marked {d}" if d else f"{s}, from before {day}" for s, d in sorted(kept.items())) + "). ")
    counted = options_words(book["options_inr"], ol, book["start_day"])
    parts = split(book, day, ol)
    words += parts["words"] + " " + counted + " " + OPEN_LOT + " "
    if plan and not plan.get("error"):
        words += plan["words"]
    elif plan:
        words += f"No plan could be written for {plan.get('for_session')}: {plan['error']}."
    # 12 Nov 2026 (audit repair 4, G-06): the book's own positions, each at the book's own size ("Your stocks" showed the real holdings
    # under the book's total); and the marks on its past rows (G-07, G-17: two cuts made by the old rules), append-only beside the ledger
    own = sorted(({"symbol": s, "qty": int(p["qty"]), "last": round(float(p["last"]), 2), "value_inr": round(p["qty"] * p["last"]),
                   # 21 Nov 2026 (the lock review, I-03): the parked index fund was labelled "from the account"
                   "source": {"replacement": "replacement", "park": "parked cash (the Nifty index fund)"}.get(p.get("source"), "from the account"),
                   "pnl_pct": round(100 * (p["last"] / p["avg"] - 1), 1) if p.get("avg") else None}
                  for s, p in book["positions"].items()), key=lambda r: -r["value_inr"])
    return {"built_at": _now(), "paper": True, "day": day, "opened_today": opened, "kept_old_price": kept, "start_day": book["start_day"], "start_inr": round(start), "value_inr": round(value),
            "return_pct": round(100 * (value / start - 1), 2), "stocks_inr": round(sum(v["qty"] * v["last"] for v in book["positions"].values())), "cash_inr": round(book["cash_inr"]),
            "options_inr": round(book["options_inr"]), "options_result_inr": round(ol["result_inr"]), "options_trades": ol["trades"],
            "options_value_inr": round(book["options_inr"] + ol["result_inr"]), "options_counted": counted, "options_left_out": ol["left_out"],
            "split": parts, "positions": len(book["positions"]), "holdings": own, "marks": _jsonl(_dir() / "marks.jsonl"),
            "replacements": sorted(reps, key=lambda r: -r["value_inr"]), "filled_today": filled,
            "plan": plan, "trades_count": len(book["trades"]), "costs_inr": round(book["costs_inr"], 2), "clock": clock, "chain": chain, "chain_ok": ok, "rules": c["version"], "words": words}


def score(day: str | None = None) -> dict:
    """The replacement ledger, +5 and +20 sessions after each fill: did the cut name fall (the cut was right), did the replacement rise, and the
    difference. Scored from the exchange's closes; written back into paper/managed/ledger.jsonl."""
    df = bars()
    day = day or str(df["date"].max().date())
    close = df.pivot(index="date", columns="symbol", values="close")
    led = _jsonl(_dir() / "ledger.jsonl")
    n_new = 0
    for r in led:
        if not r.get("filled") or r.get("symbol") not in close:
            continue
        s = close[r["symbol"]].dropna()
        s = s[s.index >= pd.Timestamp(r["for_session"])]
        for h in (5, 20):
            k = f"+{h}"
            if k in (r.get("scored") or {}) or len(s) <= h:
                continue
            ret = float(s.iloc[h] / float(r["price"]) - 1)
            r.setdefault("scored", {})[k] = {"day": str(s.index[h].date()), "ret_pct": round(100 * ret, 2),
                                            "verdict": ("the cut was right" if ret < 0 else "the cut was early") if r["side"] == "SELL" else ("the replacement rose" if ret > 0 else "the replacement fell")}
            n_new += 1
    # replacement minus cut, where both legs of one plan are scored
    by = {}
    for r in led:
        if r.get("filled"):
            by.setdefault((r["plan"], r.get("symbol")), r)
    for r in led:
        if r.get("side") == "BUY" and r.get("filled") and r.get("for_cut"):
            for h in ("+5", "+20"):
                cut = by.get((r["plan"], r["for_cut"]))
                if cut and h in (cut.get("scored") or {}) and h in (r.get("scored") or {}):
                    r["scored"][h]["minus_cut_pct"] = round(r["scored"][h]["ret_pct"] - cut["scored"][h]["ret_pct"], 2)
    # 14 Nov 2026 (Madhav's decision of 13 Nov, "a cut is graded against the market over the same sessions", built after the 2 Nov
    # cuts went 0 of 10 into the rally; his yes of 14 Nov 22:17): every scored leg also carries the Nifty 500 over the same window, from
    # the close before its fill to the close of its scoring day, and the verdict against the market. A cut is right against the market
    # when it then did worse than the Nifty 500; a replacement when it did better. The old absolute verdict stays beside it.
    n500 = _n500()
    for r in led:
        for h in ("+5", "+20"):
            sc = (r.get("scored") or {}).get(h)
            if not sc or "vs_market_pct" in sc or n500 is None:
                continue
            mk = _market_ret(n500, r["for_session"], sc["day"])
            if mk is None:
                continue
            rel = sc["ret_pct"] - mk
            sc.update({"market_pct": round(mk, 2), "vs_market_pct": round(rel, 2),
                       "verdict_vs_market": ("right against the market" if rel < 0 else "early against the market") if r["side"] == "SELL"
                       else ("beat the market" if rel > 0 else "lagged the market")})
    _write_jsonl(_dir() / "ledger.jsonl", led)
    rows = [r for r in led if r.get("filled")]

    def _vm(side: str, h: str, good) -> tuple[int, int]:
        xs = [(r.get("scored") or {}).get(h, {}).get("vs_market_pct") for r in rows if r["side"] == side]
        xs = [x for x in xs if x is not None]
        return sum(1 for x in xs if good(x)), len(xs)
    vm = {f"cuts_right_vs_market_{h[1:]}": _vm("SELL", h, lambda x: x < 0) for h in ("+5", "+20")}
    vm.update({f"replacements_beat_market_{h[1:]}": _vm("BUY", h, lambda x: x > 0) for h in ("+5", "+20")})
    out = {"scored_at": _now(), "day": day, "fills": len(rows), "new_scores": n_new,
           **{k: {"right" if "cuts" in k else "beat": a, "scored": b} for k, (a, b) in vm.items()},
           "cuts_right_5": sum(1 for r in rows if r["side"] == "SELL" and (r.get("scored") or {}).get("+5", {}).get("ret_pct", 0) < 0),
           "cuts_scored_5": sum(1 for r in rows if r["side"] == "SELL" and "+5" in (r.get("scored") or {})),
           "replacements_up_20": sum(1 for r in rows if r["side"] == "BUY" and (r.get("scored") or {}).get("+20", {}).get("ret_pct", 0) > 0),
           "replacements_scored_20": sum(1 for r in rows if r["side"] == "BUY" and "+20" in (r.get("scored") or {}))}
    (_dir() / "score.json").write_text(json.dumps(out, indent=1))
    return out


def _n500() -> pd.Series | None:
    """The Nifty 500's daily closes over the book's life (the paper's own context read; None when it cannot be read)."""
    try:
        from india import sealed
        ix = sealed.read_index("paper_context", (dt.date.today() - dt.timedelta(days=400)).isoformat(), ["NIFTY 500"])
        s = ix.assign(date=pd.to_datetime(ix["date"])).sort_values("date").set_index("date")["close"].astype(float)
        return s[~s.index.duplicated(keep="last")]
    except Exception:  # noqa: BLE001
        return None


def _market_ret(n500: pd.Series, for_session: str, upto: str) -> float | None:
    """Nifty 500 in percent from the last close before `for_session` (the book fills at that session's open) to the close of `upto`."""
    a = n500[n500.index < pd.Timestamp(for_session)]
    b = n500[n500.index <= pd.Timestamp(upto)]
    if not len(a) or not len(b) or b.index[-1] < pd.Timestamp(for_session):
        return None
    return 100 * (float(b.iloc[-1]) / float(a.iloc[-1]) - 1)


def split(book: dict, day: str, ol: dict, n500: pd.Series | None = None) -> dict:
    """14 Nov 2026 (Madhav's yes, 22:17): the headline in three parts, so the options line's result cannot hide the stock book's.
    Stocks and cash are counted with the money moved into options from cash (2 Nov) added back, so a move between sleeves is no result."""
    moved_in = sum(float(m["inr"]) * (1 if m.get("to") == "options" else -1) for m in book.get("sleeve_moves") or [])
    opt_start = float(book["options_inr"]) - moved_in
    sc_start = float(book["start_inr"]) - opt_start
    sc_now = sum(v["qty"] * v["last"] for v in book["positions"].values()) + float(book["cash_inr"]) + moved_in
    sc_pct = 100 * (sc_now / sc_start - 1) if sc_start else None
    n500 = _n500() if n500 is None else n500
    mk = _market_ret(n500, next_session(dt.date.fromisoformat(book["start_day"])).isoformat(), day) if n500 is not None and day > book["start_day"] else None
    out = {"stocks_cash_start_inr": round(sc_start), "stocks_cash_now_inr": round(sc_now), "stocks_cash_inr": round(sc_now - sc_start),
           "stocks_cash_pct": None if sc_pct is None else round(sc_pct, 2), "options_inr": round(float(ol.get("result_inr") or 0)),
           "market_pct": None if mk is None else round(mk, 2), "stocks_vs_market_pct": None if sc_pct is None or mk is None else round(sc_pct - mk, 2),
           "cash_inr": round(float(book["cash_inr"])), "cash_share_pct": round(100 * float(book["cash_inr"]) / sc_now, 1) if sc_now else None}
    def _s(x):
        return f"{'+' if x >= 0 else '−'}{abs(x):.1f}%"
    w = f"Stocks and cash {_s(sc_pct)} (₹{sc_now - sc_start:+,.0f})" if sc_pct is not None else "Stocks and cash: not counted"
    w += f", options {'+' if out['options_inr'] >= 0 else '−'}₹{abs(out['options_inr']):,.0f}"
    if mk is not None:
        w += f", the Nifty 500 {_s(mk)} over the same sessions"
    out["words"] = w + "."
    return out


def show() -> None:
    v = _load(_dir() / "view.json", {}) or {}
    print(v.get("words") or "no managed book yet: run `python -m india.managed run`")
    if v.get("clock"):
        print(v["clock"]["words"], "|", v.get("chain"))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "show"
    if cmd == "run":
        args = [a for a in sys.argv[2:] if not a.startswith("--")]
        run(args[0] if args else None, replan="--replan" in sys.argv)
        show()
    elif cmd == "score":
        print(json.dumps(score(), indent=1))
        try:                                           # 14 Nov 2026 (Madhav, 22:17): the decision audit after every score
            from india import managed_audit
            print(managed_audit.main()["words"])
        except Exception as e:  # noqa: BLE001
            print(f"managed audit failed: {type(e).__name__}: {e}", file=sys.stderr)
    else:
        show()
