"""Flag 453 (15 Dec 2026; Madhav's "Yes to all", 11 Dec): the morning note carries the facts' kind-of-market sentence word for word, background
only; the writer and the reviewer both see the block, and the code checks the sentence beside the reviewer. Made-up facts."""
import importlib.util
import json
from pathlib import Path

spec = importlib.util.spec_from_file_location("india_morningview_km", Path(__file__).resolve().parents[1] / "scripts" / "india_morningview.py")
mv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mv)

S = ("Today's market: uptrend, calm, middling breadth (at the 15 Dec close). On 2017-2023 history the options line was about level with random "
     "in this kind of market (Nifty +1.5 bp a trade against random over 203 days; Bank Nifty -2.0 bp a trade against random over 138 days). "
     "Background only: it changes no size, pause or call.")
FACTS = {"session": "2026-12-16", "lines": {"view": [S]}, "kind_of_market": {"status": "ok", "state": "up | low | middle", "words": S}}


def test_the_block_reaches_the_writer_and_the_reviewer():
    got = json.loads(mv._facts_for_prompt(FACTS))
    assert got["kind_of_market"]["words"] == S and got["lines"]["view"] == [S]
    assert "Today's market:" in mv.WRITER and "word for word" in mv.WRITER and "background only" in mv.WRITER
    assert "kind_of_market" in mv.REVIEWER and "is a correction" in mv.REVIEWER


def test_the_sentence_word_for_word_passes():
    note = "Sir, the view.\nThe view\nNifty is in an uptrend.  " + S.replace("Today's", "Today’s").replace(". On", ".\nOn") + "\nWhat Ananta is doing today"
    assert mv.kind_of_market_check(note, FACTS) == ""


def test_a_changed_or_missing_sentence_is_said():
    changed = "Today's market: uptrend, calm, broad. On 2017-2023 history the options line beat random here, so it trades bigger."
    assert "not the facts' sentence" in mv.kind_of_market_check(changed, FACTS)
    assert "leaves out" in mv.kind_of_market_check("Sir, the view. Nifty is up.", FACTS)


def test_no_block_no_check():
    assert mv.kind_of_market_check("anything", {"session": "2026-12-16"}) == ""
    assert mv.kind_of_market_check("anything", {"kind_of_market": {"status": "missing", "words": None}}) == ""


def test_its_numbers_are_in_the_facts():
    assert mv.stray_numbers(S, {**FACTS, "kind_of_market": {**FACTS["kind_of_market"], "history": {"lines": [{"vs_random_bp": 1.4569, "days": 203}]}}}) == []
