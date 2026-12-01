"""1 Dec 2026, flag 157 (the outside read of repair 4, 13 Nov): an options score that lands late, between the nightly mark and the evening
run, could give two totals for the same close. The test the item asks for: the 6 Nov Bank Nifty case (noted 'not defined', scored late on
14 Nov 17:30 IST). A close's total, from the managed view and from the account's benchmark row, is the same whether it is computed before
or after the late score lands; the late score counts from the day it became known, once. On the live record (all 20 benchmark rows,
30 Oct-30 Nov) the stored totals equal a recompute today, so no fix is needed. No live data: the ledger is made here."""
import json

from india import account, managed as m

BASE = [
    {"kind": "outcome", "date": "2026-11-02", "index": "NIFTY", "scored_at": "2026-11-03T17:30:00+05:30", "index_proxy": {"next_day": True},
     "legs": {"option": {"net_rs_realistic": 5000.0}}},
    {"kind": "outcome", "date": "2026-11-06", "index": "BANKNIFTY", "scored_at": "2026-11-09T17:30:00+05:30",
     "note": "the study's outcome is not defined for this day"}]
LATE = {"kind": "outcome", "date": "2026-11-06", "index": "BANKNIFTY", "scored_at": "2026-11-14T17:30:00+05:30", "scored_late": True,
        "exit_day": "2026-11-09", "index_proxy": {"next_day": True}, "legs": {"option": {"net_rs_realistic": 34480.0}}}
BOOK = {"start_day": "2026-10-30", "start_inr": 160000.0, "positions": {}, "cash_inr": 110000.0, "options_inr": 50000.0, "trades": [], "costs_inr": 0.0}
C = {"judge_after_sessions": 60, "version": "managed-v1"}


def _ledger(tmp_path, rows):
    (tmp_path / "paper" / "sp1" / "outcomes.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def _totals(day):
    v = m.view(json.loads(json.dumps(BOOK)), day, None, [], C)
    row = [{"day": day, "managed_inr": 160000, "managed_start_day": "2026-10-30", "start_inr": 160000, "frozen_inr": 160000}]
    account.count_options(row, 160000.0)
    return v["options_result_inr"], row[0]["managed_options_inr"]


def test_a_late_score_gives_one_total_per_close(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))
    (tmp_path / "paper" / "sp1").mkdir(parents=True)
    monkeypatch.setattr(m, "holidays", lambda: set())
    _ledger(tmp_path, BASE)
    before = {d: _totals(d) for d in ("2026-11-13", "2026-11-16")}
    assert before["2026-11-13"] == (5000, 5000) and before["2026-11-16"] == (5000, 5000)   # the view and the row agree
    _ledger(tmp_path, BASE + [LATE])                                                       # the late score lands on 14 Nov
    assert _totals("2026-11-13") == before["2026-11-13"]                                   # a close written before it keeps its total
    assert _totals("2026-11-16") == (5000 + 34480, 5000 + 34480)                           # counted from the day it was known, once
    assert m.options_line("2026-10-30", "2026-11-16")["left_out"] == []                    # the note no longer leaves it out
