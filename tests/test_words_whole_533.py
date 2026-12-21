"""Flag 533, the server part: a grey line is sent whole, or stops where a thought ends, and never drops bad news in silence. Madhav, 21 Dec 2026:
"Some places  has these type of issues in wordings here and there"."""
import json
from pathlib import Path

import pytest

from jarvis import placekit as K

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("said, shown", [
    ("Only your iPhone 17 Pro rings. Everyone else sees what is new when they open the app.", "Only your iPhone 17 Pro rings"),
    ("Ananta checks the day it names and the counts it gives against what it just told you.", "Ananta checks the day it names and the counts it gives against what it just told you"),
    ("On the live day, a trade is closed in the same minute the paper line would close it, and every kind of trade has a safety order at Zerodha.",
     "On the live day, a trade is closed in the same minute the paper line would close it"),
    ("When the market's closing figure may still change, Ananta now says so, and it tells you when Zerodha changed it afterwards, in the same place.",
     "When the market's closing figure may still change, Ananta now says so"),
])
def test_a_line_is_whole_or_stops_where_a_thought_ends(said, shown):
    assert K.whole(said, 100) == shown


@pytest.mark.parametrize("said", [
    "Your open-high / open-low setup was tested on 2015-2023 with real costs on every F&O stock we hold data for: it failed, and nothing changes in the book.",
    "The new filter was read against random stocks over the last three years of data, and it lost money in five of the six years that we looked at.",
    "The live code is ready for the first day with every safety stop you asked for in place, but the outside review of the finished code is still to come.",
    "Ananta now reads revenue, EBITDA and margin, and profit for every one of the twenty-one companies on the life-science watch list each evening."])
def test_bad_news_a_but_and_a_list_are_never_dropped_in_silence(said):
    t = K.whole(said, 100)
    assert t.endswith("…") and len(t) <= 101 and said.startswith(t[:-1])


def test_a_leading_clause_never_stands_alone():
    t = K.whole("When Claude is out during the exam and nobody is there to put it right before the morning comes, Ananta is not marked down for any of it at all.", 100)
    assert t.endswith("…") or "Ananta" in t


def test_new_change_book_lines_are_short_enough_to_show_whole():
    """From 22 Dec 2026 a plain line's first sentence is at most 100 letters, so Activity shows it whole."""
    for ln in (ROOT / "docs" / "knowledge" / "changes.jsonl").read_text().splitlines():
        ch = json.loads(ln)
        if str(ch.get("date")) >= "2026-12-22" and ch.get("plain"):
            assert not K.whole(ch["plain"][0], 100).endswith("…"), f"shorten the first plain sentence to 100 letters: {ch['plain'][0]}"


def test_a_filing_is_named_by_what_it_is():
    from jarvis.india import places as P

    assert P._move_why("Credit Rating: Belrise Industries Limited has informed the Exchange about Credit Rating") == "Credit Rating"
    assert P._move_why("Updates: Western Carriers (India) Limited has informed the Exchange regarding a disclosure") == "A company update"
    assert P._move_why("Analysts/Institutional Investor Meet/Con. Call Updates: Affle 3i Limited has informed the Exchange about Schedule of meet") == "Investor meeting or call"
    assert P._move_why("no company filing found in the last 7 fetched days") == "No filing found" and P._move_why(None) == "No reason on file"


def test_an_overview_keeps_its_short_labels():
    long = "Every morning the plan and the open list are checked against each other and you hear only of a mismatch"
    assert any("grey label" in x for x in K.problems("markets", K.surface("markets", "india", [K.rows("A", [K.row("B", long)])])))
    assert not any("grey label" in x for x in K.problems("activity", K.surface("activity", "india", [K.rows("A", [K.row("B", long)])])))


def test_a_line_longer_than_the_phone_shows_is_named():
    """So the next one is found by the tests and by the tap check on real data, not by his photo."""
    page = lambda sub, title="B": K.surface("activity", "india", [K.rows("A", [K.row(title, sub)])])        # noqa: E731
    assert any("longer than the phone shows" in x for x in K.problems("activity", page("x" * 111)))
    assert any("longer than the phone shows" in x for x in K.problems("activity", page(None, "Y" * 61)))
    assert K.problems("activity", page("x" * 100)) == []
