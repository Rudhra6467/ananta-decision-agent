"""The paper fills against the recorder's book (flag 306, pre-live T5 of 27 Nov; built 8 Dec 2026). A check only: nothing here changes a fill,
a score, a rule or a screen (the options line's rule stays as frozen; not a third price on the screens, flag 153).

T5 found that the options line's paper fills (the minute candle's first trade, as the rule says) lie outside the recorder's bid and ask at
that minute on 37 of 41 legs, so no single fill is a price the book offered, though the total was not flattered. This puts, beside each
scored option trade, what the book offered at the fill minute: the best ask for the buy (entry) and the best bid for the sell (exit), and
the trade's result at those prices. It is read beside the live fills in the reconciliation once live.

  python -m india.fillcheck            write manifests/sp1_fillcheck.json and print the summary

Reads paper/sp1/outcomes.jsonl and the recorder's book (bronze/kite_depth/date=<day>/<HHMM>.jsonl.gz, the first snapshot at or after the
minute, within 2 minutes). Writes one manifest. No Kite call."""
from __future__ import annotations

import datetime as dt
import gzip
import json
import sys
from pathlib import Path

from india import paths

OUT = "sp1_fillcheck.json"
OPEN = dt.time(9, 15)


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    except FileNotFoundError:
        return []


def hhmm(minute: int) -> str:
    """The minute index of an options bar (0 = 09:15 IST) as the recorder's file name."""
    t = dt.datetime.combine(dt.date(2000, 1, 1), OPEN) + dt.timedelta(minutes=int(minute))
    return f"{t:%H%M}"


def book_at(day: str, minute: int, key: str, data: Path) -> dict | None:
    """The recorder's quote of `key` in the snapshot of that minute (the same minute as the fill, as pre-live T5 read it)."""
    f = data / "bronze" / "kite_depth" / f"date={day}" / f"{hhmm(minute)}.jsonl.gz"
    if not f.exists():
        return None
    with gzip.open(f, "rt") as fh:
        for line in fh:
            if f'"{key}"' not in line:
                continue
            r = json.loads(line)
            if r.get("key") == key:
                return r.get("q") or None
    return None


def _best(q: dict | None, side: str) -> float | None:
    """The best price on a side of the five-level book: the lowest ask ('sell') or the highest bid ('buy')."""
    px = [float(x["price"]) for x in ((q or {}).get("depth") or {}).get(side) or [] if float(x.get("price") or 0) > 0]
    if not px:
        return None
    return min(px) if side == "sell" else max(px)


def minutes_of(o: dict, decision: dict | None, sessions: list[str]) -> tuple[tuple[str, int] | None, tuple[str, int] | None]:
    """The fill minutes as the rule names them (the same as pre-live T5): the entry at the decision's fill bar, the exit at the index proxy's
    exit minute, or the next session's 09:16 for an overnight exit."""
    from india import sp1
    entry_min = (decision or {}).get("fill_next_bar") or sp1.POINT_ENTRY.get(o.get("point"), 1)
    entry = (str(o.get("date")), int(entry_min))
    ip = o.get("index_proxy") or {}
    nextday = bool(ip.get("next_day")) or o.get("exit") == "NEXTOPEN"
    ex_day = o.get("exit_day") or (next((d for d in sessions if d > str(o.get("date"))), None) if nextday else o.get("date"))
    ex_min = 1 if nextday else ip.get("exit_min")
    return entry, ((str(ex_day), int(ex_min)) if ex_day and ex_min is not None else None)


def check_one(o: dict, data: Path, decision: dict | None = None, sessions: list[str] | None = None) -> dict | None:
    opt = (o.get("legs") or {}).get("option") or {}
    sym = opt.get("tradingsymbol")
    if not sym:
        return None
    key = f"NFO:{sym}"
    row = {"date": o.get("date"), "index": o.get("index"), "point": o.get("point"), "tradingsymbol": sym, "lot": opt.get("lot"),
           "paper_entry": opt.get("entry_realistic"), "paper_exit": opt.get("exit")}
    entry, exit_ = minutes_of(o, decision, sessions or [])
    q = book_at(entry[0], entry[1], key, data)
    row.update({"entry_at": f"{entry[0]} {hhmm(entry[1])}", "book_ask": _best(q, "sell"), "book_bid_at_entry": _best(q, "buy")})
    if exit_:
        q = book_at(exit_[0], exit_[1], key, data)
        row.update({"exit_at": f"{exit_[0]} {hhmm(exit_[1])}", "book_bid": _best(q, "buy"), "book_ask_at_exit": _best(q, "sell")})
    pe, px, a, b = row["paper_entry"], row["paper_exit"], row.get("book_ask"), row.get("book_bid")
    if pe is not None and a is not None:
        row["entry_vs_ask_pct"] = round(100 * (float(pe) / a - 1), 2)          # below 0: the paper bought cheaper than the book offered
        row["entry_inside_book"] = bool(row.get("book_bid_at_entry") is not None and row["book_bid_at_entry"] <= float(pe) <= a)
    if px is not None and b is not None:
        row["exit_vs_bid_pct"] = round(100 * (float(px) / b - 1), 2)           # above 0: the paper sold dearer than the book bid
        row["exit_inside_book"] = bool(row.get("book_ask_at_exit") is not None and b <= float(px) <= row["book_ask_at_exit"])
    lot = float(row["lot"] or 0)
    if None not in (pe, px) and lot:
        row["gross_rs_paper"] = round((float(px) - float(pe)) * lot, 2)
    if None not in (a, b) and lot:
        row["gross_rs_at_book"] = round((b - a) * lot, 2)                      # bought at the ask, sold at the bid
    return row


def run(data: Path | None = None, write: bool = True) -> dict:
    data = data or paths.data_dir()
    outs = [o for o in _jsonl(data / "paper" / "sp1" / "outcomes.jsonl") if o.get("kind") == "outcome" and o.get("legs")]
    decs = [d for d in _jsonl(data / "paper" / "sp1" / "decisions.jsonl") if d.get("kind") == "decision"]
    by_hash = {d.get("hash"): d for d in decs}
    sessions = sorted({str(d.get("date")) for d in decs})
    rows = [r for r in (check_one(o, data, by_hash.get(o.get("decision_hash")), sessions) for o in outs) if r]
    both = [r for r in rows if "gross_rs_paper" in r and "gross_rs_at_book" in r]
    legs = [k for r in rows for k in ("entry_inside_book", "exit_inside_book") if k in r]
    inside = sum(1 for r in rows for k in ("entry_inside_book", "exit_inside_book") if r.get(k))
    res = {"made_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "flag": 306,
           "what": "the options line's paper fills beside the recorder's best ask (buy) and best bid (sell) at the fill minute; a check only",
           "trades": len(rows), "legs_with_a_book": len(legs), "legs_inside_the_book": inside,
           "trades_with_a_book_at_both_ends": len(both),
           "gross_rs_paper": round(sum(r["gross_rs_paper"] for r in both), 2),
           "gross_rs_at_book": round(sum(r["gross_rs_at_book"] for r in both), 2),
           "rows": rows}
    res["words"] = (f"{res['legs_inside_the_book']} of {res['legs_with_a_book']} paper fills lie inside the book's bid and ask at their minute. "
                    f"Over the {len(both)} trades with a book at both ends, the paper made Rs {res['gross_rs_paper']:,.0f} gross; bought at the ask "
                    f"and sold at the bid it would have made Rs {res['gross_rs_at_book']:,.0f}. A check only; the rule and the scores are unchanged.")
    if write:
        p = paths.manifest_dir() / OUT
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(res, indent=1, default=str))
    return res


def main(argv: list[str]) -> int:
    r = run()
    print(r["words"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
