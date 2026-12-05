"""3 Dec 2026, flag 153: one price per option trade. An open lot was said at the quote when the line decided (bought_at, the premium paid,
the paper move), while every scored view counts from the next minute's paper fill. Once the recorder has that minute, the fill is the one
price, before scoring as after: the same open of the minute after the decision that the scorer uses (records sp1paper, entry_realistic)."""
import gzip
import json

from jarvis.india import desk
from jarvis.india import livesession as ls

CLK = {"latest_session": "2026-12-02", "latest_session_words": "Wednesday 2 Dec", "state": "closed", "today_india": "2026-12-02"}
SYM = "NIFTY26D0825600PE"


def _run(tmp_path, monkeypatch, candles=None, opt_last=150.0):
    dec = {"date": "2026-12-02", "kind": "decision", "index": "NIFTY", "point": "D3", "decided_at": "2026-12-02T10:15:41+05:30",
           "entry_bar": 60, "fill_next_bar": 61, "choice": {"dir": -1, "exit": "NEXTOPEN"}, "entry_estimate": 25600.0,
           "contracts": {"option": {"tradingsymbol": SYM, "strike": 25600, "type": "PE", "lot": 65, "expiry": "2026-12-08"}},
           "quotes_at_decision": {f"NFO:{SYM}": 120.0}}
    d = tmp_path / "data"
    monkeypatch.setattr(ls, "DATA", d)
    (d / "paper" / "sp1").mkdir(parents=True)
    (d / "paper" / "sp1" / "decisions.jsonl").write_text(json.dumps(dec) + "\n")
    if candles is not None:
        f = d / "bronze" / "kite_1m_fo" / "2026-12-08" / f"{SYM}.jsonl.gz"
        f.parent.mkdir(parents=True)
        with gzip.open(f, "wt") as fh:
            fh.write(json.dumps({"symbol": SYM, "candles": [["2026-11-30T10:16:00+0530", 99.0, 99, 99, 99, 1]]}) + "\n")   # an older fetch
            fh.write(json.dumps({"symbol": SYM, "candles": candles}) + "\n")
    monkeypatch.setattr(ls, "_scored", lambda day: {})
    monkeypatch.setattr(ls, "_CACHE", {})
    fetch = lambda syms: {s: {"last_price": opt_last if s.startswith("NFO:") else 25500.0, "ohlc": {"close": 25500.0}} for s in syms}  # noqa: E731
    return ls.options_today(CLK, fetch)


DAY = [["2026-12-02T10:15:00+0530", 121.0, 123, 119, 122, 500], ["2026-12-02T10:16:00+0530", 124.5, 126, 123, 125, 800]]


def test_the_fill_is_the_one_price_once_the_recorder_has_its_minute(tmp_path, monkeypatch):
    o = _run(tmp_path, monkeypatch, candles=DAY)
    x = o["taken"][0]
    assert x["option_fill"] == 124.5                                           # the open of 10:16, the minute after the 10:15 decision
    assert x["paper_move_inr_per_lot"] == round((150.0 - 124.5) * 65)          # counted from the fill, not the 120.0 quote
    assert "bought near Rs 124.50 at the next minute's paper fill" in o["words"] and "quoted near" not in o["words"]
    p = desk.prep({"today_live": {"options_today": o}}, {})["open_option_trades"][0]
    assert p["bought_at"] == 124.5 and p["premium_paid_inr_per_lot"] == round(124.5 * 65) and p["bought_at_is"].startswith("the paper fill")


def test_before_the_recorder_has_it_the_quote_is_said_as_a_quote(tmp_path, monkeypatch):
    for candles in (None, DAY[:1]):                                            # no file; a file without the 10:16 minute
        o = _run(tmp_path / str(len(candles or [])), monkeypatch, candles=candles)
        x = o["taken"][0]
        assert "option_fill" not in x and x["paper_move_inr_per_lot"] == round((150.0 - 120.0) * 65)
        assert "quoted near Rs 120.0 when it decided" in o["words"] and "after the close" in o["words"]
        p = desk.prep({"today_live": {"options_today": o}}, {})["open_option_trades"][0]
        assert p["bought_at"] == 120.0 and p["bought_at_is"].startswith("the quote")
