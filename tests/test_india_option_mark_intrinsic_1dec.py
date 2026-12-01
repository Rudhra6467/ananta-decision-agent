"""1 Dec 2026, flag 168 (the builder's register R-015; display and marks only): an open option was marked at Zerodha's last price after the
close (Rs 91.15) below what it is worth on exercise from the index (about Rs 141), and the screen said the paper loss as fact. An open
option is now never marked below its intrinsic value, the words name the price the mark used, and the move is called a mark, not a result."""
import json

from jarvis.india import livesession as ls

CLK = {"latest_session": "2026-11-13", "latest_session_words": "Friday 13 Nov", "state": "closed", "today_india": "2026-11-13"}


def _run(tmp_path, monkeypatch, opt_last, index_last, typ="CE", strike=25100):
    dec = {"date": "2026-11-13", "kind": "decision", "index": "NIFTY", "point": "D0", "decided_at": "2026-11-13T09:15:30+05:30",
           "choice": {"dir": 1 if typ == "CE" else -1, "exit": "NEXTOPEN"}, "entry_estimate": 25150.0,
           "contracts": {"option": {"tradingsymbol": f"NIFTY25N18{strike}{typ}", "strike": strike, "type": typ, "lot": 75, "expiry": "2026-11-18"}},
           "quotes_at_decision": {f"NFO:NIFTY25N18{strike}{typ}": 120.0}}
    monkeypatch.setattr(ls, "DATA", tmp_path / "data")
    (tmp_path / "data" / "paper" / "sp1").mkdir(parents=True)
    (tmp_path / "data" / "paper" / "sp1" / "decisions.jsonl").write_text(json.dumps(dec) + "\n")
    monkeypatch.setattr(ls, "_scored", lambda day: {})
    monkeypatch.setattr(ls, "_CACHE", {})                                       # each case its own quotes
    fetch = lambda syms: {s: {"last_price": opt_last if s.startswith("NFO:") else index_last, "ohlc": {"close": index_last}} for s in syms}  # noqa: E731
    return ls.options_today(CLK, fetch)


def test_an_open_option_is_never_marked_below_its_value_on_exercise(tmp_path, monkeypatch):
    o = _run(tmp_path, monkeypatch, opt_last=91.15, index_last=25241.0)          # the R-015 case: intrinsic 141
    x = o["taken"][0]
    assert x["option_price_now"] == 141.0 and x["quote_now"] == 91.15
    assert x["paper_move_inr_per_lot"] == round((141.0 - 120.0) * 75)
    w = o["words"]
    assert "marked at Rs 141.00, its value on exercise from the index at 25,241" in w and "Rs 91.15" in w
    assert "a mark, not a result" in w


def test_a_quote_above_intrinsic_is_used_and_named(tmp_path, monkeypatch):
    o = _run(tmp_path, monkeypatch, opt_last=180.0, index_last=25241.0)
    x = o["taken"][0]
    assert x["option_price_now"] == 180.0 and "quote_now" not in x
    assert "marked at Zerodha's last price, Rs 180.00" in o["words"] and "in profit on that mark; a mark, not a result" in o["words"]


def test_a_put_out_of_the_money_has_no_floor(tmp_path, monkeypatch):
    o = _run(tmp_path, monkeypatch, opt_last=40.0, index_last=25241.0, typ="PE", strike=25100)   # intrinsic 0
    assert o["taken"][0]["option_price_now"] == 40.0 and "in loss on that mark" in o["words"]
    assert ls._intrinsic({"strike": 25100, "option_type": "PE"}, 24900.0) == 200.0
    assert ls._intrinsic({"strike": None, "option_type": "PE"}, 24900.0) is None
