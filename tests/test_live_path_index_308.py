"""Flag 308 (Madhav, in the app, 27 Nov 20:20 Toronto: yes): live options start with Bank Nifty only; Nifty stays on paper, unchanged."""
import json
from pathlib import Path

from india.live import rules
from india.live.rules import Plan

ROWS = json.loads((Path(__file__).parent / "data" / "live_t1_rows.json").read_text())


def _plan(r):
    return Plan(date=r["date"], index=r["index"], point=r["point"], exit=r["exit"], tradingsymbol=r["sym"], lot=r["lot"],
                price=r["premium_at_decision"] / r["lot"], expiry=r["expiry"])


def test_only_bank_nifty_is_live():
    assert rules.LIVE_INDEXES == ("BANKNIFTY",)
    n = Plan("2026-12-07", "NIFTY", "D0", "ORSTOP", "NIFTY26D0826000CE", 65, 100.0)
    b = Plan("2026-12-07", "BANKNIFTY", "D0", "ORSTOP", "BANKNIFTY26DEC63400CE", 30, 100.0)
    assert rules.verdict(n, []) == ("skip", rules.SKIP_INDEX)
    assert rules.verdict(b, []) == ("trade", "")


def test_over_t1s_decisions_no_nifty_trade_and_a_skipped_nifty_holds_nothing():
    got = rules.walk([_plan(r) for r in ROWS])
    assert all(v == "skip" and why == rules.SKIP_INDEX for p, v, why in got if p.index == "NIFTY")
    allx = rules.walk([_plan(r) for r in ROWS], indexes=rules.ALL_INDEXES)
    # every Bank Nifty decision T1 traded is still traded: skipping Nifty can only free room, never take it
    for (p, v, _), (q, w, _) in zip(got, allx):
        if p.index == "BANKNIFTY" and w == "trade":
            assert v == "trade", p
