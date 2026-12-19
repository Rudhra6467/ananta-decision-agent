"""The India jobs as they stand now (flag 506, 19 Dec 2026).

The job list in the read model is written once, at its morning build. On Sat 19 Dec at 16:08 Toronto Ananta told Madhav the fact-map job's last
run had ended with an error (05:40), though it had run again at 13:35 and ended clean. This reads what can be read in a moment, and only reads:
launchd's own list (each job's last exit code) and when each job last wrote its log. Then:

  - an "exit N" problem whose job has run again since the build and ended with exit 0 is not a problem any more: it moves to `cleared`
  - a job that was fine at the build and has since ended with an error is a problem now
  - every other problem (a lost run, an empty run, a step that failed inside) is judged at the build only: it stays, with its time said
When launchd cannot be read, or the read model is old (an 'as if' replay of another day), the build's list stands and says when it is from."""
from __future__ import annotations

import datetime as dt
import plistlib
import re
import subprocess
from pathlib import Path
from zoneinfo import ZoneInfo

PREFIX = "com.ananta.india."
AGENTS = Path.home() / "Library" / "LaunchAgents"
TOR = ZoneInfo("America/Toronto")
MAX_AGE = dt.timedelta(hours=36)          # the read model is built every day; an older one belongs to another day
EXIT = re.compile(r"^exit -?\d+\b")


def launchd(text: str | None = None) -> dict[str, dict]:
    """{job: {pid, last_exit}} from `launchctl list`; {} when it cannot be read."""
    if text is None:
        try:
            text = subprocess.run(["launchctl", "list"], capture_output=True, text=True, timeout=5).stdout
        except (OSError, subprocess.SubprocessError):
            return {}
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


def last_wrote(job: str, agents: Path | None = None) -> tuple[dt.datetime | None, bool]:
    """(when the job last wrote its log, whether it is a service that always runs)."""
    try:
        pl = plistlib.loads(((agents or AGENTS) / f"{PREFIX}{job}.plist").read_bytes())
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None, False
    times = []
    for k in ("StandardOutPath", "StandardErrorPath"):
        try:
            times.append(dt.datetime.fromtimestamp(Path(pl[k]).stat().st_mtime, TOR))
        except (KeyError, OSError):
            pass
    return max(times, default=None), bool(pl.get("KeepAlive") and not pl.get("StartCalendarInterval"))


def _say(t: dt.datetime) -> str:
    return f"{t.astimezone(TOR):%a %-d %b, %H:%M} Toronto"


def now_list(rm: dict, text: str | None = None, agents: Path | None = None, now: dt.datetime | None = None) -> dict:
    """{"jobs": [{label, ok, problems}], "cleared": [words], "checked": words, "live": bool} from the read model `rm` and launchd."""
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
        if not st or st["pid"] is not None or st["last_exit"] is None:          # running now, or not in launchd's list: the build's word stands
            continue
        wrote, service = last_wrote(x["label"], agents)
        if service or wrote is None or wrote <= built:                          # no run since the build
            continue
        probs = list(x.get("problems") or [])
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
