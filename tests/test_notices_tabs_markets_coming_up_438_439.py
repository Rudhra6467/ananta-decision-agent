"""Flags 438 and 439 (Madhav in chat, 10 Dec 2026: "Yes please add and do necessary changes"): Notices in two tabs, For you and What's
new (the change book's plain sentences, This week / Earlier, how long ago); Markets' Coming up (the one calendar, results meetings for his
holdings and the big banks, the monthly Bank Nifty expiry; no beat or miss). And the note's Open / Later category (flag 392)."""
import datetime as dt

from jarvis import placekit as K
from jarvis.india import places as IP
from jarvis.service import places as P

TODAY = dt.date(2026, 12, 10)
BOOK = [
    {"date": "2026-12-09", "market": "india", "area": "safety", "words": "Route B built switched off.", "plain": ["The options money's own two stops are built, switched off."]},
    {"date": "2026-11-20", "market": "both", "area": "app", "words": "Charts.", "plain": ["Charts open in a sheet."]},
    {"date": "2026-12-08", "market": "crypto", "area": "crypto_dial", "words": "Dial words.", "plain": ["Crypto only."]},
]


def test_whats_new_is_grouped_this_week_and_earlier(monkeypatch):
    from jarvis import selfknow
    monkeypatch.setattr(selfknow, "recent", lambda days=30, market=None, now=None, limit=40: [r for r in BOOK if r["market"] in (market, "both")])
    parts = P.whats_new("india", today=TODAY)
    assert [p["title"] for p in parts] == ["This week", "Earlier"]
    assert all(p["tags"] == ["new"] for p in parts)
    wk = parts[0]["rows"][0]
    assert wk["title"] == "Safety" and wk["right"] == "Yesterday" and wk["sub"].startswith("The options money's own")
    assert wk["to"]["sheet"]["secondary"] == "Close" and "Route B built switched off." in wk["to"]["sheet"]["text"]
    assert parts[1]["rows"][0]["right"] == "20 days ago"
    assert "Crypto only." not in str(parts), "the other market's changes stay out"


def test_notices_page_has_the_two_tabs_and_tags_everything():
    page = {"parts": [K.chips(P.NEW_TABS)] + P._for_you([K.line("Nothing needs you right now.")]) + [{**K.line("x"), "tags": ["new"]}]}
    chips = page["parts"][0]
    assert [c["label"] for c in chips["items"]] == ["For you", "What's new"]
    assert all(p.get("tags") in (["you"], ["new"]) for p in page["parts"][1:])


def test_coming_up_reads_the_calendar_the_results_and_the_expiry():
    events = [{"date": "2026-12-12", "what": "India inflation (CPI) for November"},
              {"date": "2027-02-05", "what": "RBI monetary policy decision (the MPC meets 3-5 Feb)", "options_line_event_day": True},
              {"date": "2026-12-01", "what": "Old"}]
    results = {"2026-12-14": ["MARICO", "HDFCBANK", "INFY"]}
    mv = {"expiry": {"by_index": {"BANKNIFTY": {"date": "2026-12-29", "monthly": True}}}, "holdings": ["MARICO: filed its results for the quarter ended 30 Nov (Outcome of Board Meeting, Thu 10 Dec 18:27 IST). It closed +0.3% on Thu 10 Dec."]}
    rows = IP.coming_up([{"symbol": "MARICO"}], mv, today=TODAY, events=events, results=results)
    titles = [r["title"] for r in rows]
    assert rows[0]["right"] == "Filed" and rows[0]["sub"] == "Results, Thu 10 Dec", "a holding's results once filed, first"
    assert "India inflation" in titles and "RBI rate decision" in titles and "Old" not in titles
    assert any("results, held" in r["sub"] for r in rows)
    assert any("bank results" in r["sub"] for r in rows) and not any("INFY" in t.upper() for t in titles)
    assert "Bank Nifty expiry" in titles
    assert not any(w in str(rows).lower() for w in ("beat", "missed")), "no beat or miss without analysts' estimates"


def test_open_and_later_category_is_sent():
    from src.intelligence import paper_watch as pw
    assert pw.NOTE_CATEGORY == "ananta_note"
    src = open(pw.__file__).read()
    assert '"categoryId": NOTE_CATEGORY' in src
