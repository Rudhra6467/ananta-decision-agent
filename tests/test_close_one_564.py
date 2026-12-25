"""Flag 564 (found 23 Dec 2026, 7:30 am, sign-in alive): Home, the voice and the top of the Nifty page said 25,526, 'Last close' below said
25,459.95 (the day's last trade), and the day chart's change was counted from the day before's last trade (+0.05% beside +0.2%). From Sat 26
Dec a box at the close of a day shows one figure: the official close once the records have proven it, and until then the figure with "not
final yet" beside it; the page's "Last close" is the figure at its top; a day chart counts from the previous official close, and a chart whose
candles stop a day behind (00:30 IST on 25 Dec: none of 24 Dec at Zerodha) never lends its change to the top as "today"."""
import datetime as dt

from jarvis.india import livesession as L
from jarvis.india import places as P
from jarvis.india import surfaces as IS

IST = L.IST


def _tech(provisional, close=25263.65, as_of="2026-12-24", prev=25526.0):
    return {"NIFTY 50": {"status": "ok", "as_of": as_of, "close": close, "prev_close": prev, "provisional": provisional, "change_1d": close / prev - 1}}


def _page(num=25263.65, when="Thu 24 Dec close"):
    return IS._index_page("Nifty 50", num, 25526.0, when)


# ---------------------------------------------------------------- the boxes and the top of the page
def test_a_close_not_proven_says_not_final_yet():
    p = IS.one_close(_page(), "NIFTY 50", "2026-12-24", _tech(True))
    assert p["sub2"] == "Thu 24 Dec, not final yet" and p["final"] is False and p["value"] == "25,264"


def test_a_proven_close_is_shown_as_the_close():
    p = IS.one_close(_page(), "NIFTY 50", "2026-12-24", _tech(False))
    assert p["sub2"] == "Thu 24 Dec close" and p["final"] is True


def test_a_proven_close_replaces_a_read_taken_before_it():
    p = IS.one_close(_page(num=25459.95), "NIFTY 50", "2026-12-24", _tech(False, close=25526.0, prev=25563.0))
    assert p["num"] == 25526.0 and p["value"] == "25,526" and p["final"] is True


def test_the_paused_words_stay_after_not_final_yet():
    p = IS.one_close(_page(when="Thu 24 Dec close · live prices paused until 06:40 IST"), "NIFTY 50", "2026-12-24", _tech(True))
    assert p["sub2"] == "Thu 24 Dec, not final yet · live prices paused until 06:40 IST"


def test_a_day_the_records_have_not_read_is_never_called_a_close():
    """565, S14 (25 Dec): from 5:00 to 5:21 am, all day after a failed reading, and with a half-written file, Home said "Mon 28 Dec close" of a figure
    nobody had proven. A day the records have long passed is left as it was (the old box tests' closes of 4 and 9 Nov)."""
    p = IS.one_close(_page(), "NIFTY 50", "2026-12-24", _tech(False, as_of="2026-12-23"))
    assert p["final"] is False and p["sub2"] == "Thu 24 Dec, not final yet"
    for broken in ({}, {"NIFTY 50": {}}, {"NIFTY BANK": _tech(False)["NIFTY 50"]}):
        p = IS.one_close(_page(), "NIFTY 50", "2026-12-24", broken)
        assert "final" not in p and p["unchecked"] and p["sub2"] == "Thu 24 Dec, not checked"
    p = IS.one_close(_page(when="Thu 24 Dec close"), "NIFTY 50", "2026-12-24", _tech(False, as_of="2026-12-28"))
    assert "final" not in p and "unchecked" not in p and p["sub2"] == "Thu 24 Dec close"


def _tile(monkeypatch, state, kind, provisional):
    rows = {"NIFTY 50": {"last": 25263.65, "prev_close": 25526.0}, "NIFTY BANK": {"last": 62913.95, "prev_close": 62990.5}}
    monkeypatch.setattr(L, "index_now", lambda clk, fetch=None: {"rows": rows, "kind": kind})
    monkeypatch.setattr(IS, "tech_file", lambda: {**_tech(provisional), "NIFTY BANK": {"as_of": "2026-12-24", "close": 62913.95, "provisional": provisional}})
    clk = {"state": state, "latest_session": "2026-12-24", "today_india": "2026-12-25"}
    return {p["label"]: p for p in IS._index_tile({}, clk)["pages"]}


def test_homes_boxes_at_the_close_say_not_final_yet(monkeypatch):
    pages = _tile(monkeypatch, "no_session", "at the close of Thursday 24 Dec, the last regular session (the closing bars on file; ...)", True)
    assert pages["Nifty 50"]["sub2"] == "Thu 24 Dec, not final yet" and pages["Bank Nifty"]["sub2"] == "Thu 24 Dec, not final yet"
    pages = _tile(monkeypatch, "no_session", "at the close of Thursday 24 Dec, the last regular session (the closing bars on file; ...)", False)
    assert pages["Nifty 50"]["sub2"] == "Thu 24 Dec close"


def test_a_live_box_is_left_as_it_is(monkeypatch):
    pages = _tile(monkeypatch, "open", "live", True)
    assert pages["Nifty 50"]["sub2"].startswith("Live · ") and "final" not in pages["Nifty 50"]


def test_the_last_close_row_is_the_figure_at_the_top():
    top = IS.one_close(_page(num=25526.0, when="Wed 23 Dec close"), "NIFTY 50", "2026-12-23", _tech(True, close=25459.95, as_of="2026-12-23", prev=25563.0))
    row = P._last_close_row(_tech(True, close=25459.95, as_of="2026-12-23", prev=25563.0)["NIFTY 50"], top)
    assert row["v"] == "25,526.00" and row["v_sub"] == "Wed 23 Dec, not final yet"          # 23 Dec: 25,526 on top, 25,459.95 here
    top = IS.one_close(_page(), "NIFTY 50", "2026-12-24", _tech(False))
    row = P._last_close_row(_tech(False)["NIFTY 50"], top)
    assert row["v"] == "25,263.65" and row["v_sub"] == "Thu 24 Dec"
    live = IS._index_page("Nifty 50", 25300.0, 25263.65, "Live · 10:30 IST")                 # a live top: the row is the last close on file
    row = P._last_close_row(_tech(True)["NIFTY 50"], live)
    assert row["v"] == "25,263.65" and row["v_sub"] == "Thu 24 Dec, not final yet"


# ---------------------------------------------------------------- the day chart
def _bars(day: str, closes: list[float]) -> list[list]:
    d = dt.date.fromisoformat(day)
    t0 = dt.datetime(d.year, d.month, d.day, 9, 15, tzinfo=IST)
    return [[int((t0 + dt.timedelta(minutes=5 * i)).timestamp()), c, c, c, c] for i, c in enumerate(closes)]


def _chart(monkeypatch, bars, tech, latest="2026-12-24", state="no_session", top=None, rng="1D"):
    """top: the figure at the top of the page; by default the last one on file, as when Zerodha is signed out."""
    def candles(key, tf, a, b, fetch=None):
        if isinstance(bars, Exception):
            raise bars
        return bars
    t = tech["NIFTY 50"]
    box = IS.one_close(IS._index_page("Nifty 50", top if top is not None else t["close"], t["prev_close"], f"{IS._dw(latest)} close"), "NIFTY 50", latest, tech)
    monkeypatch.setattr(L, "index_bars", candles)
    monkeypatch.setattr(P, "_tech", lambda: tech)
    monkeypatch.setattr(P, "_clk", lambda: {"state": state, "latest_session": latest})
    monkeypatch.setattr(IS, "closes_now", lambda rm=None, clk=None: {} if state == "open" else {"NIFTY 50": box})
    return P.index_candles("NIFTY 50", rng, None)


def test_a_day_chart_counts_from_the_previous_official_close(monkeypatch):
    bars = _bars("2026-12-23", [25459.95]) + _bars("2026-12-24", [25440.0, 25300.0, 25263.65])
    c = _chart(monkeypatch, bars, _tech(True))
    assert c["first"] == 25526.0 and abs(c["change_pct"] - round(100 * (25263.65 / 25526.0 - 1), 2)) < 1e-9     # as the top: -1.03%
    assert c["since_words"] == "on Thu 24 Dec, not final yet"             # a market day by its date (flag 559), never "today"
    c = _chart(monkeypatch, bars, _tech(False))
    assert c["since_words"] == "on Thu 24 Dec" and c["last"] == 25263.65


def test_the_change_under_the_price_belongs_to_the_price(monkeypatch):
    """565, S1: Wed 23 Dec, 1 pm, the day this flag was written about. 25,526 stood on top and, under it in red, -5.20 (-0.02%): the change of the day's
    last trade, 25,459.95. The day had risen 0.24%, as Home said."""
    tech = _tech(True, close=25459.95, as_of="2026-12-23", prev=25465.20)
    c = _chart(monkeypatch, _bars("2026-12-22", [25446.3]) + _bars("2026-12-23", [25440.0, 25459.95]), tech, latest="2026-12-23", state="closed", top=25526.0)
    assert (c["last"], c["change"], c["change_pct"]) == (25526.0, 60.8, 0.24) and c["since_words"] == "on Wed 23 Dec, not final yet"


def test_signed_out_a_weeks_change_is_never_the_days(monkeypatch):
    """565, S3: Mon 28 Dec, 7 pm: "-430.40 (-1.67%) today", large and red, on a day that rose 0.1%: the change over the last closes on file."""
    tech = _tech(True, close=25298.10, as_of="2026-12-28", prev=25280.40)
    tech["NIFTY 50"]["chart"] = {"dates": ["2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28"],
                                 "closes": [25728.50, 25562.55, 25465.20, 25526.00, 25280.40, 25298.10]}
    c = _chart(monkeypatch, RuntimeError("403"), tech, latest="2026-12-28", state="before_open")
    assert (c["change"], c["change_pct"], c["first"]) == (17.7, 0.07, 25280.4) and c["since_words"] == "on Mon 28 Dec, not final yet"
    assert "the last 6 closes on file" in c["over"] and c["fell_back"]
    c = _chart(monkeypatch, RuntimeError("403"), tech, latest="2026-12-28", state="before_open", rng="1Y")
    assert c["since_words"] == "over the last 5 sessions"                      # six closes are not "past year"
    monkeypatch.setattr(IS, "closes_now", lambda rm=None, clk=None: {})
    assert "since_words" not in P.index_candles("NIFTY 50", "1D", None)          # nothing on top to go by: no change is lent to the price


def test_a_proven_close_ends_the_days_change(monkeypatch):
    bars = _bars("2026-12-23", [25459.95]) + _bars("2026-12-24", [25440.0, 25260.0])     # the last candle short of the official close
    c = _chart(monkeypatch, bars, _tech(False, close=25263.65))
    assert c["last"] == 25263.65 and c["change"] == round(25263.65 - 25526.0, 2) and c["since_words"] == "on Thu 24 Dec"


def test_a_chart_a_day_behind_never_lends_its_change_to_the_top(monkeypatch):
    bars = _bars("2026-12-22", [25446.3]) + _bars("2026-12-23", [25440.0, 25459.95])     # 00:30 IST on 25 Dec: no candles of 24 Dec
    c = _chart(monkeypatch, bars, _tech(True))
    # 565, S40: the reason stands under the chart, whole, and the line under the price keeps the day at the top; sent without words, the phone left the
    # last range he had tapped there ("+9.31% past 3 months" with 1D chosen)
    assert c["fell_back"] == "The chart shows Wed 23 Dec: Zerodha's candles of Thu 24 Dec are not in yet."
    assert c["since_words"] == "on Thu 24 Dec, not final yet" and c["change_pct"] == round(100 * (25263.65 / 25526.0 - 1), 2) and c["over"].endswith("(the chart: Wed 23 Dec)") and c["first"] is None
    monkeypatch.setattr(IS, "closes_now", lambda rm=None, clk=None: {})
    c = P.index_candles("NIFTY 50", "1D", None)
    assert "since_words" not in c and c["over"] == "on Wed 23 Dec"                                       # nothing on top: the drawn day's change, by its date


def test_during_the_session_the_day_is_live_not_unfinished(monkeypatch):
    today = dt.datetime.now(IST).date().isoformat()
    bars = _bars(today, [25300.0, 25310.0])
    c = _chart(monkeypatch, bars, _tech(True, as_of=today), latest=today, state="open")
    assert c["since_words"] == "today"


# ---------------------------------------------------------------- the line the voice speaks from
def _line(monkeypatch, state, provisional, closing_bars=True):
    monkeypatch.setattr(IS, "tech_file", lambda: {**_tech(provisional), "NIFTY BANK": {"as_of": "2026-12-24", "close": 62913.95, "provisional": provisional}})
    out = {"rows": {"NIFTY 50": {"last": 25263.65}, "NIFTY BANK": {"last": 62913.95}},
           "words": "Thursday 24 Dec, at the close, the last regular session: Nifty 25,263.65 (-1.03% on the previous close 25,526.00).",
           **({"rows_are_closing_bars": True} if closing_bars else {})}
    return L._say_final(out, {"state": state, "latest_session": "2026-12-24"})


def test_the_voice_says_not_final_yet_beside_the_days_last_trade(monkeypatch):
    w = _line(monkeypatch, "no_session", True)["words"]
    assert w.endswith("Nifty and Bank Nifty's closes are not final yet: the day's last trade, before the official close is confirmed.")
    assert "not final" not in _line(monkeypatch, "no_session", False)["words"]              # proven: nothing added
    w = _line(monkeypatch, "closed", True, closing_bars=False)["words"]                       # 565, S1: Zerodha's own figure is not the last trade
    assert "last trade" not in w and w.endswith("are not final yet: Zerodha's figure, before the official close is confirmed.")


def test_the_voice_says_it_could_not_check_when_the_file_is_broken(monkeypatch):
    out = {"rows": {"NIFTY 50": {"last": 25263.65}, "NIFTY BANK": {"last": 62913.95}}, "words": "Nifty 25,263.65; Bank Nifty 62,913.95."}
    monkeypatch.setattr(IS, "tech_file", lambda: {})
    w = L._say_final(dict(out), {"state": "closed", "latest_session": "2026-12-24"})["words"]
    assert w.endswith("I could not check whether Nifty and Bank Nifty's closes are the official one.")


def test_signed_out_and_paused_the_voice_still_says_it(monkeypatch):
    """The second Claude took the mark out of these two roads, and no test turned red: 6:30 to 8:10 pm, and every evening without a sign-in."""
    monkeypatch.setattr(IS, "tech_file", lambda: {**_tech(True), "NIFTY BANK": {"as_of": "2026-12-24", "close": 62913.95, "provisional": True}})
    fb = {"rows": {"NIFTY 50": {"last": 25263.65}}, "words": "At the close (the live feed is signed out until the morning sign-in, in this line): Nifty 25,263.65."}
    monkeypatch.setattr(L, "_closing_bars", lambda clk: dict(fb))
    clk = {"state": "before_open", "latest_session": "2026-12-24", "latest_session_words": "Thursday 24 Dec", "next_session_words": "Monday 28 Dec"}
    for q in ({"error": "signed out", "rows": {}}, {"error": "paused", "paused": True, "rows": {}}):
        monkeypatch.setattr(L, "quotes", lambda syms, fetch=None, q=q: q)
        assert "Nifty's close is not final yet: the day's last trade" in L.index_now(clk)["words"], q


# ---------------------------------------------------------------- 25 Dec 2026, what the second Claude found (565)
def _tops(final=False, num=25310.55, day="2026-12-28", **k):
    return {"NIFTY 50": {"label": "Nifty 50", "day": day, "num": num, "prev": 25280.40, **({"final": final} if final is not None else {}), **k}}


MON = {"NIFTY 50": {"status": "ok", "name": "NIFTY 50", "as_of": "2026-12-28", "close": 25298.10, "prev_close": 25280.40, "change_1d": 0.0007, "provisional": True,
                    "words": "NIFTY 50 closed at 25,298.10 on Mon 28 Dec (+0.1%, not final yet: the day's last trade, before Zerodha's official close): above its 50, "
                             "200-day and below its 20-day averages; RSI 46 (neutral)."}}


def test_what_the_page_says_gives_the_pages_one_figure():
    p = IS.one_panel("NIFTY 50", MON["NIFTY 50"], _tops())
    assert p["words"].startswith("NIFTY 50 closed at 25,310.55 on Mon 28 Dec (+0.1%, not final yet): above its 50") and "25,298" not in p["words"]
    assert p["close"] == 25310.55 and abs(p["change_1d"] - 0.001193) < 1e-5
    assert IS.one_panel("NIFTY 50", MON["NIFTY 50"], _tops(day="2026-12-24")) == MON["NIFTY 50"]          # another day's figure never moves in
    done = {**MON["NIFTY 50"], "provisional": False}
    assert IS.one_panel("NIFTY 50", done, _tops()) == done                                                # the official close stands


def test_the_pages_own_words_and_the_chart_behind_a_tap_give_it_too(monkeypatch, tmp_path):
    """The second Claude's round 1 was right on the page; taking either of these two out left every test green (25 Dec)."""
    import json

    from jarvis.india import service
    page = IS.one_close(IS._index_page("Nifty 50", 25310.55, 25280.4, "Mon 28 Dec close"), "NIFTY 50", "2026-12-28", MON)
    monkeypatch.setattr(IS, "today", lambda full=True: {"tiles": [{"id": "market", "pages": [page]}]})
    monkeypatch.setattr(P, "_tech", lambda: MON)
    s = json.dumps(P.index_page("nifty"), ensure_ascii=False)
    assert "25,298" not in s and "Closed at 25,310.55 on Mon 28 Dec" in s, s[:900]
    (tmp_path / "manifests").mkdir()
    (tmp_path / "manifests" / "technicals.json").write_text(json.dumps({"indices": MON}))
    monkeypatch.setattr(service.india_views, "DATA", tmp_path)
    monkeypatch.setattr(IS, "closes_now", lambda rm=None, clk=None: _tops())
    c = service.chart("NIFTY 50", who="owner")
    assert c["close"] == 25310.55 and "25,310.55" in c["words"] and "25,298" not in c["words"]


def test_while_the_market_is_open_no_close_on_file_is_the_days_figure(monkeypatch):
    """Signed out during the session, the box shows the newest close on file, under its own day; it never moves into today's words."""
    monkeypatch.setattr(IS, "tech_file", lambda: MON)
    monkeypatch.setattr(L, "index_now", lambda clk, fetch=None: {"rows": {}, "error": "signed out"})
    rm = {"data_through": "2026-12-28", "market": {}, "technicals": {"status": "ok", "indices": MON}}
    clk = {"state": "open", "latest_session": "2026-12-29", "today_india": "2026-12-29"}
    assert IS._index_tile(rm, clk)["pages"][0].get("day") == "2026-12-28" and IS.closes_now(rm, clk) == {}


def test_ananta_answers_with_the_figure_on_the_screen(monkeypatch):
    """One question got two closes: 25,310.55 from today's block, 25,298.10 with no mark from latest_closes and the technicals."""
    from jarvis.india import ask, technicals
    rm = {"data_through": "2026-12-24", "market": {"nifty_close": 25280.4, "close_final": 25280.4, "data_through": "2026-12-24",
                                                   "newer_closes": {"NIFTY 50": {"date": "2026-12-28", "close": 25298.10, "d1": 0.0007, "provisional": True}}},
          "technicals": {"status": "ok", "as_of": "2026-12-28", "indices": MON}}
    monkeypatch.setattr(IS, "closes_now", lambda rm=None, clk=None: _tops())
    n = ask.latest_closes(rm)["closes"]["NIFTY 50"]
    assert n["close"] == 25310.55 and n["not_final_yet"].startswith("not final yet: Zerodha's figure")
    assert "25,310.55" in technicals._panel(rm)["indices"]["NIFTY 50"]["words"]
    monkeypatch.setattr(IS, "closes_now", lambda rm=None, clk=None: {})                       # signed out: the last trade, named as that
    n = ask.latest_closes(rm)["closes"]["NIFTY 50"]
    assert n["close"] == 25298.10 and n["not_final_yet"].startswith("the day's last trade")


def test_the_figure_every_place_reads_is_the_box_on_home(monkeypatch):
    tech = {**_tech(True, close=25298.10, as_of="2026-12-28", prev=25280.40), "NIFTY BANK": {"as_of": "2026-12-28", "close": 63030.2, "provisional": True}}
    monkeypatch.setattr(IS, "tech_file", lambda: tech)
    monkeypatch.setattr(L, "index_now", lambda clk, fetch=None: {"rows": {"NIFTY 50": {"last": 25310.55, "prev_close": 25280.4}, "NIFTY BANK": {"last": 63050.25, "prev_close": 62977.1}}, "kind": "at today's close"})
    clk = {"state": "closed", "latest_session": "2026-12-28", "today_india": "2026-12-28"}
    tops = IS.closes_now({}, clk)
    assert (tops["NIFTY 50"]["num"], tops["NIFTY 50"]["day"], tops["NIFTY 50"]["final"]) == (25310.55, "2026-12-28", False)
    assert IS.closes_now({}, {**clk, "state": "open"}) == {}


def test_homes_box_says_not_final_yet_within_its_one_line():
    """565, S2: the phone cut "+0.1% Mon 28 Dec, not final yet" to "+0.1% Mon 28 Dec, ...". Measured in the phone's own font, "-12.7% not final yet" fits."""
    pages = [IS.one_close(IS._index_page(n, v, p, "Mon 28 Dec close"), k, "2026-12-28", {k: {"as_of": "2026-12-28", "close": v, "provisional": True}})
             for n, k, v, p in (("Nifty 50", "NIFTY 50", 25310.55, 25280.4), ("Bank Nifty", "NIFTY BANK", 55050.25, 63050.0))]
    boxes = P._index_boxes({"tiles": [{"pages": pages}]})
    assert [b["since"] for b in boxes] == ["not final yet", "not final yet"] and [b["label"] for b in boxes] == ["Nifty 50 · Mon", "Bank Nifty · Mon"]       # S25: whose day
    assert all(len(f"{b['change']} {b['since']}") <= 20 for b in boxes), boxes
    paused = IS.one_close(IS._index_page("Nifty 50", 25310.55, 25280.4, "Mon 28 Dec close · live prices paused until 06:40 IST"), "NIFTY 50", "2026-12-28",
                          {"NIFTY 50": {"as_of": "2026-12-28", "close": 25310.55, "provisional": False}})
    assert P._box_since(paused) == "Mon 28 Dec"
    assert P._box_since(IS.one_close(IS._index_page("Nifty 50", 25310.55, 25280.4, "Mon 28 Dec close"), "NIFTY 50", "2026-12-28", {})) == "not checked"


def test_the_voice_says_nothing_of_it_while_the_market_is_open(monkeypatch):
    assert "not final" not in _line(monkeypatch, "open", True, closing_bars=False)["words"]
    assert "not final" in _line(monkeypatch, "closed", True, closing_bars=False)["words"]    # Zerodha's figure after the close: not proven yet


def test_index_now_at_the_close_says_it_through_its_own_road(monkeypatch):
    """The whole road: Kite's row on a day with no session, then the closing bars on file, then the words the voice speaks from."""
    monkeypatch.setattr(IS, "tech_file", lambda: {**_tech(True), "NIFTY BANK": {"as_of": "2026-12-24", "close": 62913.95, "provisional": True}})
    monkeypatch.setattr(L, "quotes", lambda syms, fetch=None: {"rows": {}, "at": "00:30"})
    fb = {"rows": {"NIFTY 50": {"last": 25263.65}, "NIFTY BANK": {"last": 62913.95}},
          "words": "At the close (from the closing bars on file, in this line): Nifty 25,263.65 (-1.03% on the previous close 25,526.00)."}
    monkeypatch.setattr(L, "_closing_bars", lambda clk: dict(fb))
    clk = {"state": "no_session", "latest_session": "2026-12-24", "latest_session_words": "Thursday 24 Dec", "next_session_words": "Monday 28 Dec"}
    out = L.index_now(clk)
    assert out["words"].startswith("Thursday 24 Dec, at the close") and "not final yet" in out["words"]


# ---------------------------------------------------------------- 25 Dec 2026, the second Claude's round 2 (565)
def test_homes_box_carries_its_own_day_whenever_it_carries_a_mark():
    """S25: Monday's Nifty stood under "Thu, 24 Dec · Close", the account's day, from 5 am to 8:25 pm."""
    def box(tech, when="Mon 28 Dec close"):
        page = IS.one_close(IS._index_page("Nifty 50", 25310.55, 25280.4, when), "NIFTY 50", "2026-12-28", tech)
        return P._index_boxes({"tiles": [{"pages": [page]}]})[0]
    b = box({})
    assert (b["label"], b["since"]) == ("Nifty 50 · Mon", "not checked")
    b = box({"NIFTY 50": {"as_of": "2026-12-28", "close": 25310.55, "provisional": False}})
    assert (b["label"], b["since"]) == ("Nifty 50", "Mon 28 Dec")


def test_a_live_box_says_his_clock():
    """S33: "Live · 09:40 Indian time" was cut to "Live · 09:40 …"."""
    b = P._index_boxes({"tiles": [{"pages": [IS._index_page("Nifty 50", 25310.55, 25280.4, "Live · 09:40 IST")]}]})[0]
    hour = dt.datetime.now(IST).replace(hour=9, minute=40).astimezone(dt.timezone.utc).astimezone().tzinfo and None
    from zoneinfo import ZoneInfo
    his = dt.datetime.now(IST).replace(hour=9, minute=40).astimezone(ZoneInfo("America/Toronto"))
    assert hour is None and b["since"] == f"live, {his:%-I}:10 pm" and b["label"] == "Nifty 50"
    assert P._box_since({"sub2": "Pre-open · 09:09 IST"}) == "pre-open"                    # "before the open" was cut (S49)


VIX_THU = {"data_through": "2026-12-24", "market": {"vix_close": 12.70, "data_through": "2026-12-24", "newer_closes": {}},
           "market_context": {"india_vix": {"status": "ok", "as_of": "2026-12-24", "value": 12.66, "change_1": -0.0314, "provisional": False}}}
VIX_MON = {**VIX_THU, "market": {**VIX_THU["market"], "newer_closes": {"INDIA VIX": {"date": "2026-12-28", "close": 12.61, "d1": 12.61 / 12.66 - 1, "provisional": True}}}}


def test_the_fear_gauge_has_one_figure_with_its_own_change_and_mark(monkeypatch):
    """S27: 12.66 with -0.36 (-2.76%), the change of 12.70; and on Mon 28 Dec 12.49 on top, "Last close 12.61" below, no word beside either."""
    zerodha = {"num": 12.49, "prev": 12.66, "day": "2026-12-28", "source": "Zerodha's last price"}
    g = IS.one_gauge(zerodha, VIX_MON)
    assert (g["value"], g["change_pct"], g["when"], g["final"]) == ("12.49", -1.34, "Mon 28 Dec, not final yet", False)
    proven = {**VIX_MON, "market": {**VIX_MON["market"], "newer_closes": {"INDIA VIX": {"date": "2026-12-28", "close": 12.52, "d1": 12.52 / 12.66 - 1, "provisional": False}}}}
    g = IS.one_gauge(zerodha, proven)
    assert (g["value"], g["when"], g["final"]) == ("12.52", "Mon 28 Dec close", True)
    g = IS.one_gauge(None, VIX_THU)
    assert (g["value"], g["change_pct"], g["when"]) == ("12.66", -3.14, "Thu 24 Dec close")
    g = IS.one_gauge(zerodha, {"market": {}})
    assert g["when"] == "Mon 28 Dec, not checked" and g["unchecked"] and IS.one_gauge(None, {}) is None
    old = {"data_through": "2026-12-28", "market": {"vix_close": 12.61, "data_through": "2026-12-28"}}               # a file from before the mark
    assert IS.one_gauge(zerodha, old)["when"] == "Mon 28 Dec · last price"
    # its page: the top, the line under the price, the row and Ananta's answer are the one figure
    from jarvis.india import ask
    monkeypatch.setattr(L, "index_now", lambda clk, fetch=None: {"rows": {"INDIA VIX": {"last": 12.49, "prev_close": 12.66}}, "kind": "at today's close"})
    clk = {"state": "closed", "latest_session": "2026-12-28", "today_india": "2026-12-28"}
    monkeypatch.setattr(P, "_clk", lambda: clk)
    monkeypatch.setattr(L, "clock", lambda through=None, now=None: clk)
    monkeypatch.setattr(IS.views, "readmodel", lambda: VIX_MON)
    monkeypatch.setattr(L, "index_bars", lambda key, tf, a, b, fetch=None: _bars("2026-12-24", [12.70]) + _bars("2026-12-28", [12.9, 12.61]))
    c = P.index_candles("INDIA VIX", "1D", None)
    assert (c["last"], c["first"], c["change"], c["change_pct"]) == (12.49, 12.66, -0.17, -1.34) and c["since_words"] == "on Mon 28 Dec, not final yet" and c["neutral"]
    assert P._last_close_row({"as_of": "2026-12-28", "close": 12.61}, IS.closes_now()["INDIA VIX"])["v"].startswith("12.49")
    n = ask.latest_closes(VIX_MON)["closes"]["INDIA VIX"]
    assert n["close"] == 12.49 and n["not_final_yet"].startswith("not final yet") and n["change_1d"] == -0.0134


def test_the_answers_figure_carries_its_own_change_and_a_figure_not_checked_stays(monkeypatch):
    """Two breaks of round 2 that no test noticed."""
    from jarvis.india import ask
    closes = {"NIFTY 50": {"date": "2026-12-28", "close": 25298.10, "change_1d": 0.0007, "source": "x"}}
    assert ask.one_figure(closes, _tops())["NIFTY 50"]["change_1d"] == 0.0012                         # 25,310.55 on 25,280.40, not the last trade's 0.0007
    n = ask.one_figure(closes, _tops(final=None, unchecked=True))["NIFTY 50"]
    assert n["close"] == 25310.55 and n["not_final_yet"].startswith("not checked")


def test_an_older_file_proves_nothing_and_the_voice_marks_the_day_until_the_next_open(monkeypatch):
    assert IS.close_state("NIFTY 50", "2026-12-24", {"NIFTY 50": {"as_of": "2026-12-24", "close": 1.0}}) == "older"
    assert IS.gauge_state("2026-12-24", {"market": {"vix_close": 12.7, "data_through": "2026-12-24"}}) == "older"
    # from 1:30 pm in Toronto (midnight in India) until the official close: Home said "not final yet", and the voice gave the same figure without a word
    assert "not final yet" in _line(monkeypatch, "before_open", True, closing_bars=False)["words"]
    assert "not final" not in _line(monkeypatch, "before_open", False, closing_bars=False)["words"] and "not final" not in _line(monkeypatch, "pre_open", True, closing_bars=False)["words"]


def test_the_voice_counts_the_fear_gauge_in(monkeypatch):
    monkeypatch.setattr(IS, "tech_file", lambda: {**_tech(True), "NIFTY BANK": {"as_of": "2026-12-24", "close": 62913.95, "provisional": True}})
    monkeypatch.setattr(IS.views, "readmodel", lambda: {"market": {"newer_closes": {"INDIA VIX": {"date": "2026-12-24", "close": 12.7, "provisional": True}}}})
    out = {"rows": {"NIFTY 50": {"last": 25263.65}, "NIFTY BANK": {"last": 62913.95}, "INDIA VIX": {"last": 12.7}}, "words": "Nifty 25,263.65."}
    w = L._say_final(out, {"state": "closed", "latest_session": "2026-12-24"})["words"]
    assert w.endswith("Nifty, Bank Nifty and India VIX's closes are not final yet: Zerodha's figure, before the official close is confirmed.")


def test_the_phone_app_keeps_no_colour_on_the_gauge_and_no_old_range(monkeypatch):
    from pathlib import Path as _P
    src = (_P(P.__file__).resolve().parents[1] / "app" / "src" / "place.tsx").read_text()
    assert "neutral: !!d.neutral" in src and "rc && !rc.neutral" in src and "else if (d) setRangeChange(p.sym, null);" in src


def test_on_a_friday_afternoon_the_figure_he_saw_at_noon_stays(monkeypatch):
    """S30: Fri 1 Jan, 25,411 at 1 pm and 25,398, the day's last trade, at 2 pm: midnight in India, and the next day has no session."""
    tech = {"NIFTY 50": {"as_of": "2027-01-01", "close": 25398.10, "prev_close": 25380.40, "provisional": True},
            "NIFTY BANK": {"as_of": "2027-01-01", "close": 63130.20, "prev_close": 63077.10, "provisional": True}}
    monkeypatch.setattr(IS, "tech_file", lambda: tech)
    monkeypatch.setattr(IS.views, "readmodel", lambda: {})
    q = {"rows": {L.INDEX["NIFTY 50"]: {"last": 25410.55, "prev_close": 25410.55}, L.INDEX["NIFTY BANK"]: {"last": 63150.25, "prev_close": 63150.25}}, "at": "00:30"}
    monkeypatch.setattr(L, "quotes", lambda syms, fetch=None: q)
    bars = {"rows": {k: {"last": v["close"], "prev_close": v["prev_close"], "open": None, "high": None, "low": None, "change_pct": 0.07, "from_open_pct": None} for k, v in tech.items()},
            "words": "At the close (..., in this line): Nifty 25,398.10; Bank Nifty 63,130.20.", "kind": "from the closing bars on file"}
    monkeypatch.setattr(L, "_closing_bars", lambda clk: dict(bars))
    clk = {"state": "no_session", "latest_session": "2027-01-01", "today_india": "2027-01-02", "latest_session_words": "Friday 1 Jan", "next_session_words": "Monday 4 Jan"}
    out = L.index_now(clk)
    assert out["rows"]["NIFTY 50"]["last"] == 25410.55 and round(out["rows"]["NIFTY 50"]["change_pct"], 2) == 0.12
    assert "Nifty 25,410.55 (+0.12% on the previous close 25,380.40)" in out["words"] and "25,398" not in out["words"]
    assert out["words"].endswith("are not final yet: Zerodha's figure, before the official close is confirmed.") and "closing bars" not in out["kind"]
    page = IS._index_tile({}, clk)["pages"][0]
    assert (page["num"], page["final"]) == (25410.55, False) and page["sub2"].startswith("Fri 1 Jan") and page["sub2"].endswith(", not final yet")
    for k in tech:                                              # proven at 8:25 pm: the official close on file
        tech[k]["provisional"] = False
    assert L.index_now(clk)["rows"]["NIFTY 50"]["last"] == 25398.10
    for k in tech:
        tech[k]["provisional"] = True
    muhurat = {**clk, "special_session": {"name": "Muhurat", "day": "2027-01-02", "day_words": "Saturday 2 Jan", "phase": "over", "open": "18:00", "close": "19:00"}}
    assert L.index_now(muhurat)["rows"]["NIFTY 50"]["last"] == 25398.10          # that evening Zerodha's price is the special hour's


# ---------------------------------------------------------------- 25 Dec 2026, the second Claude's round 3 (565)
def _gauge_road(monkeypatch, rows, rm=VIX_MON, state="closed", tech=None):
    clk = {"state": state, "latest_session": "2026-12-28", "today_india": "2026-12-28", "latest_session_words": "Monday 28 Dec", "next_session_words": "Tuesday 29 Dec"}
    monkeypatch.setattr(IS, "tech_file", lambda: tech or {})
    monkeypatch.setattr(L, "clock", lambda through=None, now=None: clk)
    monkeypatch.setattr(IS.views, "readmodel", lambda: rm)
    monkeypatch.setattr(L, "index_now", lambda c, fetch=None: {"rows": rows, "kind": "at today's close"})
    return clk


def test_asked_for_the_fear_gauge_ananta_gives_the_pages_figure_and_its_mark(monkeypatch):
    """S54: 12.49, -1.3%, "not final yet" on the page, and "India VIX 12.61 on Mon 28 Dec (-0.4% on the day)" in the answer."""
    from jarvis.india import marketcontext as MC
    rm = {**VIX_MON, "market_context": {"status": "ok", "macro": {}, "india_vix": {"status": "ok", "as_of": "2026-12-28", "value": 12.61, "change_1": -0.0039, "provisional": True}}}
    _gauge_road(monkeypatch, {"INDIA VIX": {"last": 12.49, "prev_close": 12.66}}, rm)
    monkeypatch.setattr(MC, "LIVE_VIX", True)
    flow = next(f for n, f in vars(MC).items() if callable(f) and getattr(f, "__module__", "") == MC.__name__ and "flow" in n)
    a = flow("What is India VIX at?")
    a = a.get("answer") if isinstance(a, dict) else str(a)
    assert "India VIX 12.49 on Mon 28 Dec (-1.3% on the day, not final yet)" in a and "12.61" not in a, a[:300]
    done = {**rm, "market": {**rm["market"], "newer_closes": {"INDIA VIX": {"date": "2026-12-28", "close": 12.52, "d1": 12.52 / 12.66 - 1, "provisional": False}}},
            "market_context": {**rm["market_context"], "india_vix": {**rm["market_context"]["india_vix"], "value": 12.52, "change_1": round(12.52 / 12.66 - 1, 4), "provisional": False}}}
    _gauge_road(monkeypatch, {"INDIA VIX": {"last": 12.49, "prev_close": 12.66}}, done)
    a = flow("What is India VIX at?")
    a = a.get("answer") if isinstance(a, dict) else str(a)
    assert "India VIX 12.52 on Mon 28 Dec (-1.1% on the day)" in a and "not final" not in a, a[:300]


def test_the_gauge_of_a_day_not_on_file_is_not_final_and_its_row_is_the_top(monkeypatch):
    """Two breaks of round 3 that no test noticed: every trading day from 5 am to 12:47 pm the read model holds the day before."""
    assert IS.gauge_state("2026-12-28", VIX_THU) == "not_final"
    g = IS.one_gauge({"num": 12.49, "prev": 12.66, "day": "2026-12-28"}, VIX_THU)
    assert g["final"] is False and g["when"] == "Mon 28 Dec, not final yet"
    page = {"label": "Nifty 50", "value": "1", "sub": "", "focus": "options"}
    monkeypatch.setattr(IS, "today", lambda full=True: {"tiles": [{"id": "market", "pages": [page], "vix": g}]})
    monkeypatch.setattr(P.IX, "levels", lambda slug: {"close": 12.61, "as_of": "2026-12-28", "high_52w": 20, "low_52w": 10, "rsi14": 50})
    row = next(r for part in P.index_page("vix")["parts"] for r in (part.get("rows") or []) if r.get("k") == "Last close")
    assert row["v"].startswith("12.49") and row["v_sub"] == "Mon 28 Dec, not final yet"


def test_the_figure_stays_through_zerodhas_evening_pause(monkeypatch):
    """S44: 25,311 at 1 pm, 25,298 at 7 pm, 25,311 at 8:50 pm."""
    tech = {"NIFTY 50": {"as_of": "2026-12-28", "close": 25298.10, "prev_close": 25280.40, "provisional": True}, "NIFTY BANK": {"as_of": "2026-12-28", "close": 63030.2, "prev_close": 62977.1, "provisional": True}}
    monkeypatch.setattr(IS, "tech_file", lambda: tech)
    monkeypatch.setattr(IS.views, "readmodel", lambda: {})
    monkeypatch.setattr(L, "_LAST_READ", {"day": None, "rows": {}})
    bars = {"rows": {k: {"last": v["close"], "prev_close": v["prev_close"], "open": None, "high": None, "low": None, "change_pct": 0.07, "from_open_pct": None} for k, v in tech.items()},
            "words": "At the close (the live feed is signed out until the morning sign-in, in this line): Nifty 25,298.10; Bank Nifty 63,030.20.", "kind": "from the closing bars on file"}
    monkeypatch.setattr(L, "_closing_bars", lambda clk: dict(bars))
    clk = {"state": "closed", "latest_session": "2026-12-28", "today_india": "2026-12-28", "latest_session_words": "Monday 28 Dec", "next_session_words": "Tuesday 29 Dec"}
    paused = {"error": "paused", "paused": True, "rows": {}, "at": 0}
    monkeypatch.setattr(L, "quotes", lambda syms, fetch=None: paused)
    assert L.index_now(clk)["rows"]["NIFTY 50"]["last"] == 25298.10                       # nothing was read before: the closes on file, as today
    read = {"rows": {L.INDEX["NIFTY 50"]: {"last": 25310.55, "prev_close": 25280.40, "open": 1, "high": 1, "low": 1}, L.INDEX["NIFTY BANK"]: {"last": 63050.25, "prev_close": 62977.1, "open": 1, "high": 1, "low": 1}}, "at": 0}
    monkeypatch.setattr(L, "quotes", lambda syms, fetch=None: read)
    monkeypatch.setattr(L, "_kind", lambda c, at: ("16:00 IST", "at today's close"))
    assert L.index_now(clk)["rows"]["NIFTY 50"]["last"] == 25310.55
    for q, why in ((paused, "live prices are paused"), ({"error": "signed out", "rows": {}, "at": 0}, "signed out until the morning sign-in")):
        monkeypatch.setattr(L, "quotes", lambda syms, fetch=None, q=q: q)
        out = L.index_now({**clk, "state": "before_open"})
        assert out["rows"]["NIFTY 50"]["last"] == 25310.55 and "Nifty 25,310.55 (+0.12% on the previous close 25,280.40)" in out["words"] and why in out["words"], out["words"]
        assert "are not final yet: Zerodha's figure" in out["words"] and bool(out.get("paused")) is bool(q.get("paused"))
    assert L.index_now({**clk, "latest_session": "2026-12-29"})["rows"]["NIFTY 50"]["last"] == 25298.10          # another day's figure never moves in
    for k in tech:
        tech[k]["provisional"] = False
    assert L.index_now(clk)["rows"]["NIFTY 50"]["last"] == 25298.10                       # proven: the official close on file
    L._remember({"rows": {"x": {"last": 1.0}}}, {**clk, "state": "open"}); L._remember({"rows": {"x": {"last": 1.0}}}, {**clk, "special_session": {"day": "x"}})
    assert "x" not in L._LAST_READ["rows"]                                                 # neither a live price nor a Muhurat hour's


def test_the_fact_map_claims_no_second_source_where_there_is_none(monkeypatch):
    from jarvis.india import factmap
    monkeypatch.setattr(IS, "tech_file", lambda: {"NIFTY 50": {"as_of": "2026-12-24", "close": 25280.4, "provisional": False}})
    t = {"clock": {"state": "no_session", "latest_session": "2026-12-24"}, "index_now": {"rows_are_closing_bars": True, "rows": {"NIFTY 50": {"last": 25280.4}}}}
    assert factmap.nifty_second_source(t, {}) is None
    t["index_now"].pop("rows_are_closing_bars")
    assert factmap.nifty_second_source(t, {})["state"] == "PASS"
