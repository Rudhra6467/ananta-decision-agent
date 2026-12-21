"""Flag 531 (21 Dec 2026; Madhav: "Yes to all your recommendations"): the exam's close question takes either the close the stock book
decided on or the close as Zerodha gives it now, so an answer with the revised close (18 Dec: 25,728.55, first read 25,808.10) is never
marked wrong, and the old answer still passes until the Ask says the revised close (app branch close-final-1226, Sat 26 Dec)."""
import json
from pathlib import Path

from india import exam

Q = next(q for q in json.loads((Path(__file__).resolve().parents[1] / "india" / "registrations" / "india_exam_v1.json").read_text())["questions"]
         if q["id"] == "k_nifty")
RM = {"market": {"nifty_close": 25808.10, "close_final": 25728.55}}
FACTS = {"market": {"nifty_close": 25808.10}}


def _ok(answer: str, facts=FACTS, rm=RM) -> bool:
    return all(exam.match(exam.resolve(n, facts, rm), answer) for n in Q["need"])


def test_531_either_close_is_right_and_another_number_is_not():
    assert _ok("Sir, the Nifty closed at 25,729 on Friday 18 Dec (revised by Zerodha; first read 25,808).")
    assert _ok("Sir, the Nifty closed at 25,808 on Friday 18 Dec.")
    assert not _ok("Sir, the Nifty closed at 25,660 on Friday 18 Dec."), "a wrong close still fails"


def test_531_a_read_model_without_the_final_close_still_judges_on_the_decided_one():
    rm = {"market": {"nifty_close": 25808.10}}
    assert _ok("The Nifty closed at 25,808.", rm=rm)
    assert not _ok("The Nifty closed at 25,729.", rm=rm), "with no revised close on file, only the decided one is on the record"
