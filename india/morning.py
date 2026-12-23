"""The India morning summary (India learning loop, approved by Madhav 20 Oct 2026): did every India job run, and did it do its work?

  python -m india.morning        writes india/registrations/india_morning.md and prints it

For every launchd job named com.ananta.india.* it reads the last exit code (`launchctl list`), the plist (schedule, log files) and the log tails,
works out when the job was last due, and checks proof of work against what that job should have produced (the paper decision and marks, the SP1
ledger rows, the recorder's manifest rows, the depth snapshots, the nightly build's step results). The section "Lost or empty runs" is never
left out: it says "none" when there are none. Always listed there: a job whose last exit was not 0, a job with no output since it was due, a
job that ran without its proof of work, a failed step inside a chained job, a missing missed-movers manifest and a nightly replay that did not
pass. A Kite token rejected after Zerodha's morning flush is named as such, with the next sign-in window, not left as a traceback.
It also carries the latest missed-movers line and the nightly SP1 replay result. It reads files and `launchctl list` only; it calls no API.
"""
from __future__ import annotations

import datetime as dt
import json
import plistlib
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

from india import dayplan, paths

TOR = ZoneInfo("America/Toronto")
IST = ZoneInfo("Asia/Kolkata")
PREFIX = "com.ananta.india."
AGENTS = Path.home() / "Library" / "LaunchAgents"
REG = Path(__file__).parent / "registrations"
SP1_PAPER_START = dt.date(2026, 10, 21)
SIGNIN_FROM, SIGNIN_BY = dt.time(7, 30), dt.time(9, 10)   # IST: after Zerodha's morning token flush (about 07:00-07:30), before SP1's 09:10 cut-off
TOKEN_WORDS = ("TokenException", "NeedLogin", "Kite login needed", "no Kite token on disk", "token expired")
MARK = "=== "   # a run marker line a chained job may print to its error log; the summary reads the error log from the last marker on
GRACE = dt.timedelta(minutes=10)
STUCK = dt.timedelta(hours=12)   # 3 Nov: running with no output this long is a stuck job (the fill's quiet windows are under 9 h)
DEFAULT_DUE = {"paper": {"Hour": 22, "Minute": 30}, "evening": {"Hour": 19, "Minute": 0}, "evening_zerodha": {"Hour": 20, "Minute": 0}}   # used when a plist is missing


# ----------------------------------------------------------------------------------------------------------------------------- helpers
def _holidays() -> set:
    try:
        return dayplan.holidays(refresh=False)
    except Exception:
        return set()


def is_session(d: dt.date, hol: set | None = None) -> bool:
    hol = _holidays() if hol is None else hol
    return d.weekday() < 5 and d not in hol


def next_session(after: dt.date, hol: set | None = None) -> dt.date:
    d = after
    while not is_session(d, hol):
        d += dt.timedelta(days=1)
    return d


AUTO_SIGNIN_IST = dt.time(6, 40)   # the first automatic sign-in (06:40, 06:50, 07:10 IST since 15 Nov 2026; was 06:05)


def next_signin(now: dt.datetime, hol: set | None = None) -> str:
    """The next Kite sign-in window: on the next session's IST morning, after the flush and before 09:10 IST (SP1's cut-off)."""
    ist = now.astimezone(IST)
    day = ist.date() if (ist.time() < SIGNIN_BY and is_session(ist.date(), hol)) else next_session(ist.date() + dt.timedelta(days=1), hol)
    a = dt.datetime.combine(day, SIGNIN_FROM, IST).astimezone(TOR)
    b = dt.datetime.combine(day, SIGNIN_BY, IST).astimezone(TOR)
    window = f"{a:%a %d %b %H:%M}-{b:%H:%M} Toronto (07:30-09:10 IST, for the {day:%a %d %b} session)"
    auto = autologin_state(now)
    if auto is None:
        return window
    if auto["ok"]:
        # audit 25 Oct: the page kept telling Madhav to sign in by hand after the automatic sign-in started working
        # 2 Nov independent audit: "21:40 Toronto" was summer time; the job keeps 06:05 IST, so say it in today's Toronto time
        # 16 Nov morning review: the sign-in moved to 06:40 IST on 15 Nov (agent change book; plist 20:10 Toronto) and this still said 06:05
        at = dt.datetime.combine(day, AUTO_SIGNIN_IST, IST).astimezone(TOR)
        return (f"automatic at {at:%H:%M} Toronto, {AUTO_SIGNIN_IST:%H:%M} IST (last automatic sign-in ok {auto['at']}); "
                f"by hand only if it fails, {window}")
    return f"{window}; the automatic sign-in is failing ({auto['why'][:120]})"


AUTOLOGIN_LOG = Path.home() / "ananta_runs" / "kite_autologin.log"


def autologin_state(now: dt.datetime, log: Path | None = None) -> dict | None:
    """The newest line of the automatic Kite sign-in log: ok or failed, when, and why (None when there is no log, e.g. in tests)."""
    import os
    if log is None and os.environ.get("PYTEST_CURRENT_TEST"):
        return None   # tests never read the Mac's real sign-in log
    p = log or AUTOLOGIN_LOG
    try:
        # 12 Nov 2026 (the outside check of audit repair 1, N5): a page's on-demand sign-in now says "on-demand sign-in", so the agent's
        # lost-runs check does not take it for the scheduled job; here it still counts as a sign-in that worked or failed (not "held back")
        lines = [x for x in p.read_text().splitlines() if "auto sign-in" in x or "on-demand sign-in ok" in x or "on-demand sign-in FAILED" in x]
    except OSError:
        return None
    if not lines:
        return None
    last = lines[-1]
    at = last.split(" ")[0]
    at_t = None
    try:
        at_t = dt.datetime.fromisoformat(at).astimezone(TOR)
        at_s = f"{at_t:%a %d %b %H:%M} Toronto"
        if (now.astimezone(TOR) - at_t).days > 3:
            return {"ok": False, "at": at_s, "t": at_t, "why": "no automatic sign-in for more than 3 days"}
    except ValueError:
        at_s = at
    return {"ok": "auto sign-in ok" in last or "on-demand sign-in ok" in last, "at": at_s, "t": at_t, "why": last.split("FAILED:", 1)[-1].strip() if "FAILED" in last else ""}


def launchctl_list(text: str | None = None) -> dict[str, dict]:
    if text is None:
        try:
            text = subprocess.run(["launchctl", "list"], capture_output=True, text=True, timeout=20).stdout
        except Exception:
            text = ""
    out = {}
    for line in text.splitlines():
        parts = line.split("\t") if "\t" in line else line.split()
        if len(parts) >= 3 and parts[2].startswith(PREFIX):
            pid = None if parts[0] == "-" else parts[0]
            try:
                status = int(parts[1])
            except ValueError:
                status = None
            out[parts[2]] = {"pid": pid, "last_exit": status}
    return out


def _plist(agents: Path, label: str) -> dict:
    p = agents / f"{label}.plist"
    if not p.exists():
        return {}
    try:
        return plistlib.loads(p.read_bytes())
    except Exception:
        return {}


def last_due(intervals, now: dt.datetime) -> dt.datetime | None:
    """The latest scheduled time at or before `now` (Toronto) for a StartCalendarInterval (dict or list; launchd Weekday 0 and 7 are Sunday)."""
    if not intervals:
        return None
    if isinstance(intervals, dict):
        intervals = [intervals]
    best = None
    for iv in intervals:
        for back in range(0, 9):
            d = (now - dt.timedelta(days=back)).date()
            if "Weekday" in iv and (iv["Weekday"] % 7) != (d.isoweekday() % 7):
                continue
            t = dt.datetime.combine(d, dt.time(int(iv.get("Hour", 0)), int(iv.get("Minute", 0))), TOR)
            if t <= now and (best is None or t > best):
                best = t
                break
    return best


def _mtime(p: Path | None) -> dt.datetime | None:
    try:
        return dt.datetime.fromtimestamp(p.stat().st_mtime, TOR) if p and p.exists() else None
    except OSError:
        return None


def _tail(p: Path | None, n: int = 400) -> list[str]:
    if not p or not p.exists():
        return []
    try:
        with p.open("rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - 200_000))
            lines = fh.read().decode("utf-8", "replace").splitlines()
        return lines[-n:]
    except OSError:
        return []


def _since_marker(lines: list[str]) -> list[str]:
    idx = [i for i, x in enumerate(lines) if x.startswith(MARK)]
    return lines[idx[-1] + 1:] if idx else lines


def _errors(lines: list[str]) -> list[str]:
    """The final line of each traceback (the exception), with the module that was running when the file shows it."""
    out, mod = [], None
    for i, x in enumerate(lines):
        if x.startswith("Traceback"):
            mod = None
        m = re.search(r'/india/(\w+)\.py", line \d+, in <module>', x)
        if m and mod is None:
            mod = "india." + m.group(1)
        if re.match(r"^[\w.]+(Error|Exception|NeedLogin|Exit)\b.*:", x) or re.match(r"^[\w.]*\.(NeedLogin|CatalogException)", x):
            out.append(f"{mod or '?'}: {x.strip()[:200]}")
            mod = None
        elif re.match(r"^[A-Za-z][\w .-]{1,40} failed$", x.strip()):    # 3 Nov: a chained step's own "<step> failed" line (print -u2)
            out.append(f"step: {x.strip()}")
    return out


def _token_dead(lines: list[str]) -> bool:
    return any(w in x for x in lines for w in TOKEN_WORDS)


def _last_run_errors(err_lines: list[str], marked: bool) -> tuple[list[str], bool]:
    """(errors, token dead) for the last run. A job that prints no run marker appends every run's traceback to one error file, so only its
    last traceback belongs to the last run (26 Oct: sp1paper.score crashed on an IndexError and was reported as "token dead" from older
    NeedLogin tracebacks in the same file)."""
    if marked:
        return _errors(err_lines), _token_dead(err_lines)
    tb = [i for i, x in enumerate(err_lines) if x.startswith("Traceback")]
    last = err_lines[tb[-1]:] if tb else err_lines[-20:]
    return _errors(last), _token_dead(last)


def _json_lines(p: Path, n: int = 5000) -> list[dict]:
    out = []
    for x in _tail(p, n):
        try:
            out.append(json.loads(x))
        except ValueError:
            continue
    return out


def _last_json_block(lines: list[str]) -> dict | None:
    """The last JSON object a job printed (india.nightly and india.paper print one, indented)."""
    starts = [i for i, x in enumerate(lines) if x.strip() == "{" and not x.startswith(" ")]
    for s in reversed(starts):
        try:
            return json.loads("\n".join(lines[s:]))
        except ValueError:
            for e in range(len(lines), s, -1):
                if lines[e - 1].startswith("}"):
                    try:
                        return json.loads("\n".join(lines[s:e]))
                    except ValueError:
                        continue
    return None


# ----------------------------------------------------------------------------------------------------------------------------- proof of work
# 3 Dec 2026 (pre-live T3, flag 316): the nightly steps that write a file of their own, and that file (relative to the India data folder)
NIGHTLY_STEP_FILES = {"calendar": "silver/calendar/calendar.parquet", "firewall": "manifests/firewall.json", "r2_verify": "manifests/r2_verify.json"}


def proof(label: str, due: dt.datetime | None, ctx: dict) -> tuple[bool | None, str]:
    """(ok, what was found) for one job's last due run. ok None: nothing was expected (no session) or there is no check for this job."""
    D, hol, out_lines = ctx["data"], ctx["hol"], ctx["out_lines"]
    if due is None:
        return None, "no schedule"
    d = due.date()
    name = label[len(PREFIX):]
    if name == "paper":
        dec = D / "paper" / "decisions" / f"{d}.json"
        marks = _json_lines(D / "paper" / "marks.jsonl", 600)
        last_mark = max((m.get("at", "") for m in marks), default="")
        marked = last_mark >= due.astimezone(dt.timezone.utc).isoformat(timespec="seconds")
        if is_session(d, hol):
            if not dec.exists():
                return False, f"no decision file for the {d} session; marks {'written' if marked else 'not written'} since {due:%H:%M}"
            b = json.loads(dec.read_text())
            uni = (D / "paper" / "decisions" / f"{d}.universe.json").exists()
            return marked, (f"decision {d}: {len(b.get('signals', []))} signals (written {b.get('decided_at', '?')[:16]}Z); "
                            f"universe file {'yes' if uni else 'no'}; marks {'written' if marked else 'NOT written'} since {due:%H:%M}")
        return marked, f"no session on {d}: no decision expected; marks {'written' if marked else 'NOT written'} since {due:%H:%M}"
    if name == "sp1paper":
        ist_day = due.astimezone(IST).date()
        if not is_session(ist_day, hol) or ist_day < SP1_PAPER_START:
            sk = any('"skipped"' in x for x in out_lines[-20:])
            return (True if sk else None), f"IST {ist_day}: {'no session' if not is_session(ist_day, hol) else 'before the paper start ' + str(SP1_PAPER_START)}; run said skipped: {sk}"
        rows = [r for r in _json_lines(D / "paper" / "sp1" / "decisions.jsonl") if r.get("date") == ist_day.isoformat()]
        dec = [r for r in rows if r.get("kind") == "decision"]
        errs = [r.get("error") for r in rows if r.get("kind") == "error"]
        plan = any(r.get("kind") == "plan" for r in rows)
        ok = bool(dec) and not errs
        return ok, f"IST {ist_day}: plan {'yes' if plan else 'NO'}, {len(dec)} decision rows" + (f", errors {errs}" if errs else "")
    if name == "sp1paper.score":
        b = D / "paper" / "sp1" / "book.json"
        m = _mtime(b)
        ok = m is not None and m >= due - dt.timedelta(minutes=1)
        return ok, f"book.json {'updated ' + format(m, '%d %b %H:%M') if m else 'missing'}"
    if name == "spreads":
        ist_day = due.astimezone(IST).date()
        if not is_session(ist_day, hol):
            return None, f"IST {ist_day}: no session"
        folder = D / "bronze" / "kite_depth" / f"date={ist_day}"
        n = len(list(folder.glob("*"))) if folder.exists() else 0
        return n > 0, f"IST {ist_day}: {n} depth snapshots"
    if name == "evening":
        # 3 Nov (the Map's change 8): the evening run no longer fetches from Zerodha (evening_zerodha does); its proof is the next day plan
        # 9 Nov: the day plan is written on the session's own morning only (dayplan.own_morning), so a run on a weekend or holiday morning
        # in India owes no plan
        ist_day = due.astimezone(IST).date()
        if not is_session(ist_day, hol):
            return None, f"IST {ist_day}: no session; the day plan for {next_session(ist_day + dt.timedelta(days=1), hol)} is written on its own morning"
        plan = (D / "paper" / "dayplans" / f"{ist_day}.json").exists()
        return plan, f"day plan for {ist_day}: {'yes' if plan else 'no'}"
    if name in ("recorder_noon", "evening_zerodha"):
        lo = due.astimezone(dt.timezone.utc).isoformat(timespec="seconds")
        hi = (due + dt.timedelta(hours=12)).astimezone(dt.timezone.utc).isoformat(timespec="seconds")
        rows = [r for r in _json_lines(D / "manifests" / "kite_1m_fo.jsonl", 6000) if r.get("status") == "ok" and lo <= str(r.get("fetched_at", "")) < hi]
        return len(rows) > 0, f"recorder: {len(rows)} contracts saved since {due:%H:%M}"
    if name == "nightly":
        blk = _last_json_block(out_lines)
        if not blk:
            return False, "no result block in the log"
        failed = [k for k, v in blk.items() if str(v).startswith("FAILED")]
        # 3 Dec 2026 (pre-live T3, flag 316): the log's own "ok" is not proof. A step that writes a file of its own must have written it
        # during this run; a step said ok whose file is older than the run is named.
        stale = []
        for step, rel in NIGHTLY_STEP_FILES.items():
            if step in blk and not str(blk[step]).startswith("FAILED"):
                m = _mtime(D / rel)
                if m is None or m < due - dt.timedelta(minutes=1):
                    stale.append(f"{step} said ok but {rel} is {'missing' if m is None else 'from ' + format(m, '%d %b %H:%M')}")
        words = f"window {blk.get('window')}, {blk.get('seconds')} s" + (f"; FAILED steps: {', '.join(failed)}" if failed else "")
        # 13 Dec 2026 (flag 427): a surveillance list kept after two NSE refusals counts as clean, and is named here every time
        surv = blk.get("surveillance")
        if isinstance(surv, list) and surv and isinstance(surv[0], dict) and surv[0].get("stale"):
            words += f"; STALE surveillance list: {surv[0]['stale']}"
        if stale:
            words += "; NO PROOF: " + "; ".join(stale)
        elif not failed:
            words += "; every step ok, each step's own file written this run"
        return not failed and not stale, words
    return None, "no proof-of-work check for this job"


# ----------------------------------------------------------------------------------------------------------------------------- report
def job_report(label: str, lc: dict, agents: Path, now: dt.datetime, ctx: dict) -> dict:
    pl = _plist(agents, label)
    out_p = Path(pl["StandardOutPath"]) if pl.get("StandardOutPath") else None
    err_p = Path(pl["StandardErrorPath"]) if pl.get("StandardErrorPath") else None
    due = last_due(pl.get("StartCalendarInterval"), now - GRACE)   # a run due in the last few minutes is judged next time
    born = _mtime(agents / f"{label}.plist")
    if due is not None and born is not None and born > due:          # a job created after its last due time has not missed anything yet (23 Oct: new jobs read as lost)
        due = None
    last_out = max((m for m in (_mtime(out_p), _mtime(err_p)) if m), default=None)
    out_lines = _tail(out_p)
    err_all = _tail(err_p)
    err_mt = _mtime(err_p)
    fresh_err = err_mt is not None and due is not None and err_mt >= due - dt.timedelta(minutes=1)
    err_lines = _since_marker(err_all) if fresh_err else []
    ok, found = proof(label, due, {**ctx, "out_lines": _since_marker(out_lines)})
    errs, dead = _last_run_errors(err_lines, marked=any(x.startswith(MARK) for x in err_all))
    r = {"label": label, "pid": lc.get("pid"), "last_exit": lc.get("last_exit"), "due": due, "last_output": last_out, "proof_ok": ok, "proof": found,
         "errors": errs, "token_dead": dead, "problems": []}
    running = r["pid"] is not None
    if pl.get("KeepAlive") and not pl.get("StartCalendarInterval"):       # a service (the India web app), not a job: healthy means running now
        r["service"] = True
        if not running:
            r["problems"].append("service not running")
        else:
            r["problems_note"] = f"running now (pid {r['pid']})"
        return r
    if r["last_exit"] not in (0, None):
        if r["token_dead"]:
            r["problems"].append(f"exit {r['last_exit']}: token dead" + (", expected (the token was flushed before the session)" if label.endswith(".spreads") else "")
                                 + f"; next sign-in {ctx['signin']}")
        else:
            # 25 Oct (the India voice said a job "still fails" a day after the fix): the line says when that failing run ended
            r["problems"].append(f"exit {r['last_exit']}: " + ("; ".join(r["errors"][-2:]) if r["errors"] else "no error line in the log tail")
                                 + (f" (that run ended {last_out:%a %d %b %H:%M})" if last_out else ""))
        if label.endswith(".autologin") and r["problems"]:
            st = autologin_state(now)                       # a sign-in that worked after the failed run: the failure is over
            if st and st.get("ok") and st.get("t") and last_out and st["t"] > last_out:
                r["problems"] = []
                r["problems_note"] = f"the last scheduled run failed, but a sign-in worked after it ({st.get('at')})"
    if due is not None and not running and (last_out is None or last_out < due - dt.timedelta(minutes=1)):
        r["problems"].append(f"lost run: due {due:%a %d %b %H:%M}, no output since {last_out:%a %d %b %H:%M}" if last_out else f"lost run: due {due:%a %d %b %H:%M}, no log at all")
    elif ok is False and not running:
        r["problems"].append(f"empty run: {found}")
    if r["last_exit"] == 0 and r["errors"]:
        mods = sorted({e.split(":")[0] for e in r["errors"]})
        r["problems"].append(f"steps failed inside the job ({', '.join(mods)})" + (f": token dead; next sign-in {ctx['signin']}" if r["token_dead"] else f": {r['errors'][-1]}"))
    if running:
        r["problems_note"] = f"running now (pid {r['pid']})"
        # 3 Nov 2026 (Madhav: yes): a job that runs on with no output for 12 hours is stuck, not busy (kitefill waited 70 h on itself, 31 Oct-3 Nov)
        since = last_out if last_out is not None else due
        if since is not None and now - since >= STUCK:
            r["problems"].append(f"stuck: running (pid {r['pid']}) with no output for {int((now - since).total_seconds() // 3600)} h, since {since:%a %d %b %H:%M}")
    return r


def league_part(h: str, x: dict) -> str:
    """One horizon of the reference-traders line. 27 Oct review: with no Ananta pick scored at a horizon the line read "Ananta ;"
    (an empty value) and "1 sessions"; it now says so in words. Reporting only."""
    cv = x.get("coverage", {})
    pct = "" if x.get("ananta_pct_vs_random") is None else f", Ananta at the {x['ananta_pct_vs_random']:.0%} point of random"
    ananta = "no pick scored yet" if x.get("ANANTA") is None else format(x["ANANTA"], "+.2%")
    n = x.get("sessions")
    return (f"H{h} ({n} session{'' if n == 1 else 's'}): hindsight {x['HINDSIGHT']:+.2%}, market {x['MARKET']:+.2%}, Ananta {ananta}{pct}; "
            f"of the best rises: took {cv.get('TAKEN', 0)}, passed {cv.get('PASSED', 0)}, not covered {cv.get('NOT_COVERED', 0)}")


def build(now: dt.datetime | None = None, launchctl_text: str | None = None, agents: Path | None = None, reg: Path | None = None) -> dict:
    now = (now or dt.datetime.now(TOR)).astimezone(TOR)
    agents = agents or AGENTS
    reg = reg or REG
    D = paths.data_dir()
    hol = _holidays()
    ctx = {"data": D, "hol": hol, "signin": next_signin(now, hol)}
    lc = launchctl_list(launchctl_text)
    labels = sorted(set(lc) | {p.stem for p in agents.glob(PREFIX + "*.plist")})
    jobs = [job_report(lb, lc.get(lb, {"pid": None, "last_exit": None, "not_loaded": True}), agents, now, ctx) for lb in labels]
    for j in jobs:
        if j["label"] not in lc:
            j["problems"].insert(0, "plist present but the job is not loaded in launchd")
    lost = [f"{j['label'][len(PREFIX):]}: {p}" for j in jobs for p in j["problems"]]
    # the learning loop's own outputs. india.missed runs after the stock paper run (22:30 Toronto) for that Toronto date; india.sp1nightly runs in
    # the evening job (19:00 Toronto) for that date. Each writes a result for every date it runs, a holiday included.
    due_of = lambda name: next((j["due"] for j in jobs if j["label"] == PREFIX + name and j["due"]), None) or last_due(DEFAULT_DUE[name], now - GRACE)
    mday = due_of("paper").date()
    mm = D / "manifests" / f"missed_{mday}.json"
    missed_line = None
    if mm.exists():
        man = json.loads(mm.read_text())
        missed_line = man.get("md_line")
        if not missed_line:
            p = reg / "missed_movers.md"
            missed_line = next((x for x in (p.read_text().splitlines() if p.exists() else []) if x.startswith(f"| {mday} |")), None)
        if man.get("status") != "ok" and not str(man.get("status")).startswith("no session"):
            lost.append(f"missed movers {mday}: {man.get('status')}")
    else:
        lost.append(f"missed movers: no manifest for {mday} (india.missed did not run after the paper run)")
    # the reference-traders review (india.others, 22 Oct 2026) runs right after india.missed in the same job
    om = D / "manifests" / f"others_{mday}.json"
    others_line = None
    if om.exists():
        oman = json.loads(om.read_text())
        if oman.get("status") == "ok":
            lg = oman.get("league", {})
            parts = []
            for h in ("1", "5", "20"):
                x = lg.get(h) or {}
                if x.get("sessions"):
                    parts.append(league_part(h, x))
            others_line = "; ".join(parts) if parts else "no horizon has two live sessions yet"
            if oman.get("drafts_written"):
                others_line += f"; drafts: {', '.join(oman['drafts_written'])}"
        elif not str(oman.get("status")).startswith("no session"):
            lost.append(f"reference traders {mday}: {oman.get('status')}")
    else:
        lost.append(f"reference traders: no manifest for {mday} (india.others did not run after the paper run)")
    rday = due_of("evening_zerodha").date()          # 3 Nov: the SP1 replay moved to the Zerodha part of the evening (06:30 IST)
    rp = D / "manifests" / "sp1_nightly_replay.json"
    replay = json.loads(rp.read_text()) if rp.exists() else None
    history = _json_lines(D / "manifests" / "sp1_nightly_replay.jsonl", 400) + ([replay] if replay else [])
    mine = next((x for x in reversed(history) if x.get("date") == rday.isoformat()), None)
    if replay is None and not history:
        lost.append(f"SP1 nightly replay: no result file (india.sp1nightly has not run; expected for {rday})")
    elif mine is None:
        lost.append(f"SP1 nightly replay: no result for {rday} (the latest is for {history[-1].get('date')}: {history[-1].get('status')})")
    else:
        st = str(mine.get("status"))
        if st == "PASS" and str(mine.get("detail") or "").startswith("bar revision"):      # 7 Dec 2026 (flag 367): named, not a fault
            lost.append(f"SP1 nightly replay {rday}: PASS, with a {mine.get('detail')}")
        elif not (st == "PASS" or st == "skipped (holiday)" or st.startswith("skipped (no ledger rows)")):
            lost.append(f"SP1 nightly replay {rday}: {st}" + (f" ({mine.get('detail')})" if mine.get("detail") else "")
                        + (f"; next sign-in {ctx['signin']}" if st == "skipped (no token)" else ""))
    lost += storage_problems(D, now)
    lost += reconstruction_problems(D)
    lost += sp1_late_problems(D)
    lost += book_problems(D, ctx["hol"])
    lost += stale_inputs()
    res = {"at": now, "jobs": jobs, "lost": lost, "missed_line": missed_line, "others_line": others_line, "missed_session": str(mday), "replay": replay, "signin": ctx["signin"]}
    reg.mkdir(parents=True, exist_ok=True)
    md = markdown(res)
    (reg / "india_morning.md").write_text(md)
    res["markdown"] = md
    return res


def stale_inputs(rows: list[dict] | None = None) -> list[str]:
    """23 Dec 2026 (flag 562): the freshness check of 29 Oct (india/datacheck.py freshness) was built and never run by a job, so the US
    figures stood still from 11 Dec for 11 days with no line anywhere. Here it runs every morning: an input whose newest day (read inside
    the file, not the file's own date) is older than its source's usual wait is named. Each limit is the source's own (the dollar and the
    rupee 7 days, the other FRED series 3), so a weekend does not set it off. All the US figures come in one line; a check that cannot run
    says so."""
    if rows is None:
        try:
            from india import datacheck
            rows = datacheck.freshness()
        except Exception as exc:  # noqa: BLE001
            return [f"the freshness check could not run ({type(exc).__name__}): no input's age was checked"]
    late = [r for r in rows if r.get("ok") is False and r.get("as_of")]
    us = [r for r in late if str(r.get("input", "")).startswith("market context: ") and r["input"][16:].isupper()]
    out = []
    if us:
        out.append(f"US figures from FRED past their usual wait ({len(us)}): "
                   + ", ".join(f"{r['input'][16:]} newest {r['as_of']} ({r['age_days']} days)" for r in us))
    out += [f"an input past its usual wait: {r['input']}, newest {r['as_of']} ({r['age_days']} days; usually at most {r['expected']})"
            for r in late if r not in us]
    return out


def book_problems(D: Path, hol: set | None = None) -> list[str]:
    """3 Dec 2026 (pre-live T3, flags 313-315, 317, 318): the paper books' own files, from integrity.check_books (an empty or unreadable file,
    a row written twice, a row dated after now, a missing stock-book session, a decision file on a non-session). Named here, by path; it is
    not one of the integrity checks that count against the nightly's clean verdict. A check that cannot run says so."""
    try:
        from india import integrity
        ok, words, _ = integrity.check_books(hol=hol, data=D)
    except Exception as e:  # noqa: BLE001
        return [f"paper books: the check could not run ({type(e).__name__})"]
    return [] if ok else [words]


def sp1_late_problems(D: Path) -> list[str]:
    """26 Nov 2026: the Mac slept on battery from 08:39 to 10:41 IST, so every options-line decision of that session was made late and marked
    not tradable; the sp1paper job's proof still read "ok: plan yes, 5 decision rows" and this section said nothing. A session whose newest
    decision rows are all untradable is a lost options session and is named here. Reporting only: no decision or rule changes."""
    rows = [r for r in _json_lines(D / "paper" / "sp1" / "decisions.jsonl", 400) if r.get("kind") == "decision" and r.get("date")]
    if not rows:
        return []
    day = max(r["date"] for r in rows)
    mine = [r for r in rows if r["date"] == day]
    if any(r.get("tradable") for r in mine):
        return []
    late = max((float(r.get("late_s") or 0) for r in mine), default=0.0)
    first = min((str(r.get("decided_at") or "") for r in mine), default="")
    at = first[11:16] if len(first) >= 16 else "?"
    return [f"SP1 options line {day}: no decision was tradable ({len(mine)} decisions, the first at {at} IST, up to {round(late / 60)} min late); "
            "the session's options trade is not scored"]


def reconstruction_problems(D: Path) -> list[str]:
    """25 Oct (Madhav: "is it daily or not?"): the reconstruction card must exist for the newest session the paper job decided on. It took its
    session from a read model that was rebuilt only after it, so the 23 Oct card was never built and nobody was told. Checked only where the
    reconstruction folder exists."""
    rx = D / "paper" / "reconstruction"
    dec = D / "paper" / "decisions"
    if not rx.exists() or not dec.exists():
        return []
    days = sorted(p.stem for p in dec.glob("????-??-??.json"))
    if not days:
        return []
    have = sorted(p.stem for p in rx.glob("????-??-??.json"))
    if days[-1] not in have:
        return [f"reconstruction: no card for the {days[-1]} session (the newest card is {have[-1] if have else 'none'}); run python -m india.reconstruct evening"]
    return []


DISK_FLOOR_GB = 30


def storage_problems(D: Path, now: dt.datetime) -> list[str]:
    """25 Oct audit: the disk was 86% full with nobody watching, and the backup was spot-checked only. A line appears when free space is under
    30 GB, or when the nightly backup check (manifests/r2_verify.json) found missing or different files or is more than 2 days old."""
    import shutil

    out = []
    try:
        free = shutil.disk_usage(D).free / 1e9
        if free < DISK_FLOOR_GB:
            out.append(f"disk: only {free:.0f} GB free (the floor is {DISK_FLOOR_GB} GB); clear space before the recorder fills it")
    except OSError:
        pass
    v = D / "manifests" / "r2_verify.json"
    if v.exists():
        try:
            r = json.loads(v.read_text())
            if r.get("missing_in_bucket") or r.get("size_mismatch"):
                out.append(f"backup: {r.get('missing_in_bucket')} files missing in R2, {r.get('size_mismatch')} with a different size (manifests/r2_verify.json)")
            at = dt.datetime.fromisoformat(r["checked_at"]) if r.get("checked_at") else dt.datetime.fromtimestamp(v.stat().st_mtime, dt.timezone.utc)
            if now - at > dt.timedelta(days=2):
                out.append(f"backup: the last R2 check was {at.astimezone(TOR):%a %d %b %H:%M}, more than 2 days ago")
        except (ValueError, KeyError, TypeError):
            out.append("backup: manifests/r2_verify.json is unreadable")
    return out


def _fmt(t: dt.datetime | None) -> str:
    return format(t, "%a %d %b %H:%M") if t else "-"


def markdown(r: dict) -> str:
    at = r["at"]
    L = [f"# India morning summary ({at:%a %d %b %Y %H:%M} Toronto, {at.astimezone(IST):%H:%M} IST)", "",
         "Generated by `python -m india.morning` from `launchctl list`, the job plists, their log tails and each job's proof of work.", "",
         "## Lost or empty runs", ""]
    L += [f"- {x}" for x in r["lost"]] or ["- none"]
    L += ["", f"Next Kite sign-in window: {r['signin']}.", "", "## Jobs", "", "| job | last exit | due | last output | proof of work | note |", "|---|---|---|---|---|---|"]
    for j in r["jobs"]:
        pf = {True: "ok", False: "MISSING", None: "n/a"}[j["proof_ok"]]
        note = j.get("problems_note") or ("; ".join(j["problems"]) if j["problems"] else "")
        L.append(f"| {j['label'][len(PREFIX):]} | {j['last_exit'] if j['last_exit'] is not None else '-'} | {_fmt(j['due'])} | {_fmt(j['last_output'])} | "
                 f"{pf}: {j['proof']} | {note} |")
    try:                       # 23 Nov 2026 (Madhav: "Yes, let's do it"): the nightly yardstick, one line, options line included
        from india import yardstick
        yl = yardstick.line(str(r["missed_session"]))
    except Exception as exc:  # noqa: BLE001
        yl = f"the yardstick could not be read ({type(exc).__name__})"
    L += ["", "## Yardstick: is Ananta better than luck?", "", f"- {yl}",
          "", f"## Reference traders against Ananta ({r['missed_session']})", "", f"- {r.get('others_line') or 'no reference-traders result for the session'}",
          "", f"## Missed movers ({r['missed_session']})", ""]
    if r["missed_line"]:
        L += ["| date | gainers | catches (P&L so far) | gainer misses | losers | top (b) situations | drafts |", "|---|---|---|---|---|---|---|", r["missed_line"]]
    else:
        L.append("no line for this session")
    rp = r["replay"]
    L += ["", "## SP1 nightly replay", ""]
    if rp:
        L.append(f"- {rp.get('date')}: **{rp.get('status')}**" + (f" ({rp.get('detail')})" if rp.get("detail") else ""))
        v = rp.get("verify") or {}
        L.append(f"- ledger check (sp1paper.verify): {'ok' if v.get('ok') else 'NOT ok'}; decisions {v.get('decisions')}, outcomes {v.get('outcomes')}")
        for m in (rp.get("replay") or {}).get("mismatches", [])[:10]:
            L.append(f"- mismatch: {json.dumps(m, default=str)[:300]}")
    else:
        L.append("- no result file yet")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    paths.ensure()
    out = build()
    print(out["markdown"])
    sys.exit(0)
