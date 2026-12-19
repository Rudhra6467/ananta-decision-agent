"""Flag 498 (18 Dec 2026). Madhav, with photos of Home, Markets and More: "What Ananta did in the home tab should be shown like coming up section
in markets tab"; "In the more tab, the first section proof tab should only have 3 items. We will combine them and show only 3 instead of 6
here. They look like seperate items now". His yes to the sketch: "Yes, let's get all this done". Two faults of Coming up go with it: "Results
filed" stood over a line saying nothing was filed, and names were cut in the middle of a word."""
import datetime as dt
import json

import pytest

from jarvis import placekit as K
from jarvis.india import livesession as L
from jarvis.india import places as P
from jarvis.india import surfaces as IS
from tests import test_places_india as TPI

india = TPI.india                      # the same small book the India screens' tests use

D = dt.date(2026, 12, 18)


def _did(h):
    return next(p for p in h["parts"] if p.get("title") == "What Ananta did")


def _outcome(day, exit_day, net, index="BANKNIFTY", ce=True):
    return {"date": day, "exit_day": exit_day, "index": index, "dir": 1 if ce else -1, "exit": "NEXTOPEN", "index_proxy": {"entry": 63953.5, "exit_px": 62965.1},
            "legs": {"option": {"tradingsymbol": "BANKNIFTY26DEC63800" + ("CE" if ce else "PE"), "lot": 30, "entry_realistic": 1065.45, "exit": 559.55, "net_rs_realistic": net}}}


OPEN = {"index": "BANKNIFTY", "exit": "NEXTOPEN", "option": "63400 PE", "option_type": "PE", "option_price_at_decision": 619.9, "option_price_now": 379.25, "paper_move_inr_per_lot": -7219}


# ---- Home: one card, what it did in the market, the result on the right
def test_home_shows_it_as_one_list_like_coming_up(india):
    sec = _did(P.home())
    assert "style" not in sec, "one card with thin lines, as Coming up is drawn, not a big card for each row"
    assert sec["more"] == K.tab("activity") and 1 <= len(sec["rows"]) <= 3
    assert all(r.get("right") for r in sec["rows"]), "each row has its result on the right"
    assert K.problems("home", P.home()) == []


def _world(monkeypatch, *, taken=(), outcomes=(), day="2026-12-18", is_open=True, events=()):
    monkeypatch.setattr(IS, "_sp1_outcomes", lambda: [json.loads(json.dumps(o)) for o in outcomes])
    monkeypatch.setattr(L, "options_today", lambda clk, fetch=None: {"day": day, "taken": [dict(x) for x in taken]})
    monkeypatch.setattr(IS, "_option_open", lambda x, clk: is_open)
    monkeypatch.setattr(P, "_events", lambda full=True: list(events))
    monkeypatch.setattr(P.dt, "date", type("_D", (dt.date,), {"today": classmethod(lambda c: c(2026, 12, 18))}))
    return P.did_rows(True, {"latest_session": day}, fetch=lambda s: {})


PLAN = ("2026-12-17", 0.5, K.row("Plan for Fri 18 Dec", "No change", icon="check", tag="note", to=K.to_page(K.page("The plan", [], ask_q="x"))))
CHANGE = ("2026-12-17", 0.9, K.row("Safety", "When Claude is out during the exam, Ananta…", right="Built", icon="check", tag="change"))


def test_the_open_put_the_closed_call_and_the_plan(monkeypatch):
    rows = _world(monkeypatch, taken=[OPEN], outcomes=[_outcome("2026-12-15", "2026-12-16", -8446.0), _outcome("2026-12-16", "2026-12-17", -15392.67)], events=[CHANGE, PLAN])
    assert [(r["title"], r["sub"], r["right"]) for r in rows] == [("Bank Nifty put", "Bought Fri 18 Dec", "Open"), ("Bank Nifty call", "Closed Thu 17 Dec", "−₹15,393"),
                                                                 ("Plan for Fri 18 Dec", "Stocks", "No change")]
    assert all(r["to"]["page"]["title"] == "Options trade" for r in rows[:2]), "a trade opens its own page (flag 457)"
    assert "Safety" not in str(rows), "a change to the app is not something Ananta did in the market"


def test_a_trade_already_scored_is_not_shown_twice(monkeypatch):
    rows = _world(monkeypatch, taken=[OPEN], outcomes=[_outcome("2026-12-18", "2026-12-18", 900.0, ce=False)])
    assert [(r["title"], r["sub"], r["right"]) for r in rows] == [("Bank Nifty put", "Closed Fri 18 Dec", "₹900")]


def test_closed_tonight_and_not_scored_yet_is_said(monkeypatch):
    rows = _world(monkeypatch, taken=[{**OPEN, "closed": True, "result": {"net_inr": -4100.0}}], is_open=False)
    assert [(r["sub"], r["right"], r["right_tone"]) for r in rows] == [("Closed Fri 18 Dec", "−₹4,100", "bad")]


def test_the_newest_two_trades_stocks_included(monkeypatch):
    buy = ("2026-12-17", 2, K.row("Bought Eternal", "For the Tata Power cut", right="₹10,309", icon="up", tag="trade", to=K.to_page(K.page("Trade", [], ask_q="x"))) | {"kind": "stocks"})
    rows = _world(monkeypatch, outcomes=[_outcome("2026-12-11", "2026-12-14", 14259.0), _outcome("2026-12-15", "2026-12-16", -8446.0)], events=[buy, PLAN])
    assert [r["title"] for r in rows] == ["Bought Eternal", "Bank Nifty call", "Plan for Fri 18 Dec"] and rows[0]["sub"] == "Thu 17 Dec" and rows[1]["right"] == "−₹8,446"


def test_home_stands_when_the_options_record_cannot_be_read(monkeypatch):
    monkeypatch.setattr(L, "options_today", lambda *a, **k: 1 / 0)
    monkeypatch.setattr(IS, "_sp1_outcomes", lambda: [])
    monkeypatch.setattr(P, "_events", lambda full=True: [PLAN])
    assert [r["title"] for r in P.did_rows(True, {"latest_session": "2026-12-18"}, fetch=lambda s: {})] == ["Plan for Fri 18 Dec"]


# ---- Coming up: true headings, whole words
def test_nothing_filed_is_never_under_results_filed():
    mv = {"holdings": ["JIOFIN: filed an acquisition or merger (Acquisition, Thu 17 Dec 18:27 IST). It closed +0.3% on Thu 17 Dec.",
                       "No results, order, deal or dividend filing since Thu 17 Dec's close from the other 12: IDEA, IRFC.",
                       "None of your 13 stocks has filed results, an order, a deal or a dividend since Thu 17 Dec's close: IDEA.",
                       "MARICO: filed a results call or presentation (Analyst Meet, Thu 17 Dec 18:27 IST)."]}
    assert P.coming_up([], mv, today=D, events=[], results={}) == []


def test_filed_results_name_the_company_and_the_day():
    mv = {"holdings": ["MARICO: filed its results for the quarter ended 31 Dec (Outcome of Board Meeting, Thu 17 Dec 18:27 IST). It closed +0.3% on Thu 17 Dec.", "TATAPOWER: filed its results."]}
    rows = P.coming_up([], mv, today=D, events=[], results={})
    assert [(r["sub"], r["right"]) for r in rows] == [("Results, Thu 17 Dec", "Filed"), ("Results", "Filed")]


def test_no_name_or_line_is_cut():
    events = [{"date": "2027-01-07", "what": "India GDP first advance estimate for FY27"}, {"date": "2027-01-28", "what": "US Federal Reserve rate decision (FOMC 26-27 Jan; 2 pm in Washington on the 27th)"},
              {"date": "2027-02-01", "what": "Union Budget", "kind": "union_budget"}, {"date": "2027-02-05", "what": "RBI monetary policy decision (the MPC meets 3-5 Feb)", "options_line_event_day": True},
              {"date": "2027-01-12", "what": "India inflation (CPI) for December"}]
    mv = {"expiry": {"by_index": {"BANKNIFTY": {"date": "2026-12-29", "monthly": True}}}}
    rows = P.coming_up([{"symbol": "MARICO"}], mv, today=D, events=events, results={"2027-01-20": ["MARICO", "AUBANK"]})
    assert [r["title"] for r in rows if r["title"][:4] in ("Bank", "Indi", "US F", "Unio", "RBI ")] == ["Bank Nifty expiry", "India GDP estimate", "India inflation", "US Fed rate decision",
                                                                                                       "Union Budget", "RBI rate decision"]
    assert len(rows) == 8
    for r in rows:
        assert "…" not in r["title"] + r["sub"] and len(r["sub"]) <= P.ROW_SUB, r


# ---- More: Proof is three items, and nothing is lost
def test_proof_is_three_items(india):
    tiles = next(p for p in P.more()["parts"] if p.get("title") == "Proof")["items"]
    assert [(x["label"], x["to"]) for x in tiles] == [("Studies", K.place("studies")), ("Exams", K.place("exams")), ("Track record", K.place("record"))]
    assert all(len(x["value"]) <= 14 for x in tiles), "a tile's line holds about 14 letters"
    assert tiles[1]["value"] == "Fail, 5 Nov" and tiles[2]["value"] == "Day 6 of 60"


def test_everything_the_six_held_is_one_tap_down(india):
    st, ex, rec = (P.PLACES[n](full=True) for n in ("studies", "exams", "record"))
    for pg in (st, ex, rec):
        assert K.problems("page", pg) == []
    assert "1,440" in str(st) and "/teachers" in str(st)                             # Studies, Teachers
    assert ex["parts"][0]["value"] == "Fail" and "Night test" in str(ex)              # India exam, Night test
    assert "Session 6 of 60" in str(rec) and "6 of 60" in str(rec) and "/missed" in str(rec) and "/reconstruction" in str(rec)      # Clocks, Missed
    assert P.PLACES["proof"](full=True)["title"] == "Proof", "the taps that name Proof still open it"


def test_a_cut_short_exam_is_not_a_fail():
    assert P._exam_grade("The India exam (weekly, last run 2026-12-16): knows 16 of 18: CUT SHORT: 13 answers given while Claude was out were not graded, so not a pass.") == ("Cut short", "2026-12-16")
    assert P._exam_grade("The India exam (weekly, last run 2026-12-16): FAIL.") == ("Fail", "2026-12-16")


def test_a_guest_does_not_open_the_three_pages():
    from jarvis.india import views
    assert all(views.ROUTES[f"place/{n}"](full=False)["ready"] is False for n in ("studies", "exams", "record"))


def test_the_card_is_not_cut_in_the_middle_of_a_sentence_and_running_clocks_come_first():
    assert P._whole_sentences("17 Dec: Nifty in an uptrend. Nifty fell 0.5% on it. Nothing went to the shop; 1 new idea to") == ["17 Dec: Nifty in an uptrend.", "Nifty fell 0.5% on it."]
    b = P._clock_bars({"clocks": [{"name": "The shadow trader", "complete": True}, {"name": "Your portfolio's twin against the frozen book", "done": 38, "need": 60}]})
    assert [x["name"] for x in b["items"]] == ["Your portfolio's twin", "The shadow trader"]


@pytest.mark.parametrize("night", ["2026-12-12"])
def test_the_check_is_weekly_and_says_so(night):
    pts = " ".join(IS.exam_explain({"night": night, "bank_open": 3}, {})["points"])
    assert "Once a week" in pts and "The last check (Sat 12 Dec)" in pts and "last night" not in pts.lower() and "Every night" not in pts
