"""Flags 441, 477, 478 (15 Dec 2026): a second, independent check of the back-run's fill verdicts, against the option's own traded prices.

The back-run judges a fill from the recorder's book (one snapshot a minute). This reads Kite's one-minute candles of the same contract (GET
historical, through india/kite.py; only contracts not yet expired can be read) and asks, for the minute after the decision (inside the
1-minute order's life): did the contract trade at or under the limit? A trade at or under a buy limit means a seller was there, so the
order could have filled (a 'yes' is strong; a 'no' is strong for the limit sitting under every trade). Where the two sources disagree, the
row is named. Read only: nothing is sent.

    python scripts/entry_fill_crosscheck_478.py BACKRUN.json [--out FILE.json]
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
DATA = Path(os.path.expanduser(os.getenv("INDIA_DATA_DIR", "~/ananta_data/india")))


def tokens(data: Path = DATA) -> dict:
    f = sorted((data / "bronze" / "kite_instruments").glob("NFO_*.csv"))[-1]
    with f.open() as fh:
        return {r["tradingsymbol"]: int(r["instrument_token"]) for r in csv.DictReader(fh)}


def judge(bars: list, decided_at: str, limit: float | None, at_quote: float | None) -> dict:
    t = dt.datetime.fromisoformat(decided_at)
    # the candle that covers most of the order's minute [t, t + 60 s]: the decision's own minute when it is made in its first half
    # (a 09:15:10 entry lives 09:15:10-09:16:10), else the next minute (a 09:30:43 entry lives 09:30:43-09:31:43)
    nxt = (t.replace(second=0) + dt.timedelta(minutes=0 if t.second < 30 else 1)).strftime("%H:%M")
    row = next((b for b in bars if str(b[0])[11:16] == nxt), None)
    if row is None:
        return {"minute": nxt, "low": None, "fills_at_limit": None, "fills_at_quote": None}
    low = float(row[3])
    return {"minute": nxt, "low": low, "high": float(row[2]),
            "fills_at_limit": (low <= limit) if limit else None, "fills_at_quote": (low <= at_quote) if at_quote else None}


def run(backrun: Path, kite=None, data: Path = DATA) -> dict:
    rows = [r for r in json.loads(backrun.read_text())["rows"] if r.get("what") == "checked"]
    tok = tokens(data)
    if kite is None:
        from india import kite as kite_mod
        kite = kite_mod.Kite()
    out = []
    for r in rows:
        sym = r["tradingsymbol"]
        if sym not in tok:
            out.append({"date": r["decided_at"][:10], "point": r["point"], "symbol": sym, "read": "expired: not readable"})
            continue
        day = dt.date.fromisoformat(r["decided_at"][:10])
        bars = kite.historical(tok[sym], "minute", day, day) or []
        j = judge(bars, r["decided_at"], r.get("limit"), r.get("limit_at_quote"))
        agree_b = None if j["fills_at_limit"] is None else (j["fills_at_limit"] == bool(r.get("fills_at_once")))
        agree_q = None if j["fills_at_quote"] is None else (j["fills_at_quote"] == bool(r.get("fills_at_quote")))
        out.append({"date": r["decided_at"][:10], "point": r["point"], "symbol": sym, "read": "minute candles",
                    "limit": r.get("limit"), "limit_at_quote": r.get("limit_at_quote"), **j,
                    "book_fills_at_limit": r.get("fills_at_once"), "book_fills_at_quote": r.get("fills_at_quote"),
                    "agree_at_limit": agree_b, "agree_at_quote": agree_q})
    read = [x for x in out if x["read"] == "minute candles" and x.get("low") is not None]
    return {"made_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "rows": out, "read": len(read),
            "agree_at_limit": sum(1 for x in read if x["agree_at_limit"]), "agree_at_quote": sum(1 for x in read if x["agree_at_quote"]),
            "nothing_sent": True}


if __name__ == "__main__":
    a = sys.argv[1:]
    res = run(Path(a[0]))
    if "--out" in a:
        Path(a[a.index("--out") + 1]).write_text(json.dumps(res, indent=1) + "\n")
    for x in res["rows"]:
        print(x)
    print({k: v for k, v in res.items() if k != "rows"})
