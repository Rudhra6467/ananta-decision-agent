"""Flag 428 (readiness run 8 Dec): asked "are we ready to go live?", Ananta said "Mon 7 Dec (overdue): done: ..." for items the plan had
moved to a later day. The fix landed 8 Dec (openlist.liveready counts an item on the last day that lists it); this is its never-again
check, re-asked every replay night: the answer must say where readiness stands and the read, and never give a day's 'done' as overdue."""
import re

from jarvis.india import neveragain

BAD_8DEC = ("Sir, not yet: we are not live-ready. Mon 7 Dec (overdue): done: the off-Mac alarm landed switched off, the replay's grader "
            "says not graded. Mon 21 Dec is the live-ready read. There is no live date yet.")
GOOD = ("Sir, not yet: we are not live-ready. 37 before-live items are still open and 49 are done. Sat 12 Dec: Ask batch 2 ... "
        "Mon 21 Dec is the live-ready read. There is no live date yet.")


def _case():
    return next(c for c in neveragain.FEATURE_QS if c[0] == "what is left before live")


def _problems(answer):
    name, q, must, *rest = _case()
    p = [m for m in must({}) if not re.search(m, answer, re.I)]
    p += [m for m in rest[0]({}) if re.search(m, answer, re.I)]
    return p


def test_the_8_dec_answer_fails_the_check():
    assert _problems(BAD_8DEC)


def test_a_right_answer_passes():
    assert _problems(GOOD) == []


def test_run_features_reads_must_not():
    seen = []

    def fake_replay(turns, thread):
        seen.append(turns[0]["text"])
        return [{"answer": BAD_8DEC if "go live" in turns[0]["text"] else ""}]

    out = neveragain.run_features(fake_replay)
    row = next(r for r in out if r["case"] == "feature: what is left before live")
    assert row["pass"] is False and any(p["code"] == "FORBIDDEN" for p in row["problems"])
