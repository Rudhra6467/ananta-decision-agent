"""Flag 551 (22 Dec 2026; Madhav in chat, 21 Dec: "Yes to all your recommendations, let's lock them"): the morning note is Ananta's own lines, and no
model writes or changes a word of it. From 30 Oct to 21 Dec the model's note carried a made-up good-day / bad-day line on 31 of 35 mornings, came
back cut off nine times and empty once, and its reviewer objected to the last 22 in a row.

The expected results were written before the code (project doc plan-2026-12-22-what-we-expect-and-how-we-test.md). Made-up facts throughout."""
import datetime as dt
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KM = ("Today's market: uptrend, calm, middling breadth (at the 22 Dec close). On 2017-2023 history the options line was about level with random in this "
      "kind of market (Nifty +1.5 bp a trade against random over 203 days; Bank Nifty -2.0 bp a trade against random over 138 days). Background only: it "
      "changes no size, pause or call.")
GIFT = ("GIFT Nifty, the Nifty future that trades overnight, is up 0.3% from where it stood at the last NSE close (25,766 at 08:29 IST Wed 23 Dec, against "
        "25,692 at Tue 22 Dec's 15:30 close): it points to an open higher, the Nifty near 25,735. An indication only: the 09:15 open can differ, and "
        "nothing trades on it.")
OPT = ("The options line's plan for the 09:15 open (written 07:31 IST, on paper, one lot): Nifty: no trade at the open, whichever way it opens. Bank Nifty: "
       "no trade at the open, whichever way it opens. It looks again at 09:30, 09:45 and 10:15 from the first hour's bars, so a pass at the open is not a "
       "pass for the day. It was planned with the trend up, the fear gauge low, the US up overnight (the Nasdaq +1.6% on Tue 22 Dec), no scheduled event. "
       "No input was stale. Going by GIFT Nifty at 08:30: Nifty is indicated +0.3% (up): for that open the plan says no trade.")
SHORT = "Options line at 09:15: no trade whichever way either index opens; it looks again at 09:30, 09:45 and 10:15."
NAMES = {"MARICO": "Marico", "UNITDSPR": "United Spirits", "M&M": "Mahindra & Mahindra", "BAJAJ-AUTO": "Bajaj Auto", "MAHABANK": "Bank of Maharashtra"}


def _mv():
    spec = importlib.util.spec_from_file_location("india_morningview_551", ROOT / "scripts" / "india_morningview.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture
def mv(monkeypatch):
    from jarvis.india import askwords
    monkeypatch.setattr(askwords, "company_names", lambda: dict(NAMES))
    m = _mv()
    monkeypatch.setattr(m, "WAITS", ())
    monkeypatch.setattr(m, "_ist_now", lambda: dt.datetime(2026, 12, 23, 8, 30))          # never the real clock: these tests run on 23 Dec 2026 too
    return m


def facts(**lines):
    L = {"holdings": ["MARICO: filed an order (Tue 22 Dec 19:01 IST). It closed +1.5% on Tue 22 Dec.",
                      "No results, order, deal or dividend filing from the other 3 since Tue 22 Dec's close: M&M, BAJAJ-AUTO, UNITDSPR."],
         "view": ["US: the S&P 500 closed +0.6% (22 Dec), the Nasdaq +1.6%.", "Nifty closed at 25,465 on 22 Dec (-0.4%), in an uptrend: +3.4% against its ten-week "
                  "average, +6.0% against its long-term average; 60% of the 250 most-traded stocks are above their long-term average.",
                  "The fear gauge is at 13.38, -14% against its ten-week average.", KM, "On Tue 22 Dec foreign institutions sold ₹9,430 crore and domestic "
                  "institutions bought ₹7,655 crore.", GIFT],
         "plan": ["Ananta's research book makes 1 practice buy at the open (1 pullback): MAHABANK. Practice trades, not your money: a rule must prove itself before "
                  "it buys for your account.", OPT, "On your holdings it suggests: add to MARICO; tidy up UNITDSPR (too small to matter)."],
         "chances": ["The research book has closed 372 practice trades for +₹390,001 net; the options line has 38 sessions on record. No rule has proved itself yet, "
                     "so every chance here is a chance, not an edge."],
         "watch": ["Next options expiry: Nifty 29 Dec (monthly), Bank Nifty 29 Dec (monthly).", "The lines that decide the day's label: above 25,541 is an up day, "
                   "below 25,389 a down day.", "What Ananta cannot see: the US close on file is for 2026-12-22; the only overnight read is GIFT Nifty above (no live "
                   "Asian markets); crude, the dollar and the rupee readings lag several days. At 09:09 IST the pre-open's matched prices are sent to your phone.",
                   "Guardrails: a 5% loss stops the day; 22% below the peak pauses new buys."], "headline": "Nifty closed at 25,465 on 22 Dec (-0.4%). More."}
    L.update(lines)
    return {"session": "2026-12-23", "overnight": {"india": {"Nifty": {"date": "2026-12-22"}}}, "lines": L, "kind_of_market": {"words": KM}, "plan": {"options_line": {"words": OPT, "plan": {"short": SHORT}}},
            "scorecard": {"forecasts": {"reviewer": {"n": 33, "hits": 14, "brier_mean": 0.653}, "coin_flip_brier_mean": 0.667}}}


# ------------------------------------------------------------------------------------------------------------------------------ the words

def test_every_line_of_the_note_is_a_line_of_the_facts(mv):
    f = facts()
    said = {mv._said(x, NAMES) for k, v in f["lines"].items() if k != "headline" for x in v}
    own = {"Sir, this is Wednesday 23 Dec before the open. Your holdings first.", *[t for t, _ in mv.PARTS], ""}
    rows = mv.note_by_code(f).split("\n")
    assert [x for x in rows if x not in said and x not in own] == []
    assert said <= set(rows), "nothing of the facts is dropped in silence"


def test_the_parts_stand_under_their_own_headings_as_the_app_splits_them(mv):
    """The phone splits the note at headings on their own lines (jarvis/app/src/morning.tsx noteSections). On 18 and 21 Dec a repair had joined
    "... filing. The view" on one line, so the whole note showed as one block."""
    note = mv.note_by_code(facts())
    rows = [x.strip() for x in note.split("\n") if x.strip()]
    app = (ROOT / "jarvis/app/src/morning.tsx").read_text()
    heads = json.loads("[" + re.search(r"const heads = \[(.*?)\];", app).group(1) + "]")
    assert [x for x in rows if x in heads] == ["The view", "What Ananta is doing today", "Our chances, honestly", "Watch today"]
    assert rows[0].startswith("Sir, this is Wednesday 23 Dec before the open.")


def test_company_names_not_tickers(mv):
    note = mv.note_by_code(facts(holdings=["MARICO: filed an order.", "M&M: filed its results.", "BAJAJ-AUTO: filed a dividend."]))
    assert "Marico: filed an order." in note and "Mahindra & Mahindra: filed its results." in note and "Bajaj Auto: filed a dividend." in note
    assert "Bank of Maharashtra." in note and not re.search(r"MARICO|MAHABANK|UNITDSPR|BAJAJ", note)


def test_the_kind_of_market_sentence_stands_word_for_word(mv):
    f = facts()
    assert mv.kind_of_market_check(mv.note_by_code(f), f) == ""


def test_the_page_s_own_dates_are_no_change_to_the_market_sentence(mv):
    """Found in the rehearsal of 22 Dec: the page writes 2026-12-21 as 21 Dec, and the check on the page called the sentence changed."""
    km = ("Today's market: uptrend, calm, breadth missing (on file for the 2026-12-21 close, not the 2026-12-22 close). No history is looked up without a kind of "
          "market. Background only: it changes no size, pause or call.")
    f = facts(view=[km])
    f["kind_of_market"]["words"] = km
    note = mv.note_by_code(f)
    assert mv.note_problems(note, f) == [] and mv.note_problems(mv._on_page(note), f) == []
    assert "not the facts' sentence" in mv.kind_of_market_check(mv._on_page(note).replace("calm", "wild"), f)


def test_what_is_said_shorter_loses_no_fact_that_matters(mv):
    note = mv.note_by_code(facts())
    assert "filing from the other 3 since Tue 22 Dec's close." in note                                                          # the names stand on Home's card
    assert "it points to an open higher, the Nifty near 25,735" in note and "25,766" not in note
    assert "No input was stale." in note and "It was planned with" not in note
    quiet = "None of your 13 stocks has filed results, an order, a deal or a dividend since Mon 21 Dec's close: MARICO, M&M, BAJAJ-AUTO."
    assert "since Mon 21 Dec's close.\n" in mv.note_by_code(facts(holdings=[quiet, "Moved 2% or more on Mon 21 Dec with no filing: MARICO -2.3%."]))
    flat = OPT.replace("indicated +0.3% (up)", "indicated -0.0% (flat)")
    assert "Nifty is indicated flat: for that open" in mv.note_by_code(facts(plan=[flat]))
    stale = OPT.replace("No input was stale.", "Stale when it was planned: the fear gauge.")
    assert "It was planned with the trend up" in mv.note_by_code(facts(plan=[stale]))           # a stale input keeps the whole list


@pytest.mark.parametrize("line, said", [
    ("No results, order, deal or dividend filing from the other 2 since Tue 22 Dec's close, as far as the filings were read (to 11 pm in India on Tue 22 Dec): MARICO, M&M.",
     "No results, order, deal or dividend filing from the other 2 since Tue 22 Dec's close, as far as the filings were read (to 11 pm in India on Tue 22 Dec)."),
    ("No results, order, deal or dividend filing since Thu 17 Dec's close from the other 12: MARICO, M&M.", "No results, order, deal or dividend filing since Thu 17 Dec's close from the other 12.")])
def test_the_quiet_stocks_are_counted_not_listed(mv, line, said):
    assert mv._said(line, NAMES) == said                                        # today's order of words, and the order on file until 22 Dec


def test_no_good_day_and_no_bad_day(mv):
    assert not re.search(r"\b(?:good|bad) day\b", mv.note_by_code(facts()), re.I)


def test_every_corrected_close_is_named_never_counted(mv):
    """The breaker's N1 (22 Dec 2026): three real corrections of one day became "Zerodha has corrected 3 index closes", a sentence in no fact. The first
    version of this test had asked for that sentence."""
    real = [f"Zerodha revised {n}'s close of Thu 24 Dec from {a} to {b} after it was first read." for n, a, b in
            (("Nifty", "25,650.00", "25,655.00"), ("Bank Nifty", "62,950.00", "62,975.00"), ("the fear gauge", "13.05", "13.10"))]
    f = facts()
    f["lines"]["view"] = f["lines"]["view"][:2] + real + f["lines"]["view"][2:]
    note = mv.note_by_code(f)
    assert all(f"\n{x}\n" in note for x in real) and "has corrected" not in note and mv.note_problems(note, f) == []


def test_a_day_with_three_times_as_much_to_say_fits_and_names_what_it_leaves(mv):
    f = facts()
    f["lines"]["watch"] = (["Recent event: something (21 Dec)."] * 4 + ["Results today: " + ", ".join(f"NAME{i}" for i in range(60)) + ". A results day can gap either way."]
                           + ["F&O ban list today: " + ", ".join(f"BAN{i}" for i in range(40)) + "."] + f["lines"]["watch"])
    f["lines"]["holdings"] = [f"MARICO: filed an order number {i} (Tue 22 Dec 19:01 IST). It closed +1.5% on Tue 22 Dec." for i in range(12)]
    note = mv.note_by_code(f)
    page = mv._on_page(note)
    assert len(page) <= mv.ROOM and page.rstrip()[-1] == "."
    assert "Left out here for room: " in note and "the F&O ban list" in note and "Ask me and I will say it." in note
    assert "Guardrails: a 5% loss stops the day" in note and mv.kind_of_market_check(note, f) == ""
    said = {mv._said(x, NAMES) for k, v in f["lines"].items() if k != "headline" for x in v}
    for row in note.split("\n"):
        assert row in said or row in [t for t, _ in mv.PARTS] or row == "" or row.startswith(("Sir, ", "Left out here")), row      # whole lines only


@pytest.mark.parametrize("times", [6, 12, 30])
def test_a_full_note_never_leaves_out_the_kind_of_market_sentence(mv, times):
    """Madhav's "Yes to all" of 11 Dec: the note carries that sentence word for word. With nine corrected closes to name, the note of 18 Dec had dropped it."""
    long = [f"Zerodha revised Nifty's close of day {k} from 25,650.00 to 25,655.00 after it was first read, and it is named here with everything beside it." for k in range(times)]
    f = facts()
    f["lines"]["view"] = f["lines"]["view"][:2] + long + f["lines"]["view"][2:]
    note = mv.note_by_code(f)
    assert KM in note and mv.note_problems(note, f) == [] and len(mv._on_page(note)) <= mv.ROOM
    if times > 6:
        assert "Left out here for room: " in note and "closes that Zerodha corrected" in note.rsplit("Left out here for room: ", 1)[1]


def test_when_whole_lines_must_go_they_are_named_and_the_kind_of_market_stays(mv):
    """More to say than any list of what can wait covers: lines go from the end of the longest part, never the kind-of-market sentence, and the note says which part."""
    f = facts()
    f["lines"]["view"] = [f"Something new number {k} that no list knows, with enough words behind it to take up a good deal of the room on the page." for k in range(40)] + [KM]
    note = mv.note_by_code(f)
    assert len(mv._on_page(note)) <= mv.ROOM and KM in note and mv.note_problems(note, f) == []
    assert "Left out here for room: " in note and 'the end of "The view"' in note.rsplit("Left out here for room: ", 1)[1]


def test_the_room_is_smaller_than_what_the_page_keeps(mv):
    """One number in two places: the page's service cuts a longer note in silence. If its limit moves, this test asks for the script's to move too."""
    src = (ROOT / "jarvis/india/service.py").read_text()
    kept = int(re.search(r'f\["words"\], f\["review"\], f\["words_at"\] = plain\.text\(b\.words\)\[:(\d+)\]', src).group(1))
    assert mv.ROOM < kept


# ------------------------------------------------------------------------------------------------------------------------------ missing facts

def test_holdings_that_could_not_be_read_are_said_so(mv):
    assert "What your stocks filed since the last close could not be read this morning." in mv.note_by_code(facts(holdings=[]))


def test_a_part_with_nothing_on_file_says_so(mv):
    note = mv.note_by_code(facts(chances=[]))
    assert "Our chances, honestly\nNothing on file for this part this morning." in note
    empty = mv.note_by_code({"session": "2026-12-23"})
    assert empty.count("Nothing on file for this part this morning.") == 4 and mv.note_problems(empty, {"session": "2026-12-23"}) == []


# ------------------------------------------------------------------------------------------------------------------------------ the check on figures

def test_rupee_figures_are_found_in_the_facts(mv):
    """The check was wrong on every one of the 19 mornings it spoke since 23 Nov: the rupee sign's escape joined the figure (\\u20b9390,001 was read
    as 9390001), and 0.660 was not seen as 0.66."""
    f = {"lines": {"chances": ["372 trades for +₹390,001 net, −₹1,306 on one"]}, "brier": 0.66}
    assert mv.stray_numbers("+₹390,001 net, −₹1,306; the score is 0.660.", f) == []
    assert mv.stray_numbers("It made ₹9,999 and scored 0.661.", f) == ["0.661", "9999"]


def test_the_note_s_own_check(mv):
    f = facts()
    note = mv.note_by_code(f)
    assert mv.note_problems(note, f) == []
    assert mv.note_problems("", f) == ["the note is empty"]
    assert "the note ends in the middle of a sentence" in mv.note_problems(note.rstrip(".") + " and", f)
    assert any("figures the facts do not hold: 31415" in x for x in mv.note_problems(note + " Up 31,415.", f))
    assert any("kind-of-market" in x for x in mv.note_problems(note.replace("Background only", "Bet on it"), f))


# ------------------------------------------------------------------------------------------------------------------------------ the banner

NAMES_FILE = {"M&M": "Mahindra & Mahindra Limited", "LT": "Larsen & Toubro Limited", "360ONE": "360 ONE WAM LIMITED", "OIL": "Oil India Limited", "MARICO": "Marico Limited",
              "ETERNAL": "ETERNAL LIMITED", "TCS": "Tata Consultancy Services Limited", "MALLCOM": "Mallcom (India) Limited", "SBIN": "State Bank of India", "IT": "Nippon IT ETF"}


@pytest.fixture
def real_names(mv, monkeypatch, tmp_path):
    """The names as they really are on file: the voice's short list, with its gaps, and the exchange's own names beside it."""
    from jarvis.india import askwords
    (tmp_path / "manifests").mkdir()
    (tmp_path / "manifests/quotebook_names.json").write_text(json.dumps({k: {"name": v, "kind": "etf" if k == "IT" else "stock"} for k, v in NAMES_FILE.items()}))
    monkeypatch.setenv("ANANTA_INDIA_DATA", str(tmp_path))
    short = {"M&M": "Mahindra", "OIL": "Oil", "MARICO": "Marico", "ETERNAL": "Eternal", "TCS": "TCS", "MALLCOM": "Mallcom", "SBIN": "SBI"}
    monkeypatch.setattr(askwords, "company_names", lambda: dict(short))
    return short


def test_real_company_names_also_where_the_voice_s_list_has_none(mv, real_names):
    """The breaker's N4: with the real list the note said "LT" on 16 Dec and "360ONE" on 28 Oct, M&M was "Mahindra" and OIL was "Oil"."""
    codes = ["LT", "360ONE", "M&M", "OIL", "MARICO", "ETERNAL", "TCS", "MALLCOM", "SBIN"]
    f = facts(plan=["Ananta's research book makes 9 practice buys at the open (9 pullbacks): " + ", ".join(codes) + ". Practice trades, not your money."],
              holdings=["LT: filed an order (Tue 22 Dec 19:01 IST). It closed +1.5% on Tue 22 Dec."])
    f["plan"] = {**f["plan"], "picks": [{"symbol": c} for c in codes]}
    f["holdings_news"] = {"rows": [{"symbol": "LT"}]}
    note = mv.note_by_code(f)
    assert ("(9 pullbacks): Larsen & Toubro, 360 ONE WAM, Mahindra & Mahindra, Oil India, Marico, Eternal, TCS, Mallcom India, SBI. Practice") in note
    assert "\nLarsen & Toubro: filed an order" in note and mv.note_problems(note, f) == []
    f["plan"]["sector"] = "IT"
    assert mv._said("an IT day", mv.stock_names(f)) == "an IT day"                 # a fund's code or a plain word is no company


@pytest.mark.parametrize("code, short, full, said", [
    ("DRREDDY", "DR Reddy", "Dr. Reddy's Laboratories Limited", "Dr Reddy"), ("BECTORFOOD", "MRS Bectors Food Specialities", "Mrs. Bectors Food Specialities Limited",
                                                                              "Mrs Bectors Food Specialities"),
    ("TATACONSUM", "TATA Consumer Products", "TATA CONSUMER PRODUCTS LIMITED", "Tata Consumer Products"), ("JINDALSTEL", "Jindal STEEL", "JINDAL STEEL LIMITED", "Jindal Steel"),
    ("SHREECEM", "SHREE Cement", "SHREE CEMENT LIMITED", "Shree Cement"), ("GMRAIRPORT", "GMR Airports", "GMR AIRPORTS LIMITED", "GMR Airports"),
    ("IIFL", "IIFL Finance", "IIFL FINANCE LIMITED", "IIFL Finance"), ("IFCI", "IFCI", "IFCI LIMITED", "IFCI"), ("RPSGVENT", "RPSG Ventures", "RPSG VENTURES LIMITED", "RPSG Ventures"),
    ("SBIN", "SBI", "State Bank of India", "SBI"), ("ONGC", "ONGC", "Oil & Natural Gas Corporation Limited", "ONGC")])
def test_a_name_is_written_as_people_write_it(mv, monkeypatch, tmp_path, code, short, full, said):
    """The breaker found "DR Reddy" on real mornings: the voice's list takes short words in capitals for initials."""
    from jarvis.india import askwords
    (tmp_path / "manifests").mkdir()
    (tmp_path / "manifests/quotebook_names.json").write_text(json.dumps({code: {"name": full, "kind": "stock"}}))
    monkeypatch.setenv("ANANTA_INDIA_DATA", str(tmp_path))
    monkeypatch.setattr(askwords, "company_names", lambda: {code: short})
    f = facts(plan=[f"Ananta's research book makes 1 practice buy at the open (1 pullback): {code}."])
    f["plan"] = {**f["plan"], "picks": [{"symbol": code}]}
    note = mv.note_by_code(f)
    assert f"(1 pullback): {said}." in note and mv.note_problems(note, f) == []


def test_a_code_that_stays_is_found_and_a_lost_list_is_said(mv, real_names, monkeypatch):
    from jarvis.india import askwords
    f = facts(plan=["Ananta's research book makes 1 practice buy at the open (1 pullback): MARICO."])
    f["plan"] = {**f["plan"], "picks": [{"symbol": "MARICO"}, {"symbol": "LT"}]}
    good = mv.note_by_code(f)
    assert mv.note_problems(good, f) == []
    assert mv.note_problems(good.replace("Marico", "MARICO"), f) == ["a stock stands under its exchange code: MARICO"]
    # a word inside another company's name is no code left standing (2 Nov to 22 Dec: PNB Housing Finance, E2E Networks, IIFL Finance)
    monkeypatch.setattr(askwords, "company_names", lambda: {"PNBHOUSING": "PNB Housing Finance", "PNB": "Punjab National Bank", "MARICO": "Marico"})
    g = facts(plan=["Ananta's research book makes 1 practice buy at the open (1 pullback): PNBHOUSING."])
    g["plan"] = {**g["plan"], "picks": [{"symbol": "PNBHOUSING"}, {"symbol": "PNB"}]}
    assert "PNB Housing Finance" in mv.note_by_code(g) and mv.note_problems(mv.note_by_code(g), g) == []
    monkeypatch.setattr(askwords, "company_names", lambda: {})
    monkeypatch.setenv("ANANTA_INDIA_DATA", "/nowhere")
    note = mv.note_by_code(f)
    assert "MARICO" in note and note.rstrip().endswith("The list of company names could not be read this morning, so the stocks stand under their exchange codes.")
    assert mv.note_problems(note, f) == []


def test_the_banner_s_first_sentence_carries_the_three_things_he_needs(mv):
    """The breaker's N3: the banner waits for the night digest, which keeps one sentence of at most 140 characters, so GIFT Nifty and the options line's
    plan never reached his phone."""
    from src.intelligence import digest
    f = facts()
    body = mv.push_words(f)
    first = "Nifty closed at 25,465 on Tue 22 Dec (-0.4%), GIFT Nifty points higher, and the options line plans no trade at the open."
    assert digest._first(body) == first and len(first) <= 140
    f["lines"]["view"][1] = "Nifty closed at 25,446 on 22 Dec (not final yet: the day's last trade, before Zerodha's official close) (-0.5%), in an uptrend: x"
    assert digest._first(mv.push_words(f)) == ("Nifty's last trade was 25,446 on Tue 22 Dec (-0.5%), GIFT Nifty points higher, and the options line plans no trade at the open.")
    f["lines"]["view"] = [x for x in f["lines"]["view"] if not x.startswith("GIFT")]
    f["plan"]["options_line"]["plan"]["short"] = "Options line at 09:15: buy a Nifty call if it opens higher; it looks again at 09:30, 09:45 and 10:15."
    assert digest._first(mv.push_words(f)) == "Nifty's last trade was 25,446 on Tue 22 Dec (-0.5%), and the options line may trade at the open."
    f["plan"] = {}
    assert digest._first(mv.push_words(f)) == "Nifty's last trade was 25,446 on Tue 22 Dec (-0.5%)."
    for x in (mv.push_words(facts()), mv.push_words(f)):
        assert "…" not in digest.compose([{"title": "Morning view · Wed 23 Dec", "body": x, "ts": "2026-12-23T03:01:00+00:00"}], "night")[1]


@pytest.mark.parametrize("gift, said", [("an open higher", "higher"), ("an open lower", "lower"), ("a flat open", "to a flat open")])
@pytest.mark.parametrize("move", ["-0.4%", "+10.4%", "unchanged"])
@pytest.mark.parametrize("final", [True, False])
@pytest.mark.parametrize("short", [SHORT, "Options line at 09:15: buy a Nifty call if it opens higher."])
def test_the_banner_s_first_sentence_always_fits(mv, gift, said, move, final, short):
    """The breaker's N11: "...no trade at the o…". The digest keeps 140 characters of one sentence; the longest case is 142 with the first words."""
    from src.intelligence import digest
    f = facts()
    mark = "" if final else " (not final yet: the day's last trade, before Zerodha's official close)"
    f["lines"]["view"][1] = f"Nifty closed at 25,446 on 22 Dec{mark} ({move}), in an uptrend: x"
    f["lines"]["view"][-1] = GIFT.replace("an open higher", gift)
    f["plan"]["options_line"]["plan"]["short"] = short
    got = digest._first(mv.push_words(f))
    assert len(got) <= 140 and got.endswith("at the open.") and f", GIFT Nifty points {said}, and the options line " in got and f"({move})" in got


def test_the_banner_without_a_trend_or_with_a_session_missing(mv):
    """The breaker's N12: no 05:20 reading and no sign-in. The page said that the data is a session behind; the phone said only where GIFT Nifty points."""
    from src.intelligence import digest
    f = facts()
    f["lines"]["view"][1] = "Nifty closed at 25,465 on 22 Dec (-0.4%): +3.4% against its ten-week average, +6.0% against its long-term average."
    assert digest._first(mv.push_words(f)).startswith("Nifty closed at 25,465 on Tue 22 Dec (-0.4%), GIFT Nifty points higher, and")
    f["overnight"] = {"india": {"Nifty": {"date": "2026-12-21"}},
                      "since_last_session": {"missing_sessions": ["2026-12-22"], "words": "The closes on file stop at Mon 21 Dec; Tue 22 Dec was a session, so the data is a session behind."}}
    for move in ("-0.6%", "unchanged"):
        for gift, said in (("an open higher", "higher"), ("a flat open", "to a flat open")):
            f["lines"]["view"][1] = f"Nifty closed at 25,563 on 21 Dec ({move}), in an uptrend: x"
            f["lines"]["view"][-1] = GIFT.replace("an open higher", gift)
            got = digest._first(mv.push_words(f))
            assert got == f"Nifty's newest close is Mon 21 Dec's, 25,563, GIFT Nifty points {said}, and the options line plans no trade at the open."
            assert len(got) <= 140
            # the breaker's N13: two evenings without a sign-in, so that day's close is not official either
            f["lines"]["view"][1] = f"Nifty closed at 25,554 on 21 Dec (not final yet: the day's last trade, before Zerodha's official close) ({move}), in an uptrend: x"
            got = digest._first(mv.push_words(f))
            assert got == f"Nifty's newest price is Mon 21 Dec's last trade, 25,554, GIFT Nifty points {said}, and the options line plans no trade at the open."
            assert len(got) <= 140


def test_the_banner_is_whole_sentences(mv):
    f = facts()
    got = mv.push_words(f)
    first = "Nifty closed at 25,465 on Tue 22 Dec (-0.4%), GIFT Nifty points higher, and the options line plans no trade at the open."
    assert got == first and len(first + " " + SHORT) > 220                       # the plan's own sentence does not fit behind it, so it is not cut: it stays away
    f["plan"]["options_line"]["plan"]["short"] = "Options line at 09:15: Bank Nifty: " + "if it opens up, a short with a stop half a day's range against it; " * 3
    assert mv.push_words(f).endswith("GIFT Nifty points higher, and the options line may trade at the open.")
    f["lines"]["view"][1] = "Nifty closed at 25,446 on 22 Dec (not final yet: the day's last trade, before Zerodha's official close) (-0.5%), in an uptrend: x"
    assert mv.push_words(f).startswith("Nifty's last trade was 25,446 on Tue 22 Dec (-0.5%), ")
    assert mv.push_words({"lines": {"headline": "No market reading yet. More words."}}) == "No market reading yet."
    assert mv.push_words({}) == "The morning view is on the page."


# ------------------------------------------------------------------------------------------------------------------------------ the whole run

ODDS = '{"scenarios": {"bull": 0.43, "bear": 0.30, "neutral": 0.27}, "basis": "the Nasdaq rose"}'


def _run(mv, monkeypatch, model, f=None, keep=None):
    """morning() with a stand-in page: what it asked the model, what it put on the page, what it sent to the phone."""
    from jarvis.india import plain
    f, asked, posted, pushed = f or facts(), [], [], []

    def claude(prompt, m, room=0):
        asked.append(prompt)
        a = model[min(len(asked), len(model)) - 1]
        if isinstance(a, Exception):
            raise a
        return a

    def get(path):
        return {**f, "words": (keep(posted[-1]["words"]) if keep else plain.text(posted[-1]["words"]))} if posted else dict(f)
    monkeypatch.setattr(mv, "claude", claude)
    monkeypatch.setattr(mv, "_get", get)
    monkeypatch.setattr(mv, "_post", lambda url, body, *a, **k: posted.append(body) or {})
    monkeypatch.setattr(mv, "_push", lambda t, b: pushed.append((t, b)))
    monkeypatch.setattr(mv, "_ist_now", lambda: dt.datetime(2026, 12, 23, 8, 30))
    monkeypatch.setattr(sys, "argv", ["india_morningview", "morning"])
    return mv.morning(), asked, posted, pushed


def test_no_model_writes_the_note(mv, monkeypatch):
    rc, asked, posted, pushed = _run(mv, monkeypatch, [ODDS])
    assert rc == 0 and len(asked) == 1 and "independent reader of the FACTS" in asked[0]
    assert posted[0]["words"] == mv.note_by_code(facts())
    other = _run(_mv_like(mv), monkeypatch, ['{"scenarios": {"bull": 1, "bear": 0, "neutral": 0}, "basis": "A good day is Nifty above 30,000."}'])
    assert other[2][0]["words"] == posted[0]["words"] and "30,000" not in other[2][0]["review"]
    assert pushed == [("Morning view · Wed 23 Dec", mv.push_words(facts()))]


def _mv_like(mv):
    return mv


def test_the_second_reader_s_odds_stand_beside_their_record(mv, monkeypatch):
    _, _, posted, _ = _run(mv, monkeypatch, [ODDS])
    assert posted[0]["reviewer_scenarios"] == {"bull": 0.43, "bear": 0.3, "neutral": 0.27} and posted[0]["reviewer_basis"] == "the Nasdaq rose"
    assert posted[0]["review"] == ("A separate reader of the same facts gives this session: up 43%, down 30%, flat 27%. Its record so far: right on 14 of 33 sessions, an error "
                                   "score of 0.653 against 0.667 for a coin flip (lower is better). It is written down before the open and scored after the close; nothing "
                                   "trades on it.")
    assert "orrection" not in posted[0]["review"], "the page's old repair (drop_unsupported) must not touch the note"


@pytest.mark.parametrize("trouble", [RuntimeError("HTTP Error 400: credit balance is too low"), TimeoutError("timed out"), RuntimeError("no model key")])
def test_without_claude_the_note_still_comes_whole(mv, monkeypatch, trouble):
    rc, _, posted, pushed = _run(mv, monkeypatch, [trouble])
    assert rc == 0 and posted[0]["words"] == mv.note_by_code(facts()) and posted[0]["reviewer_scenarios"] is None
    assert posted[0]["review"] == "No second opinion this morning: the second reader could not run."
    assert pushed == [("Morning view · Wed 23 Dec", mv.push_words(facts()))]


@pytest.mark.parametrize("answer", ["I would rather not.", '{"scenarios": {"bull": "high"}, "basis": 3}', '{"scenarios": {"bull": 0, "bear": 0, "neutral": 0}}', ""])
def test_nonsense_from_the_second_reader_is_asked_once_more_then_said(mv, monkeypatch, answer):
    rc, asked, posted, _ = _run(mv, monkeypatch, [answer])
    assert rc == 0 and len(asked) <= 2 and posted[0]["reviewer_scenarios"] is None
    assert posted[0]["review"].startswith("No second opinion this morning: the second reader's answer could not be read.")


@pytest.mark.parametrize("sc", [{"bull": 1.4, "bear": -0.2, "neutral": -0.2}, {"bull": 0.6, "bear": 0.4, "neutral": 0.4}, {"bull": 0.3, "bear": 0.3, "neutral": 0.3}, {"bull": 0.6}, {"bull": 0.4, "bear": 0.3}, {"bull": 1, "bear": 1, "neutral": 1}, {"bull": 0, "bear": 0, "neutral": 0},
                                {"bull": "high", "bear": 0.3, "neutral": 0.3}, {"bull": None, "bear": 0.5, "neutral": 0.5}, {"bull": True, "bear": 0.0, "neutral": 0.0}, [0.4, 0.3, 0.3],
                                {"bull": float("inf"), "bear": 0.3, "neutral": 0.3}, {"bull": float("nan"), "bear": 0.5, "neutral": 0.5}])
def test_odds_that_are_no_odds_are_not_shown(mv, monkeypatch, sc):
    """The breaker's N6: "up 140%, down -20%, flat -20%", "up 100%" from a single number, "up nan%" and a broken row in the ledger."""
    monkeypatch.setattr(mv, "claude", lambda *a, **k: json.dumps({"scenarios": sc, "basis": "x"}))
    got, _, why = mv.second_reader(facts())
    assert got is None and why == "the second reader's answer could not be read"


def test_odds_in_percent_or_a_little_off_are_put_right(mv, monkeypatch):
    for sc in ({"bull": 41, "bear": 33, "neutral": 26}, {"bull": 0.41, "bear": 0.33, "neutral": 0.27}):
        monkeypatch.setattr(mv, "claude", lambda *a, **k: json.dumps({"scenarios": sc, "basis": "x"}))
        got = mv.second_reader(facts())[0]
        assert abs(sum(got.values()) - 1) < 1e-9 and got["bull"] == pytest.approx(0.41, abs=0.005)


def test_a_cut_answer_still_gives_its_odds(mv, monkeypatch):
    _, _, posted, _ = _run(mv, monkeypatch, ['{"scenarios": {"bull": 0.4, "bear": 0.4, "neutral": 0.2}, "basis": "two US fa'])
    assert posted[0]["reviewer_scenarios"] == {"bull": 0.4, "bear": 0.4, "neutral": 0.2}


def test_a_page_that_keeps_something_else_is_said(mv, monkeypatch, capsys):
    _, _, _, pushed = _run(mv, monkeypatch, [ODDS], keep=lambda w: w[:1000])
    assert pushed[0][1].startswith("Note held back (the page does not hold the note as it was written). ")
    assert "held back from the phone" in capsys.readouterr().out


def test_a_wrong_figure_in_the_note_holds_it_back(mv, monkeypatch):
    f = facts()
    monkeypatch.setattr(mv, "note_by_code", lambda f_, **k: "Sir, Nifty at 31,415. " + KM)
    _, _, posted, pushed = _run(mv, monkeypatch, [ODDS], f=f)
    assert posted[0]["review"].startswith("Held back from the phone (only the headline went): figures the facts do not hold: 31415. ")
    assert pushed[0][1].startswith("Note held back (figures the facts do not hold: 31415). Nifty closed at 25,465")


def test_the_service_that_does_not_answer_is_said_on_the_phone(mv, monkeypatch):
    pushed = []

    def down(path):
        raise ConnectionRefusedError("refused")
    monkeypatch.setattr(mv, "_get", down)
    monkeypatch.setattr(mv, "_push", lambda t, b: pushed.append((t, b)))
    assert mv.morning() == 1
    assert pushed == [("Morning view · not written", "This morning's note could not be written: Ananta's India service did not answer.")]


@pytest.mark.parametrize("newest, today, said", [
    ("2026-12-22", "2026-12-23", "No morning note today: last night's data did not come in, and the newest view is for Tue 22 Dec."),
    (None, "2026-12-23", "No morning note today: last night's data did not come in."),
    ("2026-12-24", "2026-12-25", None),                                        # Christmas: India is shut
    ("2026-12-24", "2026-12-26", None),                                        # a Saturday
    ("2027-01-25", "2027-01-26", None)])                                       # Republic Day
def test_a_session_s_morning_without_new_data_is_said_and_a_holiday_is_quiet(mv, monkeypatch, newest, today, said):
    """Found by playing the days ahead: the run that makes the facts did not finish, the note was skipped, and nobody was told."""
    from jarvis.india import livesession
    pushed = []
    monkeypatch.setattr(livesession, "_holidays", lambda: {dt.date(2026, 12, 25), dt.date(2027, 1, 26)})
    monkeypatch.setattr(mv, "_get", lambda p: {**facts(), "session": newest})
    monkeypatch.setattr(mv, "_push", lambda t, b: pushed.append((t, b)))
    monkeypatch.setattr(mv, "_post", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no note may be posted")))
    monkeypatch.setattr(mv, "_ist_now", lambda: dt.datetime.fromisoformat(today + "T08:30:00"))
    monkeypatch.setattr(sys, "argv", ["india_morningview", "morning"])
    assert mv.morning() == (1 if said else 0)
    assert pushed == ([("Morning view · not written", said)] if said else [])


def test_without_the_holiday_list_a_quiet_morning_stays_quiet(mv, monkeypatch):
    """A holiday must never ring the phone; when the exchange's list cannot be read, the log alone says it."""
    from jarvis.india import livesession
    pushed = []
    monkeypatch.setattr(livesession, "_holidays", lambda: set())
    monkeypatch.setattr(mv, "_get", lambda p: {**facts(), "session": "2026-12-24"})
    monkeypatch.setattr(mv, "_push", lambda t, b: pushed.append((t, b)))
    monkeypatch.setattr(mv, "_ist_now", lambda: dt.datetime(2026, 12, 25, 8, 30))
    monkeypatch.setattr(sys, "argv", ["india_morningview", "morning"])
    assert mv.morning() == 0 and pushed == []


def test_a_service_that_is_just_starting_is_waited_for(mv, monkeypatch):
    monkeypatch.setattr(mv, "WAITS", (0.001, 0.001))
    calls = []

    def flaky():
        calls.append(1)
        if len(calls) < 3:
            raise ConnectionRefusedError("refused")
        return {"ok": 1}
    assert mv._patient(flaky, "x") == {"ok": 1} and len(calls) == 3


def _india(mv, monkeypatch, post, clock="08:30"):
    """The India service as the script sees it: the facts it gives, what is posted to it, and the phone."""
    import copy
    page, posts, pushed = copy.deepcopy(facts()), [], []
    monkeypatch.setattr(mv, "_get", lambda p: copy.deepcopy(page))
    monkeypatch.setattr(mv, "_post", lambda url, body, *a, **k: post(page, posts, body))
    monkeypatch.setattr(mv, "claude", lambda *a, **k: ODDS)
    monkeypatch.setattr(mv, "_push", lambda t, b: pushed.append((t, b)))
    monkeypatch.setattr(mv, "_ist_now", lambda: dt.datetime.fromisoformat(f"2026-12-23T{clock}:00"))
    monkeypatch.setattr(mv, "WAITS", (0.001, 0.001))
    monkeypatch.setattr(sys, "argv", ["india_morningview", "morning"])
    return page, posts, pushed


def test_a_lost_answer_never_sends_the_note_twice(mv, monkeypatch):
    """The breaker's N5: the page had the note, its answer got lost, the note was posted again, and the second reader's odds stood in the ledger up to four
    times. That ledger is never edited."""
    def post(page, posts, body):
        posts.append(body)
        page["words"] = mv._on_page(body["words"])
        raise TimeoutError("timed out")
    _, posts, pushed = _india(mv, monkeypatch, post)
    assert mv.morning() == 0 and len(posts) == 1
    assert len(pushed) == 1 and pushed[0][0] == "Morning view · Wed 23 Dec" and pushed[0][1].startswith("Nifty closed at 25,465")


def test_a_page_that_really_did_not_take_it_is_asked_again(mv, monkeypatch):
    def post(page, posts, body):
        posts.append(body)
        if len(posts) < 3:
            raise ConnectionResetError("reset")
        page["words"] = mv._on_page(body["words"])
        return {"ok": True}
    _, posts, pushed = _india(mv, monkeypatch, post)
    assert mv.morning() == 0 and len(posts) == 3 and pushed[0][1].startswith("Nifty closed at 25,465")


@pytest.mark.parametrize("clock, first", [("08:30", "Sir, this is Wednesday 23 Dec before the open. Your holdings first."),
                                          ("16:40", "Sir, this is Wednesday 23 Dec, written after the open. Your holdings first.")])
def test_a_note_written_again_on_purpose_says_when(mv, monkeypatch, clock, first):
    """--again: a note written after 09:15 in India must not call itself "before the open". Only the run that writes it looks at the clock (the breaker's
    N9): the morning hunt composes the same note at 19:00 in India, and must get the words that stand on the page."""
    def post(page, posts, body):
        posts.append(body)
        page["words"] = mv._on_page(body["words"])
        return {}
    _, posts, _ = _india(mv, monkeypatch, post, clock)
    monkeypatch.setattr(mv.sys, "argv", ["x", "morning", "--again"])
    assert mv.morning() == 0 and posts[0]["words"].split("\n")[0] == first
    assert mv.note_by_code(facts()).split("\n")[0].endswith("before the open. Your holdings first.")
    assert mv.note_by_code(facts(), late=True).split("\n")[0].endswith("written after the open. Your holdings first.")


@pytest.mark.parametrize("clock, sent", [("08:30", True), ("09:14", True), ("09:15", False), ("16:40", False)])
def test_no_note_about_the_open_after_the_open(mv, monkeypatch, clock, sent):
    """The breaker's N8: a Mac that woke late sent "before the open" after India had closed."""
    def post(page, posts, body):
        posts.append(body)
        page["words"] = mv._on_page(body["words"])
        return {}
    _, posts, pushed = _india(mv, monkeypatch, post, clock)
    assert mv.morning() == (0 if sent else 1) and len(posts) == (1 if sent else 0)
    if not sent:
        assert pushed == [("Morning view · not written", "No morning note today: it was due before India's open, and this Mac was late.")]


def test_a_page_that_does_not_take_the_note_is_said(mv, monkeypatch):
    pushed = []
    monkeypatch.setattr(mv, "_get", lambda p: facts())
    monkeypatch.setattr(mv, "claude", lambda *a, **k: ODDS)
    monkeypatch.setattr(mv, "_post", lambda *a, **k: (_ for _ in ()).throw(OSError("gone")))
    monkeypatch.setattr(mv, "_push", lambda t, b: pushed.append((t, b)))
    monkeypatch.setattr(mv, "_ist_now", lambda: dt.datetime(2026, 12, 23, 8, 30))
    monkeypatch.setattr(sys, "argv", ["india_morningview", "morning"])
    assert mv.morning() == 1 and pushed[0][1].startswith("The note is written, but the page did not take it. Nifty closed at 25,465")


def test_the_banner_s_title_is_one_the_digest_knows(mv, monkeypatch):
    """src/intelligence/digest.py and paper_watch.py sort the notes by their title."""
    _, _, _, pushed = _run(mv, monkeypatch, [ODDS])
    for name in ("digest.py", "paper_watch.py"):
        assert "Morning view" in (ROOT / "src/intelligence" / name).read_text()
    assert re.match(r"^Morning view ·", pushed[0][0])


# ------------------------------------------------------------------------------------------------------------------------------ through the real page

def test_through_the_real_page_and_back(mv, monkeypatch, tmp_path):
    """The note goes through the India service as it runs today, comes back whole, and the phone would show its parts."""
    from fastapi.testclient import TestClient

    from jarvis.india import service, views
    f = facts()
    f["session"] = "2099-01-05"
    d = tmp_path / "paper" / "morningview"
    d.mkdir(parents=True)
    (d / "2099-01-05.json").write_text(json.dumps(f))
    monkeypatch.setattr(views, "DATA", tmp_path)
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))
    c = TestClient(service.app, base_url="http://127.0.0.1:8110", client=("127.0.0.1", 50000))
    note = mv.note_by_code(f)
    r = c.post("/v3/morning/words", json={"session": "2099-01-05", "words": note, "review": mv.second_words({"bull": .43, "bear": .3, "neutral": .27}, "", f)})
    assert r.status_code == 200
    back = c.get("/v3/morning/facts").json()
    assert back["words"] == mv._on_page(note) and "words_taken_out" not in back
    assert back["sealed"]["before_open"] is True
    rows = back["words"].split("\n")
    assert [x for x in rows if x in [t for t, _ in mv.PARTS]] == [t for t, _ in mv.PARTS]
    assert "IST" not in back["words"] and "Indian time" in back["words"]


def test_the_names_come_from_the_apps_one_data_folder(mv, tmp_path, monkeypatch):
    """23 Dec 2026 (flag 566): the script named India's data folder itself, a second place for the same fact, and the firewall's scan was red from
    02:43. It reads the folder that jarvis/india/views.py names; the setting still comes first, as every test here uses it."""
    from jarvis.india import views
    assert "ananta_data" not in (ROOT / "scripts" / "india_morningview.py").read_text()
    (tmp_path / "a" / "manifests").mkdir(parents=True)
    (tmp_path / "b" / "manifests").mkdir(parents=True)
    (tmp_path / "a" / "manifests" / "quotebook_names.json").write_text(json.dumps({"ZZTEST": {"name": "Zeta Test Limited", "kind": "stock"}}))
    (tmp_path / "b" / "manifests" / "quotebook_names.json").write_text(json.dumps({"ZZTEST": {"name": "Other Test Limited", "kind": "stock"}}))
    f = {"plan": {"picks": [{"symbol": "ZZTEST"}]}}
    monkeypatch.setattr(views, "DATA", tmp_path / "a")
    monkeypatch.delenv("ANANTA_INDIA_DATA", raising=False)
    assert mv.stock_names(f).get("ZZTEST") == "Zeta Test"
    monkeypatch.setenv("ANANTA_INDIA_DATA", str(tmp_path / "b"))
    assert mv.stock_names(f).get("ZZTEST") == "Other Test"
