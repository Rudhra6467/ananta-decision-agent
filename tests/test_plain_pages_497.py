"""Flag 497 (18 Dec 2026). Madhav, with the plan page and an options trade's page: "It repeats the points ... Can we make it more sharp and on
point. Simple, easy but not bragging things"; "We expected banknifty to raise. It went againest us - from ... to ... We lost ... What's next ...
Want to know about it more ... instead what you can do". Two lines on these pages were also untrue: "None is graded weak enough to cut" (Jio
Financial stood at 31 of 100 with a suggestion to reduce it) and "graded after 20 sessions" (37 sessions had run)."""
import datetime as dt
import json

import pytest

from jarvis import placekit as K
from jarvis.india import livesession as L
from jarvis.india import places as P


def _text(pg, title):
    return [i["text"] for p in pg["parts"] if p.get("t") == "points" and p.get("title") == title for i in p["items"]]


def _opt(direction, a, b, p_in, p_out, net, exit_="NEXTOPEN"):
    return {"date": "2026-12-16", "index": "BANKNIFTY", "exit": exit_, "dir": direction, "index_proxy": {"entry": a, "exit_px": b},
            "legs": {"option": {"net_rs_realistic": net, "tradingsymbol": "BANKNIFTY26DEC63800CE" if direction == 1 else "BANKNIFTY26DEC63800PE",
                                "entry_realistic": p_in, "exit": p_out, "lot": 30}}}


LOSS = _opt(1, 63953.5, 62965.1, 1065.45, 559.55, -15392.67)            # his second screenshot


def test_a_losing_trade_in_his_words():
    pg = P.option_trade_page(LOSS)
    assert _text(pg, "What happened") == ["We expected Bank Nifty to rise.", "It went against us, from 63,954 to 62,965.", "Our option fell from ₹1,065 to ₹560."]
    assert _text(pg, "What's next") == ["One loss doesn't change our rules. We look again at every open."]
    said = json.dumps(pg["parts"], ensure_ascii=False)
    assert "20 sessions" not in said and "What you can do" not in said and "What happens next" not in said
    assert said.count("15,393") == 2, "the result stands at the top and in the record, and is not told a third time"
    assert K.problems("page", pg) == []


@pytest.mark.parametrize("r,second,third,word", [
    (_opt(1, 63526.7, 64408.15, 1190.3, 1678.1, 14259.1), "It went our way, from 63,527 to 64,408.", "Our option rose from ₹1,190 to ₹1,678.", "win"),
    (_opt(-1, 64371.0, 63912.0, 828.9, 1012.9, 5262.0), "It went our way, from 64,371 to 63,912.", "Our option rose from ₹829 to ₹1,013.", "win"),
    (_opt(1, 63586.0, 63648.0, 1580.8, 1476.4, -3515.0), "It went our way, from 63,586 to 63,648.", "Our option still fell from ₹1,581 to ₹1,476.", "loss"),   # 27 Nov, real
    (_opt(-1, 25604.0, 25598.0, 203.05, 177.95, -1772.0), "It barely moved, from 25,604 to 25,598.", "Our option fell from ₹203 to ₹178.", "loss"),             # 2 Dec, real
    (_opt(1, 63000.0, 63300.0, 900.0, 902.0, -40.0), "It went our way, from 63,000 to 63,300.", "Our option rose from ₹900 to ₹902, less than the costs.", "loss"),
])
def test_every_kind_of_ending_is_told_truly(r, second, third, word):
    pg = P.option_trade_page(r)
    got = _text(pg, "What happened")
    assert got[1:] == [second, third] and f"One {word} " in _text(pg, "What's next")[0]


def test_a_win_is_no_louder_than_a_loss():
    win, loss = P.option_trade_page(_opt(1, 63526.7, 64408.15, 1190.3, 1678.1, 14259.1)), P.option_trade_page(LOSS)
    assert [p.get("title") for p in win["parts"]] == [p.get("title") for p in loss["parts"]]
    assert {i["icon"] for pg in (win, loss) for p in pg["parts"] if p.get("t") == "points" for i in p["items"]} == {"dot"}     # no tick beside a loss


def _book(tmp_path, monkeypatch, *, action="REDUCE", cut="2026-12-03", built="2026-12-18T01:48:05+00:00", score=31.0):
    (tmp_path / "data" / "paper" / "managed").mkdir(parents=True)
    reg = tmp_path / "records" / "india" / "registrations"
    reg.mkdir(parents=True)
    (reg.parent / "paper_config.json").write_text(json.dumps({"books": {"managed": {"reentry_sessions": 20}}}))
    pos = {"JIOFIN": {"source": "twin"}, "MARICO": {"source": "twin"}, "CIPLA": {"source": "replacement"}}
    (tmp_path / "data" / "paper" / "managed" / "state.json").write_text(json.dumps({"positions": pos, "cut_days": {"JIOFIN": cut} if cut else {}}))
    hs = [{"symbol": "JIOFIN", "score": score, "action": action}, {"symbol": "MARICO", "score": 96.0, "action": "ADD"}, {"symbol": "SOLD", "score": 5.0, "action": "REDUCE"}]
    (tmp_path / "data" / "paper" / "allocation_view.json").write_text(json.dumps({"built_at": built, "holdings": hs}))
    monkeypatch.setattr(P.IS, "DATA", tmp_path / "data")
    monkeypatch.setattr(P.views, "REG", reg)
    monkeypatch.setattr(P, "_name", lambda s: {"JIOFIN": "Jio Financial"}.get(s, s))
    monkeypatch.setattr(L, "_holidays", lambda: set())


RAW = {"written_at": "2026-12-18T01:48:09+00:00", "written_day": "2026-12-17", "for_session": "2026-12-18"}


def _plan(monkeypatch, no_change=True, positions=13, **plan):
    monkeypatch.setattr(P.IS, "_managed", lambda: {"plan": RAW, "positions": positions})
    return P.plan_page({"plan": {"no_change": no_change, "for_session": "2026-12-18", "brief": "One cut on Friday.", "cuts": 1, "buys": [{}], "words": "Sell x. Buy y.", **plan}}, {"cards": []})


def test_the_plan_names_the_weakest_stock_and_why_it_stays(tmp_path, monkeypatch):
    _book(tmp_path, monkeypatch)
    pg = _plan(monkeypatch)
    assert _text(pg, None) == ["Jio Financial is our lowest-graded stock, 31 out of 100. We trimmed it on 3 Dec, so we leave it for now.", "We keep the other 12 as they are."]
    said = " ".join([p.get("text") or p.get("title") or "" for p in pg["parts"]] + [i["text"] for p in pg["parts"] for i in p.get("items") or []])
    for gone in ("None is graded weak enough", "no money to move", "What was checked", "has nothing new to cut or buy", "Session", "session 60"):
        assert gone not in said, gone
    assert K.problems("page", pg) == []


def test_the_plan_never_gives_a_reason_the_record_does_not_hold(tmp_path, monkeypatch):
    _book(tmp_path, monkeypatch, cut="2026-11-02")                        # trimmed more than 20 sessions ago: another part of the rule holds it
    assert P._why_no_cut(RAW) == ["Jio Financial is our lowest-graded stock, 31 out of 100. Our rule for selling it is not met yet, so we keep it."]
    _book(tmp_path / "b", monkeypatch, cut=None)
    assert "not met yet" in P._why_no_cut(RAW)[0]
    _book(tmp_path / "c", monkeypatch, action="HOLD", score=56.0)
    assert P._why_no_cut(RAW) == ["No stock is due for a sale."]
    _book(tmp_path / "d", monkeypatch, built="2026-12-19T01:48:05+00:00")   # the grades are newer than the plan: not its reason
    assert P._why_no_cut(RAW) == ["No stock is due for a sale."]
    _book(tmp_path / "e", monkeypatch, action="HOLD", score=56.0)
    assert _text(_plan(monkeypatch), None) == ["No stock is due for a sale.", "We keep all 13 as they are."]


@pytest.mark.parametrize("now,head,nxt", [
    (dt.datetime(2026, 12, 18, 8, 45, tzinfo=dt.timezone(dt.timedelta(hours=-5))), "Nothing to buy or sell today", "We check again after today's close."),
    (dt.datetime(2026, 12, 17, 21, 0, tzinfo=dt.timezone(dt.timedelta(hours=-5))), "Nothing to buy or sell on Fri 18 Dec", "We check again after the close on Fri 18 Dec."),
])
def test_today_is_said_only_on_the_day(tmp_path, monkeypatch, now, head, nxt):
    _book(tmp_path, monkeypatch)

    class _Clock(dt.datetime):
        @classmethod
        def now(cls, tz=None):
            return now.astimezone(tz) if tz else now.replace(tzinfo=None)
    monkeypatch.setattr(P.dt, "datetime", _Clock)
    pg = _plan(monkeypatch)
    assert next(p["text"] for p in pg["parts"] if p["t"] == "heading") == head and _text(pg, "What's next") == [nxt]


def test_a_day_with_a_change_says_the_plan_once(tmp_path, monkeypatch):
    _book(tmp_path, monkeypatch)
    pg = _plan(monkeypatch, no_change=False)
    assert _text(pg, "The plan") and _text(pg, None) == []
    assert _text(pg, "What's next")[0].startswith("We buy and sell at the open") and K.problems("page", pg) == []


def test_the_choices_ask_the_same_questions_under_plainer_names():
    rows = {r["title"]: r for p in P.option_trade_page(LOSS)["parts"] if p.get("title") == "Want to know more?" for r in p["rows"]}
    assert list(rows) == ["Why did we take it?", "What did we learn?", "Something looks wrong", "All options trades"]
    assert not any(r.get("sub") for r in rows.values())
    assert "I want to flag a problem" in json.dumps(rows["Something looks wrong"]["to"])       # the flag still files as before


@pytest.mark.parametrize("e,want", [("NEXTOPEN", "next open"), ("T1130", "11:30 am"), ("T1515", "3:15 pm"), ("ORSTOP", "or sooner if its stop"), ("odd", "the rule it was bought with")])
def test_an_open_trade_says_when_it_really_closes(e, want):
    pg = P.open_option_page({"index": "BANKNIFTY", "option": "63,400 put", "exit": e}, 619.9, None)
    assert want in _text(pg, "What's next")[0] and K.problems("page", pg) == []


def test_the_book_trades_and_positions_too(monkeypatch):
    buy = {"for_session": "2026-12-08", "symbol": "CIPLA", "side": "BUY", "qty": 3, "price": 1500.0, "value_inr": 4500.0, "cost_inr": 12.0, "why": "a test buy", "stop": 1300.0}
    assert _text(P.managed_trade_page(buy), "What's next") == ["We hold it on paper, with a safety stop at ₹1,300."]
    assert _text(P.managed_trade_page({**buy, "side": "SELL", "stop": None}), "What's next") == ["The money stays in our paper book."]
    monkeypatch.setattr(P, "_jsonl", lambda p: [])
    said = json.dumps([P.managed_trade_page(buy), P.position_page({"symbol": "CIPLA", "qty": 3})])
    assert "What you can do" not in said and "What happens next" not in said and "Why do we hold it?" in said
