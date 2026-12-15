"""Flag 441 (15 Dec 2026): would the live entry of a D1-D3 decision fill within its order's life?

Read only. Reads the back-run's rows (records india/registrations/prelive/dryrun/backrun_2026-12-11.json) and the recorder's
book (bronze/kite_depth/date=<day>/<HHMM>.jsonl.gz, one snapshot a minute, taken about 13 s past the minute). Nothing is sent and
Zerodha is not asked. The live entry is a LIMIT buy, TTL 1 minute, priced as india/orders.py on the live path prices it:
the reference plus 0.5% and 2 ticks, rounded up to the 0.05 step (the live path's constants, copied here, not imported).

For each decision after 09:15 (D1-D3), it reads every snapshot from the decision minute to 5 minutes after, and says:
  - before: the snapshot the dry run used (same minute, may be up to a minute BEFORE the decision);
  - in_life: the snapshots taken while the order lives (decision to decision + 60 s): would the limit take one lot?
  - by_5min: the first snapshot by which it would;
  - the ask-priced limit (as a 09:15 D0 entry is priced), from the first snapshot after the decision, and what it costs more.
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import math
import sys
from pathlib import Path

DATA = Path.home() / "ananta_data" / "india"
TICK, BAND_TICKS, BAND_PCT = 0.05, 2, 0.005


def tick_up(x: float) -> float:
    return round(math.ceil(round(x / TICK, 6)) * TICK, 2)


def limit_buy(ref: float) -> float:
    return tick_up(ref * (1 + BAND_PCT) + BAND_TICKS * TICK)


def snaps(day: str, t0: dt.datetime, key: str, minutes: int = 6, data: Path = DATA) -> list[dict]:
    out = []
    folder = data / "bronze" / "kite_depth" / f"date={day}"
    for m in range(minutes):
        f = folder / f"{(t0 + dt.timedelta(minutes=m)):%H%M}.jsonl.gz"
        if not f.exists():
            continue
        with gzip.open(f, "rt") as fh:
            for line in fh:
                r = json.loads(line)
                if r.get("key") == key:
                    q = r.get("q") or {}
                    asks = [a for a in ((q.get("depth") or {}).get("sell") or []) if float(a.get("price") or 0) > 0]
                    out.append({"snap": r["snap"], "asks": [(float(a["price"]), int(a.get("quantity") or 0)) for a in asks],
                                "last": q.get("last_price")})
                    break
    return out


def takes(limit: float, asks: list, units: int) -> bool:
    return sum(q for p, q in asks if p <= limit) >= units


def one(r: dict, data: Path = DATA) -> dict:
    t = dt.datetime.fromisoformat(r["decided_at"])
    day = t.date().isoformat()
    key = "NFO:" + r["tradingsymbol"]
    units = int(r.get("units") or 30)
    lim = limit_buy(float(r["decision_quote"]))
    ss = snaps(day, t.replace(second=0), key, data=data)
    rows = []
    for s in ss:
        st = dt.datetime.fromisoformat(s["snap"])
        when = "before" if st < t else ("in_life" if st <= t + dt.timedelta(seconds=60) else "after")
        best = s["asks"][0][0] if s["asks"] else None
        rows.append({"snap": s["snap"][11:19], "when": when, "best_ask": best, "fills": takes(lim, s["asks"], units)})
    life = [x for x in rows if x["when"] == "in_life"]
    first_after = next((x for x in rows if x["when"] != "before" and x["best_ask"]), None)
    ask_lim = limit_buy(first_after["best_ask"]) if first_after else None
    return {"date": day, "point": r["point"], "decided_at": r["decided_at"][11:19], "symbol": r["tradingsymbol"],
            "quote": r["decision_quote"], "limit": lim, "dry_run_said": r.get("fills_at_once"),
            "in_life_fills": (any(x["fills"] for x in life) if life else None),
            "first_fill": next((x["snap"] for x in rows if x["when"] != "before" and x["fills"]), None),
            "ask_limit": ask_lim, "ask_limit_extra_rs": (round((ask_lim - lim) * units, 2) if ask_lim else None),
            "paper_fill": r.get("paper_fill"), "snaps": rows}


def run(backrun: Path, data: Path = DATA) -> dict:
    d = json.loads(backrun.read_text())
    late = [r for r in d["rows"] if r.get("point") in ("D1", "D2", "D3") and r.get("tradable")]
    res = [one(r, data) for r in late]
    return {"made_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "backrun": backrun.name,
            "decisions": len(res), "dry_run_missed": sum(1 for x in res if x["dry_run_said"] is False),
            "in_life_missed": sum(1 for x in res if x["in_life_fills"] is False),
            "in_life_unknown": sum(1 for x in res if x["in_life_fills"] is None), "rows": res, "nothing_sent": True}


if __name__ == "__main__":
    src = Path(sys.argv[1])
    out = run(src)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(out, indent=1) + "\n")
    for x in out["rows"]:
        print(x["date"], x["point"], x["decided_at"], x["symbol"], "q", x["quote"], "lim", x["limit"], "dry", x["dry_run_said"],
              "life", x["in_life_fills"], "first", x["first_fill"], "askLim", x["ask_limit"], "+Rs", x["ask_limit_extra_rs"],
              "paper", x["paper_fill"], [(s["snap"], s["when"][0], s["best_ask"], int(s["fills"])) for s in x["snaps"]])
    print({k: v for k, v in out.items() if k != "rows"})
