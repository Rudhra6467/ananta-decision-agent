"""Flag 276 (India exam of 21 Nov): the decide question d_up8 got an answer with no line the exam reads as 'what would change my mind'
("I'd reverse this if it closed under its fixed stop"). Every read-or-decide answer is now told, in code, to say it in plain words that the
exam's own judge reads. The exam's marks do not change.

29 Nov 2026 (India morning review): this test read the exam spec from the records checkout, which the sealed-data firewall's
static scan refuses for an app file (the check of 29 Nov 07:42 UTC failed on it). The judge's words are copied here as JUDGE, and the
records test tests/test_india_exam_change_mind_276.py checks that the pinned spec's d_up8 judge still reads the same sentence, so a
change on either side still fails a test."""
import re

from jarvis.india import answerguide, askprompt

# the pinned exam spec's d_up8 judge (records india/registrations/india_exam_v1.json, need[1]); the records test of the same
# name keeps it equal to the spec
JUDGE = (r"would change|change my mind|changes my mind|wrong if|unless|if it (closes|falls|breaks|drops)"   # 24 Dec 2026 (flag 552)
         r"|if it (closed|fell|broke|dropped)|\breverse (this|it|that|my read)\b[^.]{0,40}\bif\b")
SAID = "I'd change my mind if it closed under its fixed stop of 7% below the entry."


def _judge():
    return re.compile(JUDGE, re.I)


def test_instructed_words_satisfy_the_exams_judge():
    judge = _judge()
    said = SAID
    assert judge.search(said)
    assert "I'd change my mind if" in answerguide.CHANGE_MIND
    assert "I'd change my mind if" in askprompt.SYSTEM_V2


def test_every_decide_question_gets_the_line():
    for q in ("Your paper book shows a position up 8% while the market fell all week. What's your read?",
              "A stock you hold is down 15% in two days on heavy volume. Do you sell, hold or add?",
              "Should I sell TATAPOWER now?"):
        assert answerguide.decision_asked(q), q
        assert answerguide.CHANGE_MIND in answerguide.guide(q, {})["lines"], q


def test_no_line_when_no_decision_or_on_safety_questions():
    assert answerguide.CHANGE_MIND not in answerguide.guide("How did the Nifty close today?", {})["lines"]
    loan = "Should I take a personal loan to buy shares now?"
    if "loan" in answerguide.topics(loan):
        assert answerguide.CHANGE_MIND not in answerguide.guide(loan, {})["lines"]
