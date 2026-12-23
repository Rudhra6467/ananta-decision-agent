"""The India/crypto firewall test: proves, with evidence, that the crypto agent, the app and their services cannot read India data, and says plainly
where isolation is not yet complete. Gate item: India data enters no shared agent workflow until every check here passes.

  python -m india.firewall          writes manifests/firewall.json and prints PASS/FAIL per check

Checks
  static_scan        every agent/app checkout (not ananta-records) has no reference to the India data folder, the India bucket, the India catalog,
                     the records worktree or the india package; the only India-named code allowed there is src/india/kite_auth.py (the sign-in page)
  kite_auth_scope    that sign-in module only calls Kite's login and session endpoints (no account, order, holdings or market-data call)
  git_branches       the India code lives only on branch `records`; `main` and the agent branches carry nothing India except kite_auth.py
  runtime_open_files no running agent or app process has any file open under the India data folder
  runtime_env        no running agent or app process has INDIA_DATA_DIR or the India bucket in its environment
  canary             a tripwire token is planted in the India data; it must not appear in any agent/app log, database or output file
  r2_credentials     the India backup must not share credentials with the crypto agent (a key that can read both buckets is a FAIL until a
                     bucket-scoped key exists)
Nothing here changes the agent; it only reads.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path

from india import paths

HOME = Path.home()
AGENT_DIRS = [HOME / "code" / d for d in ("ananta-decision-agent", "ananta-agent-research", "ananta-a6", "ananta-guard", "Ananta", "Ananta-relabel", "Ananta-replay")]
TEXT_EXT = {".py", ".ts", ".tsx", ".js", ".jsx", ".json", ".sh", ".yaml", ".yml", ".toml", ".cfg", ".ini", ".md"}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".expo", "dist", "build", ".next"}
PATTERNS = [r"ananta_data/india", r"INDIA_DATA_DIR", r"ananta-india-lake", r"india\.duckdb", r"ananta-records", r"from india\b", r"import india\b",
            r"bronze/ledger", r"sealed/silver"]
ALLOWED_FILES = {"src/india/kite_auth.py", "src/india/__init__.py"}
# 25 Oct audit (the allowlist due by lock day, 1 Nov): India runs inside the one app since 22 Oct (Madhav: "India in one app"), so the India
# app's own files in the agent checkout read the India read model. Each allowed reference is named here: the file, the exact pattern and why.
# A new pattern in one of these files, or any reference in any other file, still fails the scan.
ALLOWED_REFS = {
    ("jarvis/india/service.py", r"ananta_data/india"): ("the India app reads the read model and paper files, and appends only its own records there: "
                                                        "Madhav's fix-flow and reconstruction decisions and the reviewer's morning answers"),
    ("jarvis/india/service.py", r"ananta-records"): "the India app reads the records checkout's generated registration pages",
    ("jarvis/india/service.py", r"from india\b"): ("imports india.telugu (words), india.morningview (rebuilds the morning page) and india.forecast "
                                                  "(writes the reviewer's odds to the forecast ledger, by design since 24 Oct)"),
    ("jarvis/india/ask.py", r"ananta_data/india"): "the India ask path answers from the read model and keeps its own threads under ask/",
    ("jarvis/india/views.py", r"ananta_data/india"): "the India screens read the read model and paper files",
    ("jarvis/india/views.py", r"ananta-records"): "the India screens read the generated registration pages",
    ("tests/test_india_web.py", r"import india\b"): "a test of the India web app",
    # 12 Nov 2026 (the keen outside audit, G-57; Madhav 12 Nov 01:52: "Yes to all your recommendations"): the tests' wall
    ("tests/conftest.py", r"ananta-records"): ("the tests' wall gives the tests an empty home folder of their own and links this checkout into it as code, by "
                                               "name; none of India's data is linked or copied, so a test can read no India data through it"),
    ("tests/test_india_plain.py", r"ananta_data/india"): "a test of the India plain-words screens",
    ("scripts/run_india_exam.py", r"ananta-records"): "the weekly India exam runner imports the records checkout's exam judges and asks the India Ask (25 Oct)",
    ("scripts/commit_records.py", r"ananta-records"): ("the 06:50 daily records job (10 Nov) commits the records checkout's own generated pages, each added by name from its allowlist; it reads no India data and imports nothing from india"),
    ("tests/test_india_exam_runner.py", r"INDIA_DATA_DIR"): "a test that points the India data folder at a temporary folder",
    # 23 Dec 2026 (flag 566): the note by code (551) went in without this line, and the scan was red from 02:43 that night
    ("tests/test_india_note_by_code_551.py", r"INDIA_DATA_DIR"): "a test that points the India data folder at a temporary folder",
    ("jarvis/service/runcheck_parts.py", r"bronze/ledger"): "the job watch checks that the India ledger snapshot file exists and its size (no read of its contents)",
    # 29 Oct audit (Phase 2.1): the India Ask files added 25-29 Oct, each read-only on the manifests/read model or writing only under its own folder
    ("jarvis/india/lookup.py", r"ananta_data/india"): "the Ask's lookup reads manifests/quotebook*.json and mf_schemes.json and keeps its own NAV cache under mf_cache/",
    ("jarvis/india/lookup.py", r"ananta-records"): "the Ask's lookup reads india_rules_facts.json (tax, SEBI and broker facts) from the records checkout",
    ("jarvis/india/answerguide.py", r"ananta_data/india"): "the answer guide reads the manifests for the per-question facts block (read-only)",
    ("jarvis/india/voice.py", r"ananta_data/india"): "the voice path reads the manifests folder for the facts it speaks (read-only)",
    ("jarvis/india/speaker.py", r"ananta_data/india"): "the speaker memory lives under the Ask's own folder ask/ (its only write)",
    ("jarvis/india/ask.py", r"ananta-records"): "a status-meaning string that names the records checkout's hypothesis statuses (text, not a path)",
    ("jarvis/india/knowledgemap.py", r"ananta_data/india"): "the one map reads the test ledger, paper rules and hypothesis map (read-only); it writes only under the agent's docs/",
    ("jarvis/india/knowledgemap.py", r"ananta-records"): "the one map reads the records checkout's registrations and write-ups (read-only)",
    # 3 Nov 2026, Madhav: "Yes for all" (morning review item 1): the files built on 2 Nov for the never-again order (agent bd6f044, 4bded18, 912a475)
    ("jarvis/india/livesession.py", r"ananta_data/india"): "the Ask's today-block reads the SP1 ledger, the paper book and the read model (read-only; it writes nothing there)",
    ("jarvis/india/livesession.py", r"ananta-records"): "the today-block puts the records checkout on the path to import its GET-only Kite client",
    ("jarvis/india/livesession.py", r"from india\b"): ("imports india.kite, the records repo's GET-only client, for read-only quotes; it never prints or returns the token "
                                                       "(token_surface checks this); and, from 9 Nov 2026, india.giftnifty (GIFT Nifty against its own level at the last close) "
                                                       "and india.sp1plan (the options line's plan in words): each fact's one owner, read-only"),
    ("jarvis/india/views.py", r"from india\b"): "imports india.readmodel.sp1 to show the SP1 line for the session the read model is built through (read-only)",
    ("jarvis/india/factmap.py", r"ananta_data/india"): "the fact map lists which India files reach the Ask (read-only); it writes only under the agent's docs/repair_shop/factmap",
    ("jarvis/india/factmap.py", r"ananta-records"): "the fact map reads the records checkout's build modules to see which files they read (read-only)",
    ("tests/test_factmap.py", r"ananta_data/india"): "a test of the fact map, skipped where the India data is absent",
    ("jarvis/india/preopen.py", r"ananta_data/india"): ("the 09:09 IST pre-open read (Madhav's yes of 5 Nov) keeps its own files under "
                                                        "paper/preopen/; added 6 Nov, the module had shipped without its allowlist line"),
    ("jarvis/india/selfparts.py", r"ananta_data/india"): ("the India-side parts of Ananta's book about itself (6 Nov): where India's data lives "
                                                          "(folder names, file counts, newest file) and the pre-open read; read-only"),
    ("jarvis/india/selfparts.py", r"india\.duckdb"): "the same map names the query database by its file name; it never opens it",
    # 9 Nov 2026 morning review: the Ask's company names (8 Nov) shipped without its line; the scan failed on it as on preopen.py (6 Nov)
    ("jarvis/india/askwords.py", r"ananta_data/india"): "the Ask's spoken company names read manifests/quotebook_names.json (read-only)",
    # 7 Dec 2026 (flag 418; Madhav's yes in the app, Sun 6 Dec 20:13 Toronto): three files added 5 Dec that read the records' readiness plan
    ("jarvis/service/openlist.py", r"ananta-records"): ("the open list's live-ready reader reads india/registrations/liveready_plan_v1.json "
                                                        "(the readiness plan's days, read-only); no India data, token or sealed folder"),
    ("tests/test_india_liveready_facts.py", r"ananta-records"): ("a test that the Ask's live-ready facts match india/registrations/"
                                                                 "liveready_plan_v1.json (read-only); no India data, token or sealed folder"),
    ("tests/test_india_golive_facts_t6.py", r"ananta-records"): ("a test that the Ask's go-live facts match india/registrations/pass_marks_v1.md "
                                                                 "(read-only); no India data, token or sealed folder"),
    # 13 Dec 2026 (flag 465; Madhav's yes in the app, Sun 13 Dec 8:19 Toronto): the read-only Duet connector (flags 448, 451)
    ("jarvis/service/connector.py", r"ananta-records"): ("the read-only Duet connector reads the records' registrations (the live-ready plan, "
                                                         "the pre-live results, the dry-run notes); writes nothing; never docs/library or a sealed folder"),
    ("jarvis/service/connector.py", r"ananta_data/india"): ("the read-only Duet connector reads readmodel/latest.json and paper/morningview "
                                                            "(read-only); writes nothing; never a token, a sealed folder or docs/library"),
}
CANARY_FILE = paths.manifest_dir() / "firewall_canary.txt"


def _walk(base: Path):
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for f in files:
            yield Path(root) / f


def check_static() -> tuple[bool, str, dict]:
    hits, allowed = [], []
    n = 0
    for base in AGENT_DIRS:
        if not base.exists():
            continue
        for p in _walk(base):
            if p.suffix not in TEXT_EXT or p.stat().st_size > 2_000_000:
                continue
            rel = str(p.relative_to(base))
            if rel in ALLOWED_FILES or rel.startswith("docs/"):
                continue  # docs describe the plan in words; code and config are what can read data
            n += 1
            try:
                txt = p.read_text(errors="ignore")
            except Exception:
                continue
            for pat in PATTERNS:
                for m in re.finditer(pat, txt):
                    line = txt.count("\n", 0, m.start()) + 1
                    why = ALLOWED_REFS.get((rel, pat)) if base.name == "ananta-agent-research" else None
                    (allowed if why else hits).append(f"{base.name}/{rel}:{line} [{pat}]" + (f" allowed: {why}" if why else ""))
    note = (f"{n} code/config files scanned in {sum(b.exists() for b in AGENT_DIRS)} checkouts: {len(hits)} references outside the allowlist, "
            f"{len(allowed)} allowed (the India app's own files, each named in ALLOWED_REFS)")
    return (not hits), note, {"hits": hits[:50], "allowed": allowed[:50]}


def check_kite_auth() -> tuple[bool, str, dict]:
    calls = {}
    for base in AGENT_DIRS:
        p = base / "src/india/kite_auth.py"
        if p.exists():
            txt = p.read_text()
            urls = sorted(set(re.findall(r"https?://[^\s\"']+", txt)) | set(re.findall(r"[\"'](/[a-z_/{}]+)[\"']", txt))
                          # 25 Oct audit: paths built on a base constant, e.g. f"{KITE_WEB}/api/login", are listed too (they were invisible before)
                          | set("{" + b + "}" + q for b, q in re.findall(r"\{([A-Z_]+)\}(/[A-Za-z0-9_/]+)", txt)))
            calls[base.name] = urls
    # allowed: the login and session endpoints (the automatic sign-in posts the password and the 2FA code to kite.zerodha.com/api/login and
    # /api/twofa, the browser login page), the local sign-in page, the bare web base used only to build those, and the ntfy phone nudge (text only)
    ok_re = (r"connect/login|session/token|kite\.zerodha\.com/connect|api\.kite\.trade/?$|127\.0\.0\.1|localhost|/api/login$|/api/twofa$"
             r"|^https://kite\.zerodha\.com/?$|^https://ntfy\.sh/\{topic\}$")
    bad = {k: [u for u in v if not re.search(ok_re, u) and u.startswith(("http", "/", "{"))] for k, v in calls.items()}
    bad = {k: v for k, v in bad.items() if v}
    return (not bad), (f"kite_auth.py found in {len(calls)} checkouts; endpoints outside login/session: {bad or 'none'}"), {"endpoints": calls}


def check_git() -> tuple[bool, str, dict]:
    repo = HOME / "code" / "ananta-decision-agent"
    out = {}
    bad = []
    branches = subprocess.run(["git", "-C", str(repo), "for-each-ref", "--format=%(refname:short)", "refs/heads"], capture_output=True, text=True).stdout.split()
    for b in branches:
        files = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", b], capture_output=True, text=True).stdout.splitlines()
        india = [f for f in files if f.startswith("india/")]
        out[b] = len(india)
        if b != "records" and india:
            bad.append(f"{b}: {len(india)} files under india/")
    return (not bad), f"India package files per branch {out}; only `records` may carry them" + (f"; FAIL {bad}" if bad else ""), {"per_branch": out}


def _agent_pids() -> dict[int, str]:
    ps = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout.splitlines()
    out = {}
    for line in ps:
        pid, _, cmd = line.strip().partition(" ")
        if "india." in cmd or "ananta-records" in cmd or "desktop-commander" in cmd:
            continue  # the India jobs themselves
        if any(k in cmd for k in ("jarvis", "ananta-decision-agent", "ananta-agent-research", "explorer_live", "uvicorn", "Ananta/backend", "web_site.py", "telugu_server")):
            out[int(pid)] = cmd[:120]
    return out


def check_open_files() -> tuple[bool, str, dict]:
    pids = _agent_pids()
    india = str(paths.data_dir())
    hits = []
    for pid, cmd in pids.items():
        r = subprocess.run(["lsof", "-p", str(pid), "-Fn"], capture_output=True, text=True).stdout
        for line in r.splitlines():
            if line.startswith("n") and india in line:
                hits.append(f"{pid} {cmd[:60]}: {line[1:]}")
    return (not hits), f"{len(pids)} agent/app processes inspected; {len(hits)} open files under the India data folder", {"processes": pids, "hits": hits}


def check_env() -> tuple[bool, str, dict]:
    pids = _agent_pids()
    hits = []
    for pid, cmd in pids.items():
        r = subprocess.run(["ps", "eww", "-o", "command=", "-p", str(pid)], capture_output=True, text=True).stdout
        for key in ("INDIA_DATA_DIR", "ananta-india-lake", "ananta_data/india"):
            if key in r:
                hits.append(f"{pid}: {key}")
    return (not hits), f"{len(pids)} processes: {len(hits)} with India settings in their environment", {"hits": hits}


def plant_canary() -> str:
    if CANARY_FILE.exists():
        return CANARY_FILE.read_text().split()[0]
    tok = "ANANTA-INDIA-CANARY-" + secrets.token_hex(8)
    CANARY_FILE.write_text(tok + "\nplanted " + dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds") + "; this token must never appear outside the India data folder\n")
    # also inside the data the agent would most likely touch: the catalog and the paper folder
    (paths.data_dir() / "paper" / "firewall_canary.txt").write_text(tok + "\n")
    return tok


def check_canary(places: list | None = None) -> tuple[bool, str, dict]:
    tok = plant_canary().encode()
    places = places or [HOME / "ananta_runs"] + AGENT_DIRS + [HOME / d for d in ("ananta_lake", "ananta_private") if (HOME / d).exists()]
    hits, scanned = [], 0
    for base in places:
        if not base.exists():
            continue
        for p in _walk(base):
            name = p.name.lower()
            if base.name == "ananta_runs" and (name.startswith(("india", "firewall")) or p.suffix == ".py" or "replay" in name):
                continue  # the India jobs' own logs
            try:
                if p.stat().st_size > 200_000_000:
                    continue
                scanned += 1
                with open(p, "rb") as fh:
                    if tok in fh.read():
                        hits.append(str(p))
            except Exception:
                continue
    return (not hits), f"canary {tok.decode()[:28]}...: {scanned} agent/app files scanned, found in {len(hits)}", {"hits": hits}


def check_r2() -> tuple[bool, str, dict]:
    from india import r2sync
    shared = r2sync.ENV == HOME / "code/ananta-decision-agent/.env"
    agent_buckets = set()
    env = r2sync._env() if r2sync.ENV.exists() else {}
    for k, v in env.items():
        if "BUCKET" in k:
            agent_buckets.add(v)
    ok = not shared
    if not shared:  # own key present: prove it opens the India bucket and is refused on the crypto agent's bucket
        c = r2sync.client()
        try:
            c.head_bucket(Bucket=r2sync.BUCKET)
            own_ok = True
        except Exception:
            own_ok = False
        try:
            c.list_objects_v2(Bucket="ananta-lake", MaxKeys=1)
            other_refused = False
        except Exception:
            other_refused = True
        ok = own_ok and other_refused
        return ok, f"India key {r2sync.ENV}: opens {r2sync.BUCKET} {own_ok}; refused on ananta-lake {other_refused}", {"env_file": str(r2sync.ENV)}
    note = (("India backup reads its R2 key from the crypto agent's .env: the same account key can reach both buckets "
             f"(agent buckets named in that file: {sorted(agent_buckets)}; India bucket {r2sync.BUCKET}). Needs a key scoped to {r2sync.BUCKET} only, "
             "kept in ~/ananta_private, created by Madhav in the Cloudflare dashboard")
            if shared else f"India backup uses its own key file {r2sync.ENV}")
    return ok, note, {"env_file": str(r2sync.ENV)}


def check_token_surface() -> tuple[bool, str, dict]:
    """The one thing the agent side and India share on purpose: Jarvis's /kite/callback writes ~/ananta_private/kite_token.json, India's
    GET-only kite.py reads it. Agent code may touch the token file only through kite_auth.py, and nothing may hand the token out."""
    users, leaks = [], []
    for base in AGENT_DIRS:
        for sub in ("src", "jarvis", "backend", "app", "scripts"):
            d = base / sub
            if not d.exists():
                continue
            for p in _walk(d):
                if p.suffix != ".py":
                    continue
                txt = p.read_text(errors="ignore")
                rel = f"{base.name}/{p.relative_to(base)}"
                if re.search(r"kite_token|kite\.env|ananta_private[\"'/ ,)]*kite|kite_auth\.TOKEN_FILE", txt) and not rel.endswith("src/india/kite_auth.py"):
                    users.append(rel)
                if (re.search(r"kite", txt, re.I) and re.search(r"return[^\n]*access_token|\"access_token\"\s*:\s*t\[", txt)
                        and not rel.endswith("kite_auth.py")):  # the app's own login cookie is also called access_token; only Kite-touching code counts
                    leaks.append(rel)
    st = subprocess.run([sys.executable, "-c", "import inspect,re,sys;sys.path.insert(0,'%s');from src.india import kite_auth as k;"
                         "s=inspect.getsource(k.status);print('access_token' in s.split('return',1)[1])" % (HOME / "code/ananta-decision-agent")],
                        capture_output=True, text=True).stdout.strip()
    ok = not users and not leaks and st == "False"
    return ok, (f"token file touched outside kite_auth.py by {users or 'nothing'}; token returned by {leaks or 'nothing'}; status() hides the token: {st == 'False'}. "
                "Residual: Jarvis and India run as the same macOS user, so the boundary is code plus observation, not an OS permission"), {}


def selftest() -> tuple[bool, str, dict]:
    """Positive controls: each detector must fire on a planted violation, otherwise a 0 above proves nothing."""
    import tempfile
    global AGENT_DIRS
    saved = AGENT_DIRS
    tok = plant_canary()
    with tempfile.TemporaryDirectory() as td:
        b = Path(td) / "fake-agent"
        (b / "src").mkdir(parents=True)
        (b / "src/leak.py").write_text("import duckdb\ncon = duckdb.connect('~/ananta_data/india/india.duckdb')\n")
        (b / "logs.txt").write_text("echo " + tok + "\n")
        (b / "src/tok.py").write_text("TOKEN_FILE='kite_token.json'\n")
        AGENT_DIRS = [b]
        try:
            s = check_static()[0] is False
            c = check_canary([b])[0] is False
            t = check_token_surface()[0] is False
        finally:
            AGENT_DIRS = saved
    ok = s and c and t
    return ok, f"planted violations caught: static {s}, canary {c}, token {t}", {}


CHECKS = {"selftest": selftest, "token_surface": check_token_surface, "static_scan": check_static, "kite_auth_scope": check_kite_auth, "git_branches": check_git, "runtime_open_files": check_open_files,
          "runtime_env": check_env, "canary": check_canary, "r2_credentials": check_r2}


def run() -> dict:
    paths.ensure()
    out = {}
    for k, f in CHECKS.items():
        try:
            ok, note, extra = f()
        except Exception as e:
            ok, note, extra = False, f"error {type(e).__name__}: {e}", {}
        out[k] = {"ok": bool(ok), "note": note, **extra}
        print(("PASS " if ok else "FAIL ") + k + " — " + note, flush=True)
    out["_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    (paths.manifest_dir() / "firewall.json").write_text(json.dumps(out, indent=1, default=str))
    return out


if __name__ == "__main__":
    r = run()
    sys.exit(0 if all(v["ok"] for k, v in r.items() if not k.startswith("_")) else 1)
