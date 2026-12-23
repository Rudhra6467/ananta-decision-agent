"""Before you change anything: does another chat's work hang on it, who has to be told, and what went wrong here before? It only reads.

Madhav, 22 Dec 2026: "It should not affect the things I am doing in the other chat ... we will be encountering those issues in the future, so we
have to take care of them now ... That should be one rule to check going forward." And 23 Dec: "If we analyze something, found something that needs
attention. Do not leave it unattended." The rule stands in the project doc claude/START-HERE-the-open-list.md; flags 555 and 568 built this.

    python3 ~/code/ananta-records/scripts/look_first.py                      the jobs in hand, and the unfinished pieces that share a file
    python3 ~/code/ananta-records/scripts/look_first.py 562                  a job, by its flag number
    python3 ~/code/ananta-records/scripts/look_first.py india/paper.py       a file, as its own folder names it
    python3 ~/code/ananta-records/scripts/look_first.py change               in a side copy, before its work goes in: every file changed there, who else
                                                                             changes it and whether both fit (a trial merge), which of Ananta's checks still
                                                                             have to be told, and at most three questions out of the pattern book
                                                                             (--session <the chat's link>: your own work of today is left out)
Several jobs and files at once are fine. Exit 0: nothing of another chat's was seen. 1: something was; read it before you go on. 2: it could not look
(never a pass).

What it cannot see: a project page, something a chat only said, and work in a folder that is no copy of the code. For those: read the page again just
before you write to it, and ask Madhav."""
from __future__ import annotations

import ast
import collections
import datetime as dt
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

H = Path.home()
APP, REC = H / "code/ananta-agent-research", H / "code/ananta-records"          # the two folders the running jobs use
HOMES = {"app": "jarvis-4", "records": "records"}
BOOK = Path(__file__).resolve().parents[1] / "india/registrations/patterns_v1.json"
HAND = re.compile(r"In hand:\s*(?!\s|nobody)([^|]+)", re.I)
RECENT, LOOK_BACK = 24 * 3600, 14 * 86400
APPENDED = ("docs/knowledge/changes.jsonl",)                 # both sides add lines at the end: keep both, in date order
ROWS = ("import json; from jarvis.service import core, requests_log as r; j = core.from_env(); print('ROWS' + json.dumps([{'flag': x['num'] - 81, "
        "'status': x['status'], 'due': x.get('due'), 'line': x.get('line') or x['text'][:160], 'note': x.get('note') or '', 'at': x.get('updated_t') or 0, "
        "'held': x.get('held') or '', 'mistake': x.get('mistake') or '', 'kind': x.get('waits') or '', 'text': x['text'], 'topic': x.get('topic') or ''} "
        "for x in r._select(j)]))")


def clean_env() -> dict:
    """Without what git sets around a hook (the folder and the index of the commit being made): every look names its own folder."""
    return {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX", "GIT_OBJECT_DIRECTORY")}


def git(*a: str, cwd: Path | None = None, env: dict | None = None) -> str:
    r = subprocess.run(["git", "--no-optional-locks", "-C", str(cwd or APP), *a], capture_output=True, text=True, timeout=40, errors="replace", env=env or clean_env())
    if r.returncode:
        raise RuntimeError(f"git {a[0]}: {r.stderr.strip()[:140]}")
    return r.stdout.strip("\n")


def when(t: float) -> str:
    return dt.datetime.fromtimestamp(t).strftime("%a %-d %b %H:%M")


# ------------------------------------------------------------------------------------------------ the jobs
def jobs() -> dict[int, dict]:
    """Every item of the open list, read in the running folder only (a side copy's own change book must never be applied to the list)."""
    r = subprocess.run([sys.executable, str(H / "ananta_runs/svc_env_run.py"), ROWS], capture_output=True, text=True, timeout=50)
    line = next((x for x in r.stdout.splitlines() if x.startswith("ROWS")), None)
    if line is None:
        raise RuntimeError("the open list could not be read")
    return {x["flag"]: x for x in json.loads(line[4:])}


def hand(row: dict) -> dict | None:
    """Who has the job: {"who", "since", "where", "session"}. The name on the job itself (openlist.take), else the old way, its note
    ("In hand: <chat>, since ..., in ..."). None when nobody does."""
    try:
        h = json.loads(row.get("held") or "null")
    except ValueError:
        h = None
    if isinstance(h, dict) and h.get("who"):
        return h
    if m := HAND.search(row.get("note") or ""):
        first = re.split(r"\.\s", m.group(1).strip())[0].rstrip(". ")[:200]
        where = re.search(r",\s*in\s+(.+)$", first)
        return {"who": re.split(r",\s*(?:since|in)\b", first)[0].strip(), "since": 0, "session": "", "where": where.group(1) if where else "", "words": first}
    return None


def hand_words(h: dict) -> str:
    return h.get("words") or h["who"] + (f", since {when(h['since'])}" if h.get("since") else "") + (f", in {h['where']}" if h.get("where") else "")


def chat_id(link: str | None) -> str:
    return re.split(r"[/_]", str(link or "").strip().rstrip("/"))[-1]


def same_chat(h: dict, who: str = "", session: str = "") -> bool:
    name = lambda x: " ".join(str(x or "").split()).casefold()                      # noqa: E731
    return bool(chat_id(session) and chat_id(session) == chat_id(h.get("session"))) or bool(name(who) and name(who) == name(h.get("who")))


# ------------------------------------------------------------------------------------------------ the folders and their work
def side_of(top: Path) -> str | None:
    """Which of the two code bases a folder holds, by what is in it and not by its name; None for any other folder."""
    if (top / "india/sealed.py").exists():
        return "records"
    return "app" if (top / "jarvis/service/openlist.py").exists() else None


@functools.lru_cache(maxsize=1)
def folders() -> dict[Path, tuple[str, str]]:
    out, cur = {}, None
    for x in git("worktree", "list", "--porcelain").splitlines():
        if x.startswith("worktree "):
            cur = Path(x[9:])
        elif x.startswith("HEAD "):
            out[cur] = (x[5:], "")
        elif x.startswith("branch "):
            out[cur] = (out[cur][0], x[7:].replace("refs/heads/", ""))
    return out


@functools.lru_cache(maxsize=1)
def pieces() -> list[dict]:
    """Every unfinished piece of the last two weeks: a branch or side copy whose work is not in yet, and what stands uncommitted in a side copy."""
    now, heads = time.time(), {}
    for x in git("for-each-ref", "--format=%(refname:short) %(objectname) %(committerdate:unix)", "refs/heads").splitlines():
        b, h, t = x.split()
        if b not in ("main", *HOMES.values()) and now - int(t) < LOOK_BACK:
            heads[h] = (b, int(t))
    side_copies = {f: h for f, (h, _) in folders().items()}
    where = {h: f.name for f, h in side_copies.items()}
    out, seen = [], set()
    for f, h in side_copies.items():
        if h not in heads and f.is_dir() and now - (t := int(git("log", "-1", "--format=%ct", h))) < LOOK_BACK:
            heads[h] = (f.name, t)
    keep = set(git("merge-base", "--independent", *heads).split()) if heads else set()        # an older copy of a piece that went on elsewhere is no piece
    live = git("rev-parse", "origin/live-path")
    for h, (name, t) in heads.items():
        side = next((s for s, f in (("records", "india/sealed.py"), ("app", "jarvis/service/openlist.py"))
                     if subprocess.run(["git", "-C", str(APP), "cat-file", "-e", f"{h}:{f}"], capture_output=True, env=clean_env()).returncode == 0), None)
        if side is None or h in seen or h not in keep or git("rev-list", "--count", f"{HOMES[side]}..{h}") == "0":
            continue
        seen.add(h)
        out.append({"name": f"live-path, the live order code ({name})" if h == live else name, "side": side, "at": t, "saved": True, "commit": h,
                    "live": h == live, "folder": where.get(h, ""), "files": set(git("diff", "--name-only", git("merge-base", h, HOMES[side]), h).splitlines())})
    for f in side_copies:
        index = Path(git("rev-parse", "--git-path", "index", cwd=f)) if f.is_dir() else None
        index = f / index if index and not index.is_absolute() else index
        if not index or not index.exists() or now - index.stat().st_mtime > 4 * 86400:
            continue
        open_ = {x[3:] for x in git("status", "--porcelain", "-uno", cwd=f).splitlines()} if f not in (APP, REC) else set()
        if open_:
            last = max(((f / x).stat().st_mtime for x in open_ if (f / x).exists()), default=0)
            out.append({"name": f.name, "side": side_of(f) or "app", "at": last, "saved": False, "commit": "", "live": False, "folder": f.name, "path": f, "files": open_})
    return out


class Trial:
    """Trial merges in a throwaway object folder: no branch, folder, index or file of Ananta changes."""

    def __enter__(self):
        self.tmp = tempfile.mkdtemp(prefix="look_first_")
        os.makedirs(self.tmp + "/objects")
        self.common = git("rev-parse", "--path-format=absolute", "--git-common-dir")
        return self

    def __exit__(self, *a):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def env(self, index: str = "") -> dict:
        e = {**clean_env(), "GIT_OBJECT_DIRECTORY": self.tmp + "/objects", "GIT_ALTERNATE_OBJECT_DIRECTORIES": self.common + "/objects",
             **{f"GIT_{x}_{y}": "trial@local" if y == "EMAIL" else "trial" for x in ("AUTHOR", "COMMITTER") for y in ("NAME", "EMAIL")}}
        return {**e, "GIT_INDEX_FILE": index} if index else e

    def snapshot(self, folder: Path) -> str:
        """The folder as it stands, what is not committed included, as a trial commit."""
        idx = f"{self.tmp}/{abs(hash(str(folder)))}.index"
        git("read-tree", "HEAD", cwd=folder, env=self.env(idx))
        git("add", "-u", cwd=folder, env=self.env(idx))
        if new := [x for x in git("ls-files", "--others", "--exclude-standard", cwd=folder, env=self.env(idx)).splitlines() if x and "node_modules" not in x]:
            git("add", "--", *new, cwd=folder, env=self.env(idx))
        return git("commit-tree", git("write-tree", cwd=folder, env=self.env(idx)), "-p", "HEAD", "-m", "trial", cwd=folder, env=self.env(idx))

    def clash(self, a: str, b: str) -> list[str] | None:
        """The files on which two commits do not fit together; an empty list when they fit, None when it could not be tried."""
        p = subprocess.run(["git", "-C", str(APP), "merge-tree", "--write-tree", "--name-only", "--no-messages", a, b], capture_output=True, text=True,
                           timeout=40, env=self.env())
        return [] if p.returncode == 0 else [x for x in p.stdout.splitlines()[1:] if x] if p.returncode == 1 else None


def fit_words(bad: list[str] | None) -> str:
    if bad is None:
        return "it could not be tried whether they fit"
    real = [x for x in bad if x not in APPENDED]
    return (f"THEY DO NOT FIT in {', '.join(real)}" if real else "they fit") + (": both add lines to the change book, keep both sides" if len(real) < len(bad) else "")


# ------------------------------------------------------------------------------------------------ a change: its files and its lines
def parse_diff(text: str) -> dict:
    """{"files", "new", "gone", "added": {file: [lines]}, "removed": {file: [lines]}} out of a git diff without context."""
    out, f = {"files": [], "new": [], "gone": [], "added": {}, "removed": {}}, None
    for x in text.splitlines():
        if x.startswith("diff --git "):
            f = x.rsplit(" b/", 1)[-1]
            out["files"].append(f)
        elif x.startswith("new file mode"):
            out["new"].append(f)
        elif x.startswith("deleted file mode"):
            out["gone"].append(f)
        elif x.startswith("+") and not x.startswith("+++"):
            out["added"].setdefault(f, []).append(x[1:])
        elif x.startswith("-") and not x.startswith("---"):
            out["removed"].setdefault(f, []).append(x[1:])
    return out


def staged_change(top: Path) -> dict:
    """What the commit being made changes. Read with git's own settings around the hook: a commit of named files has an index of its own."""
    return parse_diff(git("diff", "--cached", "-U0", "--no-color", "--no-renames", cwd=top, env=dict(os.environ)))


CODE = re.compile(r"\.(?:py|sh|ts|tsx|js|jsx|plist|swift)$")
TEST = re.compile(r"(?:^|/)tests?/|(?:^|/)test_[^/]*$")


# ------------------------------------------------------------------------------------------------ who still has to be told
def firewall_rules(folder: Path) -> tuple[set, list, set, set]:
    """(allowed references, patterns, allowed files, kinds of file read) out of a records folder's india/firewall.py, read as text: nothing of
    India is imported."""
    found = {}
    for n in ast.parse((folder / "india/firewall.py").read_text()).body:
        if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id in ("ALLOWED_REFS", "PATTERNS", "ALLOWED_FILES", "TEXT_EXT"):
            v = n.value
            found[n.targets[0].id] = {ast.literal_eval(k) for k in v.keys} if isinstance(v, ast.Dict) else ast.literal_eval(v)
    return found["ALLOWED_REFS"], found["PATTERNS"], set(found["ALLOWED_FILES"]), set(found["TEXT_EXT"])


def records_copies() -> list[Path]:
    """The records folder the jobs use first, then the side copies whose work is not in yet: a new line on a list may stand there."""
    live = {p["folder"] for p in pieces() if p["side"] == "records" and not p["live"]}
    return [REC, *[f for f in folders() if f.name in live and f.is_dir() and f != REC]]


def not_told(ch: dict, side: str, read, copies: list[Path] | None = None, app_words: str | None = None) -> tuple[list[str], list[str]]:
    """(what a check of tonight would go red over, what to look at). read: file -> its new text. 15 times from 15 Nov to 15 Dec 2026, and again on
    23 Dec (566), a new file, job or branch turned a night check red, because nobody had told the check."""
    stop, say = [], []
    changed = [f for f in ch["files"] if f not in ch["gone"]]
    if side == "app":
        copies = records_copies() if copies is None else copies
        rules = [(c, *firewall_rules(c)) for c in copies]
        _, _, patterns, files, kinds = rules[0]
        for f in changed:
            if f in files or f.startswith("docs/") or Path(f).suffix not in kinds or {"node_modules", "dist", "build", ".expo"} & set(Path(f).parts):
                continue
            text = read(f)
            for pat in patterns:
                if not re.search(pat, text) or (f, pat) in rules[0][1]:
                    continue
                there = next((c.name for c, allowed, *_ in rules[1:] if (f, pat) in allowed), None)
                if there:
                    say.append(f"{f} names {pat}: the firewall is told of it in {there}, which has to go in with this")
                else:
                    stop.append(f"{f} names {pat}, and the sealed-data firewall does not know it: read the path from where it is already named, or add the line to "
                                "ALLOWED_REFS (records india/firewall.py), with its reason")
    if app_words is None:
        app_words = "\n".join(p.read_text(errors="ignore") for d in {APP, *[f for f in folders() if f.name in {x["folder"] for x in pieces() if x["side"] == "app"}]}
                              for n in ("jarvis/india/schedule.py", "docs/knowledge/what_runs.md", "jarvis/service/runcheck_parts.py", "jarvis/india/factmap.py")
                              if (p := d / n).exists())
    for f in ch["new"]:
        if f.endswith(".plist") and (label := Path(f).stem) not in app_words and label.rsplit(".", 1)[-1] not in app_words:
            stop.append(f"the new job {label} is in none of Ananta's job lists: jarvis/india/schedule.py (its Indian time), docs/knowledge/what_runs.md, and "
                        "jarvis/service/runcheck_parts.py (a run that is missed)")
    names = {m for f, xs in ch["added"].items() if CODE.search(f) and not TEST.search(f) for x in xs
             for m in re.findall(r"[\"'/]([A-Za-z][A-Za-z0-9_]*(?:[-.][A-Za-z0-9_]+)*\.(?:jsonl?|parquet|csv|lock))[\"']", x)}
    old = "\n".join(x for xs in ch["removed"].values() for x in xs)
    for n in sorted(names):
        if n not in old and not _known_name(n) and Path(n).stem not in app_words:
            say.append(f"a new data file, {n}: does Ananta read it (then the fact map, jarvis/india/factmap.py, finds its reader), or is it internal (then "
                       "write it there with its reason)?")
    return stop, say


def _known_name(name: str) -> bool:
    """A data file that code already names somewhere is not new."""
    for home in HOMES.values():
        if subprocess.run(["git", "-C", str(APP), "grep", "-q", "-F", "-e", name, home, "--", "*.py", "*.sh"], capture_output=True, timeout=40, env=clean_env()).returncode == 0:
            return True
    return False


# ------------------------------------------------------------------------------------------------ the questions the pattern book asks
def fits(p: dict, ch: dict) -> int:
    """How strongly a kind of mistake fits a change: the lines and files that its marks (patterns_v1.json, "fits") are found in."""
    f, n = p.get("fits") or {}, 0
    code = [x for x in ch["files"] if CODE.search(x) and not TEST.search(x)]
    if f.get("new"):
        n += 2 * sum(1 for x in ch["new"] if re.search(f["new"], x))
    if f.get("files"):
        n += 2 * sum(1 for x in code if re.search(f["files"], x))
    for k in ("added", "removed"):
        if f.get(k):
            n += sum(1 for x in code for y in ch[k].get(x, []) if not y.lstrip().startswith("#") and re.search(f[k], y))
    if f.get("many_removed") and sum(len(ch["removed"].get(x, [])) for x in code) >= f["many_removed"]:
        n += 2
    return n


def questions(ch: dict, book: dict, seen: dict[str, list[int]] | None = None, most: int = 3) -> list[str]:
    """At most three questions, of the kinds of mistake this change looks most like, each with how often it was met and its last case."""
    rows = []
    for p in book["patterns"]:
        if p.get("ask") and (n := fits(p, ch)):
            rows.append((min(n, 6) * float(p.get("weight") or 1), len(rows), p))
    out = []
    for _, _, p in sorted(rows, key=lambda r: (-r[0], r[1]))[:most]:
        met = sorted({*p["cases"], *((seen or {}).get(p["id"]) or [])})
        out.append(f"{p['ask']} ({p['id']}, {p['name'].lower()}; met {len(met)} times; last: {p.get('last') or 'flag ' + str(met[-1])})")
    return out


def nobody_calls(ch: dict, tree: str, cwd: Path, env: dict) -> list[str]:
    """New functions that nothing but a test calls (built but not connected, the kind of flags 510 and 339)."""
    out = []
    for f, xs in ch["added"].items():
        if not f.endswith(".py") or TEST.search(f):
            continue
        for x in xs:
            m = re.match(r"(?:async )?def ([a-z]\w{3,})\(", x)
            if m and f"def {m.group(1)}(" not in "\n".join(ch["removed"].get(f, [])):
                used = subprocess.run(["git", "-C", str(cwd), "grep", "-h", "-w", "-e", m.group(1), tree, "--", "*.py", ":!tests"], capture_output=True, text=True, timeout=40, env=env)
                if sum(1 for y in used.stdout.splitlines() if not re.search(rf"def {m.group(1)}\(", y) and not y.lstrip().startswith("#")) == 0:
                    out.append(f"{m.group(1)} ({f})")
    return out[:6]


# ------------------------------------------------------------------------------------------------ the answers
def look_file(path: str, todo: list[dict]) -> tuple[list[str], bool]:
    """Who else changes this file: unfinished pieces, and whoever changed it within a day."""
    homes = [s for s, b in HOMES.items() if git("ls-tree", "--name-only", b, "--", path)]
    if not homes and not any(path in p["files"] for p in todo):
        raise RuntimeError(f"no file {path} in the app or in the records: name it as its own folder does")
    out, other = [], False
    for p in sorted(todo, key=lambda p: -p["at"]):
        if path in p["files"] and (not homes or p["side"] in homes):
            other = True
            out.append(f"  changed too in {p['name']} ({'not in yet' if p['saved'] else 'NOT EVEN SAVED THERE YET'}; last work {when(p['at'])})")
    for s in homes:
        t, h, subject, *body = git("log", "-1", "--format=%ct%x02%h%x02%s%x02%B", HOMES[s], "--", path).split("\x02")
        fresh = time.time() - int(t) < RECENT
        chat = re.search(r"Claude-Session:\s*(\S+)", body[0] if body else "")
        other |= fresh
        out.append(f"  last changed in the {s} {when(int(t))} ({h}, {subject[:90]})" + (f"; chat {chat.group(1).rstrip('/')[-8:]}" if chat else "")
                   + (": less than a day ago, so that chat may still count on it" if fresh else ""))
    return out, other


def look_job(n: int, rows: dict[int, dict]) -> tuple[list[str], bool]:
    r = rows.get(n)
    if r is None:
        raise RuntimeError(f"no flag {n} on the list")
    who, over = hand(r), r["status"] in ("DONE", "WONT")
    return [f"flag {n}: {'closed' if over else 'due ' + (r['due'] or 'no day')}; {'IN HAND: ' + hand_words(who) if who and not over else 'nobody has it'}; last moved {when(r['at'])}",
            f"  {r['line'][:200]}"], bool(who) and not over


def look_change(top: Path, session: str = "") -> tuple[list[str], bool]:
    """Everything before a side copy's work goes in. session: the chat that asks; what it changed itself today is left out."""
    side = side_of(top)
    if side is None:
        raise RuntimeError(f"{top} is neither the records nor the app")
    book, out, other = json.loads(BOOK.read_text()), [], False
    with Trial() as t:
        mine = t.snapshot(top)
        env = t.env()
        base = git("merge-base", git("rev-parse", "HEAD", cwd=top), HOMES[side], cwd=top)
        ch = parse_diff(git("diff", "-U0", "--no-color", "--no-renames", base, mine, cwd=top, env=env))
        if not ch["files"]:
            return [f"{top.name}: nothing is changed there against {HOMES[side]}"], False
        out.append(f"{top.name}: {len(ch['files'])} files changed against {HOMES[side]} ({len(ch['new'])} new)")
        out.append(f"  with {HOMES[side]} as it stands now: {fit_words(t.clash(mine, HOMES[side]))}")
        head = git("rev-parse", "HEAD", cwd=top)
        for p in sorted(pieces(), key=lambda p: -p["at"]):
            both = sorted(p["files"] & set(ch["files"]))
            if p["side"] != side or not both or p.get("path") == top or p["commit"] == head or p["folder"] == top.name:
                continue
            other = True
            theirs = p["commit"] or t.snapshot(p["path"])
            out.append(f"  {p['name']} changes {', '.join(both[:6])}{f' and {len(both) - 6} more' if len(both) > 6 else ''} too: {fit_words(t.clash(mine, theirs))}")
        for f in (x for x in ch["files"] if x not in ch["new"] and CODE.search(x)):
            last = git("log", "-1", "--format=%ct%x02%h%x02%s%x02%(trailers:key=Claude-Session,valueonly)", HOMES[side], "--", f)
            at, h, subject, chat = last.split("\x02") if last else ("0", "", "", "")
            if time.time() - int(at) < RECENT and not (session and chat_id(session) == chat_id(chat)):
                other = True
                out.append(f"  {f} went in {when(int(at))} ({h}, {subject[:80]}): that chat may still count on it")
        read = lambda f: git("show", f"{mine}:{f}", cwd=top, env=env)              # noqa: E731
        stop, say = not_told(ch, side, read)
        lonely = nobody_calls(ch, mine, top, env)
    out.append("STILL TO BE TOLD: " + ("nothing" if not stop + say else "") + "".join(f"\n  - {x}" for x in stop + say))
    if lonely:
        out.append(f"NOBODY CALLS YET: {', '.join(lonely)}")
    try:
        rows = jobs()
        seen = collections.defaultdict(list)
        for r in rows.values():
            if r["mistake"] and r["mistake"] != "none":
                seen[r["mistake"]].append(r["flag"])
    except Exception as e:  # noqa: BLE001  the questions are still asked
        seen = {}
        out.append(f"the open list could not be read, so the repeats are the book's own ({type(e).__name__})")
    if ask := questions(ch, book, seen):
        out.append("BEFORE IT GOES IN, ASK:" + "".join(f"\n  {i}. {x}" for i, x in enumerate(ask, 1)))
    out.append("And: what did you find beside it? Each thing ends today repaired, on the list with a day and its kind, or decided against with the reason.")
    return out, other or bool(stop)


def look_all() -> tuple[list[str], bool]:
    rows, todo = jobs(), pieces()
    held = [(r["flag"], hand_words(who), r["at"]) for r in rows.values() if r["status"] not in ("DONE", "WONT") and (who := hand(r))]
    out = [f"JOBS IN HAND ({len(held)})" + "".join(f"\n  flag {n}: {who}; last moved {when(t)}" for n, who, t in sorted(held)),
           f"UNFINISHED PIECES ({len(todo)})" + "".join(f"\n  {p['side']:8s} {p['name']}: {len(p['files'])} files, last work {when(p['at'])}"
                                                        + ("" if p["saved"] else ", not even saved there yet") for p in sorted(todo, key=lambda p: -p["at"]))]
    by = collections.defaultdict(list)
    for p in todo:
        for f in p["files"]:
            by[(p["side"], f)].append(p["name"])
    shared = {k: v for k, v in by.items() if len(v) > 1}
    out.append(f"THE SAME FILE IN TWO OF THEM ({len(shared)})" + "".join(f"\n  {f}: {', '.join(v)}" for (_, f), v in sorted(shared.items(), key=lambda z: -len(z[1]))))
    return out, bool(held or shared)


def main(args: list[str]) -> int:
    other = False
    try:
        if not args:
            lines, other = look_all()
            print("\n".join(lines))
            return 1 if other else 0
        if args[0] == "change":
            me = args[args.index("--session") + 1] if "--session" in args[:-1] else ""
            named = [x for x in args[1:] if not x.startswith("--") and x != me]
            top = Path(git("rev-parse", "--show-toplevel", cwd=Path(named[0]).expanduser() if named else Path.cwd()))
            lines, other = look_change(top, me)
            print("\n".join(lines))
            return 1 if other else 0
        rows = jobs() if any(a.lstrip("#").isdigit() for a in args) else {}
        todo = pieces() if any(not a.lstrip("#").isdigit() for a in args) else []
        for a in args:
            lines, hit = look_job(int(a.lstrip("#")), rows) if a.lstrip("#").isdigit() else look_file(a, todo)
            other |= hit
            if not a.lstrip("#").isdigit():
                print(a + ("" if hit else ": nobody else is on it"))
            print("\n".join(lines))
    except Exception as e:  # noqa: BLE001  a look that failed must never read as "nobody"
        print(f"LOOK FIRST: NOT DONE, {type(e).__name__}: {str(e)[:200]}")
        return 2
    return 1 if other else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
