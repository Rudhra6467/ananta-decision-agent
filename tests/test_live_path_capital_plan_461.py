"""16 Dec 2026, flag 461: the capital plan's rules in the live code (INDIA_LOCK.md "Decision of 12 Dec"; Madhav 12 Dec: "lock this").
Built switched off: while ENFORCE is off nothing is read and nothing changes. Each rule has its own test here, on stand-in data:
  - the whole-test stop at Rs 40,000 left of the Rs 1,00,000 (live options back to paper, the kill switch on);
  - the sleeve's money read from Ananta's own live record, never from the cash Zerodha shows;
  - the one refill, recorded only with a written 'ordinary' review, Madhav's written yes and the change door's commit; route B's high
    starts again from the new sleeve; never a second, never automatic;
  - the review after every 10 live trades."""
import ast
import json
from pathlib import Path

import pytest

from india import orders
from india.live import capital, rules, switches
from live_fakes import FakeKite

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    switches.turn_off(by="Madhav")


def _trade(i, net, opened=False, day=None):
    """A closed (or open) live trade as capital.live_trades gives it; 'at' orders them."""
    return {"date": day or f"2027-01-{12 + i // 3:02d}", "tradingsymbol": f"BANKNIFTY27JAN{60000 + i}CE", "point": "D0",
            "at": f"2027-01-{12 + i // 3:02d} 09:{15 + i % 3:02d}:00", "premium_rs": 30_000.0, "net_rs": float(net), "open": opened}


def _fill(oid, what, side, qty, price, at, sym="BANKNIFTY27JAN60000CE", date="2027-01-12", point="D0"):
    return {"order_id": oid, "date": date, "index": "BANKNIFTY", "point": point, "tradingsymbol": sym, "what": what, "side": side,
            "qty": qty, "price": price, "at": at}


# ---------------------------------------------------------------- the record
def test_trades_from_the_live_record_carry_the_fee_and_mark_open_ones_or_count_them_lost():
    f = [_fill("O1", "entry", "BUY", 30, 1000.0, "2027-01-12 09:15:20"), _fill("O2", "exit", "SELL", 30, 900.0, "2027-01-12 11:00:00"),
         _fill("O3", "entry", "BUY", 30, 800.0, "2027-01-13 09:15:20", sym="BANKNIFTY27JAN61000PE", date="2027-01-13")]
    t = capital.live_trades(f, [{"exchange": "NFO", "tradingsymbol": "BANKNIFTY27JAN61000PE", "last_price": 850.0}])
    assert [(x["net_rs"], x["open"]) for x in t] == [(-3000.0 - 136.0, False), (1500.0 - 136.0, True)]
    blind = capital.live_trades(f, [])
    assert blind[1]["net_rs"] == -24_000.0 - 136.0                                   # no last price: its whole premium counts as lost


def test_no_trades_yet_is_the_plan_as_locked():
    st = capital.state([])
    assert (st["left_rs"], st["sleeve_rs"], st["reserve_rs"], st["back_to_paper"], st["sleeve_stopped"], st["review_due"]) == (
        100_000.0, 75_000.0, 25_000.0, False, False, None)


# ---------------------------------------------------------------- the whole-test stop at Rs 40,000
def test_the_whole_test_stop_comes_at_rs_40000_left_and_stays():
    near = capital.state([_trade(i, -11_900) for i in range(5)])                     # 100,000 - 59,500 = 40,500 left
    assert near["left_rs"] == 40_500.0 and near["back_to_paper"] is False
    at = capital.state([_trade(i, -12_000) for i in range(5)])                       # 40,000 left: back to paper
    assert at["left_rs"] == 40_000.0 and at["back_to_paper"] is True
    back = capital.state([_trade(i, -12_000) for i in range(5)] + [_trade(9, 5_000)])   # a later win does not undo it
    assert back["back_to_paper"] is True


def test_an_open_loss_counts_toward_the_stop():
    st = capital.state([_trade(0, -30_000), _trade(1, -30_500, opened=True)])
    assert st["left_rs"] == 39_500.0 and st["back_to_paper"] is True


def test_with_the_refill_the_stop_still_counts_the_whole_rs_100000():
    st = capital.state([_trade(i, -9_000) for i in range(6)] + [_trade(7, -5_000)], refill={"amount_rs": 25_000.0, "at": "2027-01-13 00:00:00"})
    assert st["refilled"] and st["reserve_rs"] == 0.0 and st["left_rs"] == 41_000.0 and st["back_to_paper"] is False
    more = capital.state([_trade(i, -9_000) for i in range(6)] + [_trade(7, -6_000)], refill={"amount_rs": 25_000.0, "at": "2027-01-13 00:00:00"})
    assert more["left_rs"] == 40_000.0 and more["back_to_paper"] is True               # Rs 60,000 lost in all: back to paper


# ---------------------------------------------------------------- the sleeve read from Ananta's own record, never the Zerodha cash
class _K(FakeKite):
    def __init__(self, net=None, **kw):
        super().__init__(**kw)
        self._positions = {"net": net or []}


def _write_fills(rows):
    p = capital.fills_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_switched_off_nothing_is_read_and_the_money_is_rs_75000(monkeypatch):
    called = []
    monkeypatch.setattr(capital, "read_state", lambda *a, **k: called.append(1))
    assert orders.capital_money([]) == (75_000.0, None) and called == []


def test_on_the_sleeve_is_its_record_and_a_smaller_sleeve_refuses_what_it_cannot_cover(monkeypatch):
    monkeypatch.setattr(switches, "ENFORCE", True)
    _write_fills([_fill("O1", "entry", "BUY", 30, 1000.0, "2027-01-12 09:15:20"), _fill("O2", "exit", "SELL", 30, 100.0, "2027-01-12 11:00:00")])
    money, why = orders.capital_money([])
    assert why is None and money == 75_000.0 - 27_000.0 - 136.0                      # 47,864 on the record
    plan = rules.Plan("2027-01-13", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY27JAN60500CE", 30, 1000.0)
    assert rules.verdict(plan, [], money)[0] == "trade"
    small = rules.Plan("2027-01-13", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY27JAN60500CE", 30, 1000.0)
    assert rules.verdict(small, [rules.Plan("2027-01-13", "BANKNIFTY", "D1", "T1515", "X", 30, 600.0)], money)[1] == rules.SKIP_MONEY


def test_the_zerodha_cash_is_never_read(monkeypatch):
    monkeypatch.setattr(switches, "ENFORCE", True)
    k = _K()
    plan = rules.Plan("2027-01-13", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY27JAN60500CE", 30, 1000.0, extra={"ask_now": 1000.0})
    monkeypatch.setattr(orders, "enforce_block", lambda **kw: "stop here")
    orders._prepare(k, plan, [])
    assert not any("margins" in g or "/user" in g for g in k.gets)                   # the account's cash is not asked for
    src = (ROOT / "india" / "live" / "capital.py").read_text()
    assert "margins" not in src and "kite" not in src.lower().replace("india/kite.py", "")


def test_todays_fills_count_before_reconciliation_keeps_them(monkeypatch):
    monkeypatch.setattr(switches, "ENFORCE", True)
    p = orders.ledger_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    d = {"date": "2027-01-12", "index": "BANKNIFTY", "point": "D0", "tradingsymbol": "BANKNIFTY27JAN60000CE"}
    p.write_text("".join(json.dumps(x) + "\n" for x in (
        {"step": "after", "ok": True, "what": "entry", "answer": {"order_id": "O1"}, "decision": d},
        {"step": "after", "ok": True, "what": "exit", "answer": {"order_id": "O2"}, "decision": d})))
    k = _K()
    k._trades = [{"order_id": "O1", "transaction_type": "BUY", "quantity": 30, "average_price": 1000.0, "fill_timestamp": "2027-01-12 09:15:20"},
                 {"order_id": "O2", "transaction_type": "SELL", "quantity": 30, "average_price": 700.0, "fill_timestamp": "2027-01-12 10:00:00"}]
    assert orders.capital_money([], k, "2027-01-12") == (75_000.0 - 9_000.0 - 136.0, None)
    assert orders.capital_money([], k, "2027-01-13")[1] == capital.SKIP_UNREAD           # a later day: yesterday's fills must be on file
    def _no_answer():
        raise ConnectionError("no answer")
    k.trades = _no_answer
    assert orders.capital_money([], k, "2027-01-12")[1] == capital.SKIP_UNREAD           # Zerodha's trades unreadable: a no


def test_an_unreadable_record_refuses_the_entry(monkeypatch):
    monkeypatch.setattr(switches, "ENFORCE", True)
    p = orders.ledger_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"step": "after", "ok": True, "what": "entry", "answer": {"order_id": "O1"}}) + "\n")
    assert orders.capital_money([]) == (0.0, capital.SKIP_UNREAD)                    # an entry was sent and no fills are on file
    _write_fills([])
    capital.fills_path().write_text("{not json\n")
    assert orders.capital_money([])[1] == capital.SKIP_UNREAD


def test_at_the_floor_the_entry_path_refuses_and_turns_the_kill_switch_on(monkeypatch):
    monkeypatch.setattr(switches, "ENFORCE", True)
    rows = []
    for i in range(5):
        d = f"2027-01-{12 + i:02d}"
        rows += [_fill(f"E{i}", "entry", "BUY", 30, 1000.0, f"{d} 09:15:20", date=d, sym=f"S{i}"),
                 _fill(f"X{i}", "exit", "SELL", 30, 600.0, f"{d} 11:00:00", date=d, sym=f"S{i}")]
    _write_fills(rows)                                                               # 5 x (-12,000 - 136): 39,320 left
    assert orders.capital_money([]) == (0.0, capital.SKIP_FLOOR)
    assert switches.kill_on() is True


# ---------------------------------------------------------------- route B's high on the live record, and the one refill
def test_route_b_stop_on_the_record_and_the_high_starts_again_at_the_refill():
    tr = [_trade(0, 10_000), _trade(1, -14_000), _trade(2, -20_000)]                 # high 85,000, then 51,000: exactly 40% under
    st = capital.state(tr)
    assert st["hwm_rs"] == 85_000.0 and st["sleeve_stopped"] is True
    after = capital.state(tr + [_trade(5, 1_000)], refill={"amount_rs": 25_000.0, "at": "2027-01-13 12:00:00"})
    assert after["hwm_rs"] == 77_000.0 and after["sleeve_rs"] == 77_000.0 and after["sleeve_stopped"] is False


def test_the_refill_needs_an_ordinary_review_his_written_yes_and_the_change_door():
    with pytest.raises(capital.Refused, match="no written review"):
        capital.record_refill("yes", "13 Jan 2027 09:00 Toronto", "abc1234")
    capital.record_review(10, "fault", "india/registrations/live/review_10.md")
    with pytest.raises(capital.Refused, match="found a fault"):
        capital.record_refill("yes", "13 Jan 2027 09:00 Toronto", "abc1234")
    capital.record_review(10, "ordinary", "india/registrations/live/review_10b.md")
    with pytest.raises(capital.Refused, match="written yes"):
        capital.record_refill("", "13 Jan 2027 09:00 Toronto", "abc1234")
    with pytest.raises(capital.Refused, match="change door"):
        capital.record_refill("Yes, refill", "13 Jan 2027 09:00 Toronto", "")
    with pytest.raises(capital.Refused, match="reserve"):
        capital.record_refill("Yes, refill", "13 Jan 2027 09:00 Toronto", "abc1234", amount_rs=30_000)
    r = capital.record_refill("Yes, refill", "13 Jan 2027 09:00 Toronto", "abc1234")
    assert r["amount_rs"] == 25_000.0 and r["review_upto"] == 10 and capital.read_refill()["change_commit"] == "abc1234"
    with pytest.raises(capital.Refused, match="no second"):
        capital.record_refill("Yes again", "14 Jan 2027 09:00 Toronto", "def5678")


def test_nothing_in_the_entry_path_refills_by_itself():
    for f in [ROOT / "india" / "orders.py", *sorted((ROOT / "india" / "live").glob("*.py")), *sorted((ROOT / "scripts").glob("*.py"))]:
        if f.name == "capital.py":
            continue
        if f.name == "rehearsal_30.py":                                # made-up records in its own temporary live folder (C3)
            assert 'tempfile.mkdtemp(prefix="rehearsal30_capital_")' in f.read_text()
            continue
        tree = ast.parse(f.read_text())
        names = {ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n, ast.Call)}
        assert not any(x.endswith("record_refill") for x in names), f.name


# ---------------------------------------------------------------- the review after every 10 live trades
def test_a_review_is_due_after_every_10_closed_trades():
    tr = [_trade(i, 100) for i in range(9)]
    assert capital.state(tr)["review_due"] is None
    tr.append(_trade(9, 100))
    assert capital.state(tr)["review_due"] == 10
    assert capital.state(tr, reviews=[{"upto": 10, "verdict": "ordinary"}])["review_due"] is None
    tr += [_trade(10 + i, 100) for i in range(10)]
    assert capital.state(tr, reviews=[{"upto": 10, "verdict": "ordinary"}])["review_due"] == 20
    with pytest.raises(capital.Refused):
        capital.record_review(15, "ordinary", "somewhere.md")
    with pytest.raises(capital.Refused):
        capital.record_review(20, "fine", "somewhere.md")
