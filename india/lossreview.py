"""The weekly loss review (flag 363; Madhav in chat 1 Dec 2026: "Yes, that sounds good. Make sure we are setting it up to the engine properly.
Check thoroughly and also for clashes and dependencies"). Reporting only: no rule, fill or trade changes.

Every losing India trade of the week goes in one of three groups:
  1. FOLLOWED: it followed its plan; a normal loss; no action.
  2. SLIP: our own slip (a late or untradable decision, a trade left unscored, a stop or exit not as registered, a day the reconstruction
     could not read): fixed and given a never-again check.
  3. PATTERN: the same kind of loss seen 3+ times in the last 20 sessions (the options line's shorts against the uptrend; trades on an
     edge smaller than its error; a stock family's loss tag): forwarded to the evidence ladder for Madhav's decision.
A slip outranks a pattern, and a pattern outranks a normal loss.

It is BUILT ON the reconstruction (india/reconstruct.py): stock trades and their tags come from its evening cards (paper/reconstruction/
<day>.json, 'reviews'), and its forwarded findings (registrations/reconstruction_queue.jsonl) are read, never written (one writer per file).
It adds what the cards lack: the options line (paper/sp1 decisions and outcomes). A new pattern is filed on the open list by the reader.

  python -m india.lossreview [YYYY-MM-DD] [--out DIR]   the week ending that day (default: today in India); writes nothing without --out
Wiring (one guarded line in the evening chain after the reconstruction, the fact map, Monday's morning review) waits for Fri 4 Dec.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

from india import paths

RULES = "lossreview-v1-2026-12-02"
WINDOW_SESSIONS = 20
PATTERN_N = 3
LATE_S = 60.0
FOLLOWED, SLIP, PATTERN = "FOLLOWED", "SLIP", "PATTERN"


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
    except FileNotFoundError:
        return []


def _load(p: Path):
    try:
        return json.loads(Path(p).read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def _f(x, default=0.0) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return default


def _choice(dec: dict) -> dict:
    c = dec.get("choice") or {}
    return c if isinstance(c, dict) else {}


def _trend(dec: dict) -> str:
    lv = dec.get("levels") or {}
    return str(lv.get("trend") or "") if isinstance(lv, dict) else ""


def options_trades(paper: Path) -> list[dict]:
    """Every scored options trade with its decision's facts: side, trend, predicted edge and its error, lateness."""
    sp1 = paper / "sp1"
    dec = {(d["date"], d["index"], d["point"]): d for d in _jsonl(sp1 / "decisions.jsonl") if d.get("kind") == "decision"}
    out = []
    for o in _jsonl(sp1 / "outcomes.jsonl"):
        leg = (o.get("legs") or {}).get("option")
        if o.get("kind") != "outcome" or not leg:
            continue
        d = dec.get((o["date"], o["index"], o["point"])) or {}
        ch = _choice(d)
        out.append({"book": "options", "id": f"{o['date']}|{o['index']}|{o['point']}", "date": o["date"], "exit_day": o.get("exit_day") or o["date"],
                    "what": f"{o['index']} {'short' if int(o.get('dir') or 0) < 0 else 'long'} at {o['point']} ({o.get('exit')})",
                    "net_inr": round(_f(leg.get("net_rs_realistic")), 2), "dir": int(o.get("dir") or 0), "trend": _trend(d),
                    "edge": _f(ch.get("pred_net"), None), "se": _f(ch.get("se"), None), "late_s": _f(d.get("late_s"), 0.0),
                    "tradable": str(d.get("tradable", "True")) != "False", "has_decision": bool(d)})
    return out


def unscored(paper: Path, upto: str) -> list[dict]:
    """Options decisions that chose a trade, whose day is over, and that have no outcome row: a slip of ours."""
    sp1 = paper / "sp1"
    scored = {(o["date"], o["index"], o["point"]) for o in _jsonl(sp1 / "outcomes.jsonl") if o.get("kind") == "outcome"}
    out = []
    for d in _jsonl(sp1 / "decisions.jsonl"):
        if d.get("kind") != "decision" or d["date"] >= upto or (d["date"], d["index"], d["point"]) in scored:
            continue
        ch = _choice(d)
        if ch and int(_f(ch.get("dir"), 0)) != 0 and str(d.get("tradable", "True")) != "False":
            out.append({"id": f"{d['date']}|{d['index']}|{d['point']}", "date": d["date"]})
    return out


def stock_trades(paper: Path, days: list[str]) -> tuple[list[dict], list[str]]:
    """Closed stock trades from the reconstruction's cards on these days (deduplicated by id), and the days whose card was unreadable."""
    seen, out, missing = set(), [], []
    for day in days:
        card = _load(paper / "reconstruction" / f"{day}.json")
        rv = (card or {}).get("reviews") or {}
        if not card or rv.get("status") not in (None, "ok"):
            missing.append(day)
            continue
        for t in rv.get("trades") or []:
            if t.get("id") in seen:
                continue
            seen.add(t.get("id"))
            out.append({"book": "stocks", "id": t.get("id"), "date": t.get("signal_date"), "exit_day": t.get("exit_date"),
                        "what": f"{t.get('symbol')} {t.get('campaign')} ({t.get('reason')})", "net_inr": _f(t.get("net_inr")),
                        "campaign": t.get("campaign"), "tag": t.get("tag"), "reason": t.get("reason")})
    return out, missing


def _against_trend(t: dict) -> bool:
    return (t.get("dir", 0) < 0 and t.get("trend") == "up") or (t.get("dir", 0) > 0 and t.get("trend") == "down")


def _edge_under_error(t: dict) -> bool:
    return t.get("edge") is not None and t.get("se") is not None and t["edge"] < t["se"]


PATTERNS = {
    "options_against_trend": ("the options line's trades against the index trend", lambda t: t["book"] == "options" and _against_trend(t)),
    "options_edge_under_error": ("options trades on a predicted edge smaller than its own error", lambda t: t["book"] == "options" and _edge_under_error(t)),
}


def slips_of(t: dict, registered_exits: set[str]) -> list[str]:
    s = []
    if t["book"] == "options":
        if not t.get("has_decision"):
            s.append("no decision row for this trade")
        if t.get("late_s", 0) > LATE_S:
            s.append(f"decided {t['late_s']:.0f} s late")
        if not t.get("tradable", True):
            s.append("traded on a decision marked not tradable")
    elif registered_exits and t.get("reason") not in registered_exits:
        s.append(f"exit '{t.get('reason')}' is not a registered exit")
    return s


def review(end: str, paper: Path | None = None, sessions: list[str] | None = None, queue: list[dict] | None = None,
           registered_exits: set[str] | None = None) -> dict:
    """The week ending on `end` (its last 5 sessions). Pure over what it is given; reads the paper folder when not."""
    paper = Path(paper) if paper else paths.data_dir() / "paper"
    if sessions is None:
        from india import reconstruct
        sessions = reconstruct.sessions()
    sessions = sorted(s for s in sessions if s <= end)
    week, window = sessions[-5:], sessions[-WINDOW_SESSIONS:]
    if queue is None:
        queue = _jsonl(Path(__file__).parent / "registrations" / "reconstruction_queue.jsonl")
    registered_exits = registered_exits or set()          # given by the caller from the G01 exit book; empty: not checked (no guess)
    opts = options_trades(paper)
    stocks, missing = stock_trades(paper, week)
    in_window = [t for t in opts if window and t["exit_day"] >= window[0]] + stocks
    losers = [t for t in opts if t["exit_day"] in week and t["net_inr"] < 0] + [t for t in stocks if t["net_inr"] < 0]
    counts = {k: sum(1 for t in in_window if t["net_inr"] < 0 and fn(t)) for k, (_, fn) in PATTERNS.items()}
    forwarded = {}
    for q in queue:
        key = str(q.get("key") or "")
        if q.get("type") in ("EXIT_LESSON", "PATTERN", "MISS_PATTERN"):
            forwarded[key] = q.get("words", "")
    rows = []
    for t in sorted(losers, key=lambda x: (x["exit_day"] or "", x["id"] or "")):
        s = slips_of(t, registered_exits)
        pats = [k for k, (_, fn) in PATTERNS.items() if fn(t) and counts[k] >= PATTERN_N]
        if t["book"] == "stocks":
            key = f"EXIT_LESSON:{t.get('campaign')}:{t.get('tag')}"
            if key in forwarded:
                pats.append(key)
        group = SLIP if s else PATTERN if pats else FOLLOWED
        rows.append({**{k: t.get(k) for k in ("book", "id", "exit_day", "what", "net_inr", "tag")}, "group": group, "slips": s, "patterns": pats})
    for u in unscored(paper, end):
        if u["date"] in week:
            rows.append({"book": "options", "id": u["id"], "exit_day": u["date"], "what": "an options decision with no score", "net_inr": None,
                         "tag": None, "group": SLIP, "slips": ["the trade was never scored"], "patterns": []})
    for day in missing:
        rows.append({"book": "stocks", "id": f"card {day}", "exit_day": day, "what": "the reconstruction card for this day", "net_inr": None, "tag": None,
                     "group": SLIP, "slips": ["the reconstruction card is missing or unreadable, so its trades are not in this review"], "patterns": []})
    groups = {g: [r for r in rows if r["group"] == g] for g in (FOLLOWED, SLIP, PATTERN)}
    return {"rules": RULES, "end": end, "week": week, "window": [window[0], window[-1]] if window else [],
            "losing_trades": len(losers), "groups": {g: len(v) for g, v in groups.items()},
            "pattern_counts": {k: {"words": PATTERNS[k][0], "losing_in_window": n, "forwarded": n >= PATTERN_N} for k, n in counts.items()},
            "rows": rows}


def words(r: dict) -> str:
    g = r["groups"]
    L = [f"# Weekly loss review, week ending {r['end']}", "",
         f"{r['losing_trades']} losing trades this week ({', '.join(r['week'])}): {g['FOLLOWED']} followed their plan, {g['SLIP']} were our own slips, "
         f"{g['PATTERN']} belong to a pattern seen {PATTERN_N}+ times in the last {WINDOW_SESSIONS} sessions. Reporting only; nothing about trading changes here.",
         "Options trades are counted on their exit day; stock trades on the day the reconstruction reviewed them (3 sessions after their exit).", ""]
    for name, title in ((SLIP, "Our own slips (each gets a fix and a never-again check)"), (PATTERN, "Patterns (to the evidence ladder, for Madhav's decision)"),
                        (FOLLOWED, "Followed the plan (normal losses, no action)")):
        rows = [x for x in r["rows"] if x["group"] == name]
        L += [f"## {title}", ""] + ([f"- {x['exit_day']} {x['book']}: {x['what']}" + (f", Rs {x['net_inr']:,.0f}" if x['net_inr'] is not None else "")
                                      + (f"; {'; '.join(x['slips'])}" if x["slips"] else "") + (f"; pattern: {', '.join(x['patterns'])}" if x["patterns"] else "")
                                      for x in rows] or ["- none"]) + [""]
    L += ["## Pattern counts (losing trades in the window)", ""]
    L += [f"- {v['words']}: {v['losing_in_window']}" + (" (forwarded)" if v["forwarded"] else "") for v in r["pattern_counts"].values()]
    return "\n".join(L) + "\n"


def last_of_week(d: dt.date, hol: set | None = None) -> bool:
    """True when the next NSE session falls in a later week (Monday-start)."""
    from india import morning
    nxt = morning.next_session(d + dt.timedelta(days=1), hol)       # next_session counts its own day
    return nxt.isocalendar()[:2] != d.isocalendar()[:2]


def out_dir() -> Path:
    return paths.data_dir() / "paper" / "lossreview"


def weekly(day: str, out: Path | None = None) -> Path | None:
    """9 Dec 2026 (flag 363, the wiring): called at the end of the reconstruction's evening run (india/reconstruct.py, one guarded line).
    On the week's last session (usually Friday; the Thursday when Friday is an NSE holiday) it writes the week's review
    (lossreview_<day>.md and .json) beside the paper record; on any other day it does nothing. Reporting only, and a failure here never
    stops the evening run (the caller guards it)."""
    if not last_of_week(dt.date.fromisoformat(day)):
        return None
    out = out or out_dir()
    out.mkdir(parents=True, exist_ok=True)
    r = review(day)
    (out / f"lossreview_{day}.json").write_text(json.dumps(r, indent=1, default=str))
    p = out / f"lossreview_{day}.md"
    p.write_text(words(r))
    return p


def main(argv: list[str]) -> int:
    end = argv[0] if argv and not argv[0].startswith("--") else dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()
    r = review(end)
    if "--out" in argv:
        out = Path(argv[argv.index("--out") + 1])
        out.mkdir(parents=True, exist_ok=True)
        (out / f"lossreview_{end}.json").write_text(json.dumps(r, indent=1, default=str))
        (out / f"lossreview_{end}.md").write_text(words(r))
    print(words(r))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
