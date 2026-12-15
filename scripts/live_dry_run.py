"""The 10-session live dry run (flag 404; Madhav's yes in chat, 4 Dec 2026), the morning-after form. Switched off: nothing is ever sent.

For each options decision of one session (paper/sp1/decisions.jsonl), it builds what the live path would send and checks it against the
real Zerodha book of that minute, as the recorder kept it (bronze/kite_depth/date=<day>/<HHMM>.jsonl.gz):
  - the 09:15 ask: the decision's own quote against the book's best ask at the decision minute;
  - a missed fill: whether the live LIMIT (orders.limit_price) reaches enough of the book's asks to buy one lot at once;
  - the cap at the limit price: the lot's premium at the limit against the Rs 37,500 cap (rules.PREMIUM_CAP);
  - the AMO's band: for a next-open exit, the AMO's 30%-under limit against the contract's lower price band that minute;
  - the paper fill beside it (paper/sp1/outcomes.jsonl, the realistic fill);
and runs orders.dry_run (Zerodha's positions by GET and the margin calculator, through india/kite.py; nothing sent), with its ledger note
in a separate dry-run folder (INDIA_LIVE_DIR, default ~/ananta_live/india_dryrun), never the live folder.

The design asked for it at each decision's real time, by its own scheduled job: that job needs Madhav (a new launchd job; flag 404's YOU
item). Until then the readiness run runs this each morning on the session before. What only the real-time form can see: Zerodha's answer
at 09:15 itself (the margin calculator then, a TTL order's acceptance), said as such in each result.

    python scripts/live_dry_run.py [YYYY-MM-DD] [--out DIR] [--no-kite]

Writes <out>/dryrun_<day>.json and prints one line per decision. No figure from the account is written: the positions read only decides
whether something is held, and the margin is the calculator's figure for one lot."""
from __future__ import annotations

import datetime as dt
import gzip
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("INDIA_LIVE_DIR", str(Path("~/ananta_live/india_dryrun").expanduser()))

from india import orders  # noqa: E402
from india.live import rules  # noqa: E402

DATA = Path(os.path.expanduser(os.getenv("INDIA_DATA_DIR", "~/ananta_data/india")))


def today_ist(now: dt.datetime | None = None) -> str:
    """Today's date in India (IST, UTC+5:30, no clock change)."""
    now = now or dt.datetime.now(dt.timezone.utc)
    return (now.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30)))).date().isoformat()


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    except FileNotFoundError:
        return []


BOOK_EARLY_S = 5


def books_after(day: str, decided_at: str, key: str, data: Path = DATA, minutes: int = 3) -> list[tuple[dt.datetime, dict]]:
    """15 Dec 2026 (flag 477): the recorder's snapshots of `key` taken at the decision or after it, within `minutes`, oldest first. The
    recorder snapshots once a minute, about 6-22 s past it, so the decision minute's own file can be up to a minute before the decision (a
    D1-D3 decision at 09:30:43 and its file at 09:30:13): such a snapshot is not the order's book and is never used. A snapshot at most
    BOOK_EARLY_S seconds before the decision is the same moment (a 09:15:10 decision and its 09:15:06-09:15:09 book) and is used: skipping
    it would judge a 09:15 entry on the book a minute later, a false result the other way."""
    t0 = dt.datetime.fromisoformat(decided_at)
    t = t0 - dt.timedelta(seconds=BOOK_EARLY_S)
    folder = data / "bronze" / "kite_depth" / f"date={day}"
    out = []
    for m in range(minutes + 1):
        f = folder / f"{(t + dt.timedelta(minutes=m)):%H%M}.jsonl.gz"
        if not f.exists():
            continue
        with gzip.open(f, "rt") as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("key") == key:
                    st = dt.datetime.fromisoformat(r["snap"]) if r.get("snap") else None
                    if r.get("q") and st is not None and st >= t:
                        out.append((st, r["q"]))
                    break
    return out


def book_at(day: str, decided_at: str, key: str, data: Path = DATA) -> dict | None:
    """The recorder's quote of `key` at the decision: the first snapshot taken at or after it, within 2 minutes (flag 477)."""
    b = books_after(day, decided_at, key, data, minutes=2)
    return b[0][1] if b else None


def ask_in_life(day: str, decided_at: str, key: str, data: Path = DATA) -> tuple[float | None, dict | None]:
    """15 Dec 2026 (flags 441, 478): the ask the live path would price off, as orders.book_ask reads it: the first snapshot with an ask
    taken within orders.ASK_WAIT_S of the decision, and that snapshot's quote; (None, None) when the book shows no ask in that minute."""
    t = dt.datetime.fromisoformat(decided_at)
    for st, q in books_after(day, decided_at, key, data, minutes=2):
        if (st - t).total_seconds() > orders.ASK_WAIT_S:
            break
        a = orders.best_ask(q.get("depth"))
        if a:
            return a, q
    return None, None


def fill_now(limit: float, asks: list[dict], units: int) -> bool:
    """Would a LIMIT buy at `limit` take `units` from the book's asks at once?"""
    got = sum(int(a.get("quantity") or 0) for a in asks if float(a.get("price") or 0) and float(a["price"]) <= limit)
    return got >= units


def check(d: dict, outcomes: list[dict], data: Path = DATA) -> dict:
    """The book checks for one decision (no Kite)."""
    plan = rules.plan_from_decision(d)
    out = {"index": d.get("index"), "point": d.get("point"), "decided_at": d.get("decided_at"), "tradable": d.get("tradable")}
    if plan is None:
        return {**out, "what": "no choice"}
    key = f"NFO:{plan.tradingsymbol}"
    q = book_at(plan.date, d["decided_at"], key, data)
    out.update({"tradingsymbol": plan.tradingsymbol, "exit": plan.exit, "decision_quote": plan.price})
    if not q:
        return {**out, "what": "no book", "why": "the recorder kept no quote of this contract at the decision minute"}
    # 15 Dec 2026 (flags 441, 477, 478): the live entry is priced off the book's ask read when it is sent (an empty book read again for up
    # to a minute), so the check reads the first snapshot after the decision with an ask, prices off it, and judges the fill in that book
    units = int(plan.lot) * rules.LOTS
    best_ask, aq = ask_in_life(plan.date, d["decided_at"], key, data)
    asks = ((aq or q).get("depth") or {}).get("sell") or []
    ref = best_ask
    limit = orders.limit_price("BUY", ref) if ref else None
    at_quote = orders.limit_price("BUY", plan.price) if plan.price else None
    first_asks = (q.get("depth") or {}).get("sell") or []
    out.update({"best_ask": best_ask, "best_bid": next((float(b["price"]) for b in ((q.get("depth") or {}).get("buy") or []) if float(b.get("price") or 0) > 0), None),
                "limit": limit, "units": units, "fills_at_once": bool(limit and fill_now(limit, asks, units)),
                "no_ask_in_minute": best_ask is None,
                "limit_at_quote": at_quote, "fills_at_quote": bool(at_quote and fill_now(at_quote, first_asks, units)),
                "premium_at_limit": round(limit * units, 2) if limit else None,
                "within_cap": (limit * units <= rules.PREMIUM_CAP) if limit else None,      # no ask: no price, so no cap verdict
                "ask_over_quote_pct": round(100 * (best_ask / plan.price - 1), 2) if (best_ask and plan.price) else None})
    if plan.overnight and ref:
        amo = orders.amo_sell_price(ref)
        lo = q.get("lower_circuit_limit")
        out.update({"amo_limit": amo, "lower_band": lo, "amo_inside_band": bool(lo is None or amo >= float(lo))})
    paper = next((o for o in outcomes if o.get("kind") == "outcome" and o.get("date") == plan.date and o.get("index") == plan.index
                  and o.get("point") == plan.point), None)
    opt = ((paper or {}).get("legs") or {}).get("option") or {}
    out["paper_fill"] = opt.get("entry_realistic")
    out["what"] = "checked"
    return out


def run(day: str | None = None, out_dir: Path | None = None, use_kite: bool = True, data: Path = DATA) -> dict:
    decs = [d for d in _jsonl(data / "paper" / "sp1" / "decisions.jsonl") if d.get("kind") == "decision"]
    # 10 Dec 2026 (flag 437): with no day given, the day is today in India, never 'the last day with a decision': at 09:17 IST the
    # session's own D0 decision may not be on file yet, and the first real-time run of 10 Dec read 9 Dec instead.
    day = day or today_ist()
    todays = [d for d in decs if str(d.get("date")) == day and d.get("choice")]
    outcomes = _jsonl(data / "paper" / "sp1" / "outcomes.jsonl")
    rows = []
    k = None
    if use_kite and todays:
        from india import kite as kite_mod
        k = kite_mod.Kite()
    for d in todays:
        r = check(d, outcomes, data)
        # 11 Dec 2026 (flag 430): the stop reads the index's own bars (GET, Kite's minute bars): the 09:15-09:29 range and the entry bar's open
        ir = orders.index_reading(k, d, orders.index_token(d["date"], data=data)) if k is not None else {}
        plan = rules.plan_from_decision(d, or_range=ir.get("or_range"), entry_open=ir.get("entry_open"))
        if k is not None and plan is not None and r.get("what") == "checked" and r.get("no_ask_in_minute"):
            # 15 Dec 2026 (flag 478): live would read the book for a minute and skip; the dry run never reads today's book for a past minute
            r["dry_run"] = {"done": False, "why": orders.SKIP_NO_ASK + " (the recorder's book)"}
        elif k is not None and plan is not None and r.get("what") == "checked":
            plan = rules.Plan(**{**plan.__dict__, "extra": {**plan.extra, "ask_now": r["best_ask"]}})   # the recorder's ask (flag 478)
            try:
                dr = orders.dry_run(k, plan, [])
                r["dry_run"] = {"done": dr.get("done"), "why": dr.get("why"), "margin_1lot": dr.get("margin"), "exit_route": dr.get("exit_route"),
                                "would_send": [x["what"] + " " + x["path"] for x in dr.get("would_send") or []]}
            except Exception as e:  # noqa: BLE001  a dry run that cannot finish is itself a finding
                r["dry_run"] = {"done": False, "why": f"the dry run stopped: {type(e).__name__}: {str(e)[:160]}"}
        r["only_real_time_can_see"] = "Zerodha's own answer at the decision minute: the margin then, and whether a 1-minute TTL LIMIT is accepted"
        rows.append(r)
    res = {"day": day, "made_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "form": "morning-after, from the recorder's book",
           "decisions": rows, "nothing_sent": True,
           "note": None if todays else "no options decision with a choice on file for this day yet (or none was taken)"}
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / f"dryrun_{day}.json").write_text(json.dumps(res, indent=1, default=str))
    return res


def line(r: dict) -> str:
    if r.get("what") != "checked":
        return f"{r.get('index')} {r.get('point')}: {r.get('what')}" + (f" ({r['why']})" if r.get("why") else "")
    if r.get("no_ask_in_minute"):
        return f"{r['index']} {r['point']} {r['tradingsymbol']}: quote {r['decision_quote']}, NO ASK in the book within a minute: live skips it"
    s = (f"{r['index']} {r['point']} {r['tradingsymbol']}: quote {r['decision_quote']}, best ask {r['best_ask']}, limit {r['limit']}, "
         f"{'fills at once' if r['fills_at_once'] else 'WOULD NOT FILL at once'}, premium at the limit Rs {r['premium_at_limit']:,.0f} "
         f"({'within' if r['within_cap'] else 'OVER'} the cap)")
    if "amo_limit" in r:
        s += f", AMO {r['amo_limit']} vs lower band {r['lower_band']} ({'inside' if r['amo_inside_band'] else 'OUTSIDE'})"
    if r.get("paper_fill") is not None:
        s += f", paper fill {r['paper_fill']}"
    if r.get("dry_run"):
        s += f"; dry run: {'ready' if r['dry_run'].get('done') else 'not ready: ' + str(r['dry_run'].get('why'))}"
    return s


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]).expanduser() if "--out" in a else None
    day_arg = next((x for x in a if x[:2] == "20" and len(x) == 10), None)
    res = run(day_arg, out, use_kite="--no-kite" not in a)
    print(f"dry run {res['day']} ({res['form']}); nothing sent" + (f"; {res['note']}" if res.get("note") else ""))
    for r in res["decisions"]:
        print(" - " + line(r))
