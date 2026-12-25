"""The morning hunt for mistakes of a kind we have already met (Madhav, 20 Dec 2026: "we keep finding similar and same simple patterns of things
again and again ... keep a check and fix it before hand. Like attack it before it attacks us. Like a good driver who knows his car").

The kinds, their past cases and the limits live in india/registrations/patterns_v1.json. This reads only, and speaks only of what it finds:
each line names its pattern. Something an open item already covers is said as known, with its flag; when that item closes while the thing is
still there, the line turns into a finding by itself, so an item can never be closed over a fault this can see.

    python3 scripts/pattern_check.py      exit 0: nothing new; 1: something to look at; 2: it could not read (never a pass)

It also reads Ananta's own alarms (23 Dec 2026): that morning it said "0 to look at" while two of them had been red since the night. An alarm is known
when an open item carries its name, "[alarm: firewall static_scan]", in its words or its note.

What it cannot do: it hunts for the kinds written down. A new kind of mistake goes into the pattern book the day it is found."""
from __future__ import annotations

import ast
import datetime as dt
import json
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commit_check  # noqa: E402
import look_first as L  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REG = ROOT / "india" / "registrations"
APP = Path.home() / "code" / "ananta-agent-research"
DATA = Path.home() / "ananta_data" / "india"
ENV_RUN = Path.home() / "ananta_runs" / "svc_env_run.py"
REHEARSAL = Path.home() / "ananta_live" / "india_rehearsal"
LAKE_PY = Path.home() / "ananta_venvs" / "lake" / "bin" / "python"   # the records' own python: India's modules need its packages        # the rehearsal nights (flag 522), one folder per Indian day
CLOSED = ("DONE", "WONT")
DAY = r"(?:\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)|(?:early|late|mid)[- ](?:January|February|March|April))"
AIM = re.compile(rf"(?:go(?:ing)? live|live day|live money|live-ready read|live date)[^.]{{0,80}}\b{DAY}|\b{DAY}\b[^.]{{0,40}}(?:is an aim|the live day|live money)", re.I)
LIVE_REF = "origin/live-path"
# what the app itself says, read through its own code in the service's environment (the same functions the app and Claude are served by)
SAID = """
import json
from jarvis.service import connector, core, openlist, requests_log
from jarvis.india import ask
j = core.from_env()
rows = [{'flag': r['num'] - 81, 'status': r['status'], 'kind': r.get('waits'), 'line': r.get('line') or '', 'text': r['text'][:400], 'note': r.get('note') or '',
         'closed_by': r.get('closed_by') or '', 'updated': r.get('updated_t') or 0, 'opened': r.get('t') or 0, 'due': r.get('due') or '',
         'held': r.get('held') or '', 'mistake': r.get('mistake') or '', 'whole': r['text']} for r in requests_log._select(j)]
try:
    answers = [list(x) for x in j.db.execute('SELECT t, key, answer FROM owner_answers').fetchall()]
except Exception:
    answers = []
try:
    import importlib.util, pathlib
    from jarvis.india import plain, views
    spec = importlib.util.spec_from_file_location('mv', pathlib.Path(connector.__file__).parents[2] / 'scripts' / 'india_morningview.py')
    mv = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mv)
    f = json.loads((views.DATA / 'paper' / 'morningview' / 'latest.json').read_text())
    own = [plain.text(mv.note_by_code(f)), plain.text(mv.note_by_code(f, late=True))]          # late: written again on purpose after India's open
    note = {'session': f.get('session'), 'words': f.get('words') or '', 'own': own, 'wrong': mv.note_problems(f.get('words') or '', f)}
except Exception as e:
    note = {'error': type(e).__name__}
w = connector.what_needs_me({})['open_list']
g = connector.golive_checklist({})
prelive = connector.records() / 'india' / 'registrations' / 'prelive'
lost = {}
for n, t in connector.TOOLS.items():
    if n != 'read_record':
        try:
            lost[n] = connector.lost_in_the_cut(t['fn']({}))
        except Exception as e:
            lost[n] = ['it failed: ' + type(e).__name__]
print('SAID' + json.dumps({'rows': rows, 'answers': answers, 'note': note, 'shown': len(w['you']) + len(w['work']) + len(w['dated']),
      'held': sum(1 for r in openlist._board(j, j.now()) + openlist._due(j) if r['kind'] != 'PARKED'),
      'lost': lost, 'read': (g.get('latest_read') or {}).get('source', ''), 'claude_tests': sorted(connector._prelive_tests()['failed']),
      'ananta_tests': sorted(ask.latest_tests(prelive)['failed'])}))
"""


def hand_written_days(sources: dict[str, str]) -> list[str]:
    """P1: a day or an aim for going live written by hand in a sentence the app says. Docstrings and comments are the record, not speech."""
    out = []
    for name, src in sorted(sources.items()):
        tree = ast.parse(src)
        docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs and (m := AIM.search(n.value)):
                out.append(f"{name}:{n.lineno} says a go-live day by hand: \"{' '.join(m.group(0).split())[:90]}\"; read it from the plan")
    return out


FIXED_TORONTO = re.compile(r"timedelta\(\s*hours\s*=\s*-\s*[45]\s*\)")


def fixed_clocks(sources: dict[str, str]) -> list[str]:
    """P1 (flag 559, 22 Dec 2026): Toronto's clock written by hand as one fixed offset. jarvis/india/views.py fixed it at UTC-4, so every
    India page time was an hour late from 1 Nov (EST, UTC-5). Toronto is read from its own rules (zoneinfo America/Toronto), once."""
    return [f"{name} fixes Toronto's clock at one offset ({m.group(0)}); read it from America/Toronto" for name, src in sorted(sources.items())
            if (m := FIXED_TORONTO.search(src))]


def newest_read(names: list[str]) -> str:
    found = [(m.group(1), n) for n in names if (m := re.fullmatch(r"(?:golive|liveready)_read_(\d{4}-\d{2}-\d{2})\.md", n))]
    return max(found)[1] if found else ""


def one_voice(said: dict, reads: list[str]) -> list[str]:
    """P1: the app, Claude's connector and the files must agree."""
    out = []
    if (want := newest_read(reads)) and not said["read"].endswith(want):
        out.append(f"Claude is handed {said['read'].rsplit('/', 1)[-1] or 'no read'} as the newest go-live read; the newest is {want}")
    if said["claude_tests"] != said["ananta_tests"]:
        out.append(f"Claude is told these tests fail: {', '.join(said['claude_tests'])}; Ananta says {', '.join(said['ananta_tests'])}")
    return out


def closes(view: dict | None, sp1: dict | None) -> list[str]:
    """P1 (flag 528, 21 Dec 2026): the morning note's previous close is the one the options line used (its read of Zerodha's day candle
    before the open). On 21 Dec the note said 25,808.10 (the last trade in the daily file) and the line used 25,728.55."""
    n = (((view or {}).get("overnight") or {}).get("india") or {}).get("Nifty") or {}
    o = ((sp1 or {}).get("overnight") or {}).get("NIFTY") or {}
    if n.get("close") is None or o.get("prev_close") is None or str(n.get("date")) != str(o.get("prev_date")):
        return []
    if abs(float(n["close"]) - float(o["prev_close"])) < 0.01:
        return []
    return [f"the morning note of {view.get('session')} gives the {n['date']} Nifty close as {float(n['close']):,.2f}; the options line used "
            f"{float(o['prev_close']):,.2f}"]


NOTE_BY_CODE_FROM = "2026-12-23"     # the first session whose note is Ananta's own lines (flag 551)


def own_words(note: dict | None) -> list[str]:
    """P1 (flag 551, 22 Dec 2026): the morning note on the page is Ananta's own lines, word for word. A model wrote it until 21 Dec: a made-up line on
    31 of 35 mornings, cut off nine times. The note is composed again here from the facts on file; any other word on the page is a finding."""
    n = note or {}
    if n.get("error") or not n.get("session"):
        return [f"the morning note could not be read beside its facts ({n.get('error') or 'no session on file'})"]
    if n["session"] < NOTE_BY_CODE_FROM:
        return []
    if not n["words"]:
        return [f"the morning note for {n['session']} is empty"]
    out = [f"the morning note for {n['session']}: {x}" for x in n["wrong"]]
    own = [n["own"]] if isinstance(n["own"], str) else n["own"]
    if n["words"].strip() not in [x.strip() for x in own]:
        a = n["words"].split("\n")
        b = own[1 if len(own) > 1 and "written after the open" in a[0] else 0].split("\n")
        first = next((x for x, y in zip(a, b) if x != y), (a if len(a) > len(b) else b)[min(len(a), len(b)):][:1] or "")
        out.append(f"the morning note for {n['session']} is not word for word what its facts say; the first difference: \"{str(first)[:90]}\"")
    return out


def note_closes(view: dict | None, watch: dict | None, later: list[dict] | None = None) -> list[str]:
    """P1 (flag 550, 22 Dec 2026): a close the morning note gives as final is the exchange's official one. After a late sign-in the note took its number from the
    day plan and its mark from the index file: "The fear gauge is at 13.33", and the official close was 13.38. A number said as the day's last trade
    is honest, and a close Zerodha corrects after the note has gone out was right when it was written. later: those corrections, as india.technicals
    says them (close_changes, the one owner of that question). Until 23 Dec this read every change of the record as one, also the official close taking
    the place of the day's last trade, and said of a right note (Tue 22 Dec: 25,562.55) that "the official close is 25,553.70" (557)."""
    v, w, out = view or {}, watch or {}, []
    for name, key, short in (("NIFTY 50", "Nifty", "the Nifty"), ("NIFTY BANK", "Bank Nifty", "Bank Nifty"), ("INDIA VIX", "fear gauge", "the fear gauge")):
        said = ((v.get("overnight") or {}).get("india") or {}).get(key) or {}
        day, official = str(said.get("date") or ""), ((w.get("closes") or {}).get(name) or {}).get(str(said.get("date") or ""))
        if said.get("close") is None or official is None or said.get("provisional"):
            continue
        since = [c for c in (w.get("changes") if later is None else later) or [] if c.get("index") == name and c.get("date") == day
                 and str(c.get("seen_at")) > str(v.get("built_at"))]
        then = float(since[0]["was"]) if since else float(official)
        if abs(float(said["close"]) - then) >= 0.01:
            d = dt.date.fromisoformat(day)
            out.append(f"the morning note for {v.get('session')} gave {short} at {float(said['close']):,.2f} as {d:%a} {d.day} {d:%b}'s close; the official close is {then:,.2f}")
    return out


def _corrections() -> list[dict]:
    """The closes Zerodha changed after they had been official, read with the records' own python; an error here stops the hunt, never passes."""
    py = LAKE_PY if LAKE_PY.exists() else Path(sys.executable)
    r = subprocess.run([str(py), "-B", "-c", "import json; from india import technicals as t; print('LATER' + json.dumps(t.close_changes(days=6)))"], cwd=ROOT,
                       capture_output=True, text=True, timeout=40)
    line = next((x for x in r.stdout.splitlines() if x.startswith("LATER")), None)
    if line is None:
        raise RuntimeError("the later corrections of a close could not be read: " + (r.stderr.strip().splitlines() or ["no answer"])[-1][:120])
    return json.loads(line[5:])


def _shut() -> set:
    """The exchange's holidays on file (india.dayplan, as every job reads them); an empty set when they can't be read.
    22 Dec 2026: read with the records' own python. The morning run starts this hunt with the system python3, which has no pandas, so
    india.dayplan could not be imported, the list read as empty, and every morning said the holiday list could not be read."""
    py = LAKE_PY if LAKE_PY.exists() else Path(sys.executable)
    r = subprocess.run([str(py), "-c", "from india import dayplan; print('SHUT' + ' '.join(sorted(map(str, dayplan.holidays(refresh=False)))))"],
                       cwd=ROOT, capture_output=True, text=True, timeout=30)
    line = next((x for x in r.stdout.splitlines() if x.startswith("SHUT")), "SHUT")
    return {dt.date.fromisoformat(x) for x in line[4:].split()}


def calendar_readers(day: dt.date) -> list[str]:
    """P9, 23 Dec 2026 (flag 554): every India reader that decides for itself whether a day is a session, driven through the next ten days
    against the one calendar (scripts/calendar_readers.py, with the records' own python). A reader that cannot be driven is said."""
    py = LAKE_PY if LAKE_PY.exists() else Path(sys.executable)
    try:
        r = subprocess.run([str(py), "-B", str(ROOT / "scripts" / "calendar_readers.py"), day.isoformat()], cwd=ROOT, capture_output=True,
                           text=True, timeout=50)
    except Exception as e:  # noqa: BLE001
        return [f"the session readers could not be driven through the next ten days ({type(e).__name__})"]
    lines = r.stdout.splitlines()
    if not any(x.startswith("READERS ") for x in lines):
        return ["the session readers could not be driven through the next ten days: " + ((r.stderr.strip().splitlines() or ["no answer"])[-1])[:160]]
    return [x for x in lines if not x.startswith("READERS ")]


def read_again(watch: dict | None, now: float, shut: set | None = None) -> list[str]:
    """P4 (flag 550, 22 Dec 2026): a day's official index close is on file before the note that uses it (08:30 IST the next day). From 3 Nov to
    21 Dec nobody read it in the evening: the stock book, the note and the scores used the day's last trade, wrong on 14 of 36 evenings, once by 179
    points, and five repairs were made where it showed. watch: manifests/index_close_watch.json, where india.technicals keeps when each
    day's official close was first on file (its is_final decides what is official; this only reads the times). shut: the exchange's holidays; with
    them a session that has no close on file at all is said too (the breaker's C10)."""
    w = watch or {}
    days, t = sorted((w.get("closes") or {}).get("NIFTY 50") or {}), dt.datetime.fromtimestamp(now, IST)
    by = lambda d: dt.datetime.combine(d + dt.timedelta(days=1), dt.time(8, 30), IST)          # noqa: E731
    due = [d for d in map(dt.date.fromisoformat, days) if by(d) <= t]
    if not days:
        return ["no day with an index close is on file"]
    if shut is not None and not shut:
        return ["the exchange's holiday list could not be read, so a session with no close on file would not be seen"]
    if shut:
        s = t.date()
        while by(s) > t or s.weekday() >= 5 or s in shut:
            s -= dt.timedelta(days=1)
        if str(s) > days[-1]:
            d = dt.date.fromisoformat(days[-1])
            return [f"no close of {s:%a} {s.day} {s:%b} is on file, though it was a session: the scores, the stock book and the note went back to {d:%a} {d.day} {d:%b}"]
    if not due:
        return []
    d, out, users = max(due), [], {}
    # each of them asks before it uses a close (technicals.official_first), so the hour the close came says who had to do without
    doors = (("the scores", dt.time(7, 15)), ("the stock book", dt.time(8, 3)), ("the note", dt.time(8, 33)))
    for name, short in (("NIFTY 50", "the Nifty"), ("NIFTY BANK", "Bank Nifty"), ("INDIA VIX", "the fear gauge")):
        at = ((w.get("official") or {}).get(name) or {}).get(str(d))
        late = [who for who, t0 in doors if at is None or dt.datetime.fromisoformat(at) > dt.datetime.combine(d + dt.timedelta(days=1), t0, IST)]
        if late:
            out.append(short)
            users.update(dict.fromkeys(late))
    who = [x for x, _ in doors if x in users]
    return [f"the official close of {d:%a} {d.day} {d:%b} was not on file in time for {', '.join(out)}: "
            f"{' and '.join([', '.join(who[:-1]), who[-1]] if len(who) > 1 else who)} used the day's last trade"] if out else []


def gaps(m: dict | None) -> list[str]:
    """P1 (flag 531, 21 Dec 2026): a revised close goes with distances worked out from it. The read model said 25,729 (revised) beside +5.1%
    from the 50-day, which was the first read's 25,808; on 25,729 it is +4.8%."""
    m = m or {}
    old, now, gap = m.get("nifty_close"), m.get("close_final"), m.get("nifty_vs_sma50")
    if not old or not now or gap is None or not m.get("close_revised"):
        return []
    want = f"{100 * (now / (old / (1 + gap) + (now - old) / 50) - 1):+.1f}% from the 50-day"
    if want in str(m.get("words")):
        return []
    return [f"the read model says the {m.get('data_through')} Nifty close as revised ({now:,.2f}) beside a distance from its average that is not "
            f"worked out from it (it should say {want})"]


LAKE = Path.home() / "ananta_venvs" / "lake" / "bin" / "python"
PENDING_DAYS = 5                # a revision this new may still be written by tonight's scoring run (the evening job, 20:42 Toronto)
# the scorecards read again in the records' own environment (pandas and the sealed reader live there, not in this script's python)
SCORES = """
import json, datetime as dt
from india import dailycall, forecast, sealed
fr = [json.loads(x) for x in forecast.LEDGER.read_text().splitlines() if x.strip()] if forecast.LEDGER.exists() else []
fcs = {r['forecast_id']: r for r in fr if r.get('kind') == 'forecast'}
refs = [r for r in forecast.latest_scores(fr) if r in fcs]
fx = []
if refs:
    since = min(fcs[r]['session'] for r in refs)
    ix = sealed.read_index('forecast_score', (dt.date.fromisoformat(since) - dt.timedelta(days=10)).isoformat(), sorted({fcs[r]['subject'] for r in refs}))
    fx = forecast.revisions(fr, ix)
cr = dailycall._rows()
nx = dailycall._nifty() if cr else None
cx = dailycall.revisions(cr, nx) if cr else []
ix_ = [str(d.date()) for d in nx.index] if cr else []
end = lambda d, h: ix_[ix_.index(d) + h] if d in ix_ and ix_.index(d) + h < len(ix_) else d
print('SCORES' + json.dumps({'forecasts': [[fcs[x['ref']]['session'], x['was']['outcome'], x['outcome']] for x in fx],
                             'calls': [[x['data_through'], x['horizon'], x['was']['score'], x['score'], end(x['data_through'], x['horizon'])] for x in cx]}))
"""


def scores(found: dict | None, today: str, err: str | None = None) -> list[str]:
    """P1 (flag 530, 21 Dec 2026): every standing score agrees with the index closes as Zerodha gives them now. On 21 Dec, 30 forecast scores
    and 29 daily-call scores did not (18 Dec's forecasts were right on the first-read close and wrong on the revised one). A day newer than
    PENDING_DAYS is left to tonight's scoring run, so only a revision the scorers failed to write is a finding."""
    if err:
        return [f"the scorecards could not be checked against today's closes: {err}"]
    import datetime as _dt
    edge = (_dt.date.fromisoformat(today) - _dt.timedelta(days=PENDING_DAYS)).isoformat()
    f = [x for x in (found or {}).get("forecasts") or [] if str(x[0]) <= edge]
    # 25 Dec 2026: a call made on 26 Nov and scored at 20 sessions ends on 24 Dec, whose close was revised that night; dated by its start it
    # looked overdue. A score is dated by the session that ends it (its fifth field), so tonight's scoring run still has its days.
    c = [x for x in (found or {}).get("calls") or [] if str(x[4] if len(x) > 4 else x[0]) <= edge]
    out = []
    if f:
        out.append(f"{len(f)} forecast score(s) no longer match the index closes as Zerodha gives them now (first: the forecast for {f[0][0]}, "
                   f"scored {f[0][1]}, now {f[0][2]}); the scoring run's revisions did not write them")
    if c:
        out.append(f"{len(c)} daily-call score(s) no longer match the closes (first: the call on {c[0][0]} at {c[0][1]} session(s), "
                   f"scored {c[0][2]}, now {c[0][3]}); the call's revisions did not write them")
    return out


def _scores_now() -> tuple[dict | None, str | None]:
    try:
        r = subprocess.run([str(LAKE), "-c", SCORES], cwd=ROOT, capture_output=True, text=True, timeout=55)
    except Exception as e:  # noqa: BLE001  said as a finding, never a pass
        return None, f"{type(e).__name__}"
    line = next((x for x in r.stdout.splitlines() if x.startswith("SCORES")), None)
    if line is None:
        return None, (r.stderr.strip().splitlines() or ["no answer"])[-1][:160]
    return json.loads(line[6:]), None


def _words(p: Path) -> str | None:
    try:
        return p.read_text()
    except (OSError, UnicodeDecodeError):
        return None


def _load(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def callers(files: dict[str, str], steps: list[str]) -> list[str]:
    """P2: the live steps nobody runs. files: {path: source} of the live path, without its tests; a rehearsal or a dry run is not a caller."""
    used = set()
    for name, src in files.items():
        if re.search(r"(^|/)(tests|rehearsal|live_dry_run|live_back_run|storm)", name) or name.endswith("india/orders.py"):
            continue
        used |= {c.func.attr for c in ast.walk(ast.parse(src)) if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)}
    return [s for s in steps if s not in used]


def join_order(design: str) -> list[str]:
    """P2: the live day's written steps must turn the money stops on before the first order can go."""
    m = re.search(r"^## Part 7\b.*?(?=^## |\Z)", design, re.M | re.S)
    steps = m.group(0) if m else ""
    stops, orders = re.search(r"`ENFORCE` on", steps), re.search(r"`LIVE_ORDERS` on", steps)
    if not (stops and orders):
        return ["the live day's steps do not name both switches (the money stops and the orders)"]
    return [] if stops.start() < orders.start() else ["the live day's steps turn the orders on before the money stops"]


def storms(result: dict | None, head: str, truths_src: str | None = None) -> list[str]:
    """P3: whole made-up live nights, with trouble put in, on the code as it stands.
    22 Dec 2026 (flag 556; the kind "the checker itself is wrong", flag 557): and counted strictly. On 21 Dec the drive's own check let a night pass when
    the record differed from Zerodha but Madhav had been paged (31 of 2,240 nights, each a lot held with no stop). The drive's record
    must say it was counted strictly, and the drive's code (tests/storm_drives.py on the live path) must not let a page excuse a
    difference or a lot left without a stop."""
    if not result:
        return ["the whole live night has never been driven from end to end with trouble put in (no storm drive on file)"]
    if result.get("failed"):
        return [f"the last storm drive failed: {', '.join(map(str, result['failed']))[:200]}"]
    out = [] if head.startswith(str(result.get("commit") or "-")) else [f"the live path has changed since its last storm drive ({result.get('commit')} then, {head[:8]} now)"]
    if result.get("counted") != "strict":
        out.append("the last storm drive was not counted strictly: a page to Madhav could still let a night pass with the record unlike Zerodha's")
    if truths_src is not None and (re.search(r"if\s+diffs\s+and\s+not\s+pages", truths_src) or "unguarded" not in truths_src):
        out.append("the storm drives' own check lets a page excuse a difference, or does not ask whether every lot held has a stop (tests/storm_drives.py)")
    return out


def ages(limits: dict[str, float], mtimes: dict[str, float | None], now: float) -> list[str]:
    """P4: a file Ananta speaks from that nobody has refreshed; and P10: a check whose own result is older than its rhythm sees nothing."""
    out = []
    for f, h in sorted(limits.items()):
        t = mtimes.get(f)
        if t is None:
            out.append(f"{f} is missing")
        elif now - t > h * 3600:
            out.append(f"{f} is {(now - t) / 3600:.0f} hours old (its limit is {h:g})")
    return out


ACCOUNT_AGE_H = 102             # the evening job reads the account every day; a long weekend without a sign-in is about four days


def account(acc: dict | None, decided: dict | None, now: float | None = None) -> dict[str, list[str]]:
    """P2 (flags 536 to 539, 21 Dec 2026): every part of the live path was built and tested against a stand-in Zerodha, and nobody had asked the real one
    whether this account may place the order. It could not: futures and options were switched off, no address was on file for a program's
    orders, and whose account it would be was open (the connected one is his father's, and only its owner may sign in). Most of it had been written down
    in October and had reached no list. acc: the "account" part of the evening's ledger snapshot (india/ledger.py: the kind and the switched-on markets, nothing else)."""
    k, out = decided or {}, {"P2:fno": [], "P2:kind": [], "P2:address": [], "P2:signin": []}
    if not (acc or {}).get("read_at"):
        out["P2:fno"].append("what the Zerodha account may trade has not been read (the account part of the evening's ledger snapshot)")
    else:
        age = (now - dt.datetime.fromisoformat(acc["read_at"]).timestamp()) / 3600 if now else 0
        if age > ACCOUNT_AGE_H:
            out["P2:fno"].append(f"what the Zerodha account may trade was last read {age:.0f} hours ago")
        if "NFO" not in (acc.get("exchanges") or []):
            out["P2:fno"].append("futures and options are switched off on the Zerodha account: a Bank Nifty option order would be refused")
        resident = bool(re.search(r"(?:^|/)res", str(acc.get("kind") or "")))
        if k.get("kind") in ("NRO", "resident") and resident != (k["kind"] == "resident"):
            out["P2:kind"].append(f"Zerodha calls the account {'a resident one' if resident else 'not a resident one'}; the decision on file is {'an NRO' if k['kind'] == 'NRO' else 'a resident'} "
                                  "account before any real money")
    if k.get("kind") not in ("NRO", "resident"):
        out["P2:kind"].append("no decision on file says whose account makes the first real trade, and which kind it is")
    if not k.get("address_registered"):
        out["P2:address"].append("no internet address is on file as registered with Zerodha for a program's orders; without one it would refuse every one of Ananta's")
    if k.get("live_sign_in") not in ("by hand", "automatic"):
        out["P2:signin"].append("Zerodha asks for one sign-in by hand a day and Ananta signs in by itself; no decision on file says which it is on live days")
    elif k["live_sign_in"] == "by hand" and not k.get("sign_in_road"):
        # 22 Dec 2026 (flag 561): his father signs in each trading morning in India, and the Kite sign-in pages answer only a browser on the Mac
        out["P2:signin"].append("the account's owner signs in by hand on live days, and no road for that sign-in to reach Ananta is on file: "
                                "today it works only in a browser on the Mac itself")
    return out


def own_restart(auto: str | None) -> list[str]:
    """P3, 23 Dec 2026 (flag 576): the live night was driven through 2,240 storms, and nobody had asked the Mac it runs on. macOS updates went in by themselves,
    one waited that needs a restart, and on 30 Sept one had restarted the Mac at 5:04 am Toronto, inside India's session. After a restart the Mac
    waits for the password at its screen, and nothing of Ananta runs until it is typed. auto: the system's own switch as `defaults read` gives it."""
    if auto == "0":
        return []
    if auto != "1":
        return ["whether the main Mac installs macOS updates by itself could not be read"]
    return ["the main Mac installs macOS updates by itself and may restart at night; it then waits for the password, and nothing of Ananta runs until it is typed"]


def _auto_updates() -> str | None:
    try:
        r = subprocess.run(["/usr/bin/defaults", "read", "/Library/Preferences/com.apple.SoftwareUpdate", "AutomaticallyInstallMacOSUpdates"],
                           capture_output=True, text=True, timeout=10, stdin=subprocess.DEVNULL)
        return r.stdout.strip() if r.returncode == 0 else None
    except Exception:  # noqa: BLE001  not readable is said, never a pass
        return None


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
EVENT_KINDS = ("rbi_policy", "union_budget", "election")     # what the options line's model was taught as a scheduled event (india/scenario.py SCHEDULED)
SAY_AHEAD = 10                  # days: an event day still marked "expected" is said this long before it


def model_year(model: dict | None, day: dt.date, kept: dict | None) -> list[str]:
    """P4 (flag 534, 21 Dec 2026): the options line's model is fitted for one year, and its playbook refits it each January. The refit stood in
    INDIA_LOCK and on no list, and nothing in the code looks at the year: from 1 Jan 2027 the 2026 model would have gone on unsaid. A later
    year needs Madhav's decision on file, and that decision has an end."""
    y = (model or {}).get("year")
    if not y:
        return ["the year of the options line's model could not be read (manifests/sp1paper_model.json)"]
    if day.year <= int(y):
        return []
    k = kept or {}
    if int(k.get("year") or 0) == int(y) and day <= dt.date.fromisoformat(k["until"]):
        return []
    return [f"the options line decides with its {y} model in {day.year}" + (f"; the decision to keep it ran out on {k['until']}" if k.get("until") else ", and no decision on file says so")]


def open_events(rows: list[dict] | None, day: dt.date) -> list[str]:
    """P4 (flag 541, 21 Dec 2026): the options line's event flag reads only "official" days. The Budget of Mon 1 Feb 2027 stood as "expected"
    until the government names the day, and no item said to change it: the line would have decided on Budget day as on any other."""
    if not rows:
        return ["the calendar of dated events could not be read (india/registrations/calendar_ahead.json)"]
    out = []
    for r in rows:
        if r.get("kind") in EVENT_KINDS and r.get("status") != "official":
            on = dt.date.fromisoformat(r["date"])
            if 0 <= (on - day).days <= SAY_AHEAD:
                out.append(f"{r['what']} on {on:%a %-d %b} is still '{r.get('status')}' in the calendar, so the options line would decide on it as on any other "
                           "day: mark it official, with its source, once the day is named")
    return out


def runs_out(files: dict[str, object], day: dt.date) -> list[str]:
    """P4 (flag 546, 21 Dec 2026): a rule or a decision written with an end ("until") that comes in the next SAY_AHEAD days. Eleven answered situations were to come
    back to Madhav together on 27 Jan, in the first live weeks, and nothing said so beforehand."""
    ends: dict[tuple, int] = {}

    def walk(name, x):
        if isinstance(x, dict):
            try:
                on = dt.date.fromisoformat(str(x.get("until") or ""))
                if 0 <= (on - day).days <= SAY_AHEAD:
                    ends[(name, on)] = ends.get((name, on), 0) + 1
            except ValueError:
                pass
            x = list(x.values())
        for y in x if isinstance(x, list) else []:
            walk(name, y)
    for name, x in files.items():
        walk(name, x)
    return [f"{name}: {n} {'entry runs' if n == 1 else 'entries run'} out on {on:%a %-d %b}; decide before then what follows" for (name, on), n in sorted(ends.items())]


def answer_models(costs: list[dict], decided: list[str] | None, since: float) -> list[str]:
    """P5 (21 Dec 2026): the exam, the replay and the clean days prove Ananta's answers on one model; another model's answers are not proven by them."""
    if not decided:
        return ["no decided model for Ananta's answers is on file (patterns_v1.json, decided)"]
    other = sorted({str(r.get("model")) for r in costs if r.get("t", 0) >= since and r.get("model")} - set(decided))
    return [f"India answered or was checked with {', '.join(other)}, and the exam and the clean days are proof only for {', '.join(decided)}"] if other else []


def proofs(rows: list[dict], answers: list, since: float) -> list[str]:
    """P5: closed without proof, lately."""
    done = {int(k.split(":")[1]) - 81 for t, k, a in answers if a == "done" and str(k).startswith("ask:") and k.split(":")[1].isdigit()}
    out = []
    for r in rows:
        if r["status"] != "DONE" or r["updated"] < since:
            continue
        if r["flag"] in done and "?" in r["line"]:
            out.append(f"flag {r['flag']} was a question and was closed by a Done tap: was its work done?")
        elif not r["closed_by"]:
            out.append(f"flag {r['flag']} was closed with no proof named")
    return out


def red_book(rc: int | None, out: str) -> list[str]:
    """P5 (21 Dec 2026): a change landed while the app's own change-book test went red (three lines of 20 Dec over its 600-character limit
    kept the app suite red on jarvis-4 into the next morning; their 'checked' named only the tests near them). rc: that test's exit code."""
    if rc in (0, None):
        return []
    last = [x for x in (out or "").splitlines() if x.strip()]
    return [f"the app's change-book test is red on jarvis-4 ({(last[-1] if last else 'no output')[:120]}); a landing left it so"]


def failing_tests(failed: list[str], rows: list[dict]) -> list[str]:
    """P5: a pre-live test that still reads FAIL, and no open item that names it."""
    words = " ".join(r["text"] + " " + r["note"] + " " + r["line"] for r in rows if r["status"] not in CLOSED)
    return [f"pre-live test {t} reads FAIL and no open item names it" for t in failed if not re.search(rf"\b{t}\b", words)]


def dead_nights(root: Path) -> list[str]:
    """P6, 22 Dec 2026 (flag 522): a rehearsal night that died says so nowhere. The nightly job returns at once (--detach) and launchd sees only
    that, so a night killed in the middle leaves its file saying "running" and nobody holding its lock (tests/rehearsal_night.py on the live
    path writes "running": true as it starts and false at its end, and holds <day>/rehearsal.lock for its whole night). A night still
    running, such as one that holds a lot to the next open, holds its lock and is not named."""
    import fcntl
    out = []
    for f in sorted(root.glob("*/rehearsal.json")):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            out.append(f"the rehearsal night of {f.parent.name} left a file that cannot be read")
            continue
        if d.get("running") is not True:
            continue
        try:
            with (f.parent / "rehearsal.lock").open("a") as fh:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(fh, fcntl.LOCK_UN)
        except OSError:
            continue                                   # its process still holds the lock: the night is still on
        out.append(f"the rehearsal night of {f.parent.name} died: its file still says running and no process holds it (started {d.get('started_at')})")
    return out


FLOOR_TRIGGER = 0.10                                   # two price steps, as the live path's orders.FLOOR_TRIGGER


def floor_stops(root: Path, since: str | None) -> list[str]:
    """P3, 23 Dec 2026 (flag 572): a backstop at the price floor counts as a stop by its letter and never fires. The first rehearsal night
    put the only stop of a Rs 514.55 call at 0.05; the storms and the reconcile check counted it. Every rehearsal night started on or after
    `since` (the live path's newest commit, so a night on older code is history) is read: a GTT sent at two price steps or less on an
    option worth more when it was placed is named, with its night."""
    out = []
    for f in sorted(root.glob("*/rehearsal.json")):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue                                   # dead_nights names a file that cannot be read
        if since and str(d.get("started_at") or "") < since:
            continue
        led = f.parent / "live_india" / "live" / "orders.jsonl"
        try:
            rows = [json.loads(x) for x in led.read_text().splitlines() if x.strip()] if led.exists() else []
        except (OSError, ValueError):
            out.append(f"the rehearsal night of {f.parent.name}: its order record cannot be read, so its stops are not known")
            continue
        for r in rows:
            if r.get("step") != "before" or r.get("what") not in ("gtt", "gtt_again"):
                continue
            try:
                cond = json.loads((r.get("data") or {}).get("condition") or "{}")
                trig, last = min(float(v) for v in cond.get("trigger_values") or []), float(cond.get("last_price"))
            except (TypeError, ValueError):
                out.append(f"the rehearsal night of {f.parent.name}: a backstop whose trigger cannot be read")
                continue
            if trig <= FLOOR_TRIGGER < last:
                out.append(f"the rehearsal night of {f.parent.name} set its backstop at {trig} on an option at {last}: at the price floor it "
                           "never fires, so the lot had no real stop at Zerodha")
    return out


LIVE_WT = Path.home() / "code" / "ananta-records-live"   # the worktree the rehearsal nights run from (flag 522)
SP1_DECISIONS = Path.home() / "ananta_data" / "india" / "paper" / "sp1" / "decisions.jsonl"
VALUE_AT = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from india.live import rules
d = json.loads(sys.stdin.read())
si = rules.stop_inputs(d)
opt = (d.get("contracts") or {}).get("option") or {}
q = d.get("quotes_at_decision") or {}
fut = ((d.get("contracts") or {}).get("future") or {}).get("tradingsymbol")
lvl = si.get("index_stop", si.get("intraday_stop", si.get("time_backstop_index")))
T = rules._years_to_expiry(d.get("decided_at"), opt.get("expiry"))
p, F = q.get("NFO:" + str(opt.get("tradingsymbol"))), q.get("NFO:" + str(fut))
ok = None not in (lvl, T, p, F) and "index_entry" in si
print(json.dumps(rules.stop_share(p, F, opt["strike"], T, opt["type"] == "CE", (float(lvl) - si["index_entry"]) * 1.25) if ok else None))
"""


def _value_at(decision: dict) -> float | None:
    """The option's value 1.25 stops away as a share of its price at the decision, by the live code's own rules.stop_share (flag 578),
    read in the records' python from the worktree the nights run on; None when it cannot be said."""
    import subprocess
    try:
        r = subprocess.run([str(LAKE_PY), "-I", "-c", VALUE_AT, str(LIVE_WT)], input=json.dumps(decision), capture_output=True,
                           text=True, timeout=60)
        return json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 and r.stdout.strip() else None
    except Exception:  # noqa: BLE001
        return None


def far_stops(root: Path, since: str | None, decisions: Path = SP1_DECISIONS, value_at=_value_at) -> list[str]:
    """P10, 24 Dec 2026 (flag 578): a backstop far under where the design puts it passes every floor check and fires only after a much
    bigger move. The fix of 23 Dec (572) widened the rupee loss: on the night of Thu 24 Dec a Rs 368.55 put, worth about Rs 50 with the
    index 1.25 stops away, had its backstop at Rs 7.25; the test of 572 only asked that the trigger be under the value at the stop. Every
    rehearsal night started on or after `since` is read: each first backstop (what 'gtt') is held against the paper decision it came
    from, valued 1.25 stops away by the live code itself; under that by more than two price steps, it is named."""
    out = []
    try:
        rows = [json.loads(x) for x in decisions.read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        rows = None
    for f in sorted(root.glob("*/rehearsal.json")):
        try:
            d = json.loads(f.read_text())
        except (OSError, ValueError):
            continue                                   # dead_nights names a file that cannot be read
        if since and str(d.get("started_at") or "") < since:
            continue
        led = f.parent / "live_india" / "live" / "orders.jsonl"
        try:
            sent = [json.loads(x) for x in led.read_text().splitlines() if x.strip()] if led.exists() else []
        except (OSError, ValueError):
            continue                                   # floor_stops names an order record that cannot be read
        for r in sent:
            if r.get("step") != "before" or r.get("what") != "gtt":
                continue
            dec = r.get("decision") or {}
            if rows is None:
                out.append(f"the rehearsal night of {f.parent.name}: the paper line's decisions cannot be read, so its backstop is not checked")
                break
            row = next((x for x in rows if x.get("date") == dec.get("date") and x.get("index") == dec.get("index")
                        and x.get("point") == dec.get("point")
                        and ((x.get("contracts") or {}).get("option") or {}).get("tradingsymbol") == dec.get("tradingsymbol")), None)
            try:
                cond = json.loads((r.get("data") or {}).get("condition") or "{}")
                trig, last = min(float(v) for v in cond.get("trigger_values") or []), float(cond.get("last_price"))
            except (TypeError, ValueError):
                continue                               # floor_stops names a trigger that cannot be read
            share = value_at(row) if row else None
            if share is None:
                out.append(f"the rehearsal night of {f.parent.name}: the backstop at {trig} could not be held against its decision's value "
                           "1.25 stops away")
            elif trig < last * float(share) - 2 * 0.05:
                out.append(f"the rehearsal night of {f.parent.name} set its backstop at {trig} on an option at {last}, under its value 1.25 "
                           f"stops away ({last * float(share):.2f}): it fires only after a much bigger move")
    return out


def key_unread(cases: Path | None = None, ask: Path | None = None) -> list[str]:
    """P10, 24 Dec 2026 (flag 552): the exam's key marked right answers wrong in four of its eight fails since 30 October, and nobody
    tested it on the old answers before the next exam. Every run whose answers are not yet among the key's cases
    (india/registrations/exam_key_cases_v1.json, held by tests/test_india_exam_key_552.py) is named until they are read against the
    questions and added (scripts/exam_key_cases.py add), so a change to the judges is tested on them too."""
    import datetime as _dt
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import exam_key_cases as K
    left = K.unread(cases or K.CASES, ask or K.ASK)
    return [f"the exam of {_dt.datetime.fromtimestamp(t, _dt.timezone.utc):%a %d %b} has answers the key was never tested on: read its "
            "fails against the questions, then scripts/exam_key_cases.py add (552)" for t in left]


def _commit_time(ref: str) -> str | None:
    """The commit time of ref in UTC, as the nights write their started_at (isoformat with +00:00); None if git cannot say."""
    try:
        t = _git("show", "-s", "--format=%ct", ref).strip()
        return dt.datetime.fromtimestamp(int(t), dt.timezone.utc).isoformat()
    except Exception:  # noqa: BLE001
        return None


def dropped(said: dict, may_be_cut: dict | None = None) -> list[str]:
    """P6: cut or overwritten in silence."""
    out = [f"Claude's '{tool}' loses {', '.join(gone)} at its size limit" for tool, ks in sorted((said.get("lost") or {}).items())
           if (gone := [k for k in ks if k not in (may_be_cut or {}).get(tool, [])])]
    if said["shown"] < said["held"]:
        out.append(f"Claude is shown {said['shown']} of {said['held']} open items")
    by = {r["flag"]: r for r in said["rows"]}
    last = {}
    for t, k, a in sorted(said["answers"]):
        last[str(k)] = a
    for k, a in sorted(last.items()):
        kind, _, n = k.partition(":")
        r = by.get(int(n) - 81) if n.isdigit() else None
        if r and r["status"] not in CLOSED and ((kind == "item" and a == "first") or (kind == "ask" and a == "yes")):
            if not re.search(r"\byou (?:asked|said yes|wanted)|\byes\b|first", r["note"], re.I):
                out.append(f"flag {r['flag']}: Madhav answered '{a}' in the app, and his words are no longer on it")
    return out


def too_many(last_note: dict | None, listed: int) -> list[str]:
    """P7: only Madhav's own phone rings (20 Dec: two phones from 17 Nov, three from 19 Dec, and nothing said so)."""
    out = []
    if listed > 1:
        out.append(f"{listed} phones are on the note list; only Madhav's should ring")
    elif not listed:
        out.append("no phone is on the note list: Madhav's own phone gets nothing through the app until he opens it")
    if last_note and int(last_note.get("phones") or 0) > 1 and last_note.get("ts", "") > "2026-12-20T16:30":
        out.append(f"the last phone note went to {last_note['phones']} phones")
    return out


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
WHOLE_DAY = re.compile(rf"\b(\d{{1,2}}) ({'|'.join(MONTHS)})[a-z]* (20\d\d)\b")


def _days(words: str) -> list[dt.date]:
    return [dt.date(int(y), MONTHS.index(m) + 1, int(d)) for d, m, y in WHOLE_DAY.findall(words)]


def old_locks(page: str | None, decisions: str | None, day: dt.date) -> list[str]:
    """P15 (flag 593, 24 Dec 2026): the one page that lists every lock must not fall behind. On 24 Dec 8 of its 12 rows of 13 Nov were over or replaced: it still
    said "no real money before 60 paper sessions", which Madhav had replaced on 23 Nov, and no lock made since stood on it. page: the app's
    docs/knowledge/LOCKS.md; decisions: docs/INDIA_LOCK.md, whose headings "### Decision(s) of <day> <month>" are his decisions in their order. A lock is past its end
    when the last whole date in its "Ends" column is over; what is written under "No longer locks" is history."""
    if not page or not decisions:
        return ["the lock page (LOCKS.md) or the decisions (INDIA_LOCK.md) could not be read, so a lock past its end would not be seen"]
    heads = [(int(d), MONTHS.index(m) + 1) for d, m in re.findall(rf"^### Decisions? of (?:\d{{1,2}}-)?(\d{{1,2}}) ({'|'.join(MONTHS)})", decisions, re.M)]
    if not heads:
        return ["no decision with its day was found in INDIA_LOCK.md, so the lock page could not be held against them"]
    newest = max(dt.date(day.year if (m, d) <= (day.month, day.day) else day.year - 1, m, d) for d, m in heads)      # the headings name no year
    read = _days(m.group(0)) if (m := re.search(r"Read against the decisions up to [^.]*", page)) else []
    out = []
    if not read:
        out.append("the lock page does not say up to which day's decisions it was read")
    elif max(read) < newest:
        out.append(f"Madhav decided something on {newest:%a} {newest.day} {newest:%b}, and the lock page was last read against his decisions up to {max(read).day} "
                   f"{max(read):%b}: read it again, and look where an older rule still stands")
    ends, tables = False, 0
    for x in page.split("## No longer locks")[0].splitlines():
        cells = [c.strip() for c in x.strip().strip("|").split("|")] if x.startswith("|") else []
        if not cells:
            ends = False
        elif cells[-1].lower() == "ends":
            ends, tables = True, tables + 1
        elif (ends or cells[-1].startswith("Ends")) and (on := _days(cells[-1])) and max(on) < day:
            out.append(f"the lock page still holds \"{cells[0][:80]}\", whose end was {max(on).day} {max(on):%b}: Madhav renews it, or it goes to the locks that are over")
    return out + ([] if tables else ["no table of the lock page has a last column \"Ends\", so no lock's end was looked at"])


ALARM = re.compile(r"\[alarm:\s*([^\]]+)\]", re.I)
NEW_THINGS = ("firewall", "fact map")                    # the checks that go red when something new arrives and nobody told them (P8)


def went_in(changes: list[dict], today: dt.date) -> str:
    """What went in since the day before, for the reader of an alarm: a repair can bring its own fault (P13)."""
    last = [c for c in changes if c.get("status") == "live" and str(c.get("date")) >= str(today - dt.timedelta(days=1))]
    flags = sorted({int(e["num"] if isinstance(e, dict) else e) - 81 for c in last for e in c.get("closes") or []})
    return (f"{len(last)} change(s) went in since the day before" + (f", for flags {', '.join(map(str, flags))}" if flags else "")) if last else "nothing went in since the day before"


def alarms(sc: dict | None, rows: list[dict], went: str = "") -> dict[str, list]:
    """P8 and P14 (23 Dec 2026): every alarm of Ananta's own self-check that stands this morning, with the open item that names it. On 23 Dec the
    firewall had been red since 02:43 and the fact map since 00:30 over new files of our own, and this hunt said that there was nothing to look at.
    The small ones (severity low) are left to the self-check, but for the night's wrong answers."""
    out: dict[str, list] = {"P8:told": [], "P14:alarms": []}
    if not isinstance((sc or {}).get("items"), list):
        out["P14:alarms"].append("Ananta's own self-check could not be read, so an alarm of the night would not be seen")
        return out
    named = {}
    for r in rows:
        if r["status"] not in CLOSED:
            for x in ALARM.findall(f"{r.get('whole') or r['text']} {r['note']} {r['line']}"):
                named.setdefault(" ".join(x.lower().split()), r["flag"])
    for x in sc["items"]:
        src = str(x.get("source") or "")
        if x.get("severity") == "low" and src != "nightly replay" or x.get("market") == "crypto" and x.get("severity") != "high":
            continue
        for name in [f"{src} {p}" for p in x.get("parts") or []] or [src]:
            flag = named.get(name.lower())
            what = " ".join(str(x.get("what") or "").split())
            out["P8:told" if src in NEW_THINGS else "P14:alarms"].append(
                (f"an alarm of Ananta's own stands: {what[:200].rsplit(' ', 1)[0] if len(what) > 200 else what}"
                 + ("" if flag else f". {went}. No open item names it: repair it, or put [alarm: {name}] on the item that covers it"), flag))
    return out


STAND_H = 14                    # hours: a chat may stop at 8:30 pm and go on at 8 am


def stands(rows: list[dict], work: dict[str, float], now: float, cards: dict | None = None) -> list[str]:
    """P12: a job in somebody's hands, due by tomorrow, that nothing has moved since the day before: neither the job nor the folder it is built in.
    On 22 Dec 550 and 551 stood finished and not in for three hours, and no one was told that their chat had stopped. work: {folder or branch: its last work}.
    A job in the name of a scheduled task whose day has not passed is not standing: it waits for its day (24 Dec 2026: 565, due Fri 25 Dec 12:10, was named for nothing)."""
    today = dt.datetime.fromtimestamp(now).date()
    out, by = [], str(today + dt.timedelta(days=1))
    waits = [(t.get("name") or "", f) for t in (cards or {}).get("tasks") or [] for x in t.get("duties") or [] if str(x.get("date") or "") >= str(today) for f in x.get("flags") or []]
    for r in rows:
        if r["status"] in CLOSED or r["kind"] == "PARKED" or (r.get("due") or by) > by or not (h := L.hand(r)):
            continue
        if any(f == r["flag"] and L.same_chat(h, name) for name, f in waits):
            continue
        moved = max([r["updated"], h.get("since") or 0, *(t for n, t in work.items() if n and n in str(h.get("where") or h.get("words") or ""))])
        if now - moved > STAND_H * 3600:
            out.append(f"flag {r['flag']} ({r['line'][:70]}) is with {h['who']} and has not moved since {L.when(moved)}: ask that chat, or take it over on Madhav's word")
    return out


def two_hands(rows: list[dict], cards: dict, today: dt.date) -> list[str]:
    """P12: a job in one chat's hands that a scheduled task is set to do as well. On 22 Dec six jobs stood on two lists. A task that only lands finished
    work, or reads what a chat built, is no second hand."""
    by, out = {r["flag"]: r for r in rows if r["status"] not in CLOSED}, []
    for t in cards.get("tasks") or []:
        for x in t.get("duties") or []:
            if str(x.get("date")) < str(today) or x.get("do") in ("land", "read", "restart", "exam"):
                continue
            for f in x.get("flags") or []:
                if f in by and (h := L.hand(by[f])) and not L.same_chat(h, t["name"]):
                    out.append(f"flag {f} is with {h['who']}, and the scheduled task '{t['name']}' is set to {x['do']} it on {x['date']}")
    return out


def left_work(rows: list[dict], todo: list[dict]) -> list[str]:
    """P12 and P14: work in a side copy that is not in yet and that no open item names, so nobody will bring it in (564, promised in a chat's notes only)."""
    words = " ".join(" ".join(str(r.get(k) or "") for k in ("whole", "text", "line", "note", "held")) for r in rows if r["status"] not in CLOSED)
    return [f"{p['name']} holds {len(p['files'])} changed file(s) that are {'not in yet' if p['saved'] else 'not even saved there'} (last work {L.when(p['at'])}), and no open "
            "item names it" for p in todo if not p["live"] and not any(re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", words) for n in {p["name"], p["folder"]} - {""})]


UNDONE = re.compile(r"\b(?:not (?:yet )?(?:built|done|wired|connected|tested|checked|fixed|covered|scheduled|installed|run again)|never (?:built|run|tested|checked|wired|read)"
                    r"|still (?:open|to (?:do|build|test|come))|to[- ]do\b|left (?:open|undone)|needs? (?:a |an )?(?:test|fix|check|owner|decision)"
                    r"|recommend(?:ed|ation)?|worth (?:testing|building|checking)|known gap|blind spot|no (?:job|check|test) (?:runs|reads|looks|covers))", re.I)
NAMED = re.compile(r"\b(?:flags?|items?)\s*#?\d{2,3}|\b[1-9]\d\d\b(?!\s*(?:%|days|trades|sessions|names|points|stocks))|\b(?:done|closed|fixed|decided against)\b", re.I)


def left_on_pages(pages: dict[str, str]) -> list[str]:
    """P14 (Sundays): a line of the week's run notes, reviews and reads that says something is still to be done, or is recommended, and names no flag. The run
    note of 18 Dec said "Never read the open list from a checkout that holds unlanded change-book lines: it closes their items", and it stood on no list
    until 23 Dec. A word list finds the lines; whoever reads this decides."""
    out = []
    for name, text in sorted(pages.items()):
        for i, x in enumerate(text.splitlines(), 1):
            x = x.strip()
            if len(x) > 30 and not x.startswith("#") and "Open list:" not in x and UNDONE.search(x) and not NAMED.search(x):
                out.append(f"{name}:{i} says that something is left and names no flag: \"{x[:170].rsplit(' ', 1)[0] if len(x) > 170 else x}\"")
    return out


def _pages_of_the_week(today: dt.date) -> dict[str, str]:
    """The pages the runs wrote in the last eight days, by the day in their names; read on Sundays only."""
    if today.weekday() != 6:
        return {}
    since = str(today - dt.timedelta(days=8))
    files = [*(REG / "reviews").glob("2*.md"), *(REG / "prelive").glob("*_2*.md")]
    return {str(p.relative_to(REG)): p.read_text(errors="ignore") for p in files if (m := re.search(r"2\d{3}-\d\d-\d\d", p.name)) and m.group(0) >= since}


COPY_DAYS = 2


def old_copies(behind: list[tuple[str, float]], now: float) -> list[str]:
    """P2 (flag 555, 22 Dec 2026): the live order code runs its own copy of the shared code. It ran on 27 November's copy until 22 Dec, with an older holiday
    calendar, and nobody was told. behind: the shared files it holds in an older version, and when the records' own last changed."""
    old = sorted(Path(f).name for f, t in behind if now - t > COPY_DAYS * 86400)
    return [f"the live order code, and so every rehearsal night, runs {len(old)} shared file(s) in an older version for more than {COPY_DAYS} days: {', '.join(old[:12])}"] if old else []


def _behind() -> list[tuple[str, float]]:
    base = _git("merge-base", "records", LIVE_REF).strip()
    own = set(_git("diff", "--name-only", base, LIVE_REF, "--", "india").split())
    return [(f, float(_git("log", "-1", "--format=%ct", "records", "--", f) or 0)) for f in _git("diff", "--name-only", base, "records", "--", "india").split()
            if f.endswith(".py") and f not in own and _git("ls-tree", "--name-only", LIVE_REF, "--", f).strip()]


# every sentence on India's pages, as the phone gets them; a bracket that does not close is a sentence cut in two
CUT = """
import json, re, time
from jarvis.india import livesession as LS, places as P, plain, screenmap as SM
if LS._in_pause_window(time.time()):          # 05:00 to 06:40 in India Zerodha refuses every read before its reset (flag 447). On 24 Dec three evening runs of
    LS._PAUSE['until'] = time.time() + 900    # this hunt asked all the same, and Ananta's own alarm rang over the refusals (596): the pages are read with prices paused
    LS.gift_now = lambda *a, **k: {'error': LS.PAUSED_WORDS}
out, n, lost = {}, 0, []
def walk(where, x):
    global n
    if isinstance(x, dict):
        for k, v in x.items():
            if k not in ('to', 'ask', 'q', 'key', 'id', 'route', 'url', 'before'):
                walk(where, v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            walk(where, v)
    elif isinstance(x, str) and len(x) > 12:
        n += 1
        if x.count('(') != x.count(')') and not re.search(r'[:;]-?[)(]', x) and '\u2026' not in x:
            out.setdefault(' '.join(x.split())[:160], where)
for name in sorted(P.PLACES):
    try:
        page = plain.scrub(P.PLACES[name](full=True))
        walk(name, page)
        for one in SM._pages(page):
            walk(name + ' > ' + str(one.get('title')), one)
    except Exception as e:
        lost.append(name + ' (' + type(e).__name__ + ')')
print('CUT' + json.dumps({'cut': [[w, s] for s, w in out.items()], 'read': n, 'lost': lost}))
"""


def cut_sentences(d: dict | None) -> list[str]:
    """P6 (flag 566, 23 Dec 2026): the Nifty page said "Closed at 25,459.95 on Wed 23 Dec (-0.0%" and, as a line of its own, "Not final yet: ... close)". The
    app cuts a text into lines at semicolons and full stops, also inside brackets."""
    if not d or not d.get("read"):
        return ["the sentences on India's pages could not be read"]
    out = [f"a sentence on the page {w} is cut in two: \"{x}\"" for w, x in d.get("cut") or []]
    return out + ([f"these pages could not be built, so nobody read them: {', '.join(d['lost'])}"] if d.get("lost") else [])


def _service(code: str, mark: str, seconds: int = 55) -> dict | None:
    r = subprocess.run([sys.executable, str(ENV_RUN), code], cwd=APP, capture_output=True, text=True, timeout=seconds)
    line = next((x for x in r.stdout.splitlines() if x.startswith(mark)), None)
    return json.loads(line[len(mark):]) if line else None


def met_again(rows: list[dict], now: float, days: int = 14) -> list[str]:
    """The kinds of mistake that were met at least twice in the last two weeks, counted from the list itself (flag 568)."""
    by: dict[str, list[int]] = {}
    for r in rows:
        if r.get("mistake") and r["mistake"] != "none" and now - (r.get("opened") or 0) <= days * 86400:
            by.setdefault(r["mistake"], []).append(r["flag"])
    return [f"{k} {len(v)} times (flags {', '.join(map(str, sorted(v)))})" for k, v in sorted(by.items(), key=lambda x: -len(x[1])) if len(v) > 1]


def sort_out(found: dict[str, list], known: dict[str, int], open_flags: set[int], late: set[int] = frozenset()) -> tuple[list[str], list[str]]:
    """(findings, known): a thing an open item covers is known; once that item is closed, or past its day (late), it is a finding again. A thing can bring
    its own item with it (words, flag); else the book's "known" says which one covers its kind."""
    new, old = [], []
    for key, xs in found.items():
        for x in xs:
            x, f = x if isinstance(x, tuple) else (x, known.get(key))
            ok = f in open_flags and f not in late
            (old if ok else new).append(f"{key.split(':')[0]} {x}" + (f" (flag {f})" if ok else f" (flag {f} is past its day, and it is still so)" if f in open_flags
                                                                     else f" (flag {f} is closed, and it is still so)" if f else ""))
    return new, old


def _book_test() -> tuple[int | None, str]:
    """The app's own change-book test, run on its checkout (reads only; about a second)."""
    py = Path.home() / "ananta_venvs" / "jarvis" / "bin" / "python"
    try:
        r = subprocess.run([str(py), "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_changebook.py"], cwd=APP,
                           capture_output=True, text=True, timeout=50)
    except Exception as e:  # noqa: BLE001  could not run: said, never a pass
        return 2, f"could not run: {type(e).__name__}"
    return r.returncode, r.stdout


def _git(*a) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=True).stdout


def look(now: float | None = None) -> tuple[list[str], list[str]]:
    now = now or time.time()
    book = json.loads((REG / "patterns_v1.json").read_text())
    r = subprocess.run([sys.executable, str(ENV_RUN), SAID], cwd=APP, capture_output=True, text=True, timeout=55)
    line = next((x for x in r.stdout.splitlines() if x.startswith("SAID")), None)
    if line is None:
        raise RuntimeError("what the app says could not be read: " + (r.stderr.strip().splitlines() or ["no answer"])[-1][:160])
    said = json.loads(line[4:])
    try:
        cut = _service(CUT, "CUT")
    except Exception:  # noqa: BLE001  said as a finding, never a pass
        cut = None
    todo, here = L.pieces(), dt.datetime.fromtimestamp(now).date()
    work = {n: p["at"] for p in todo for n in (p["name"], p["folder"])}
    book_lines = [json.loads(x) for x in (APP / "docs/knowledge/changes.jsonl").read_text().splitlines()[-40:] if x.strip()]
    live = [f for f in _git("ls-tree", "-r", "--name-only", LIVE_REF, "--", "india", "scripts").splitlines() if f.endswith(".py")]
    files = {f: src for f in live if "orders" in (src := _git("show", f"{LIVE_REF}:{f}"))}
    storm = REG / "prelive" / "storms_latest.json"
    phones, notes = Path.home() / ".ananta" / "expo_push_tokens.json", Path.home() / "ananta_runs" / "apple_push.jsonl"     # counted, never shown
    sc_found, sc_err = _scores_now()
    day = dt.datetime.fromtimestamp(now, IST).date()                                 # the day in India, where the sessions are
    decided = book.get("decided") or {}
    costs = DATA / "reports" / "ai_costs.jsonl"
    found = {
        "P1:days": hand_written_days({str(p.relative_to(APP)): p.read_text() for d in ("india", "service") for p in (APP / "jarvis" / d).glob("*.py")}),
        "P1:clocks": fixed_clocks({**{str(p.relative_to(APP)): p.read_text(errors="ignore") for p in (APP / "jarvis").rglob("*.py")},
                                   **{str(p.relative_to(ROOT)): p.read_text(errors="ignore") for p in (ROOT / "india").rglob("*.py")}}),
        "P1:voice": one_voice(said, [p.name for p in (REG / "prelive").glob("*_read_*.md")]),
        "P1:closes": closes(view := _load(DATA / "paper" / "morningview" / "latest.json"),
                            _load(DATA / "paper" / "sp1" / "plans" / f"{(view or {}).get('session')}.json")),
        "P1:note": own_words(said.get("note")),
        "P4:close": read_again(watch := _load(DATA / "manifests" / "index_close_watch.json"), now, _shut()),
        "P1:final": note_closes(view, watch, _corrections()),
        "P1:gaps": gaps((_load(DATA / "readmodel" / "latest.json") or {}).get("market")),
        "P1:scores": scores(sc_found, time.strftime("%Y-%m-%d", time.localtime(now)), sc_err),
        "P2:steps": ([f"no job runs these steps of a live night: {', '.join(gone)}"] if (gone := callers(files, book["live_steps"])) else []),
        "P2:join": join_order((REG / "live_path_design_v1.md").read_text()),
        "P3:storms": storms(json.loads(storm.read_text()) if storm.exists() else None, _git("rev-parse", LIVE_REF).strip(),
                            _git("show", f"{LIVE_REF}:tests/storm_drives.py")),
        "P2:copies": old_copies(_behind(), now),
        "P4:ages": ages(book["ages_hours"], {f: (p.stat().st_mtime if (p := Path(f).expanduser() if f.startswith("~") else DATA / f).exists() else None) for f in book["ages_hours"]}, now),
        **account((_load(snaps[-1]) or {}).get("account") if (snaps := sorted((DATA / "bronze" / "ledger").glob("2*.json"))) else None, decided.get("live_account"), now),
        "P4:model": model_year(_load(DATA / "manifests" / "sp1paper_model.json"), day, decided.get("options_model")),
        "P4:events": open_events((_load(REG / "calendar_ahead.json") or {}).get("rows"), day),
        "P4:until": runs_out({p.name: _load(p) for p in sorted(REG.glob("*.json"))}, day),
        "P5:model": answer_models([json.loads(x) for x in costs.read_text().splitlines()[-4000:] if x.strip()] if costs.exists() else [],
                                  (decided.get("answer_models") or {}).get("models"), now - 3 * 86400),
        "P5:proof": proofs(said["rows"], said["answers"], now - 3 * 86400),
        "P5:tests": failing_tests(said["ananta_tests"], said["rows"]),
        "P5:book": red_book(*_book_test()),
        "P6:dropped": dropped(said, book.get("may_be_cut")),
        "P6:nights": dead_nights(REHEARSAL),
        "P3:floor": floor_stops(REHEARSAL, _commit_time(LIVE_REF)),
        "P10:far": far_stops(REHEARSAL, _commit_time(LIVE_REF)),
        "P10:key": key_unread(),
        "P3:restart": own_restart(_auto_updates()),
        "P9:readers": calendar_readers(day),
        "P6:cut": cut_sentences(cut),
        **alarms(_load(Path.home() / "ananta_data" / "selfcheck.json"), said["rows"], went_in(book_lines, here)),
        "P10:hooks": commit_check.installed(),
        "P12:stands": stands(said["rows"], work, now, cards := json.loads((REG / "scheduled_tasks_v1.json").read_text())),
        "P12:hands": two_hands(said["rows"], cards, here),
        "P14:work": left_work(said["rows"], todo),
        "P14:pages": left_on_pages(_pages_of_the_week(here)),
        "P15:locks": old_locks(_words(APP / "docs/knowledge/LOCKS.md"), _words(ROOT / "docs/INDIA_LOCK.md"), here),
        "P7:phones": too_many(json.loads(notes.read_text().splitlines()[-1]) if notes.exists() else None, len(json.loads(phones.read_text())) if phones.exists() else 0)}
    global MET
    MET = met_again(said["rows"], now)
    return sort_out(found, book.get("known") or {}, {x["flag"] for x in said["rows"] if x["status"] not in CLOSED},
                    {x["flag"] for x in said["rows"] if x["status"] not in CLOSED and x["kind"] != "PARKED" and x.get("due") and x["due"] < str(here)})


MET: list[str] = []


def main() -> int:
    try:
        new, old = look()
    except Exception as e:  # noqa: BLE001  a check that could not read must never sound like a pass
        print(f"PATTERN CHECK: NOT DONE, {type(e).__name__}: {str(e)[:200]}")
        return 2
    print(f"PATTERN CHECK: {len(new)} to look at, {len(old)} known and on the list")
    for x in new:
        print(f"- {x}")
    for x in old:
        print(f"  known: {x}")
    if MET:
        print("  met again in two weeks: " + "; ".join(MET) + ". The second time, find where it was born before repairing it (patterns_v1.json, second_time).")
    return 1 if new else 0


if __name__ == "__main__":
    sys.exit(main())
