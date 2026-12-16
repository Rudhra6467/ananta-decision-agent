"""The capital plan in the live code (flag 461; INDIA_LOCK.md "Decision of 12 Dec"; Madhav in chat, 12 Dec 2026 ~20:25 Toronto: "Liked your
suggestion, review again and lock this"). Built Wed 16 Dec 2026, switched off: it acts only through orders._prepare while switches.ENFORCE
is on (it is off), exactly as route B's stops do. The paper line is not touched.

The plan, as locked:
  - Rs 1,00,000 in all, hard: the Rs 75,000 sleeve (route B) and a Rs 25,000 reserve kept in the bank, outside Zerodha.
  - The sleeve's money is read from Ananta's own live record (the live folder's fills.jsonl, which reconciliation keeps from the ledger's
    own orders joined to Zerodha's trades), never from the cash Zerodha shows: whatever else sits in the account is never traded.
  - The whole-test stop: when what is left of the Rs 1,00,000 falls to Rs 40,000 (the reserve counted as left), live options go back to
    paper: no new entry, the kill switch goes on (only Madhav turns it off), and the losses are studied before anything else.
  - A written review after every 10 live trades (the weekly loss review writes it); record_review keeps its verdict here.
  - One refill, never automatic: only after a review whose verdict is "ordinary" (ordinary ups and downs, the system working as designed,
    not a bug, a bad fill or a broken stop), with Madhav's written yes, recorded through the change door (record_refill names the change's
    commit). Route B's high-water mark starts again from the new sleeve. A second refill is refused.
Fees: each live trade is charged Rs 136 a lot, the top of the Rs 95-136 round trip measured on 4 Dec, so what is left is never read high.
Any doubt is a no: a record that cannot be read refuses the entry; an open trade with no last price counts its whole premium as lost.
Writes only to the live folder (switches.live_dir()), apart from the paper records; nothing running imports it.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from india.live import switches

BUDGET_RS = 100_000.0
SLEEVE_RS = 75_000.0
RESERVE_RS = 25_000.0
FLOOR_RS = 40_000.0
SLEEVE_DD = 0.40                 # route B's first stop, read here on the live record (survival.SLEEVE_DD is the same number)
REVIEW_EVERY = 10
FEE_RS_PER_TRADE = 136.0
VERDICTS = ("ordinary", "fault")
SKIP_UNREAD = "skip: Ananta's own live record could not be read, so the sleeve's money is unknown (capital plan)"
SKIP_FLOOR = "skip: Rs 40,000 or less is left of the Rs 1,00,000; live options are back on paper until Madhav decides (capital plan)"
SKIP_SLEEVE = ("skip: the sleeve is 40% or more under its high-water mark on Ananta's own live record; no new entry until Madhav says "
               "resume (route B, capital plan)")


def now_ist() -> str:
    """India time, written as Zerodha writes a fill's time ('YYYY-MM-DD HH:MM:SS'), so a refill and the fills compare in one clock."""
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d %H:%M:%S")


class Refused(ValueError):
    """A capital record this module will not write, and the words say why."""


def _dir() -> Path:
    return switches.live_dir() / "live"


def fills_path() -> Path:
    return _dir() / "fills.jsonl"                          # the same file reconcile.keep_fills writes


def refill_path() -> Path:
    return _dir() / "capital_refill.json"


def reviews_path() -> Path:
    return _dir() / "capital_reviews.jsonl"


def live_trades(fill_rows: list[dict], net: list[dict] | None = None) -> list[dict]:
    """Every live options trade on Ananta's own record, in entry order: {'date', 'tradingsymbol', 'point', 'at', 'premium_rs', 'net_rs',
    'open'}. An entry is a BUY of what='entry'; its sells (exit, exit_amo, or the backstop's sell joined by contract and decision) follow it.
    A closed trade's net is its sells less its buys less the fee; an open one is marked at Zerodha's last price (positions 'net', GET), and
    with no last price its whole premium counts as lost."""
    marks = {}
    for r in net or []:
        if str(r.get("exchange") or "NFO").upper() == "NFO" and r.get("last_price") not in (None, ""):
            try:
                marks[r.get("tradingsymbol")] = float(r["last_price"])
            except (TypeError, ValueError):
                pass
    rows = sorted((r for r in fill_rows or [] if str(r.get("index") or "").upper() in ("BANKNIFTY", "NIFTY")), key=lambda r: str(r.get("at") or ""))
    seen, out = {}, []
    for r in rows:
        key = (str(r.get("date")), r.get("tradingsymbol"), r.get("point"))
        if r.get("what") == "entry" and str(r.get("side")).upper() == "BUY":
            t = seen.setdefault(key, {"date": key[0], "tradingsymbol": key[1], "point": key[2], "at": str(r.get("at") or ""),
                                      "units": 0, "buy_value": 0.0, "sold_units": 0, "sold_value": 0.0})
            if t not in out:
                out.append(t)
            t["units"] += int(r.get("qty") or 0)
            t["buy_value"] += int(r.get("qty") or 0) * float(r.get("price") or 0)
    for r in rows:
        key = (str(r.get("date")), r.get("tradingsymbol"), r.get("point"))
        if key in seen and str(r.get("side")).upper() == "SELL":
            seen[key]["sold_units"] += int(r.get("qty") or 0)
            seen[key]["sold_value"] += int(r.get("qty") or 0) * float(r.get("price") or 0)
    res = []
    for t in out:
        if t["units"] <= 0:
            continue
        buy = t["buy_value"] / t["units"]
        left = t["units"] - t["sold_units"]
        closed_part = t["sold_value"] - min(t["sold_units"], t["units"]) * buy
        if left <= 0:
            net_rs, is_open = closed_part - FEE_RS_PER_TRADE, False
        else:
            mark = marks.get(t["tradingsymbol"])
            net_rs = closed_part + (left * (mark - buy) if mark is not None else -left * buy) - FEE_RS_PER_TRADE
            is_open = True
        res.append({"date": t["date"], "tradingsymbol": t["tradingsymbol"], "point": t["point"], "at": t["at"],
                    "premium_rs": round(t["buy_value"], 2), "net_rs": round(net_rs, 2), "open": is_open})
    return res


def state(trades: list[dict], refill: dict | None = None, reviews: list[dict] | None = None) -> dict:
    """Where the capital plan stands, from live_trades() (a pure function):
      left_rs         what is left of the Rs 1,00,000 now (the reserve counted), open trades at their marks
      sleeve_rs       the sleeve's money now: Rs 75,000, plus the refill once made, plus every live trade's result
      reserve_rs      the reserve not yet moved into the sleeve
      hwm_rs, dd      the sleeve's high-water mark (from closed trades; it starts again at the refill) and how far under it the sleeve is
      back_to_paper   true from the first moment what is left was Rs 40,000 or less (it stays: going live again is Madhav's)
      sleeve_stopped  true from the first moment, since the refill, the sleeve was 40% or more under its high (a resume is Madhav's)
      closed, review_due   the closed live trades, and the multiple of 10 whose written review is not on file yet (None if none)"""
    refill_rs = float((refill or {}).get("amount_rs") or 0.0)
    refill_at = str((refill or {}).get("at") or "")
    closed = sorted((t for t in trades if not t["open"]), key=lambda t: t["at"])
    v, applied = SLEEVE_RS, False
    hwm, low_left, stopped = v, BUDGET_RS, False
    for t in closed:
        if refill_rs and not applied and t["at"] >= refill_at:
            v, applied, stopped = v + refill_rs, True, False
            hwm = v
        v += t["net_rs"]
        hwm = max(hwm, v)
        low_left = min(low_left, v + (RESERVE_RS - (refill_rs if applied else 0.0)))
        stopped = stopped or (hwm > 0 and (hwm - v) / hwm >= SLEEVE_DD - 1e-12)
    if refill_rs and not applied:
        v, applied, stopped = v + refill_rs, True, False
        hwm = v
    now = v + sum(t["net_rs"] for t in trades if t["open"])
    reserve = RESERVE_RS - (refill_rs if applied else 0.0)
    left = now + reserve
    low_left = min(low_left, left)
    dd = (hwm - now) / hwm if hwm > 0 else 1.0
    stopped = stopped or dd >= SLEEVE_DD - 1e-12
    done_upto = max([int(r.get("upto") or 0) for r in reviews or []] + [0])
    due = (len(closed) // REVIEW_EVERY) * REVIEW_EVERY
    return {"left_rs": round(left, 2), "sleeve_rs": round(now, 2), "reserve_rs": round(reserve, 2), "hwm_rs": round(hwm, 2), "dd": round(dd, 6),
            "back_to_paper": low_left <= FLOOR_RS + 1e-9, "sleeve_stopped": stopped, "refilled": bool(refill_rs), "closed": len(closed),
            "open": sum(1 for t in trades if t["open"]), "review_due": due if due and due > done_upto else None}


def read_record(ledger: list[dict], path: Path | None = None, fresh: list[dict] | None = None, today: str | None = None) -> list[dict] | None:
    """The live fills on file, joined (by order id) with today's fills read fresh; None when they cannot be trusted. No file is an empty
    record only while the ledger shows no entry sent before `today` (today's own entries are in `fresh`)."""
    path = path or fills_path()
    try:
        kept = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    except FileNotFoundError:
        sent = [r for r in ledger or [] if r.get("step") == "after" and r.get("ok") and r.get("what") == "entry"
                and not (today and str((r.get("decision") or {}).get("date")) == str(today))]
        if sent:
            return None
        kept = []
    except Exception:  # noqa: BLE001  what cannot be read is not trusted
        return None
    have = {str(r.get("order_id")) for r in kept}
    return kept + [r for r in fresh or [] if str(r.get("order_id")) not in have]


def read_refill(path: Path | None = None) -> dict | None:
    """The one refill, if recorded. A file that cannot be read counts as no refill: the sleeve is then read smaller, never larger."""
    try:
        r = json.loads((path or refill_path()).read_text())
        return r if float(r.get("amount_rs") or 0) > 0 and r.get("at") else None
    except Exception:  # noqa: BLE001
        return None


def read_reviews(path: Path | None = None) -> list[dict]:
    try:
        return [json.loads(x) for x in (path or reviews_path()).read_text().splitlines() if x.strip()]
    except Exception:  # noqa: BLE001
        return []


def read_state(ledger: list[dict], net: list[dict] | None, fresh: list[dict] | None = None, today: str | None = None) -> dict | None:
    """The capital plan's state from the live folder, for the entry path; None when the record cannot be read (the entry is refused)."""
    rows = read_record(ledger, fresh=fresh, today=today)
    if rows is None:
        return None
    return state(live_trades(rows, net), read_refill(), read_reviews())


def record_review(upto: int, verdict: str, written: str, at: str | None = None) -> dict:
    """Keep one written review's verdict: upto, the number of closed live trades it covers (a multiple of 10); verdict 'ordinary' (ordinary
    ups and downs, the system working as designed) or 'fault' (a bug, a bad fill or a broken stop); written, where the review is filed."""
    if verdict not in VERDICTS:
        raise Refused(f"a review's verdict is one of {', '.join(VERDICTS)}")
    if int(upto) <= 0 or int(upto) % REVIEW_EVERY:
        raise Refused(f"a review covers a multiple of {REVIEW_EVERY} live trades")
    if len(str(written or "").strip()) < 6:
        raise Refused("name where the written review is filed")
    row = {"upto": int(upto), "verdict": verdict, "written": str(written).strip(), "at": at or now_ist()}
    p = reviews_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as fh:
        fh.write(json.dumps(row, sort_keys=True) + "\n")
    return row


COMMIT = re.compile(r"^[0-9a-f]{7,40}$")


def record_refill(yes: str, when: str, change_commit: str, amount_rs: float = RESERVE_RS, at: str | None = None) -> dict:
    """The one refill, by decision only (never called by the entry path; a test holds that). Refused unless: no refill is on file; the
    latest written review is on file and its verdict is 'ordinary'; Madhav's own written yes and when he said it are given; the change
    door's commit is named; and the amount is more than nothing and no more than the reserve. Route B's high-water mark starts again."""
    if read_refill() is not None or refill_path().exists():
        raise Refused("the one refill is already on file; there is no second")
    revs = read_reviews()
    if not revs:
        raise Refused("no written review is on file; a refill comes only after one")
    if revs[-1].get("verdict") != "ordinary":
        raise Refused("the latest written review found a fault, not ordinary ups and downs; no refill")
    yes, when = " ".join(str(yes or "").split()).strip('"'), " ".join(str(when or "").split())
    if len(yes) < 2 or len(when) < 6:
        raise Refused("a refill needs Madhav's own written yes and the day and time he said it")
    if not COMMIT.match(str(change_commit or "")):
        raise Refused("a refill is recorded through the change door: name its commit")
    amt = float(amount_rs)
    if not 0 < amt <= RESERVE_RS:
        raise Refused(f"a refill is more than nothing and no more than the Rs {RESERVE_RS:,.0f} reserve")
    row = {"amount_rs": amt, "yes": yes, "when": when, "change_commit": str(change_commit), "review_upto": int(revs[-1]["upto"]),
           "at": at or now_ist()}
    p = refill_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(row, sort_keys=True) + "\n")
    return row
