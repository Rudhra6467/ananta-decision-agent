"""The look before a change, in every folder (flags 555 and 568, 23 Dec 2026). The cases of 22 and 23 December are the tests: one job built by two chats
(558), six pieces for one Saturday that share their files, a new test that turned the firewall red the night after (566), a job no check knew (522), and
206 of 347 changes made in folders where nothing was checked. A small repository of its own stands in for Ananta's."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import commit_check as C  # noqa: E402
import look_first as L  # noqa: E402

BRIEF, CODES = "Ananta project brief edits", "Error codes and the go-live"
LINK = "https://claude.ai/code/session_01TwDmeeNYY"
BOOK = json.loads((ROOT / "india/registrations/patterns_v1.json").read_text())
FIREWALL = '''PATTERNS = [r"ananta_data/india", r"INDIA_DATA_DIR"]
ALLOWED_FILES = {"src/india/kite_auth.py"}
TEXT_EXT = {".py", ".md", ".json"}
ALLOWED_REFS = {
    ("tests/test_factmap.py", r"ananta_data/india"): "a test of the fact map",
}
'''


def sh(cwd, *a, **kw):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env |= {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_GLOBAL": "/dev/null"}
    return subprocess.run(["git", "-C", str(cwd), *a], env=env, capture_output=True, text=True, check=True, **kw).stdout.strip()


def put(folder: Path, files: dict[str, str]):
    for f, t in files.items():
        (folder / f).parent.mkdir(parents=True, exist_ok=True)
        (folder / f).write_text(t)


def save(folder, msg="work"):
    sh(folder, "add", "-A")
    sh(folder, "commit", "-q", "--no-verify", "-m", msg)
    return sh(folder, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """main folder, the app's and the records' own folders, the live path; side copies are added by the tests."""
    base = tmp_path / "base"
    base.mkdir()
    sh(base, "init", "-q", "-b", "main")
    put(base, {"README.md": "x\n"})
    save(base)
    app, rec = tmp_path / "ananta-agent-research", tmp_path / "ananta-records"
    lines = "".join(f"line{i} = {i}\n" for i in range(40))
    for folder, branch, files in (
            (app, "jarvis-4", {"jarvis/service/openlist.py": "x = 1\n", "jarvis/india/ask.py": lines, "docs/knowledge/changes.jsonl": '{"date": "2026-12-22"}\n',
                               "jarvis/india/schedule.py": 'TARGETS = {"com.ananta.india.evening": 1}\n', "docs/knowledge/what_runs.md": "the jobs\n",
                               "jarvis/service/runcheck_parts.py": "PARTS = []\n", "jarvis/india/factmap.py": 'INTERNAL = ["manifests/technicals.json"]\n'}),
            (rec, "records", {"india/sealed.py": "x = 1\n", "india/firewall.py": FIREWALL, "india/paper.py": lines, "india/technicals.py": lines, "scripts/pattern_check.py": lines})):
        sh(base, "worktree", "add", "-q", "--detach", str(folder))
        sh(folder, "checkout", "-q", "--orphan", branch)
        sh(folder, "rm", "-rfq", ".")
        put(folder, files)
        save(folder, "home")
    old = sh(base, "rev-parse", "records")
    sh(base, "worktree", "add", "-q", "--detach", str(tmp_path / "live"), old)
    put(tmp_path / "live", {"india/live/runner.py": "x = 1\n"})
    sh(base, "update-ref", "refs/remotes/origin/live-path", save(tmp_path / "live", "live path"))
    monkeypatch.setattr(L, "APP", app)
    monkeypatch.setattr(L, "REC", rec)

    def side(name, home, branch=None):
        L.pieces.cache_clear(), L.folders.cache_clear()
        sh(base, "worktree", "add", "-q", *(["-b", branch] if branch else ["--detach"]), str(tmp_path / name), home)
        return tmp_path / name
    L.pieces.cache_clear(), L.folders.cache_clear()
    yield type("Repo", (), {"base": base, "app": app, "rec": rec, "side": staticmethod(side), "tmp": tmp_path})
    L.pieces.cache_clear(), L.folders.cache_clear()


def look(folder, monkeypatch, rows=None, session=""):
    monkeypatch.setattr(L, "jobs", lambda: rows or {})
    L.pieces.cache_clear(), L.folders.cache_clear()
    out, other = L.look_change(folder, session)
    return "\n".join(out), other


def change(**files):
    """A change as parse_diff gives it: {file: [added lines]}; a name that starts with new_ is a new file."""
    return {"files": list(files), "new": [], "gone": [], "added": {k: v for k, v in files.items()}, "removed": {}}


# ------------------------------------------------------------------------------------------------- the same file in two side copies
def test_two_side_copies_that_change_one_file_are_named_with_whether_they_fit(repo, monkeypatch):
    a, b, c = repo.side("ask-1226", "jarvis-4", "india-ask-1226"), repo.side("times", "jarvis-4", "times-1226"), repo.side("mine", "jarvis-4")
    text = (repo.app / "jarvis/india/ask.py").read_text()
    book = (repo.app / "docs/knowledge/changes.jsonl").read_text()
    put(a, {"jarvis/india/ask.py": text.replace("line3 = 3\n", "line3 = 'said'\n"), "docs/knowledge/changes.jsonl": book + '{"date": "2026-12-26", "a": 1}\n'})
    save(a)
    put(b, {"jarvis/india/ask.py": text.replace("line30 = 30\n", "line30 = 'Toronto'\n")})                        # not even saved there
    put(c, {"jarvis/india/ask.py": text.replace("line3 = 3\n", "line3 = 'mine'\n"), "docs/knowledge/changes.jsonl": book + '{"date": "2026-12-23", "c": 1}\n'})
    words, other = look(c, monkeypatch)
    assert other and "with jarvis-4 as it stands now: they fit" in words
    assert ("india-ask-1226 changes docs/knowledge/changes.jsonl, jarvis/india/ask.py too: THEY DO NOT FIT in jarvis/india/ask.py: both add lines to the change book, "
            "keep both sides") in words
    assert "times changes jarvis/india/ask.py too: they fit" in words, "what is not saved yet in the other copy counts too"
    before = sh(repo.base, "count-objects")
    look(c, monkeypatch)
    assert sh(repo.base, "count-objects") == before and sh(c, "diff", "--cached", "--name-only") == "", "the look leaves nothing behind"


def test_nothing_of_another_chat_s_is_a_clean_look(repo, monkeypatch):
    a = repo.side("mine", "records")
    put(a, {"docs/page.md": "words\n"})
    words, other = look(a, monkeypatch)
    assert not other and "1 files changed against records (1 new)" in words and "STILL TO BE TOLD: nothing" in words and "what did you find beside it?" in words
    assert L.look_change(repo.side("empty", "records"))[0] == ["empty: nothing is changed there against records"]


def test_a_file_that_went_in_today_is_said_but_not_to_the_chat_that_put_it_there(repo, monkeypatch):
    put(repo.rec, {"india/paper.py": "a = 1\n"})
    sh(repo.rec, "add", "-A")
    sh(repo.rec, "commit", "-q", "-m", f"The closes read again (550)\n\nClaude-Session: {LINK}")
    a = repo.side("mine", "records")
    put(a, {"india/paper.py": "a = 2\n"})
    words, other = look(a, monkeypatch)
    assert other and "india/paper.py went in " in words and "The closes read again (550)" in words
    assert "went in " not in look(a, monkeypatch, session="cse_01TwDmeeNYY")[0]


def test_a_look_that_fails_is_never_a_pass(monkeypatch, capsys):
    monkeypatch.setattr(L, "jobs", lambda: (_ for _ in ()).throw(RuntimeError("the open list could not be read")))
    assert L.main(["562"]) == 2 and "NOT DONE" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------- who still has to be told
def test_the_firewall_is_asked_before_the_night_566(repo, monkeypatch):
    a = repo.side("note-by-code", "jarvis-4")
    put(a, {"tests/test_note_551.py": 'monkeypatch.setenv("INDIA_DATA_DIR", str(tmp))\n', "scripts/morningview.py": 'P = "~/ananta_data/india/manifests"\n'})
    words, other = look(a, monkeypatch)
    assert other and "tests/test_note_551.py names INDIA_DATA_DIR, and the sealed-data firewall does not know it" in words
    assert "scripts/morningview.py names ananta_data/india, and" in words
    r = repo.side("rec-side", "records")                                                      # the line on the list stands ready in the other half of the work
    put(r, {"india/firewall.py": FIREWALL.replace("ALLOWED_REFS = {\n", 'ALLOWED_REFS = {\n    ("tests/test_note_551.py", r"INDIA_DATA_DIR"): "a test",\n')})
    save(r)
    words, _ = look(a, monkeypatch)
    assert "tests/test_note_551.py names INDIA_DATA_DIR: the firewall is told of it in rec-side, which has to go in with this" in words
    sh(repo.rec, "merge", "-q", "--ff-only", sh(r, "rev-parse", "HEAD"))
    put(a, {"scripts/morningview.py": "from jarvis.india import views\n"})
    words, other = look(a, monkeypatch)
    assert not other and "STILL TO BE TOLD: nothing" in words


def test_a_new_job_stands_in_the_job_lists_before_it_is_installed_522():
    ch = {"files": ["scripts/launchd/com.ananta.india.rehearsal.plist"], "new": ["scripts/launchd/com.ananta.india.rehearsal.plist"], "gone": [], "added": {}, "removed": {}}
    stop, _ = L.not_told(ch, "records", lambda f: "", copies=[], app_words='"com.ananta.india.evening": ')
    assert len(stop) == 1 and "the new job com.ananta.india.rehearsal is in none of Ananta's job lists" in stop[0]
    assert L.not_told(ch, "records", lambda f: "", copies=[], app_words='"com.ananta.india.rehearsal": (["09:08"], WEEKDAYS)') == ([], [])


def test_a_new_data_file_is_named_and_a_known_one_is_not(monkeypatch):
    monkeypatch.setattr(L, "_known_name", lambda n: n == "technicals.json")
    ch = change(**{"india/kite_index.py": ['    with open(manifests / "kite_index.lock", "a") as fh:', '    json.loads((M / "technicals.json").read_text())'],
                   "tests/test_x.py": ['tmp / "made_up.json"']})
    stop, say = L.not_told(ch, "records", lambda f: "", copies=[], app_words="")
    assert stop == [] and len(say) == 1 and "a new data file, kite_index.lock" in say[0]
    assert L.not_told(ch, "records", lambda f: "", copies=[], app_words='"manifests/kite_index.lock": "two jobs never write one file at once"') == ([], [])


def test_the_real_firewall_can_be_read_this_way():
    allowed, patterns, files, kinds = L.firewall_rules(ROOT)
    assert ("tests/test_india_note_by_code_551.py", "INDIA_DATA_DIR") in allowed and "ananta-records" in patterns and "src/india/kite_auth.py" in files and ".py" in kinds
    from india import firewall as F
    assert allowed == set(F.ALLOWED_REFS) and patterns == F.PATTERNS and files == F.ALLOWED_FILES and kinds == F.TEXT_EXT


# ------------------------------------------------------------------------------------------------- the questions
def test_at_most_three_questions_and_they_fit_the_change():
    ask = lambda ch, seen=None: [x.rsplit("(P", 1)[1].split(",")[0] for x in L.questions(ch, BOOK, seen)]      # noqa: E731
    clock = change(**{"jarvis/india/views.py": ["TOR = dt.timezone(dt.timedelta(hours=-4))", "    today = dt.date.today()"]})
    assert ask(clock)[0] == "9", "559: a clock written by hand"
    assert ask(change(**{"india/marketcontext.py": ["    except Exception:", "        return {}"]}))[0] == "11", "562: a failed request that reads as an answer"
    assert ask({**change(**{"scripts/pattern_check.py": ["x = 1"]})})[0] == "10", "a change to a check"
    new = change(**{"tests/test_note_551.py": ["x"], "jarvis/india/newjob.py": ["y"]})
    assert ask({**new, "new": list(new["files"])})[0] == "8", "566: something new arrives"
    gone = {**change(**{"india/evening.py": []}), "removed": {"india/evening.py": ["def read_closes_again(day):", "    if day in done:"]}}
    assert ask(gone)[0] == "13", "3 Nov: the evening reading of the closes, taken out as a double"
    big = change(**{"jarvis/india/ask.py": ["def one():", "    x = s[:40]", "    push(x)", "    except KeyError:", "        return []", "    t = dt.datetime.now()", "    read_text()"]})
    assert len(ask(big)) == 3
    assert L.questions(change(**{"docs/page.md": ["words"], "tests/test_a.py": ["dt.date.today()"]}), BOOK) == [], "a page and a test ask nothing"


def test_a_question_says_how_often_it_was_met_and_counts_the_list_itself():
    q = L.questions(change(**{"jarvis/india/views.py": ["t = dt.date.today()"]}), BOOK, {"P9": [900, 901, BOOK["patterns"][8]["cases"][0]]})[0]
    assert f"met {len(BOOK['patterns'][8]['cases']) + 2} times" in q and "one hour late since 1 Nov (559)" in q


def test_a_new_function_that_only_a_test_calls_is_named(repo, monkeypatch):
    a = repo.side("mine", "jarvis-4")
    put(a, {"jarvis/india/fresh.py": "def freshness(day):\n    return used(day)\n\n\ndef used(day):\n    return day\n", "tests/test_fresh.py": "freshness(1)\n"})
    assert "NOBODY CALLS YET: freshness (jarvis/india/fresh.py)" in look(a, monkeypatch)[0]


# ------------------------------------------------------------------------------------------------- whose job
def test_the_name_is_read_from_the_job_and_from_the_old_note():
    held = json.dumps({"who": BRIEF, "since": 1798030200, "where": "the side copies", "session": LINK})
    h = L.hand({"held": held, "note": "Tests green."})
    assert h["who"] == BRIEF and L.hand_words(h).startswith(f"{BRIEF}, since ") and L.hand_words(h).endswith("in the side copies")
    old = L.hand({"held": "", "note": "In hand: Error codes and the go-live, since Tue 22 Dec 13:33, in ananta-records-fx1222. Tested, not in."})
    assert old["who"] == CODES and old["where"] == "ananta-records-fx1222" and L.hand_words(old).endswith("in ananta-records-fx1222")
    assert L.hand({"note": "In hand: nobody yet. By Friday."}) is None and L.hand({"note": "First answer: yes"}) is None and L.hand({"held": "broken", "note": ""}) is None
    assert L.same_chat(h, session="cse_01TwDmeeNYY") and L.same_chat(h, who="ananta project  BRIEF edits") and not L.same_chat(h, who=CODES, session="session_01XXXX")
    assert not L.same_chat({"who": BRIEF, "session": ""}, session=""), "two empty links are not the same chat"


ROWS = {558: {"status": "PLANNED", "held": json.dumps({"who": BRIEF, "since": 1798030200, "session": LINK}), "note": ""}, 551: {"status": "OPEN", "held": "", "note": ""},
        550: {"status": "DONE", "held": "", "note": ""}}


def test_a_change_for_another_chat_s_job_is_stopped_and_its_own_is_not_558():
    stop, _ = C.whose_job({558}, "Build both packs\n\nJob: 558\nClaude-Session: https://claude.ai/code/session_01OTHER", ROWS)
    assert len(stop) == 1 and f"flag 558 is with {BRIEF}, since " in stop[0] and "tell Madhav" in stop[0]
    assert C.whose_job({558}, f"Build both packs\n\nClaude-Session: {LINK}", ROWS) == ([], [])
    assert C.whose_job({558}, f"Build both packs\n\nChat: {BRIEF}", ROWS) == ([], [])
    assert "needs your Claude-Session line" in C.whose_job({558}, "Build both packs", ROWS)[0][0], "a change that does not say whose it is"
    assert C.whose_job({551}, "x", ROWS) == ([], ["nobody has flag 551 in hand: take it first, so that no other chat begins it (START-HERE, One job, one chat)"])
    assert C.whose_job({550}, "x", ROWS) == ([], ["flag 550 is closed already"]) and "not on the open list" in C.whose_job({9999}, "x", ROWS)[0][0]


def test_a_job_only_mentioned_does_not_stop_a_change():
    ch = change(**{"docs/knowledge/changes.jsonl": ['{"date": "2026-12-23", "closes": [{"num": 647, "how": "Fixed"}, 632]}', "broken"]})
    assert C.named_jobs(change(), "Readiness 22 Dec: 547, 538, 560, 561 and flag 558 read") == set()
    assert C.named_jobs(ch, "Three loose ends (566)\n\nJob: 555, 568\n") == {555, 568, 566, 551}


# ------------------------------------------------------------------------------------------------- the check in every folder
def test_a_folder_is_known_by_what_is_in_it(repo):
    a, r = repo.side("note1222", "jarvis-4"), repo.side("fx1222", "records")
    assert [L.side_of(x) for x in (repo.app, a, repo.rec, r, repo.base)] == ["app", "app", "records", "records", None]


def test_the_change_book_line_is_asked_for_in_a_side_copy_too(repo, monkeypatch):
    a = repo.side("side", "jarvis-4")
    put(a, {"jarvis/india/ask.py": "x = 2\n"})
    sh(a, "add", "-A")
    ch = L.staged_change(a)
    assert ch["files"] == ["jarvis/india/ask.py"] and ch["added"] == {"jarvis/india/ask.py": ["x = 2"]}
    stop, _ = C.commit_msg(a, "A change", ch, rows={})
    assert len(stop) == 1 and "adds no line to docs/knowledge/changes.jsonl" in stop[0]
    assert C.commit_msg(a, "A change\n\nNo-change-line: the line comes with the last commit", ch, rows={})[0] == []
    ch["added"]["docs/knowledge/changes.jsonl"] = ['{"date": "2026-12-23"}']
    assert C.commit_msg(a, "A change", ch, rows={})[0] == []
    r = repo.side("rside", "records")
    put(r, {"india/paper.py": "x = 2\n"})
    sh(r, "add", "-A")
    assert "India's code changed" in C.commit_msg(r, "x", L.staged_change(r), rows={})[0][0] and C.commit_msg(r, "x\n\nChange-book: 2026-12-23", L.staged_change(r), rows={})[0] == []


def test_a_commit_is_stopped_over_what_the_night_would_find(repo):
    a = repo.side("side", "jarvis-4")
    put(a, {"tests/test_note_551.py": 'os.environ["INDIA_DATA_DIR"]\n'})
    sh(a, "add", "-A")
    stop, say = C.commit_msg(a, "A test\n\nClaude-Session: x", L.staged_change(a), rows={})
    assert len(stop) == 1 and "sealed-data firewall does not know it" in stop[0] and any("which job is this for?" in x for x in say)


def test_india_s_files_stand_on_no_branch_but_records(repo):
    b = repo.side("on-a-branch", "records", "live-path")
    assert "on live-path: the sealed-data firewall goes red" in C.pre_commit(b)[0]
    assert C.pre_commit(repo.side("detached", "records")) == [] and C.pre_commit(repo.rec) == [] and C.pre_commit(repo.base) == []


def test_the_lock_tests_of_the_folder_itself_run(repo, monkeypatch):
    a = repo.side("side", "records")
    put(a, {"tests/test_india_lock.py": "def test_x():\n    assert False, 'a pinned file was changed'\n"})
    monkeypatch.setattr(C, "Path", type("P", (type(Path()),), {"home": classmethod(lambda cls: repo.tmp)}))
    py = repo.tmp / "ananta_venvs/lake/bin/python"
    py.parent.mkdir(parents=True)
    py.write_text(f'#!/bin/sh\nexec "{sys.executable}" "$@"\n')
    py.chmod(0o755)
    assert "the lock tests failed" in C.pre_commit(a)[0] and "a pinned file was changed" in C.pre_commit(a)[0]
    put(a, {"tests/test_india_lock.py": "def test_x():\n    assert True\n"})
    assert C.pre_commit(a) == []


def test_the_two_hooks_only_call_this_check_and_a_foreign_one_is_named(tmp_path):
    assert len(C.installed(tmp_path)) == 2 and "nothing is checked before a change" in C.installed(tmp_path)[0]
    C.install(tmp_path)
    assert C.installed(tmp_path) == [] and "scripts/commit_check.py" in (tmp_path / "commit-msg").read_text() and os.access(tmp_path / "pre-commit", os.X_OK)
    (tmp_path / "commit-msg").write_text("#!/bin/sh\nexit 0\n")
    assert C.installed(tmp_path) == ["the commit-msg hook is not the one that asks Ananta's own check (scripts/commit_check.py install puts it back)"]


def test_the_hooks_work_in_a_real_commit_and_a_merge_is_left_alone(repo):
    """The whole road: git calls the hook, the hook this file, from a side copy, also for a commit of one named file."""
    run = lambda name: f'#!/bin/sh\nexec "{sys.executable}" -B "{repo.tmp}/run.py" {name} "$@"\n'                 # noqa: E731
    put(repo.tmp, {"run.py": f"import sys\nfrom pathlib import Path\nsys.path.insert(0, {str(ROOT / 'scripts')!r})\nimport look_first as L, commit_check as C\n"
                             f"L.APP, L.REC = Path({str(repo.app)!r}), Path({str(repo.rec)!r})\nL.jobs = lambda: {{}}\nsys.exit(C.main(sys.argv[1:]))\n"})
    for n in ("pre-commit", "commit-msg"):
        put(repo.base, {f".git/hooks/{n}": run(n)})
        (repo.base / f".git/hooks/{n}").chmod(0o755)
    a = repo.side("side", "jarvis-4", "times-1226")
    put(a, {"jarvis/india/ask.py": "x = 2\n", "jarvis/india/schedule.py": "TARGETS = {}\n"})
    with pytest.raises(subprocess.CalledProcessError) as e:
        sh(a, "commit", "-q", "-m", "no line", "jarvis/india/ask.py")
    assert "STOPPED" in e.value.stderr + e.value.stdout and "adds no line" in e.value.stderr + e.value.stdout
    sh(a, "commit", "-q", "-m", "one file\n\nNo-change-line: a test", "jarvis/india/ask.py")
    assert sh(a, "show", "--name-only", "--format=", "HEAD") == "jarvis/india/ask.py", "the other changed file is not in it and was not asked about"
    b = repo.side("other", "jarvis-4")
    put(b, {"docs/page.md": "x\n"})
    sh(b, "add", "-A")
    sh(b, "commit", "-q", "-m", "a page")
    sh(b, "merge", "-q", "--no-ff", "-m", "together", "times-1226")
    assert sh(b, "log", "-1", "--format=%s") == "together"
