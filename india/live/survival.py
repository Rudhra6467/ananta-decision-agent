"""The survival check, record mode (design part 5; the rules are in india/paper_config.json: a 5% loss in a day, 22% under the high-water mark).

For each day of a book: the day's start equity, the high-water mark, the worst moment of the day, and whether the 5% day line or the
22% pause line was crossed. It changes nothing: check() is a pure function and read_series() only reads a file. What enforce mode would
do (close every live position and block entries at the day line; block entries until Madhav resumes at the pause line) is returned as
words by actions(), and only when switches.ENFORCE is on; it is off. Paper keeps recording both paths as now. T15 reads this.
"""
from __future__ import annotations

import json
from pathlib import Path

from india.live import switches

DAY_LOSS = 0.05
PAUSE_DD = 0.22
# Route B (flag 401; Madhav in chat, 4 Dec 2026 ~13:55 Toronto: "yes to all above and we will go with B (Rs 75,000 as an accepted-risk sleeve
# with its own stops)"). The options sleeve's own stops, beside the 5% and 22% lines. Built switched off (they act only through actions(),
# only when switches.ENFORCE is on); the pinned india/paper_config.json is not changed here.
SLEEVE_DD = 0.40          # no new entry once the sleeve is 40% under its high-water mark, until Madhav says resume
HALF_PREMIUM = 0.50       # no second entry on a day the first trade lost more than half its premium


def sleeve_stop(rows: list[dict], sleeve_dd: float = SLEEVE_DD) -> list[dict]:
    """Route B's first stop on check()'s rows: 'sleeve_line' when the day's worst moment is 40% or more under the high-water mark;
    'sleeve_stopped' stays true from the first crossing (a resume is Madhav's and is not modelled here)."""
    out, stopped = [], False
    for r in rows:
        line = r["dd"] >= sleeve_dd - 1e-12
        stopped = stopped or line
        out.append({**r, "sleeve_line": line, "sleeve_stopped": stopped})
    return out


def second_entry_blocked(trades_today: list[dict], half: float = HALF_PREMIUM) -> bool:
    """Route B's second stop. trades_today: the day's earlier trades in entry order, each {'premium_rs', 'net_rs'} (net_rs once closed;
    an open trade counts its marked loss). True when the day's first trade lost more than half its premium: no second entry today."""
    if not trades_today:
        return False
    first = trades_today[0]
    prem = float(first.get("premium_rs") or 0)
    return prem > 0 and -float(first.get("net_rs") or 0) > half * prem


def check(days: list[dict], day_loss: float = DAY_LOSS, pause_dd: float = PAUSE_DD) -> list[dict]:
    """days: in date order, each {'date', 'start', 'low', 'end'} in rupees (low = the worst equity seen that day, realised plus open).
    Missing low counts as min(start, end). Returns one row per day; 'paused' stays true from the first crossing (until a resume,
    which is Madhav's and is not modelled here)."""
    out, hwm, paused = [], None, False
    for d in days:
        start, end = float(d["start"]), float(d["end"])
        low = float(d["low"]) if d.get("low") is not None else min(start, end)
        low = min(low, start, end)
        hwm = start if hwm is None else max(hwm, start)
        day_loss_pct = (start - low) / start if start > 0 else 1.0
        dd = (hwm - low) / hwm if hwm > 0 else 1.0
        day_line = day_loss_pct >= day_loss - 1e-12
        pause_line = dd >= pause_dd - 1e-12
        paused = paused or pause_line
        out.append({"date": d["date"], "start": start, "hwm": hwm, "low": low, "end": end, "day_loss": round(day_loss_pct, 6),
                    "dd": round(dd, 6), "day_line": day_line, "pause_line": pause_line, "paused": paused})
        hwm = max(hwm, end)
    return out


def actions(rows: list[dict], trades_today: list[dict] | None = None, book: str = "stocks") -> list[str]:
    """What enforce mode would do on the last day. Record mode (ENFORCE off): nothing, said plainly. For book='options' route B's stops
    (flag 401) take the place of the 5% and 22% lines (still recorded in the rows): the sleeve 40% under its high-water mark, and a first
    trade today that lost more than half its premium. Stocks keep the 5% and 22% lines."""
    if not rows:
        return []
    r = rows[-1]
    if not switches.ENFORCE:
        return ["record only (ENFORCE is off)"]
    acts = []
    if book == "options":
        if sleeve_stop(rows)[-1]["sleeve_stopped"]:
            acts.append("route B: the sleeve is 40% under its high; no new entry until Madhav says resume")
        if second_entry_blocked(trades_today or []):
            acts.append("route B: today's first trade lost more than half its premium; no second entry today")
        return acts
    if r["day_line"]:
        acts.append("close every live position; no new entry today")
    if r["paused"]:
        acts.append("no new entry until Madhav resumes")
    return acts


def read_series(path: Path) -> list[dict]:
    """Read a book's day rows from a JSON-lines file of {'date', 'start', 'low', 'end'}; reads only."""
    rows = [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
    return sorted(rows, key=lambda r: r["date"])


def record(path: Path) -> list[dict]:
    """The runner: read a book's series and check it. Writes nothing."""
    return check(read_series(path))


def guard(path: Path, expect: str | None = None) -> dict:
    """3 Dec 2026 (live-path review M7, flag 377; design part 5: 'an unreadable survival check turns the kill switch on'). Read and check the
    book's survival rows before the live day's first entry. If the file is missing, cannot be read, holds no rows, or has no row for
    `expect` (the last session, when the caller names it), the check cannot be trusted: the kill switch goes on, and the phone is told by
    switches.turn_on. A readable check changes nothing in record mode (ENFORCE off); what enforce mode would do is in 'actions'."""
    try:
        rows = record(path)
    except Exception as e:  # noqa: BLE001  what cannot be read is not trusted
        why = f"the survival check could not be read ({type(e).__name__})"
        switches.turn_on(why)
        return {"ok": False, "why": why, "rows": [], "actions": []}
    if not rows:
        why = "the survival check has no rows"
        switches.turn_on(why)
        return {"ok": False, "why": why, "rows": [], "actions": []}
    if expect and rows[-1]["date"] < expect:
        why = f"the survival check's last row is {rows[-1]['date']}, not {expect}"
        switches.turn_on(why)
        return {"ok": False, "why": why, "rows": rows, "actions": []}
    return {"ok": True, "why": "", "rows": rows, "actions": actions(rows)}
