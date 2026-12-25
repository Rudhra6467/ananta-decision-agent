"""The daily link check (Madhav, 19 Dec 2026: "everything should be well linked and the dependencies and the workflow should be very
consistent and accurate to the plan"; then "Yes please, let's set this up once for all"). It only reads.

The same fact lives in four places: the live-ready plan (india/registrations/liveready_plan_v1.json, with its .md copy), the open list, the
branches a fix waits on, and the scheduled tasks. Each task has a card in india/registrations/scheduled_tasks_v1.json: what it does, on
which day. This says where two of them disagree, and nothing else. What went wrong before, and is caught here: a restart day no task was
allowed to do (19 Dec), two tasks planning one exam (17 Dec), fixes missing from the plan's days (17 Dec), a before-live item on no day (504).

    python3 scripts/link_check.py                     the check; exit 0 when everything agrees, 1 when something does not, 2 when it could not read
    python3 scripts/link_check.py --tasks seen.json   also compares the cards with the live scheduled tasks, as the run saw them this morning:
                                                      [{"id": ..., "enabled": true, "next_run_at": "...", "updated_at": "..."}], plus each one-off that fired today with "enabled": false, "ended_reason": "run_once_fired"

What it cannot do: it finds things that disagree, not a plan that is wrong everywhere; and the plan's project doc is outside this Mac, so the
run that reads the doc compares its days with the "Next days" lines printed here."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "india" / "registrations"
APP = Path.home() / "code" / "ananta-agent-research"
ENV_RUN = Path.home() / "ananta_runs" / "svc_env_run.py"
CLOSED = ("DONE", "WONT")
BRANCH = re.compile(r"\bbranch(?:es)? `?([a-z][a-z0-9]*(?:-[a-z0-9]+)+)", re.I)
ROWS = ("import json; from jarvis.service import core, openlist, requests_log; j = core.from_env(); "
        "print('ROWS' + json.dumps([{'flag': r['num'] - 81, 'status': r['status'], 'kind': r.get('waits'), 'due': r.get('due'), "
        "'market': openlist.market_of(r), 'text': (r.get('line') or r['text'])[:160], 'note': r.get('note') or '', "
        "'words': (r.get('line') or '') + ' ' + r['text']} for r in requests_log._select(j)]))")
AFTER_LIVE = re.compile(r"(?:after|until) the first live (?:step|day|week)|once the scope freeze lifts|after the scope freeze", re.I)
LOOK_AHEAD = 30                 # days: an item nobody will be running for is said this long before its day


def d(x) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(x)[:10])
    except ValueError:
        return None


def name(r: dict) -> str:
    return f"flag {r['flag']} ({r['text'].rstrip('. ')[:80]})"


def named(row: str) -> set[int]:
    """The flag numbers a page row names, a range ("471-474") counted whole."""
    out = {int(x) for x in re.findall(r"\b\d{2,4}\b", row)}
    for a, b in re.findall(r"\b(\d{2,4})\s?[-–]\s?(\d{2,4})\b", row):
        if 0 < int(b) - int(a) <= 20:
            out |= set(range(int(a), int(b) + 1))
    return out


def check_plan(rows: dict[int, dict], plan: dict, md: str, cards: dict, today: dt.date) -> list[str]:
    """The plan against the open list."""
    out, day = [], {}
    for x in plan["days"]:
        for f in x.get("flags", []):
            day[f] = x                                                     # an item on several days counts on the last one (flag 428)
    later = set(plan.get("not_before_live") or [])
    live = {f: r for f, r in rows.items() if r["status"] not in CLOSED and r["market"] in ("india", "both") and r["kind"] != "PARKED"}
    before_live = d(cards["before_live_until"])
    for f, r in sorted(live.items()):
        due, on = d(r["due"]), d((day.get(f) or {}).get("date"))
        if due and due < today:
            out.append(f"{name(r)} was due {due:%a %-d %b} and is still open")
        if on and due and on != due:
            out.append(f"{name(r)} is due {due:%a %-d %b} on the open list and {on:%a %-d %b} in the plan")
        if f not in day and f not in later and r["kind"] in ("WORK", "YOU") and (due is None or due <= before_live):
            out.append(f"{name(r)} is open before the live day and is on no day of the plan")
    for f, x in sorted(day.items()):
        if f not in rows:
            out.append(f"the plan names flag {f}, which is not on the open list")
        elif rows[f]["status"] in CLOSED and (on := d(x.get("date"))) and on > today:
            out.append(f"{name(rows[f])} is closed, and the plan still has it on {on:%a %-d %b}")
    for x in plan["days"]:
        if (on := d(x.get("date"))) and on >= today:
            row = next((z for z in md.splitlines() if z.startswith("|") and x["day"] in z.split("|")[1]), None)
            if row is None:
                out.append(f"the plan's day {x['day']} is missing from its page (liveready_plan_v1.md)")
            elif miss := [f for f in x.get("flags", []) if f not in named(row)]:
                out.append(f"the plan's page does not name {', '.join(f'flag {f}' for f in miss)} on {x['day']}")
    return out


def check_waiting(rows: dict[int, dict], plan: dict) -> list[str]:
    """An item that waits for the first live step cannot be due before that step can happen. 21 Dec 2026: eight of them stood on Mon 11 Jan,
    dated when the live day was expected in early January; the earliest live day had moved to Thu 14 Jan, and nothing moved them with it. The
    plan's first_live_step holds the one date they all wait for: when the live day moves, it moves there, and this names every item behind it."""
    first = d((plan.get("first_live_step") or {}).get("earliest"))
    if first is None:
        return ["the plan has no earliest day for the first live step (first_live_step), so what waits for it cannot be checked"]
    return [f"{name(r)} waits for the first live step and is due {due:%a %-d %b}, before that can have happened (earliest {first:%a %-d %b})"
            for f, r in sorted(rows.items()) if r["status"] not in CLOSED and r["kind"] != "PARKED" and r["market"] in ("india", "both")
            and AFTER_LIVE.search(r.get("words") or r["text"]) and (due := d(r["due"])) and due <= first]


def check_order(rows: dict[int, dict], plan: dict) -> list[str]:
    """What has to come before what (Madhav, 21 Dec 2026: "Look out for dependencies"): the order of the work after the first live step, and what one item
    needs from another before it can start. Read on the list's own due days, so a date that is moved alone is said."""
    due = {f: d(r["due"]) for f, r in rows.items() if r["status"] not in CLOSED and d(r["due"])}
    order = [f for f in (plan.get("after_first_live_step") or {}).get("order", []) if f in due]
    pairs = list(zip(order, order[1:])) + [(a, int(b)) for b, need in (plan.get("needs") or {}).items() for a in need if a in due and int(b) in due]
    return [f"{name(rows[b])} is due {due[b]:%a %-d %b}, before {name(rows[a])}, which has to come first (due {due[a]:%a %-d %b})" for a, b in pairs if due[b] < due[a]]


def check_branches(rows: dict[int, dict], branches: dict[str, dict], today: dt.date) -> list[str]:
    """The branches a fix waits on. branches: {name: {"ahead": commits not landed, "last": date, "begun": it has had a commit of its own}}. A branch made this
    morning has nothing ahead either, and has not landed: on 23 Dec 2026 that was said of the four jobs just taken in hand."""
    out, named = [], set()
    for f, r in sorted(rows.items()):
        if r["status"] in CLOSED:
            continue
        for b in sorted(set(BRANCH.findall(r["note"]))):
            named.add(b)
            if b not in branches:
                out.append(f"{name(r)} names the branch {b}, which does not exist")
            elif not branches[b]["ahead"] and branches[b].get("begun", True):
                out.append(f"{name(r)} is open, and its branch {b} has already landed")
    for b, x in sorted(branches.items()):
        if b not in named and x["ahead"] and (last := d(x["last"])) and (today - last).days <= LOOK_AHEAD:
            out.append(f"the branch {b} has {x['ahead']} commit(s) that never landed, and no open item names it")
    return out


def _utc(x) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def check_tasks(rows: dict[int, dict], cards: dict, today: dt.date, seen: list[dict] | None = None,
                seen_at: dt.datetime | None = None) -> list[str]:
    """The scheduled tasks' cards against the open list, against each other, and against the live tasks when the run passes them in."""
    out, duties = [], []
    for t in cards["tasks"]:
        for x in t.get("duties", []):
            if (on := d(x["date"])) and on >= today:
                duties.append({**x, "on": on, "task": t["name"]})
                if t.get("ends") and on > d(t["ends"]):
                    out.append(f"{t['name']} has '{x['do']}' on {on:%a %-d %b}, after its own last day")
                for f in x.get("flags", []):
                    r = rows.get(f)
                    # 22 Dec 2026: on its own day, a duty whose item is closed was done (558 by the build of 22 Dec); only a later one is said
                    if r is None or (r["status"] in CLOSED and on > today):
                        out.append(f"{t['name']} is set to {x['do']} for flag {f} on {on:%a %-d %b}, and that item is not open")
                    elif d(r["due"]) and d(r["due"]) != on:
                        out.append(f"{t['name']} is set to {x['do']} for {name(r)} on {on:%a %-d %b}, and the open list says {d(r['due']):%a %-d %b}")
    once = {}
    for x in duties:
        if x["do"] in cards["only_one"]:
            once.setdefault((x["do"], x["on"], x.get("branch")), []).append(x["task"])
    for (do, on, _), who in once.items():
        if len(who) > 1:
            out.append(f"'{do}' on {on:%a %-d %b} is planned twice: {' and '.join(who)}")
    for f, do in ((int(k), v) for k, v in cards["standing"].items()):      # a standing yes (279: the Saturday restart) needs a task that does it
        r = rows.get(f)
        if r and r["status"] not in CLOSED and (due := d(r["due"])) and due >= today and not any(x["do"] == do and x["on"] == due for x in duties):
            out.append(f"{name(r)} is due {due:%a %-d %b}, and no scheduled task is set to do it")
    ends = max((d(t["ends"]) for t in cards["tasks"] if t.get("carries_the_list")), default=today)
    for f, r in sorted(rows.items()):
        if r["status"] in CLOSED or r["market"] not in ("india", "both") or r["kind"] == "PARKED" or not (due := d(r["due"])):
            continue
        for b in sorted(set(BRANCH.findall(r["note"]))):
            if due >= today and not any(x["do"] == "land" and x.get("branch") == b and x["on"] == due and f in x.get("flags", []) for x in duties):
                out.append(f"{name(r)} waits on the branch {b} for {due:%a %-d %b}, and no scheduled task is set to land it that day")
        if ends < due <= today + dt.timedelta(days=LOOK_AHEAD) and not any(f in x.get("flags", []) for x in duties):
            out.append(f"{name(r)} is due {due:%a %-d %b}, after the last day of every run that works the list")
    if seen is not None:
        by = {s["id"]: s for s in seen}
        for t in (t for t in cards["tasks"] if t.get("id")):
            s = by.pop(t["id"], None)
            # 22 Dec 2026: a one-off that already fired on its own day is done, not stopped (the run lists it with ended_reason)
            over = t.get("once") and (d(t["once"]) < today or (s or {}).get("ended_reason") == "run_once_fired")
            # 25 Dec 2026 (585): the tasks were listed at 9:35 and the card's task was set up at 9:48 the same morning; the afternoon
            # read the old list and called it missing. A list older than the card cannot say it is missing: list the tasks again.
            made = _utc(t.get("updated_at"))
            if s is None and seen_at and made and made > seen_at:
                out.append(f"the scheduled task '{t['name']}' was set up after the tasks were listed (at {seen_at:%d %b %H:%M} UTC): "
                           "list the tasks again before calling it missing")
            elif s is None or not s.get("enabled"):
                if not over:
                    out.append(f"the scheduled task '{t['name']}' has a card and is not running")
            elif str(s.get("updated_at"))[:19] != str(t["updated_at"])[:19]:
                out.append(f"the scheduled task '{t['name']}' was changed after its card was written: read it and bring the card up to date")
            elif t.get("once") and d(s.get("next_run_at")) and abs((d(s["next_run_at"]) - d(t["once"])).days) > 1:
                out.append(f"the scheduled task '{t['name']}' runs {d(s['next_run_at']):%a %-d %b}, and its card says {d(t['once']):%a %-d %b}")
        out += [f"a scheduled task with no card: '{s.get('name') or i}'" for i, s in by.items() if s.get("enabled") and i not in cards["not_ananta"]]
    return out


def next_days(plan: dict, today: dt.date, n: int = 4) -> list[str]:
    xs = [x for x in plan["days"] if d(x.get("date")) and d(x["date"]) >= today][:n]
    return [f"{x['day']}: " + ", ".join(str(f) for f in x.get("flags", [])) for x in xs]


def read_rows() -> dict[int, dict]:
    r = subprocess.run([sys.executable, str(ENV_RUN), ROWS], cwd=APP, capture_output=True, text=True, timeout=50)
    line = next((x for x in r.stdout.splitlines() if x.startswith("ROWS")), None)
    if line is None:
        raise RuntimeError("the open list could not be read")
    return {x["flag"]: x for x in json.loads(line[4:])}


def read_branches(app: Path = APP) -> dict[str, dict]:
    def git(*a):
        return subprocess.run(["git", "-C", str(app), *a], capture_output=True, text=True, check=True).stdout
    skip = {"jarvis-4", "main", "records"}
    out = {}
    for line in git("for-each-ref", "--format=%(refname:short) %(committerdate:short)", "refs/heads").splitlines():
        b, last = line.split()
        if b not in skip:
            did = git("reflog", "show", "--format=%gs", b).splitlines()
            out[b] = {"ahead": int(git("rev-list", "--count", f"jarvis-4..{b}")), "last": last,
                      "begun": not did or any(not x.startswith("branch: ") for x in did)}           # no reflog any more: it has stood for long
    return out


def main(argv: list[str] | None = None) -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--tasks", help="the live scheduled tasks as this morning's run saw them (a json file)")
    a = a.parse_args(argv)
    today = dt.datetime.now(ZoneInfo("America/Toronto")).date()
    try:
        plan = json.loads((REG / "liveready_plan_v1.json").read_text())
        cards = json.loads((REG / "scheduled_tasks_v1.json").read_text())
        rows, branches = read_rows(), read_branches()
        seen = json.loads(Path(a.tasks).read_text()) if a.tasks else None
        seen_at = dt.datetime.fromtimestamp(Path(a.tasks).stat().st_mtime, dt.timezone.utc) if a.tasks else None
        bad = (check_plan(rows, plan, (REG / "liveready_plan_v1.md").read_text(), cards, today) + check_waiting(rows, plan) + check_order(rows, plan)
               + check_branches(rows, branches, today)
               + check_tasks(rows, cards, today, seen, seen_at))
    except Exception as e:  # noqa: BLE001  a check that could not read must never sound like a pass
        print(f"LINK CHECK {today}: NOT DONE, {type(e).__name__}: {str(e)[:200]}")
        return 2
    n = sum(1 for r in rows.values() if r["status"] not in CLOSED)
    against = (f"the live scheduled tasks as listed {seen_at.astimezone(ZoneInfo('America/Toronto')):%a %-d %b %H:%M} Toronto" if seen is not None
               else "the tasks' cards only (the live tasks were not passed in)")
    print(f"LINK CHECK {today}: " + (f"{len(bad)} thing(s) do not agree" if bad else "everything agrees")
          + f" ({n} open items, {len(branches)} branches, {len(cards['tasks'])} tasks; checked against {against})")
    print("\n".join(f"- {x}" for x in bad) + ("\n" if bad else "") + "Next days in the plan (compare with the plan's project doc): " + " | ".join(next_days(plan, today)))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
