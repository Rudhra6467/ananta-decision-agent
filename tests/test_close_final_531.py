"""Flag 531 (21 Dec 2026; Madhav: "Yes to all your recommendations. Let's finish this setup in completeness").

Zerodha revised Friday 18 Dec's Nifty close from 25,808.10 (the first read, which the stock book decided on) to 25,728.55. The read model
keeps the decided close (the money split reads the trend numbers made from it) and now carries close_final and close_revised beside it.
The app's screens, the Ask's facts and Claude's connector say close_final, and the Ask names the first read when the two differ."""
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
