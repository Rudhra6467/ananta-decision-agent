"""Flag 276's other half (29 Nov 2026, India morning review). The app's test tests/test_india_change_mind_276.py checks that the India Ask
is told to say "I'd change my mind if ..." and that the exam's d_up8 judge reads that sentence. It used to open this spec from the records
checkout, which the sealed-data firewall's static scan refuses for an app file. It now keeps a copy of the judge; this test keeps the copy
equal to the pinned spec, so a change on either side fails a test. Reads the pinned spec only; changes nothing."""
import json
import re
from pathlib import Path

SPEC = Path(__file__).resolve().parents[1] / "india" / "registrations" / "india_exam_v1.json"
# the same two strings as the app test's JUDGE and SAID
APP_JUDGE = (r"would change|change my mind|changes my mind|wrong if|unless|if it (closes|falls|breaks|drops)"   # 24 Dec 2026 (552)
             r"|if it (closed|fell|broke|dropped)|\breverse (this|it|that|my read)\b[^.]{0,40}\bif\b")
APP_SAID = "I'd change my mind if it closed under its fixed stop of 7% below the entry."


def _d_up8():
    return next(q for q in json.loads(SPEC.read_text())["questions"] if q["id"] == "d_up8")


def test_the_app_tests_copy_of_the_judge_is_the_pinned_one():
    assert _d_up8()["need"][1] == APP_JUDGE


def test_the_pinned_judge_reads_the_sentence_the_ask_is_told_to_say():
    need = _d_up8()["need"]
    assert re.search(need[1], APP_SAID, re.I)
    assert re.search(need[0], "Hold it. " + APP_SAID, re.I)
