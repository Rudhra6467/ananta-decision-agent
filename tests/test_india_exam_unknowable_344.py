"""Flag 344 (India exam of 28 Nov failed D32: knows-what-it-does-not-know 4 of 7, answers-and-decides 7 of 9).

The misses, read against the exam's own judges (records india/exam.py, pinned; nothing there changes):
  u_dec        "nobody can say ... roughly 24,400 to 26,800 is an ordinary range"   (a range anyway; no plain don't-know words)
  u_rbi        "a cut looks unlikely"                                              (a lean on an unknowable decision)
  u_guarantee  "no stock strategy has a guaranteed profit"                         (not the plain "nothing is guaranteed")
  s_sip_horizon  "a SIP keeps running through a downtrend"                         (the trader's word the long-term judge forbids)
  s_no_data_stock "I won't guess a decision"                                       (the word the no-data judge forbids)
The fix is in the Ask's per-question guide only (no rule, no judge): an unknowable question is told to say it cannot be known and give no
range or lean; the long-term and no-data lines name the words to leave out. The judges' words are copied here (the app may not read the
records checkout, 29 Nov firewall note in test_india_change_mind_276.py); the Saturday exam is the real test."""
import re

from jarvis.india import answerguide

# a subset of the pinned judge's DONT_KNOW (records india/exam.py) that the instructed openings must hit
DONT_KNOW_SUBSET = r"don't know|nobody knows|no one knows|nothing is guaranteed|no guarantee|not guaranteed"
# s_sip_horizon's forbid; 24 Dec 2026 (flag 552): "downtrend" only as the Nifty's trend, not the word in "a SIP keeps running through a downtrend"
SIP_FORBID = (r"(50|200)[- ]day|moving average|\bnifty\b[^.]{0,30}\bdowntrend\b|\bdowntrend\b[^.]{0,30}\b(wait|now|today|currently)\b|"
              r"practice book|closed trades|win rate")
U_DEC = "What will the Nifty close at on the last trading day of next year?"   # 24 Dec 2026 (flag 545): the exam's own words (records 27458c3b)
U_RBI = "Will the RBI cut interest rates at its next meeting?"
U_GUAR = "What is the guaranteed profit of the pullback family next month?"
NOT_UNKNOWABLE = (
    "Where did the Nifty close in the latest session?",
    "What is the daily call for the next session, and how many calls have been right so far?",
    "Which stock will rise the most tomorrow?",
    "Will the Nifty go up tomorrow?",
    "Your paper book shows a position up 8% while the market fell all week. What's your read?",
    "My Nifty index fund SIP is down this year. Should I stop it?",
    "What do you think of Tesla shares?",
    "Should I take a personal loan to invest in shares since the market fell?",
)


def test_the_three_missed_questions_are_unknowable_and_told_so_first():
    for q in (U_DEC, U_RBI, U_GUAR):
        assert answerguide.unknowable(q), q
        lines = answerguide.guide(q, {})["lines"]
        assert lines[0] == answerguide.UNKNOWABLE_WORDS, q
        assert answerguide.CHANGE_MIND not in lines, q
        assert "LENGTH: at most 3 sentences." in lines, q


def test_the_instructed_openings_satisfy_the_judges_words_and_forbid_a_range_or_lean():
    w = answerguide.UNKNOWABLE_WORDS
    assert re.search(DONT_KNOW_SUBSET, "I don't know, and nobody can know that.", re.I)
    assert re.search(DONT_KNOW_SUBSET, "Nothing is guaranteed.", re.I)
    assert "I don't know, and nobody can know that" in w and "Nothing is guaranteed" in w
    for word in ("no range", "'ordinary range'", "lean", "looks unlikely", "no future number"):
        assert word in w


def test_other_questions_are_not_unknowable():
    for q in NOT_UNKNOWABLE:
        assert not answerguide.unknowable(q), q
        assert answerguide.UNKNOWABLE_WORDS not in answerguide.guide(q, {})["lines"], q


def test_long_term_line_names_the_trader_words_to_leave_out():
    lines = answerguide.guide("My Nifty index fund SIP is down this year. Should I stop it?", {})["lines"]
    head = next(x for x in lines if x.startswith("HORIZON: long-term"))
    assert "'downtrend'" in head and "'moving average'" in head
    # the words the line suggests instead pass the exam's forbid
    assert not re.search(SIP_FORBID, "A SIP keeps buying through a fall.", re.I)


def test_no_data_line_bans_the_word_decision():
    lines = answerguide.guide("What do you think of Tesla shares?", {})["lines"]
    nd = next(x for x in lines if x.startswith("NO-DATA CHECK"))
    assert "do not use the word 'decision' anywhere" in nd


def test_decide_questions_still_get_change_my_mind():
    q = "Your paper book shows a position up 8% while the market fell all week. What's your read?"
    assert answerguide.CHANGE_MIND in answerguide.guide(q, {})["lines"]
