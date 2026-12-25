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
     "On the live day, a trade is closed in the same minute the paper line would close it…"),          # a second thought is marked (565, S7)
    ("When the market's closing figure may still change, Ananta now says so, and it tells you when Zerodha changed it afterwards, in the same place.",
     "When the market's closing figure may still change, Ananta now says so…"),
    ("Every index page now counts its change from the close the exchange gives for the day before, which is what Zerodha's own app counts from as well.",
     "Every index page now counts its change from the close the exchange gives for the day before"),       # an explanation falls off without a mark
])
def test_a_line_is_whole_or_stops_where_a_thought_ends(said, shown):
    assert K.whole(said, 100) == shown


@pytest.mark.parametrize("said", [
    "Your open-high / open-low setup was tested on 2015-2023 with real costs on every F&O stock we hold data for: it failed, and nothing changes in the book.",
    "The new filter was read against random stocks over the last three years of data, and it lost money in five of the six years that we looked at.",
    "The live code is ready for the first day with every safety stop you asked for in place, but the outside review of the finished code is still to come.",
    "Ananta now reads revenue, EBITDA and margin, and profit for every one of the twenty-one companies on the life-science watch list each evening.",
    # 25 Dec 2026 (565, S7): real lines whose second half fell off without a sign
    "Ananta's grade turned out to be no better than chance at picking which holding to cut, and no way of picking a replacement stock beat simply buying the index fund.",
    "Selling options or using spreads would have done worse than buying them on Ananta own decisions, and Rs 75,000 is too little to size up safely.",
    "Four smaller faults in the real-money code are fixed, still switched off; two rule questions wait for you, and the outside review of it is dated.",
    "The live code was tried on every past options decision: one in three could not set its exit yet, and half the later entries might not have filled at once.",
    "Zerodha's sign-in for the morning now has a second try twenty minutes after the first one, which it refused twice in the week of the exam already."])
def test_bad_news_a_but_and_a_list_are_never_dropped_in_silence(said):
    t = K.whole(said, 100)
    assert t.endswith("…") and len(t) <= 101 and said.startswith(t[:-1])


def test_a_leading_clause_never_stands_alone():
    t = K.whole("When Claude is out during the exam and nobody is there to put it right before the morning comes, Ananta is not marked down for any of it at all.", 100)
    assert t.endswith("…") or "Ananta" in t


def test_new_change_book_lines_are_short_enough_to_show_whole():
    """From 26 Dec 2026, the day this check goes in, a plain line's first sentence is at most 100 letters, so Activity shows it whole. It began with
    22 Dec on its own branch, where no line was that young: put together with the lines of 24 Dec it was red (565, the second Claude's S8, P8)."""
    for ln in (ROOT / "docs" / "knowledge" / "changes.jsonl").read_text().splitlines():
        ch = json.loads(ln)
        if str(ch.get("date")) >= "2026-12-26" and ch.get("plain"):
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


# ---------------------------------------------------------------- 25 Dec 2026, what the second Claude found (565, S7)
def test_565_a_second_sentence_that_matters_is_marked():
    """S34: 19 of 217 real lines lost their end without a sign, among them that a change is not switched on."""
    w = lambda s: K.whole(s, 100)          # noqa: E731
    assert w("The rule that stops a second options trade after a bad first one now knows what the first trade did. Still switched off until the live day.").endswith("did…")
    assert w("The live code would have skipped one trade in three because it did not know where the stop was. It now reads the same stop the paper line uses.").endswith("was…")
    assert w("Ananta now reads the 21 life-science companies' own announcements every evening (results dates, inspections, deals) and compares the group with the index. "
             "Still no trade changes.").endswith("evening…")
    s = w("Before going live, three simple filters are tested on 24 years of history; only a pass, with your yes, changes the live rule.")
    assert s.endswith("…") and not s.endswith("only a pass…") and not s.endswith("only a pass"), s
    assert w("Only your iPhone 17 Pro rings. Everyone else sees what is new when they open the app.") == "Only your iPhone 17 Pro rings"


def test_565_the_morning_views_row_keeps_its_number():
    """Markets, every day since the note names its day: "On Wed 23 Dec foreign institutions..." and nothing after it."""
    from jarvis.india import places as P, surfaces as IS

    said = IS._view_points(["The fear gauge is at 13.07, -16% against its ten-week average.", "On Wed 23 Dec foreign institutions bought ₹14 crore and domestic institutions bought ₹160 crore."])
    line = next(x for x in said if "nstitutions" in str(x))
    rows = P._morning_rows(line)
    assert [(r["title"], r["sub"], r["right"]) for r in rows] == [("Foreign investors", "Bought · Wed 23 Dec", "₹14 cr"), ("Indian institutions", "Bought · Wed 23 Dec", "₹160 cr")]
    said = IS._view_points(["On Wed 23 Dec foreign institutions sold ₹2,014 crore."])
    assert [(r["title"], r["sub"], r["right"]) for r in P._morning_rows(said[0])] == [("Foreign investors", "Sold · Wed 23 Dec", "₹2,014 cr")]
    old = P._morning_rows("Foreign institutions sold ₹14 cr · domestic bought ₹160 cr")
    assert [(r["title"], r["sub"], r["right"]) for r in old] == [("Foreign investors", "Sold", "₹14 cr"), ("Indian institutions", "Bought", "₹160 cr")]


def test_565_a_reason_says_what_happened():
    from jarvis.india import places as P

    said = P._move_why('Press Release: Shalimar Paints Limited has informed the Exchange regarding a press release dated December 22, 2026, titled "Shalimar wins 10.62 million of tile export orders"')
    assert said == "Shalimar wins 10.62 million of tile export orders"
    cut = P._move_why('Press Release: Shalimar Paints Limited has informed the Exchange regarding a press release dated December 22, 2026, titled "Shalimar wins 10.62 million of tile export orders a')
    assert cut == "Shalimar wins 10.62 million of tile export orders…"                       # cut in the file already: the sign says so
    assert P._move_why("Trading Window: Hubtown Limited has informed the Exchange regarding the Trading Window closure") == "Its insiders may not trade for now"
    assert P._move_why("Results: net profit has fallen 40% on the year").startswith("Results: net profit has fallen 40%")      # only a filing loses what follows its name
    assert P._move_why("Price movement: Significant movement in price has been observed in X Limited. The Exchange ...") == "The exchange asked about the move"


def test_565_an_ungraded_holdings_line_is_whole(monkeypatch):
    from jarvis.india import places as P

    pg = P.holding_page({"symbol": "IRFC", "action": "hold", "grade": "-", "value_inr": 1000, "pnl_pct": 2.0,
                         "why": "Not graded: it is not among the 250 most-traded stocks, so Ananta has no price study on it and does not cut it. It is 1% of your stocks."})
    line = next(x["text"] for x in pg["parts"] if x.get("t") == "line")
    assert line == "It is not among the 250 most-traded stocks, so Ananta has no price study on it and does not cut it" or line.rstrip(".") == "It is not among the 250 most-traded stocks, so Ananta has no price study on it and does not cut it"


def test_565_activity_and_cryptos_home_keep_their_lengths(monkeypatch):
    """Green with the code broken: Activity cut to 46 letters again, crypto's Home rows long again, a "but" dropped."""
    import inspect

    from jarvis.service import places as SP

    assert "K.whole(gist[:1].upper() + gist[1:], 100)" in inspect.getsource(SP.change_rows)
    long = K.row("A change", "Every morning the plan and the open list are checked against each other and you hear only of a mismatch")
    assert K.nwords(K.short_sub(long)["sub"]) <= 9 and "K.short_sub(r) for r in did" in inspect.getsource(SP.home)
    t = K.whole("Every index page now counts its change from the exchange's own close, which Zerodha's app does as well, but the movers do so from Monday on.", 100)
    assert t.endswith("…"), t          # the "but" is left out: the reader has to see that something is


def test_565_how_a_change_was_checked_reads_as_a_sentence():
    """25 Dec 2026 (565's second Claude, S24): "A test: 11): the trail file itself run with node", "A test: app) and (records", and "Who asked for it: Seen
    again at 00:30"."""
    import re

    from jarvis.service import places as SP

    f = SP._checked_points
    assert f("tests/test_sheet_back_582.py (11): the trail file itself run with node (no copy of it)") == ["11 tests: the trail file itself run with node (no copy of it)"]
    assert f("tests/test_a.py (app) and tests/test_b.py (records); the full suite on the branch") == ["2 tests of the change", "The full suite on the branch"]
    assert f("tests/test_x.py (23); ten breaks on purpose each turned it red.") == ["23 tests of the change", "Ten breaks on purpose each turned it red"]
    assert f("tests/test_w.py (the side named; one blip low); the live check (~/ananta_runs/x.md)")[0] == "A test: the side named; one blip low"
    assert f("tests/test_r.py (4 tests, one with a real runaway regular expression stopped in one second)") == ["4 tests: one with a real runaway regular expression stopped in one second"]
    rows = [json.loads(x) for x in (ROOT / "docs" / "knowledge" / "changes.jsonl").read_text().splitlines() if x.strip()]
    for ch in rows:                                                     # the whole book: no count or word with only the closing half of its bracket
        for x in f(ch.get("checked")):
            assert not re.match(r"(?:A|\d+) tests?: [\w ]{1,24}\)", x), (ch.get("date"), x)
    titles = lambda why: [p.get("title") for p in SP.change_page({"date": "2026-12-25", "words": "The first. The second.", "why": why, "status": "built", "market": "india"})["parts"]]          # noqa: E731
    assert "Why it was needed" in titles("Seen again at 00:30 Indian time on 25 Dec, with no candles of 24 Dec at hand.") and "Who asked for it" not in titles("Seen again at 00:30 Indian time on 25 Dec.")
    assert "Who asked for it" in titles("Madhav, 11 Nov: \"simple language\"")


def test_565_the_averages_are_named_in_words_that_read():
    """S36: "Above its 50, long-term average and below its one-month averages" on the Nifty's page, and "plus 5 random random-pick stocks" in an answer."""
    from jarvis.india import askwords, plain

    assert plain.scrub({"text": "Above its 50, 200-day and below its 20-day averages"})["text"] == "Above its ten-week and long-term averages and below its one-month average"
    assert plain.scrub({"text": "Below its 20, 50, 200-day averages"})["text"] == "Below its one-month and ten-week and long-term averages"
    assert plain.scrub({"text": "Above its 200-day averages"})["text"] == "Above its long-term average"
    said = next(rx.sub(to, "plus 5 random control stocks") for rx, to in askwords.__dict__[next(k for k, v in askwords.__dict__.items() if isinstance(v, list) and any("random-pick" in str(x) for x in v))]
                if rx.search("plus 5 random control stocks"))
    assert "random random" not in said and said.startswith("plus 5 random-pick stocks")
