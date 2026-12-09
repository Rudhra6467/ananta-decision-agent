"""The daily survival rows, record mode (flag 339; design part 5; pre-live T15's finding of 29 Nov). Built switched off on live-path.

For each session of the options line under the live rules: the day's start equity, the high-water mark, the worst moment inside the
session (realised plus open, from the recorder's 1-minute option bars) and the end, then survival.check marks the 5% day line and the
22% pause. Until now the rows had only end-of-day results by exit day, so the day line could be rehearsed on end-of-day crossings only.

It reads the paper record and the recorder's minutes and writes its rows only to the live folder (switches.live_dir(), outside the
India data folder). It never sends anything, and nothing running imports it; it joins on the live day with the rest of the path.
Open trades are marked at each minute's low before their exit costs; a closed trade counts its realistic net (costs included) from its
exit minute. Minutes are 09:15 IST plus the decision's fill bar (entry) and the outcome's exit_min (exit), as SP1 logs them.
"""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from india.live import survival, switches

START_RS = 75_000.0
CAP_RS = 37_500.0
OPEN = dt.time(9, 15)


def _at(day: str, minutes_after_open: int) -> dt.datetime:
    return dt.datetime.combine(dt.date.fromisoformat(day), OPEN) + dt.timedelta(minutes=int(minutes_after_open))


def load_trades(paper_dir: Path, live_rules: bool = True) -> tuple[list[dict], list[str]]:
    """The options line's trades from sp1/decisions.jsonl and sp1/outcomes.jsonl (read only), and every session with a decision.
    live_rules: Bank Nifty only, a 1-lot premium of Rs 37,500 or less, one position at a time (as T15 of 29 Nov counted them)."""
    sp1 = Path(paper_dir) / "sp1"
    dec, sessions = {}, set()
    for ln in (sp1 / "decisions.jsonl").read_text().splitlines():
        r = json.loads(ln) if ln.strip() else {}
        if r.get("kind") == "decision":
            dec[(r["date"], r["index"], r["point"])] = r
            sessions.add(r["date"])
    trades, busy_until = [], ""
    for ln in (sp1 / "outcomes.jsonl").read_text().splitlines():
        r = json.loads(ln) if ln.strip() else {}
        leg = (r.get("legs") or {}).get("option")
        if r.get("kind") != "outcome" or not leg:
            continue
        xd = r.get("exit_day") or r["date"]
        sessions.add(xd)
        if live_rules and (r["index"] != "BANKNIFTY" or float(leg["premium_rs_realistic"]) > CAP_RS or r["date"] < busy_until):
            continue
        d = dec.get((r["date"], r["index"], r["point"])) or {}
        opt = (d.get("contracts") or {}).get("option") or {}
        trades.append({"date": r["date"], "point": r["point"], "tradingsymbol": leg["tradingsymbol"], "expiry": opt.get("expiry", ""),
                       "lot": float(leg["lot"]), "entry": float(leg["entry_realistic"]), "net": float(leg["net_rs_realistic"]),
                       "entry_at": _at(r["date"], int(d.get("fill_next_bar") or 0)), "exit_day": xd,
                       "exit_at": _at(xd, int((r.get("index_proxy") or {}).get("exit_min") or 375))})
        busy_until = xd
    return trades, sorted(sessions)


def day_rows(trades: list[dict], sessions: list[str], minutes, start: float = START_RS) -> list[dict]:
    """One row a session: {'date', 'start', 'low', 'end', 'low_at', 'marked'}. minutes(tradingsymbol, expiry) gives a frame of 1-minute
    bars indexed by time with a 'low' column (india.optpaper.minutes); a trade with no bars is marked at its realised net only."""
    rows, eq = [], float(start)
    for day in sessions:
        live = [t for t in trades if t["entry_at"].date().isoformat() <= day <= t["exit_day"]]
        closed_today = [t for t in live if t["exit_day"] == day]
        end = eq + sum(t["net"] for t in closed_today)
        low, low_at, marked = min(eq, end), "", True
        stamps = set()
        bars = {}
        for t in live:
            df = minutes(t["tradingsymbol"], t["expiry"])
            if df is None or len(df) == 0:
                marked = False
                continue
            day_df = df[[str(i)[:10] == day for i in df.index]]
            bars[id(t)] = {str(i)[:16]: float(v) for i, v in zip(day_df.index, day_df["low"])}
            stamps |= set(bars[id(t)])
        for m in sorted(stamps):
            ts = dt.datetime.fromisoformat(m)
            val = eq
            for t in live:
                if t["exit_day"] == day and ts >= t["exit_at"]:
                    val += t["net"]                                   # closed: its realistic net, costs included
                elif ts >= t["entry_at"] and id(t) in bars:
                    px = bars[id(t)].get(m)
                    if px is not None:
                        val += (px - t["entry"]) * t["lot"]           # open: marked at the minute's low, before exit costs
            if val < low:
                low, low_at = val, m
        rows.append({"date": day, "start": round(eq, 2), "low": round(low, 2), "end": round(end, 2), "low_at": low_at, "marked": marked})
        eq = end
    return rows


def rows_path() -> Path:
    return switches.live_dir() / "live" / "survival_rows.jsonl"


def record(paper_dir: Path, minutes, start: float = START_RS) -> list[dict]:
    """The daily job's body, record mode: build the rows, check them, write them to the live folder. Acts on nothing."""
    trades, sessions = load_trades(paper_dir)
    checked = survival.sleeve_stop(survival.check(day_rows(trades, sessions, minutes, start)))   # route B's sleeve line (flag 401)
    f = rows_path()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in checked))
    return checked
