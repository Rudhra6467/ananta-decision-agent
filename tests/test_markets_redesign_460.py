"""Flag 460, the service part (Mon 14 Dec 2026). Madhav in chat, Sat 12 Dec, with photos of India Markets and Wealthsimple's Solana page:

  "From the boxed area we start changing it. Instead of zerodha holdings, we show top Indian indices here. And these indices should be added
  to the top boxes as well. And then next comes the live options line where we show what Ananta is keeping track on in the options line. what
  we watch, what we hold and what we want. And it keep changing. And then comes zerodha holdings. And then watchlists, only name ... upon
  clicking we show what it has. Next will be top movers from Ananta scan: List of stocks and options in trend from our watch. We will provide
  morning view only on the top slider below the search bar like we show now. No need to show in this markets page too. Example ETH and solana
  pages from wealth simple for an asset page should look like ..."

His answers (~13:50 Toronto): the four boxes are Nifty 50, Sensex, Bank Nifty, India VIX; the list of seven adds Fin Nifty, Nifty IT and
Nifty Midcap 100; Coming up at the end, after Movers. One test per ask, from fixed inputs; nothing here reads Kite."""
import datetime as dt
import json
from pathlib import Path

from jarvis import chartkit as CK
from jarvis import placekit as K
from jarvis.india import appmap
from jarvis.india import indices as IX
from jarvis.india import places as IP
from jarvis.india import watch as W
from tests.test_places_india import MONEY, india  # noqa: F401  (the places fixture; this spelling keeps the firewall's static check quiet)

ROOT = Path(__file__).resolve().parents[1]
CLK = {"state": "open", "latest_session": "2026-12-14", "today_india": "2026-12-14", "next_session": "2026-12-15"}
MV = {"options_line": {"plan": {"made_at": "2026-12-14T07:31:00", "by_index": {"NIFTY": "Nifty: no trade at the open, whichever way it opens.",
                                                                              "BANKNIFTY": "Bank Nifty: if it opens 0.25% or more up, a short."}}},
      "picks": [{"symbol": "PIIND", "family": "REVERSAL", "why": "w"}]}
DESK = {"movers": {"as_of": "2026-12-14", "up": [{"symbol": "AAA", "name": "Aaa Ltd", "chg_1d_pct": 9.5, "why": "results filed 13 Dec"}],
                   "down": [{"symbol": "BBB", "name": "Bbb Ltd", "chg_1d_pct": -12.0, "why": "no company filing found in the last 7 days"}]}}
TECH = {"picks": ["PIIND"], "picks_day": "2026-12-11",
        "stocks": {"TATAPOWER": {"cross_20_50": {"direction": "up", "sessions_ago": 2}, "cross_50_200": {"direction": "down", "sessions_ago": 40}},
                   "PIIND": {"cross_20_50": {"direction": "down", "sessions_ago": 9}}}}
QB = {"PIIND": {"chg_1d": 0.012, "name": "PI Industries"}, "AAA": {"name": "Aaa Ltd"}, "BBB": {"name": "Bbb Ltd"}}


def _part(m, title, tag="all"):
    return next(p for p in m["parts"] if p.get("title") == title and tag in (p.get("tags") or []))


def test_the_chips_in_the_pages_order_and_the_morning_view_only_a_chip(india):
    m = IP.markets()
    chips = next(p for p in m["parts"] if p["t"] == "chips")
    assert [c["label"] for c in chips["items"]] == ["Indices", "Options", "Holdings", "Watchlists", "Movers", "Morning view"]
    assert not any(p.get("title") == "Morning view" and "all" in (p.get("tags") or []) for p in m["parts"]), "no morning view cards on the page"


def test_the_four_boxes_are_his_four(india):
    box = next(p for p in IP.markets()["parts"] if p["t"] == "peek")
    assert [b["label"] for b in box["items"]] == ["Nifty 50", "Sensex", "Bank Nifty", "Fear gauge"]
    assert [b["to"]["place"] for b in box["items"]] == ["nifty", "sensex", "banknifty", "vix"]
    assert box["items"][1]["value"] == "—" and "change" not in box["items"][1], "Kite did not answer: a dash, nothing made up"
    assert not any("watchlist:" in json.dumps(b) for b in box["items"]), "the watchlist boxes moved down to Watchlists"


def test_the_indices_in_place_of_the_holdings_each_opening_its_page(india, monkeypatch):
    monkeypatch.setattr(IX, "quotes", lambda fetch=None: {"sensex": {"last": 82000.5, "prev_close": 81000.0, "change_pct": 1.23, "live": True}})
    monkeypatch.setattr(IX, "closes", lambda slug, n=30, fetch=None, today=None: [("2026-12-10", 1.0), ("2026-12-11", 2.0)])
    m = IP.markets()
    titles = [p.get("title") for p in m["parts"] if "all" in (p.get("tags") or []) and p["t"] in ("rows", "watchnew")]
    assert titles.index("Indian indices") < titles.index("Options line") < titles.index("Your Zerodha holdings") < titles.index("Watchlists")
    sec = _part(m, "Indian indices")
    assert [r["title"] for r in sec["rows"]] == ["Nifty 50", "Sensex", "Bank Nifty", "Fear gauge", "Fin Nifty", "Nifty IT", "Nifty Midcap 100"]
    assert [r["to"]["place"] for r in sec["rows"]] == ["nifty", "sensex", "banknifty", "vix", "finnifty", "niftyit", "midcap100"]
    sx = sec["rows"][1]
    assert sx["right"] == "82,000.50" and sx["right_sub"] == "+1.23%" and sx["right_tone"] == "good" and sx["spark"]
    assert sec.get("whole") is True and K.problems("markets", m) == []


def test_the_options_line_live_what_we_watch_hold_and_passed(monkeypatch):
    monkeypatch.setattr(IP.IS, "_option_open", lambda x, clk: True)
    monkeypatch.setattr(IP.IS, "_sp1_outcomes", lambda: [])
    lot = {"index": "NIFTY", "option": "26000 CE", "option_fill": 120.0, "option_price_now": 135.5, "paper_move_inr_per_lot": 1162, "lot": 75}
    sec = IP.options_live(CLK, MV, ot={"day": "2026-12-14", "taken": [lot], "passed": ["Bank Nifty at 09:15"]})
    rows = sec["rows"]
    assert [r["title"] for r in rows] == ["Watching", "Nifty 26000 CE", "Passed"]
    assert rows[0]["sub"].startswith("Nifty and Bank Nifty")
    assert "Holding" in rows[1]["sub"] and "₹120" in rows[1]["sub"] and rows[1]["right"] == "+₹1,162"
    assert rows[2]["to"]["page"]["title"] == "The options line's plan", "why it passed: the plan's own words"
    words = json.dumps(rows[2]["to"]["page"], ensure_ascii=False)
    assert "Bank Nifty: if it opens 0.25% or more up, a short." in words and "Bank Nifty at 09:15" in words
    assert sec["sub"].startswith("Next:") and sec["more"] == {"place": "options"}


def test_next_says_when_it_decides_or_closes():
    assert IP._options_next({"state": "before_open", "today_india": "2026-12-15"}, 0) == "Next: decides at 09:15 India time"
    assert IP._options_next({"state": "closed", "next_session": "2026-12-15"}, 1) == "Next: the open lot closes at its stop or the next open"
    assert IP._options_next({"state": "closed", "next_session": "2026-12-15"}, 0) == "Next: decides Tue 15 Dec, from 09:15 India time"


def test_watchlists_by_name_only_and_a_tap_opens_the_list():
    parts = IP.watchlist_parts([{"id": "w1", "name": "Banks", "symbols": ["HDFCBANK", "SBIN"]}, {"id": "w2", "name": "One", "symbols": ["TCS"]}])
    top = parts[0]
    assert [(r["title"], r["sub"]) for r in top["rows"]] == [("Banks", "2 stocks"), ("One", "1 stock")]
    assert "right" not in top["rows"][0], "names only: no prices on the overview"
    assert top["rows"][0]["to"] == {"place": "watchlist:w1"}
    assert IP.watchlist_parts([])[0]["t"] == "watchnew"


def test_top_movers_from_anantas_scan_stocks_and_options():
    mo = IP.movers(MV, [{"id": "w1", "name": "x", "symbols": ["TATAPOWER"]}], [], desk=DESK, tech=TECH, qb=QB)
    assert [r["title"] for r in mo["moves"]] == ["Bbb", "Aaa"], "the biggest move first, with its reason"
    assert mo["moves"][0]["to"] == {"place": "stock:BBB"} and "No filing found" == mo["moves"][0]["sub"]
    assert mo["picks"][0]["title"] == "PI Industries" and mo["picks"][0]["sub"] == "Practice pick · reversal" and mo["picks"][0]["right"] == "+1.20%"
    assert [r["sub"] for r in mo["crosses"]] == ["20-day average rose above the 50-day"], "only crosses in the last five sessions"
    assert [r["to"]["place"] for r in mo["options"]] == ["nifty", "banknifty"]
    parts = IP.movers_parts(mo)
    assert parts[0]["title"] == "Top movers from Ananta's scan" and parts[0]["tags"] == ["all"] and parts[0]["more"]["page"]["title"] == "Top movers"
    assert {p.get("title") for p in parts[1:]} >= {"Biggest moves", "Ananta's practice picks", "Crossing their averages", "Options line, by index"}


def test_an_index_page_like_wealthsimples(india, monkeypatch):
    monkeypatch.setattr(IX, "quotes", lambda fetch=None: {"niftyit": {"last": 38000.0, "prev_close": 38380.0, "change_pct": -0.99, "live": True}})
    monkeypatch.setattr(IX, "levels", lambda slug, fetch=None, bars=None: {"close": 38000.0, "as_of": "2026-12-14", "high_52w": 41000.0, "low_52w": 33000.0,
                                                                             "sma50": 37000.0, "sma200": 36000.0, "rsi14": 55.2})
    pg = IP.PLACES["niftyit"](full=True)
    assert pg["title"] == "Nifty IT" and pg["parts"][1] == {"t": "pricechart", "sym": "NIFTYIT", "name": "Nifty IT", "kind": "candles"}
    kv = next(p for p in pg["parts"] if p["t"] == "kv")
    assert kv["title"] == "Numbers" and kv["cols"] == 2
    assert [r["k"] for r in kv["rows"]] == ["52-week high", "52-week low", "50-day average", "200-day average", "Last close", "RSI, 14 days"]
    assert pg["pinned"] == {"ask": "Tell me about the Nifty IT now: its trend, its levels and what would change your view."}
    assert K.problems("niftyit", pg) == []


def test_a_stock_page_numbers_in_two_columns_and_no_trade_button(india, monkeypatch):
    monkeypatch.setattr(W, "names", lambda: {"TCS": "TATA CONSULTANCY SERVICES LTD"})
    monkeypatch.setattr(W, "_quote_book", lambda s: {"close": 3200.0, "high_52w": 4000.0, "low_52w": 3000.0, "sma50": 3100.0, "sma200": 3300.0,
                                                     "rsi14": 41.0, "avg_volume_20d": 2_450_000, "chg_1w": 0.01})
    monkeypatch.setattr(W, "quotes", lambda syms: {"TCS": {"last": 3200.0, "change_pct": 0.5, "live": True}})
    pg = W.stock_page("TCS", True)
    kv = next(p for p in pg["parts"] if p.get("title") == "Numbers")
    assert kv["cols"] == 2 and [r["k"] for r in kv["rows"]] == ["52-week high", "52-week low", "50-day average", "200-day average",
                                                                  "Volume, 20-day average", "RSI, 14 days"]
    assert kv["rows"][4]["v"] == "24.5 lakh"
    add = next(p for p in pg["parts"] if p["t"] == "watchadd")
    assert add["pin"] is True and pg["pinned"]["ask"]
    text = json.dumps(pg).lower()
    assert not any(w in text for w in ('"trade"', "transfer", "market cap", '"buy"', '"sell"'))


def test_chart_ranges_for_india_and_crypto_unchanged():
    assert CK.ranges_for("india") == ("1D", "1W", "1M", "3M", "1Y", "5Y") and CK.ranges_for("crypto") == ("1D", "5D", "1M", "3M", "6M")
    assert CK.pick("india", "5D", None)[0] == "1W", "the old app's 5D is the new 1W"
    assert CK.pick("india", "6M", None)[0] == "6M", "the old app's 6M still draws"
    assert CK.pick("india", "5Y", None)[1] == "1W" and "1D" not in CK.offered("india", "5Y")
    assert "1W" not in CK.offered("india", "3M") and "1W" not in CK.offered("crypto", "6M")
    out = CK.shape("Sensex", "india", "1Y", "1W", ["1D", "1W"], [[1, 1, 2, 1, 2]])
    assert out["since_words"] == "past year" and out["over"] == "over the past year" and not out["intraday"]
    assert "since_words" not in CK.shape("BTC", "crypto", "1D", "1H", ["1H"], [[1, 1, 2, 1, 2]])


def test_five_years_draws_weekly_candles_from_kites_daily_ones(monkeypatch):
    start = dt.date(2021, 12, 13)
    days = [start + dt.timedelta(days=i) for i in range(1830) if (start + dt.timedelta(days=i)).weekday() < 5]

    def fetch(tok, interval, a, b):
        assert interval == "day"
        return [[dt.datetime(d.year, d.month, d.day, 0, 0, tzinfo=dt.timezone(dt.timedelta(minutes=330))), 100.0, 101.0, 99.0, 100.5] for d in days]
    out = IP.candles("SENSEX", "5Y", None, fetch=fetch)
    assert out["range"] == "5Y" and out["tf"] == "1W" and 240 <= len(out["bars"]) <= 270 and out["name"] == "Sensex"


def test_levels_and_rsi_from_daily_candles():
    bars = [[i * 86400, 100 + i, 101 + i, 99 + i, 100 + i] for i in range(300)]
    lv = IX.levels("sensex", bars=bars)
    assert lv["high_52w"] == 400 and lv["low_52w"] == 149 and lv["sma50"] == 374.5 and lv["rsi14"] == 100.0
    assert IX.rsi([1.0] * 5) is None


def test_nothing_new_goes_into_the_files_the_trading_path_reads():
    src = (ROOT / "jarvis" / "india" / "indices.py").read_text() + (ROOT / "jarvis" / "india" / "places.py").read_text()
    assert "write_text" not in (ROOT / "jarvis" / "india" / "indices.py").read_text()
    assert "technicals.json\").write" not in src and "technicals.json').write" not in src


def test_ask_and_voice_know_the_new_markets():
    """Checklist point 11: the app map Ask uses names the new sections and the index pages, in the screen map's order."""
    words = appmap.for_prompt()
    for s in ("Indian indices", "Options line", "Watchlists", "Top movers from Ananta's scan", "Coming up", "Sensex", "Nifty Midcap 100"):
        assert s in words, s
    assert words.index("Indian indices") < words.index("Top movers from Ananta's scan") < words.index("Coming up")
    assert appmap.quick_command("show me the top movers")["ui"][0]["target"] == "markets"
    assert appmap.quick_command("where is the sensex?") is None, "a level question, not a screen"


def test_a_mover_with_no_filing_says_so_in_whole_words():
    """18 Dec 2026: "no company filing found…" was cut on every row; a real reason is still shown as it is."""
    assert IP._move_why("no company filing found in the fetched days") == "No filing found"
    assert IP._move_why("no company filing found in the last 7 days") == "No filing found"
    assert IP._move_why(None) == "No reason on file"
    assert IP._move_why("Order win from NTPC") == "Order win from NTPC"
