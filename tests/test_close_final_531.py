"""Flag 531 (21 Dec 2026; Madhav: "Yes to all your recommendations. Let's finish this setup in completeness").

Zerodha revised Friday 18 Dec's Nifty close from 25,808.10 (the first read, which the stock book decided on) to 25,728.55. The read model
keeps the decided close (the money split reads the trend numbers made from it) and now carries close_final and close_revised beside it.
The app's screens, the Ask's facts and Claude's connector say close_final, and the Ask names the first read when the two differ."""
import datetime as dt
import json

from jarvis.india import ask, surfaces, views

REVISED = {"status": "ok", "data_through": "2026-12-18", "nifty_close": 25808.10, "close_final": 25728.55, "trend_state": "above_both",
           "close_revised": {"decided": 25808.10, "final": 25728.55}, "nifty_vs_sma50": 0.051, "breadth_200d_liquid": 0.63}
OLD = {k: v for k, v in REVISED.items() if k not in ("close_final", "close_revised")}


def test_531_the_screens_say_the_revised_close():
    line = views.plain_brief({"market": REVISED})[0]
    assert "25,729" in line and "25,808" not in line, line
    assert views.market_block({"market": REVISED})["btc"] == 25728.55
    assert views._close(OLD) == 25808.10, "a read model built before flag 531 still shows its one close"


def test_531_the_ask_gives_the_revised_close_and_names_the_first_read():
    n = ask.latest_closes({"market": REVISED, "data_through": "2026-12-18"})["closes"]["NIFTY 50"]
    assert n["close"] == 25728.55 and "first read of 25,808.10" in n["source"], n
    o = ask.latest_closes({"market": OLD, "data_through": "2026-12-18"})["closes"]["NIFTY 50"]
    assert o["close"] == 25808.10 and o["source"] == "decision day"


def test_531_the_card_line_falls_back_to_the_revised_close():
    assert surfaces._nifty({"market": REVISED})["close"] == 25728.55


GAPS = {**REVISED, "nifty_vs_sma200": 0.0749, "vs_sma50_final": 0.0479, "vs_sma200_final": 0.0716}


def test_531_the_distance_from_the_average_goes_with_the_revised_close():
    """21 Dec 2026 (Madhav: "make sure to check for dependencies"): 25,729 stood beside the first read's +5.1%; on 25,729 it is +4.8%."""
    assert views.market_block({"market": GAPS})["vs_pct"] == 4.79 and views.market_block({"market": OLD})["vs_pct"] == 5.1
    assert surfaces._nifty({"market": GAPS})["vs_sma50_pct"] == 4.8 and surfaces._nifty({"market": OLD})["vs_sma50_pct"] == 5.1
    f = ask.market_facts(GAPS)
    assert (f["nifty_vs_sma50"], f["nifty_vs_sma200"], f["nifty_close"], f["close_final"]) == (0.0479, 0.0716, 25808.10, 25728.55)
    assert ask.market_facts(OLD)["nifty_vs_sma50"] == 0.051, "an unrevised day reads as before"


# ---------------------------------------------------------------- 25 Dec 2026, what the second Claude found (565, S10)
MC = {"india_vix": {"status": "ok", "as_of": "2026-12-24", "value": 12.66, "change_1": -0.0314, "provisional": False}}
THU = {"data_through": "2026-12-24", "market": {"status": "ok", "data_through": "2026-12-24", "nifty_close": 25263.65, "close_final": 25280.40, "vix_close": 12.70,
                                                "trend_state": "above_both", "newer_closes": {}}, "market_context": MC}


def test_565_the_fear_gauge_is_one_figure_everywhere(monkeypatch, tmp_path):
    """24 Dec: 12.70 on Markets, the gauge's page, the voice and Claude's connector, 12.66 in Ananta's answer; Zerodha had corrected it."""
    from jarvis.india import livesession
    from jarvis.service import connector
    assert views.vix_close(THU) == {"close": 12.66, "day": "2026-12-24", "final": True, "prev": 13.07}
    assert ask.latest_closes(THU)["closes"]["INDIA VIX"]["close"] == 12.66
    assert ask.market_facts(THU["market"], THU)["vix_close"] == 12.66
    assert connector._market(THU)["vix_close"] == 12.66
    assert surfaces._index_tile(THU, None)["vix"]["value"] == "12.66"
    (tmp_path / "manifests").mkdir(); (tmp_path / "readmodel").mkdir()
    (tmp_path / "manifests/technicals.json").write_text(json.dumps({"indices": {"NIFTY 50": {"close": 25280.4, "as_of": "2026-12-24", "prev_close": 25526.0}}}))
    (tmp_path / "readmodel/latest.json").write_text(json.dumps(THU))
    monkeypatch.setattr(livesession, "DATA", tmp_path)
    fb = livesession._closing_bars({"state": "closed", "latest_session": "2026-12-24", "latest_session_words": "Thursday 24 Dec"})
    assert fb["rows"]["INDIA VIX"]["last"] == 12.66 and "India VIX 12.66" in fb["words"]


def test_565_the_newest_day_of_the_gauge_wins():
    """28 Dec, 3 pm: Monday's 12.61 was on file and the box showed Thursday's 12.70 under Monday's line (S15)."""
    mon = {**THU, "market": {**THU["market"], "newer_closes": {"INDIA VIX": {"date": "2026-12-28", "close": 12.61, "d1": 12.61 / 12.66 - 1, "provisional": True}}}}
    assert views.vix_close(mon) == {"close": 12.61, "day": "2026-12-28", "final": False, "prev": 12.66}
    t = surfaces._index_tile(mon, None)["vix"]
    assert t["value"] == "12.61" and t["when"] == "Mon 28 Dec, not final yet"          # with its mark since 564 (565, S27)
    assert "not_final_yet" in ask.latest_closes(mon)["closes"]["INDIA VIX"]
    assert views.vix_close({"market": {}}) is None and views.vix_close({}) is None


LATE = {"data_through": "2026-12-28", "market": {"status": "ok", "data_through": "2026-12-28", "nifty_close": 25298.10, "close_final": 25298.10, "close_not_final": True,
                                                 "trend_state": "above_both", "newer_closes": {}, "breadth_200d_liquid": 0.55}}


def test_565_a_close_that_is_not_final_says_so_wherever_it_goes():
    """The official close comes late, as on Thu 24 Dec: Claude got the day's last trade as "close_final", and the brief gave it as the close."""
    from jarvis.service import connector
    m = connector._market(LATE)
    assert "close_final" not in m and m["close_so_far"] == 25298.10 and "not final yet" in m["close_is"]
    assert "not final yet" in ask.latest_closes(LATE)["closes"]["NIFTY 50"]["not_final_yet"] or "last trade" in ask.latest_closes(LATE)["closes"]["NIFTY 50"]["not_final_yet"]
    assert "not final yet" in ask.market_facts(LATE["market"], LATE)["close_is"]
    assert "25,298 (not final yet) on" in views.plain_brief(LATE)[0]
    assert connector._market(THU)["close_final"] == 25280.40 and "close_is" not in connector._market(THU)
    assert "not_final_yet" not in ask.latest_closes(THU)["closes"]["NIFTY 50"] and "not final" not in views.plain_brief(THU)[0]


def test_565_every_sentence_and_distance_reads_the_revised_close(monkeypatch):
    """The second Claude put the first read back in five places, one at a time, and no test turned red."""
    from jarvis.service import connector
    rm = {"data_through": "2026-12-18", "market": GAPS, "decisions_today": {}, "sp1": {}, "guardrails": {}, "stock_book": {}}
    monkeypatch.setattr(views, "readmodel", lambda: rm)
    said = {"brief": views.plain_brief(rm)[0], "account": json.dumps(views._account_sp1(rm), default=str), "day": json.dumps(views.day_summary(rm), default=str),
            "exposure": json.dumps(views.exposure(), default=str), "history": json.dumps(views.history())}
    for where, words in said.items():
        assert "25,808" not in words and "25808" not in words and "5.1%" not in words, (where, words[:400])
    assert all("25,729" in said[k] for k in ("brief", "account", "day")), said
    assert "4.79" in said["exposure"], said["exposure"][:600]
    m = connector._market(rm)
    assert m["close_final"] == 25728.55 and m["close_revised"]["decided"] == 25808.10


def test_565_the_gauges_change_belongs_to_its_own_day_and_figure(monkeypatch):
    """Round 2: with either of these broken no test turned red. The market summary may still hold Thursday's change (-3.1%) beside Monday's close; and what the
    stock book decided on keeps its own day's gauge."""
    from jarvis.service import connector
    mon = {**THU, "market": {**THU["market"], "newer_closes": {"INDIA VIX": {"date": "2026-12-28", "close": 12.61, "d1": 12.61 / 12.66 - 1, "provisional": True}}}}
    assert ask.latest_closes(mon)["closes"]["INDIA VIX"]["change_1d"] == -0.0039
    assert ask.latest_closes(THU)["closes"]["INDIA VIX"]["change_1d"] == -0.0314
    # Thursday's decision keeps Thursday's gauge, as Zerodha gives it now (S50: from Monday's build on it was the first figure, 12.70, again); never Monday's 12.61
    from jarvis.india import livesession
    monkeypatch.setattr(livesession, "_holidays", lambda: {dt.date(2026, 12, 25)})
    assert ask.market_facts(mon["market"], mon)["vix_close"] == 12.66 and connector._market(mon)["vix_close"] == 12.66
    tue = {**THU, "market": {**THU["market"], "newer_closes": {"INDIA VIX": {"date": "2026-12-29", "close": 12.55, "d1": 12.55 / 12.61 - 1, "provisional": True}}}}
    assert ask.market_facts(tue["market"], tue)["vix_close"] == 12.70                                  # two sessions on: Thursday's own close is no longer in the file
    no_change = {"data_through": "2026-12-24", "market": {"vix_close": 12.70}}
    assert views.vix_close(no_change)["prev"] is None and ask.latest_closes(no_change)["closes"]["INDIA VIX"]["change_1d"] is None
