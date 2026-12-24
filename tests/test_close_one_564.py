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


def test_another_day_on_file_is_not_known_so_nothing_is_claimed():
    """Found by the old box tests (closes of 4 and 9 Nov said "not final yet"): a day the records say nothing about is left as it was."""
    p = IS.one_close(_page(), "NIFTY 50", "2026-12-24", _tech(False, as_of="2026-12-23"))
    assert "final" not in p and p["sub2"] == "Thu 24 Dec close"          # never called final without the proof of that very day, nor unfinished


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


def _chart(monkeypatch, bars, tech, latest="2026-12-24", state="no_session"):
    monkeypatch.setattr(L, "index_bars", lambda key, tf, a, b, fetch=None: bars)
    monkeypatch.setattr(P, "_tech", lambda: tech)
    monkeypatch.setattr(P, "_clk", lambda: {"state": state, "latest_session": latest})
    return P.index_candles("NIFTY 50", "1D", None)


def test_a_day_chart_counts_from_the_previous_official_close(monkeypatch):
    bars = _bars("2026-12-23", [25459.95]) + _bars("2026-12-24", [25440.0, 25300.0, 25263.65])
    c = _chart(monkeypatch, bars, _tech(True))
    assert c["first"] == 25526.0 and abs(c["change_pct"] - round(100 * (25263.65 / 25526.0 - 1), 2)) < 1e-9     # as the top: -1.03%
    assert c["since_words"] == "today, not final yet"
    c = _chart(monkeypatch, bars, _tech(False))
    assert c["since_words"] == "today" and c["last"] == 25263.65


def test_a_proven_close_ends_the_days_change(monkeypatch):
    bars = _bars("2026-12-23", [25459.95]) + _bars("2026-12-24", [25440.0, 25260.0])     # the last candle short of the official close
    c = _chart(monkeypatch, bars, _tech(False, close=25263.65))
    assert c["last"] == 25263.65 and c["change"] == round(25263.65 - 25526.0, 2)


def test_a_chart_a_day_behind_never_lends_its_change_to_the_top(monkeypatch):
    bars = _bars("2026-12-22", [25446.3]) + _bars("2026-12-23", [25440.0, 25459.95])     # 00:30 IST on 25 Dec: no candles of 24 Dec
    c = _chart(monkeypatch, bars, _tech(True))
    assert "since_words" not in c and c["over"] == "on Wed 23 Dec: Zerodha's candles of Thu 24 Dec are not in yet"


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
    assert w.endswith("Nifty and Bank Nifty's closes are not final yet: the day's last trade, before the official close.")
    assert "not final" not in _line(monkeypatch, "no_session", False)["words"]              # proven: nothing added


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
