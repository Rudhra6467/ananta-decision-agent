"""The India jobs as they stand now (flag 506, 19 Dec 2026).

The job list in the read model is written once, at its morning build. On Sat 19 Dec at 16:08 Toronto Ananta told Madhav the fact-map job's last
run had ended with an error (05:40), though it had run again at 13:35 and ended clean. This reads what can be read in a moment, and only reads:
launchd's own list (each job's last exit code) and when each job last wrote its log. Then:

  - an "exit N" problem whose job has run again since the build and ended with exit 0 is not a problem any more: it moves to `cleared`
  - a job that was fine at the build and has since ended with an error is a problem now
  - so is a job whose last exit code is an error the build did not know, with or without a log (a job that could not start writes none), and a job
    that is no longer in launchd's list (25 Dec 2026, the second Claude's S17: both counted as "ran cleanly", with today's time)
  - every other problem (a lost run, an empty run, a step that failed inside) is judged at the build only: it stays, with its time said
Home, More and the notes under an answer read the same list (views._health, places._down_story; S5: the answer said "all 25 ran cleanly" over a note
that said "Not running cleanly: factmap").
When launchd cannot be read, or the read model is old (an 'as if' replay of another day), the build's list stands and says when it is from."""
from __future__ import annotations

import datetime as dt
import plistlib
import re
import subprocess
import time
from pathlib import Path
from zoneinfo import ZoneInfo

PREFIX = "com.ananta.india."
AGENTS = Path.home() / "Library" / "LaunchAgents"
TOR = ZoneInfo("America/Toronto")
MAX_AGE = dt.timedelta(hours=36)          # the read model is built every day; an older one belongs to another day
EXIT = re.compile(r"^exit -?\d+\b")
NOT_LOADED = re.compile(r"\bnot loaded in launchd\b")          # the records' own words (india/morning.py)
_SEEN: dict = {"t": 0.0, "text": None}    # launchd's list, kept 20 seconds: one screen asks for it several times


def launchd(text: str | None = None) -> dict[str, dict]:
    """{job: {pid, last_exit}} from `launchctl list`; {} when it cannot be read."""
    if text is None:
        if _SEEN["text"] is not None and time.monotonic() - _SEEN["t"] < 20:
            text = _SEEN["text"]
        else:
            try:
                text = subprocess.run(["launchctl", "list"], capture_output=True, text=True, timeout=5).stdout
            except (OSError, subprocess.SubprocessError):
                return {}
            _SEEN.update(t=time.monotonic(), text=text)
    out = {}
    for line in text.splitlines():
        p = line.split()
        if len(p) >= 3 and p[2].startswith(PREFIX):
            try:
                code = int(p[1])
            except ValueError:
                code = None
            out[p[2][len(PREFIX):]] = {"pid": None if p[0] == "-" else p[0], "last_exit": code}
    return out


def last_wrote(job: str, agents: Path | None = None) -> tuple[dt.datetime | None, bool | None]:
    """(when the job last wrote its log, whether it is a service that always runs); (None, None) when its file is there and cannot be read.
    25 Dec 2026 (565, the second Claude's S29): a job file cut in half gives an error of its own kind (ExpatError), and with it every question to Claude
    failed. Nothing here may stand in the way of an answer."""
    try:
        raw = ((agents or AGENTS) / f"{PREFIX}{job}.plist").read_bytes()
    except OSError:
        return None, False
    try:
        pl = plistlib.loads(raw)
        pl.get
    except Exception:  # noqa: BLE001
        return None, None
    times = []
    for k in ("StandardOutPath", "StandardErrorPath"):
        try:
            times.append(dt.datetime.fromtimestamp(Path(pl[k]).stat().st_mtime, TOR))
        except (KeyError, OSError):
            pass
    return max(times, default=None), bool(pl.get("KeepAlive") and not pl.get("StartCalendarInterval"))


def _say(t: dt.datetime) -> str:
    """His clock, one way (flag 559): "Sat 26 Dec, 2:05 pm Toronto"."""
    return f"{t.astimezone(TOR):%a %-d %b, %-I:%M %p} Toronto".replace("AM", "am").replace("PM", "pm")


def now_list(rm: dict, text: str | None = None, agents: Path | None = None, now: dt.datetime | None = None) -> dict:
    """{"jobs": [{label, ok, problems}], "cleared": [words], "checked": words, "live": bool} from the read model `rm` and launchd. Whatever goes wrong in
    the fresh look, the build's own list stands and says so: an answer never fails over it (565, S29)."""
    try:
        return _now_list(rm, text, agents, now)
    except Exception:  # noqa: BLE001
        jobs = (rm.get("jobs") or {}) if isinstance(rm, dict) else {}
        return {"jobs": [dict(x) for x in (jobs.get("jobs") or []) if isinstance(x, dict)], "cleared": [], "live": False,
                "checked": "judged at the read model's last build; the fresh look at the Mac's own list did not work just now"}


def _now_list(rm: dict, text: str | None, agents: Path | None, now: dt.datetime | None) -> dict:
    jobs = [dict(x) for x in ((rm.get("jobs") or {}).get("jobs") or [])]
    try:
        built = dt.datetime.fromisoformat(str(rm.get("built_at")).replace("Z", "+00:00"))
        built = built if built.tzinfo else built.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        built = None
    now = now or dt.datetime.now(TOR)
    at_build = f"judged at the read model's build, {_say(built)}; not read again since" if built else "judged at the read model's last build (its time is not on file)"
    live = launchd(text) if built and dt.timedelta(0) <= now - built <= MAX_AGE else {}
    if not live:
        return {"jobs": jobs, "cleared": [], "checked": at_build, "live": False}
    cleared = []
    for x in jobs:
        st = live.get(x["label"])
        probs = list(x.get("problems") or [])
        if not st:                                                              # the Mac does not know this job: it will not run
            x.update(ok=False, problems=[f"not in the Mac's list of jobs, read at {_say(now)}: it will not run until it is loaded again"] + probs)
            continue
        back = [p for p in probs if NOT_LOADED.search(p)]
        if back:                                                                # it was not loaded at the build, and the list just read shows it (565, S38)
            probs = [p for p in probs if p not in back]
            x.update(ok=not probs, problems=probs)
            cleared.append(f"{x['label']}: it was not loaded at the build, and it is loaded again")
        wrote, service = last_wrote(x["label"], agents)
        if service is None:                                                     # its file is damaged: what launchd holds in memory is lost at the next restart
            x.update(ok=False, problems=[f"its job file on the Mac cannot be read, seen at {_say(now)}: it will not start again after a restart"] + probs)
            continue
        if st["pid"] is not None or st["last_exit"] is None:                    # running now, or it has not run since it was loaded: the build's word stands
            continue
        if service:
            if x.get("ok"):
                x.update(ok=False, problems=[f"a service that should always run is not running, read at {_say(now)}"] + probs)
            continue
        if wrote is None or wrote <= built:                                     # it has written nothing since the build
            if st["last_exit"] != 0 and x.get("ok") and x["label"] != "autologin":
                x.update(ok=False, problems=[f"exit {st['last_exit']}: its last start ended with an error and it wrote nothing (read at {_say(now)})"] + probs)
            continue
        if st["last_exit"] != 0:
            if x["label"] != "autologin":                       # a sign-in by hand ends that failure, which launchd cannot show: its own record says it
                x.update(ok=False, problems=[f"exit {st['last_exit']} (that run ended {_say(wrote)})"] + [p for p in probs if not EXIT.match(p)])
            continue
        keep = [p for p in probs if not EXIT.match(p)]
        if len(keep) < len(probs):
            cleared.append(f"{x['label']}: an earlier run failed, but it ran again and ended clean at {_say(wrote)}")
        x["problems"] = [f"{p} (as judged at {_say(built)}; it has run again since, {_say(wrote)}, with no error code)" for p in keep]
        if probs and not keep:
            x["ok"] = True
    return {"jobs": jobs, "cleared": cleared, "live": True,
            "checked": f"each job's last exit code read at {_say(now)}; lost, empty or half-done runs are {at_build}"}
