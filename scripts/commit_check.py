"""The check before a change, in every folder Claude works in (flag 555, 23 Dec 2026). The repository's two git hooks only call this file.

25 Oct 2026: a pinned file was changed and committed before anyone noticed, so the lock tests run before every commit. 5 Nov (Madhav: "how much
Ananta does know about what we did here in the back end? That should always be there"): a commit that changes Ananta's code adds its plain line to
the change book. Until 23 Dec both acted in two folders only, and 206 of the 347 changes since 1 Dec were committed in others.

  pre-commit   the lock tests of the folder it is made in; India's files stand on no branch but records
  commit-msg   the change-book line; the job ("Job: 555" on a line of its own, or one the change closes): is it another chat's; which of Ananta's checks
               has not been told of something new; then at most three questions out of the pattern book
  install      puts the two hooks in place; installed() is what the morning hunt asks

What stops a commit says what to do. Skip it once with git commit --no-verify, and say why in the message."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import look_first as L  # noqa: E402

BOOK_FILE = "docs/knowledge/changes.jsonl"
LOCK_TESTS = {"records": ("lake", ["tests/test_india_lock.py", "tests/test_india_audit_fixes.py"]),
              "app": ("jarvis", ["tests/test_crypto_lock.py", "tests/test_library.py"])}
JOB = re.compile(r"^Jobs?:[ \t]*(.+)$", re.M | re.I)
HOOK = '''#!/bin/sh
# 23 Dec 2026 (flag 555): the check before a change lives in Ananta's records, scripts/commit_check.py, and acts in every folder of this repository.
# Put back with: python3 ~/code/ananta-records/scripts/commit_check.py install
exec "$HOME/ananta_venvs/lake/bin/python" -B "$HOME/code/ananta-records/scripts/commit_check.py" {name} "$@"
'''


def hooks_folder() -> Path:
    return Path(L.git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "hooks"


def installed(folder: Path | None = None) -> list[str]:
    """What is wrong with the hooks that stand there; empty when both are these."""
    d, out = folder or hooks_folder(), []
    for n in ("pre-commit", "commit-msg"):
        p = d / n
        if not p.exists() or not p.stat().st_mode & 0o100:
            out.append(f"the {n} hook is not there or cannot run, so nothing is checked before a change")
        elif p.read_text() != HOOK.format(name=n):
            out.append(f"the {n} hook is not the one that asks Ananta's own check (scripts/commit_check.py install puts it back)")
    return out


def install(folder: Path | None = None) -> None:
    d = folder or hooks_folder()
    for n in ("pre-commit", "commit-msg"):
        (d / n).write_text(HOOK.format(name=n))
        (d / n).chmod(0o755)


def pre_commit(top: Path) -> list[str]:
    side = L.side_of(top)
    if side is None:
        return []
    r = subprocess.run(["git", "-C", str(top), "symbolic-ref", "--short", "-q", "HEAD"], capture_output=True, text=True, env=L.clean_env())
    if side == "records" and r.stdout.strip() not in ("", "records"):
        return [f"India's files stand on the branch records only, and this folder is on {r.stdout.strip()}: the sealed-data firewall goes red over it "
                "tonight. Work without a branch: git checkout --detach (the work stays), then git branch -D " + r.stdout.strip()]
    py, tests = LOCK_TESTS[side]
    tests = [t for t in tests if (top / t).exists()]
    if not tests:
        return []
    r = subprocess.run([str(Path.home() / "ananta_venvs" / py / "bin/python"), "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", *tests], cwd=top,
                       capture_output=True, text=True, env=L.clean_env())
    return [] if r.returncode == 0 else ["the lock tests failed; the commit is stopped\n" + "\n".join(r.stdout.splitlines()[-20:])]


def book_line(side: str, ch: dict, msg: str) -> list[str]:
    """5 Nov 2026: Ananta's code never changes without the line she reads about it."""
    if re.search(r"^No-change-line:", msg, re.M):
        return []
    files = [f for f in ch["files"] if not {"node_modules", "dist", "dist_new", "dist_prev"} & set(Path(f).parts)]
    if side == "app" and any(f.startswith(("jarvis/", "scripts/")) for f in files) and not any(x.startswith("{") for x in ch["added"].get(BOOK_FILE, [])):
        return [f"this changes Ananta's code and adds no line to {BOOK_FILE}, the change book Ananta reads. Add one plain line per change (date, market, area, "
                "words, why, status, checked, commits, source), or put 'No-change-line: <why>' in the message (tests or wording only, or: the line comes "
                "with the last commit of this work)"]
    if side == "records" and any(re.match(r"india/.*\.py$", f) for f in files) and not re.search(r"^Change-book:", msg, re.M):
        return [f"India's code changed. Add its line to the change book in the app ({BOOK_FILE}) and put 'Change-book: <the app's commit or today's date>' in "
                "this message, or 'No-change-line: <why>'"]
    return []


def named_jobs(ch: dict, msg: str) -> set[int]:
    """The jobs this change is for: on a line of its own ("Job: 555"), or closed by its change-book line. A job only mentioned is not asked about."""
    out = {int(n) for x in JOB.findall(msg) for n in re.findall(r"\b\d{1,4}\b", x)}
    for x in ch["added"].get(BOOK_FILE, []):
        try:
            out |= {int(c["num"] if isinstance(c, dict) else c) - 81 for c in json.loads(x).get("closes") or []}
        except (ValueError, TypeError, KeyError):
            pass
    return out


def whose_job(names: set[int], msg: str, rows: dict[int, dict]) -> tuple[list[str], list[str]]:
    """(what stops the commit, what to know). The chat is known by its Claude-Session line, or by a line "Chat: <its name>"."""
    line = lambda k: (re.search(rf"^{k}:[ \t]*(.+)$", msg, re.M) or [None, ""])[1].strip()          # noqa: E731
    me, link = line("Chat"), line("Claude-Session")
    stop, say = [], []
    for n in sorted(names):
        r = rows.get(n)
        if r is None:
            stop.append(f"flag {n} is not on the open list: name the job by its flag number")
        elif r["status"] in ("DONE", "WONT"):
            say.append(f"flag {n} is closed already")
        elif not (h := L.hand(r)):
            say.append(f"nobody has flag {n} in hand: take it first, so that no other chat begins it (START-HERE, One job, one chat)")
        elif not L.same_chat(h, me, link):
            stop.append(f"flag {n} is with {L.hand_words(h)}. Stop and tell Madhav: he may not know that the other chat has it. If that chat is you, the "
                        "message needs your Claude-Session line, or 'Chat: <the name on the job>'")
    return stop, say


def commit_msg(top: Path, msg: str, ch: dict, rows=None) -> tuple[list[str], list[str]]:
    side = L.side_of(top)
    if side is None or not ch["files"]:
        return [], []
    stop, say = book_line(side, ch, msg), []
    if names := named_jobs(ch, msg):
        a, b = whose_job(names, msg, rows if rows is not None else L.jobs())
        stop, say = stop + a, say + b
    code = [f for f in ch["files"] if L.CODE.search(f)]
    if not code:
        return stop, say
    if not names and "Claude-Session:" in msg:
        say.append("which job is this for? 'Job: <flag>' on a line of its own, and the check asks whether another chat has it")
    a, b = L.not_told(ch, side, lambda f: L.git("show", f":{f}", cwd=top, env=dict(os.environ)))
    stop, say = stop + a, say + b
    say += L.questions(ch, json.loads(L.BOOK.read_text()))
    return stop, say


def main(args: list[str]) -> int:
    what = args[0] if args else ""
    if what == "install":
        install()
        print("\n".join(installed()) or f"both hooks stand in {hooks_folder()} and ask scripts/commit_check.py")
        return 0
    try:
        top = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip())
        if what == "pre-commit":
            stop, say = pre_commit(top), []
        elif what == "commit-msg":
            if Path(subprocess.run(["git", "rev-parse", "--git-path", "MERGE_HEAD"], capture_output=True, text=True, cwd=top).stdout.strip() or "-").exists():
                return 0                              # a merge brings in changes that were each checked when they were made
            msg = "\n".join(x for x in Path(args[1]).read_text().splitlines() if not x.startswith("#"))
            stop, say = commit_msg(top, msg, L.staged_change(top))
        else:
            print(__doc__)
            return 2
    except Exception as e:  # noqa: BLE001  a check that could not look is never a pass
        print(f"{what}: NOT DONE, {type(e).__name__}: {str(e)[:300]}. The commit is stopped; git commit --no-verify skips the check once (say why in the message).")
        return 1
    for x in stop:
        print(f"{what}: STOPPED. {x}")
    if say and not stop:
        print(f"{what}, before this goes in:")
    for x in say:
        print(f"  - {x}")
    return 1 if stop else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
