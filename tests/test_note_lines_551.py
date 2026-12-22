"""Flag 551 (22 Dec 2026; Madhav in chat, 21 Dec: "Yes to all your recommendations, let's lock them"). The morning note is now Ananta's own lines,
with no model rewriting them, so the lines themselves have to be right and read well. Found by reading them as Madhav will: "Yesterday" was
Friday on a Monday (the model used to drop the word), "1 practice buys", a day's move of "-0.0%".

The expected results were written before the code (project doc plan-2026-12-22-what-we-expect-and-how-we-test.md)."""
from __future__ import annotations

import gzip
import json

import pytest

from india import morningview as mv


def flows(fii, dii, d1="18-Dec-2026", d2="18-Dec-2026"):
    return {"foreign institutions": {"date": d1, "net_crore": fii}, "domestic institutions": {"date": d2, "net_crore": dii}}


def test_on_a_monday_the_institutions_day_is_friday_by_name():
    assert mv.flow_words(flows(4126.17, -150.79)) == "On Fri 18 Dec foreign institutions bought ₹4,126 crore and domestic institutions sold ₹151 crore."


@pytest.mark.parametrize("day,said", [("23-Nov-2026", "On Mon 23 Nov "), ("2026-12-24", "On Thu 24 Dec "), ("31-Dec-2026", "On Thu 31 Dec "), ("01-Jan-2027", "On Fri 1 Jan ")])
def test_after_a_holiday_and_over_the_new_year(day, said):
    assert mv.flow_words(flows(1.0, 1.0, day, day)).startswith(said)


def test_two_different_days_are_both_said():
    assert mv.flow_words(flows(10.0, -20.0, "18-Dec-2026", "17-Dec-2026")) == ("Foreign institutions bought ₹10 crore (Fri 18 Dec) and domestic institutions "
                                                                                 "sold ₹20 crore (Thu 17 Dec).")


def test_no_day_is_said_as_no_day():
    assert mv.flow_words(flows(10.0, 5.0, None, None)).startswith("On the last day NSE has published, foreign institutions bought")
    assert "NSE gave no day" in mv.flow_words(flows(10.0, 5.0, "18-Dec-2026", "soon"))


def test_only_one_of_the_two_is_on_file():
    assert mv.flow_words({"foreign institutions": {"date": "18-Dec-2026", "net_crore": -9430.0}}) == "On Fri 18 Dec foreign institutions sold ₹9,430 crore."


@pytest.mark.parametrize("x,want", [(-0.0004, "unchanged"), (0.0, "unchanged"), (0.00049, "unchanged"), (0.0006, "+0.1%"), (-0.0065, "-0.7%"), (None, "n/a")])
def test_a_move_that_rounds_to_nothing_is_unchanged(x, want):
    assert mv._move(x) == want


@pytest.mark.parametrize("x,want", [({"symbol": "MARICO", "action": "ADD"}, "add to MARICO"), ({"symbol": "UNITDSPR", "action": "TIDY"}, "tidy up UNITDSPR (too small to matter)"),
                                    ({"symbol": "JIOFIN", "action": "REDUCE"}, "reduce JIOFIN"), ({"symbol": "LICI", "action": "trim"}, "trim LICI")])
def test_a_suggestion_reads_as_a_sentence(x, want):
    assert mv.suggest_words(x) == want


def facts(**over):
    f = {"session": "2026-12-21",
         "overnight": {"us": {"S&P 500": {"date": "2026-12-18", "ret": 0.015}, "Nasdaq 100": {"date": "2026-12-18", "ret": 0.016}},
                       "india": {"Nifty": {"date": "2026-12-18", "close": 25728.55, "d1": 0.0003, "vs_sma50": 0.048, "vs_sma200": 0.071},
                                 "fear gauge": {"date": "2026-12-18", "close": 13.39, "vs_sma50": -0.14}}, "flows": flows(4126.17, -150.79)},
         "setup": {"trend_state": "above_both", "breadth_200d": 0.63, "expiry": {}, "events": {}, "scenario_levels": {}},
         "plan": {"picks": [{"symbol": "MAHABANK"}], "picks_by_family": {"pullback": 1}, "options_line": {"words": "The options line's plan."},
                  "holdings_suggestions": [{"symbol": "MARICO", "action": "ADD"}, {"symbol": "UNITDSPR", "action": "TIDY"}], "managed_book": {"brief": "No change."}},
         "scorecard": {"words": "No rule has proved itself yet."}, "yesterday": {"lessons": []}, "holdings_news": {"lines": ["MARICO: filed an order."], "rows": []},
         "premarket": {"results_today": {"held_with_results_published": ["MARICO"]}}}
    f.update(over)
    return f


def test_the_lines_of_a_monday_say_no_yesterday():
    L = mv.lines(facts())
    text = " ".join(x for k in ("holdings", "view", "plan", "chances", "watch") for x in L[k])
    assert "esterday" not in text
    assert "On Fri 18 Dec foreign institutions bought" in text and "Results came out after the last close for names held" in text


def test_a_close_that_is_not_final_says_so_in_plain_words():
    """The expected result of 22 Dec: "The number, with 'not final yet'"."""
    f = facts()
    n = f["overnight"]["india"]["Nifty"]
    n["provisional"] = True
    line = next(x for x in mv.lines(f)["view"] if x.startswith("Nifty closed at"))
    assert " (not final yet: the day's last trade, before Zerodha's official close) (" in line and "provisional" not in line
    n["provisional"] = False
    assert "final" not in next(x for x in mv.lines(f)["view"] if x.startswith("Nifty closed at"))
    v = f["overnight"]["india"]["fear gauge"]                                   # the breaker's C3: the fear gauge's line had no mark
    assert "final" not in next(x for x in mv.lines(f)["view"] if x.startswith("The fear gauge"))
    v["provisional"] = True
    assert f"The fear gauge is at {v['close']} (not final yet: the day's last trade, before Zerodha's official close), " in "\n".join(mv.lines(f)["view"])


def test_an_expiry_day_names_the_index_as_a_person_does():
    """Tue 22 Dec 2026, read on the page: "Expiry day for NIFTY options"."""
    st = facts()["setup"]
    both = mv.lines(facts(setup={**st, "expiry": {"today": ["NIFTY", "BANKNIFTY"], "by_index": {}}}))["watch"]
    assert both[0] == "Expiry day for Nifty and Bank Nifty options: moves can be sharp in the last hour."
    one = mv.lines(facts(setup={**st, "expiry": {"today": ["NIFTY"], "by_index": {"BANKNIFTY": {"date": "2026-12-29", "monthly": True}}}}))["watch"]
    assert one[0] == "Expiry day for Nifty options: moves can be sharp in the last hour." and one[1] == "Next options expiry: Bank Nifty 29 Dec (monthly)."
    assert mv.lines(facts(setup={**st, "expiry": {"today": ["FINNIFTY"]}}))["watch"][0].startswith("Expiry day for FINNIFTY options")


def test_the_lines_read_as_sentences():
    L = mv.lines(facts())
    assert any("makes 1 practice buy at the open (1 pullback): MAHABANK." in x for x in L["plan"])
    assert "On your holdings it suggests: add to MARICO; tidy up UNITDSPR (too small to matter)." in L["plan"]
    assert any("Nifty closed at 25,729 on 18 Dec (unchanged), in an uptrend" in x for x in L["view"])
    two = facts(plan={**facts()["plan"], "picks": [{"symbol": "A"}, {"symbol": "B"}], "picks_by_family": {"pullback": 2}})
    assert any("makes 2 practice buys at the open (2 pullbacks): A, B." in x for x in mv.lines(two)["plan"])


def test_a_missing_number_is_left_out_never_said_as_zero():
    """The breaker's N7 (22 Dec 2026): "0% of the 250 most-traded stocks", "foreign institutions bought \u20b90 crore", "0 sessions on record"."""
    f = facts()
    f["setup"]["breadth_200d"] = None
    line = next(x for x in mv.lines(f)["view"] if x.startswith("Nifty closed at"))
    assert "250 most-traded" not in line and line.endswith("against its long-term average.")
    one = {"foreign institutions": {"date": "21-Dec-2026", "net_crore": None}, "domestic institutions": {"date": "21-Dec-2026", "net_crore": 1234.5}}
    assert mv.flow_words(one) == "On Mon 21 Dec domestic institutions bought \u20b91,234 crore."
    assert mv.flow_words({k: {"date": "21-Dec-2026", "net_crore": None} for k in one}) == ""
    f = facts()
    f["overnight"]["flows"] = {k: {"date": "21-Dec-2026", "net_crore": None} for k in one}
    assert not any("crore" in x or not x.strip() for x in mv.lines(f)["view"])
    assert "0 session" not in mv._chances_words({}, {}, {"pullback": {"closed": 3, "realised_inr": 100}}, 0)
    assert mv._chances_words({}, {}, {}, 0).startswith("The practice record could not be read this morning. No rule has proved itself yet")
    assert "the options line has 1 session on record" in mv._chances_words({}, {}, {"pullback": {"closed": 3, "realised_inr": 100}}, 1)


MAN = """{"date": "2026-12-22", "status": 200, "fetched_at": "2026-12-22T10:21:16+00:00", "complete": false, "rows": 230}
{"date": "2026-12-22", "status": 200, "fetched_at": "2026-12-23T01:47:52+00:00", "complete": true, "rows": 408}
{"date": "2026-12-23", "status": 200, "fetched_at": "2026-12-23T03:00:07+00:00", "complete": false, "rows": 3}
"""


@pytest.mark.parametrize("record, until", [
    (MAN, "2026-12-23 08:30"),                                                  # Tuesday whole, Wednesday so far
    ("\n".join(MAN.splitlines()[:2]), "2026-12-22 23:59"),                      # nothing of Wednesday yet
    (MAN.splitlines()[0], "2026-12-22 15:51"),                                  # the evening's fetch failed
    (MAN.splitlines()[0] + "\n" + MAN.splitlines()[2], "2026-12-22 15:51"),     # a gap in between: only what is whole before it counts
    (MAN.replace("2026-12-22", "2026-12-21").replace("2026-12-23T01", "2026-12-22T01"), None),          # Tuesday's own file is missing: Wednesday's proves nothing of it
    (MAN.replace("200", "503"), None), ("", None), ("not json\n" + MAN, "2026-12-23 08:30")])
def test_how_far_the_filings_were_read_is_known(tmp_path, monkeypatch, record, until):
    import datetime as dt
    from india import desk
    monkeypatch.setattr(desk, "_man", lambda: tmp_path)
    monkeypatch.setattr(desk, "_filings_file_ok", lambda day: True)
    (tmp_path / "announce_api.jsonl").write_text(record)
    got = desk.filings_read_to("2026-12-22 15:30", now=dt.datetime(2026, 12, 23, 8, 30))
    assert (got.strftime("%Y-%m-%d %H:%M") if got else None) == until


def test_filings_that_could_not_be_read_are_never_called_no_filings(tmp_path, monkeypatch):
    """The breaker's N2: the folder of filings was not there, and the note said "None of your 13 stocks has filed results ..."."""
    import datetime as dt
    from india import desk
    monkeypatch.setattr(desk.paths, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(desk, "_man", lambda: tmp_path)
    def filed(day, rows):
        f = tmp_path / f"bronze/announce_api/{day[:4]}/{day.replace('-', '')}.json.gz"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(gzip.compress(json.dumps(rows).encode()))
        return f
    tue, wed = filed("2026-12-22", []), filed("2026-12-23", [])
    kw = dict(held=["MARICO", "TATACHEM"], qb={"as_of": "2026-12-22", "quotes": {"TATACHEM": {"chg_1d": -0.031}}}, ahead={}, numbers={}, now=dt.datetime(2026, 12, 23, 8, 30))
    lost = desk.holdings_news(**kw)
    assert lost["lines"] == ["What your stocks filed since Tue 22 Dec's close could not be read.", "Moved 2% or more on Tue 22 Dec: TATACHEM -3.1%."]
    (tmp_path / "announce_api.jsonl").write_text(MAN.splitlines()[0] + "\n")
    part = desk.holdings_news(**kw)["lines"]
    assert part[0] == ("None of your 2 stocks has filed results, an order, a deal or a dividend since Tue 22 Dec's close, as far as the filings were read (to 3 pm in India on "
                       "Tue 22 Dec): MARICO, TATACHEM.")
    (tmp_path / "announce_api.jsonl").write_text(MAN)
    whole = desk.holdings_news(**kw)["lines"]
    assert whole[0] == "None of your 2 stocks has filed results, an order, a deal or a dividend since Tue 22 Dec's close: MARICO, TATACHEM."
    assert whole[1] == "Moved 2% or more on Tue 22 Dec with no filing: TATACHEM -3.1%."
    # the breaker's N10: the record says the filings were fetched, but the file is cut, gone, or holds something that is no list
    good = tue.read_bytes()
    for harm in (lambda: tue.write_bytes(good[:-6]), lambda: tue.write_bytes(gzip.compress(b'{"error": "try again"}')), lambda: tue.unlink()):
        harm()
        assert desk.holdings_news(**kw)["lines"][0] == "What your stocks filed since Tue 22 Dec's close could not be read."
        tue.write_bytes(good)
    wed.unlink()
    assert "as far as the filings were read (to 11 pm in India on Tue 22 Dec)" in desk.holdings_news(**kw)["lines"][0]


def test_a_build_that_crashes_still_lets_the_phone_say_so(monkeypatch, capsys):
    """The breaker's third suspicion: the job stops at a failed build, so the script that rings the phone never ran and the morning was silent."""
    from india import dayplan, technicals
    monkeypatch.setattr(technicals, "official_first", lambda: "official")
    monkeypatch.setattr(dayplan, "holidays", lambda refresh=True: set())
    monkeypatch.setattr(dayplan, "own_morning", lambda: "2026-12-23")
    monkeypatch.setattr(mv, "build", lambda s=None: (_ for _ in ()).throw(KeyError("overnight")))
    assert mv.main(["build"]) == 0
    out = capsys.readouterr()
    assert "KeyError" in out.err + out.out and "the note's script tells the phone" in out.out
    monkeypatch.setattr(mv, "build", lambda s=None: {"lines": {"headline": "Nifty closed at 25,465."}})
    assert mv.main(["build"]) == 0 and "Nifty closed at 25,465." in capsys.readouterr().out
    monkeypatch.setattr(dayplan, "own_morning", lambda: None)
    assert mv.main(["build"]) == 0 and "not built" in capsys.readouterr().out


def test_the_label_s_lines_say_when_they_come_from_the_day_s_last_trade():
    """After a late sign-in (the breaker's C16) the note gives the official close, but the day's forecast was written with lines set from the last trade. They
    stay, as decided on 26 Oct, and the note says where they come from."""
    f = facts()
    f["setup"]["scenario_levels"] = {"up_above": 25523, "down_below": 25370, "set_from_date": "2026-12-22", "set_from_close": 25446.30}
    n = f["overnight"]["india"]["Nifty"]
    n.update(date="2026-12-22", close=25465.20, plan_close=25446.30, plan_date="2026-12-22", provisional=False)
    line = next(x for x in mv.lines(f)["watch"] if x.startswith("The lines that decide"))
    assert line.endswith("below 25,370 a down day (set when the day's forecast was written, from the day's last trade of 25,446, before the official close of 25,465).")
    n.update(close=25446.30, provisional=True)
    n.pop("plan_close")
    assert next(x for x in mv.lines(f)["watch"] if x.startswith("The lines that decide")).endswith("below 25,370 a down day.")


def test_a_missing_trend_leaves_a_whole_sentence():
    """The breaker's N11: "(-0.4%), : +3.2% against its ten-week average"."""
    f = facts()
    f["setup"]["trend_state"] = None
    line = next(x for x in mv.lines(f)["view"] if x.startswith("Nifty closed at"))
    assert line.startswith("Nifty closed at 25,729 on 18 Dec (unchanged): +4.8% against its ten-week average, ") and ", :" not in line


def test_a_session_whose_close_is_not_on_file_is_named():
    """The breaker's C10, on the note: when Tuesday's close is missing, Monday's is not passed off as the last one."""
    got = mv.since_last_session("2026-12-23", "2026-12-21", hol=set())
    assert got["words"] == "The closes on file stop at Mon 21 Dec; Tue 22 Dec was a session, so the data is a session behind."
    f = facts()
    f["overnight"]["since_last_session"] = got
    assert got["words"] in mv.lines(f)["view"]


def test_the_sentence_about_the_quiet_stocks_reads_as_one(tmp_path, monkeypatch):
    """On the rehearsal of 22 Dec it said "... since Tue 22 Dec's close, as far as the filings were read (to 11 pm in India on Tue 22 Dec) from the other 12."."""
    from india import desk
    monkeypatch.setattr(desk.paths, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(desk, "filings_read_to", lambda since, now=None: __import__("datetime").datetime(2026, 12, 22, 23, 10))
    monkeypatch.setattr(desk, "news", lambda files: ({"JIOFIN": [{"at": "2026-12-22 16:47", "kind": "order", "what": "Awarding of order", "text": ""}]}, {}))
    now = __import__("datetime").datetime(2026, 12, 23, 8, 30)
    got = desk.holdings_news(since="2026-12-22 15:30", held=["JIOFIN", "MARICO", "UNITDSPR"], ahead={}, qb={"as_of": "2026-12-22", "quotes": {}}, numbers={}, now=now)["lines"]
    assert got[1] == ("No results, order, deal or dividend filing from the other 2 since Tue 22 Dec's close, as far as the filings were read (to 11 pm in India on Tue 22 Dec): "
                      "MARICO, UNITDSPR.")
