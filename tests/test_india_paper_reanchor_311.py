"""Flag 311 (28 Nov 2026): a corporate action filed after an entry (TECHM's 1:1 bonus, ex 30 Nov) re-anchors the walk on the new adjusted
entry; the stored entry_adj now follows it, so the executed book and the baseline agree and no reader shows a fake 50% fall. Nothing the
walk decides changes: the same exit, price, result and size with the old stored entry as with the new one."""
import copy

import numpy as np
import pandas as pd

from india import paper


def _bars(n=30, start=100.0, factor=1.0):
    d = pd.bdate_range("2026-10-16", periods=n)
    c = start * (1 + 0.004 * np.arange(n))
    return pd.DataFrame({"date": d, "adj_open": c / factor, "adj_high": c * 1.01 / factor, "adj_low": c * 0.99 / factor, "adj_close": c / factor})


def _trade(policy, entry_adj):
    return {"id": "x", "policy": policy, "entry_date": "2026-10-16", "entry_adj": entry_adj, "risk_frac": 0.04, "notional": 50_000.0, "status": "open"}


def test_stored_entry_follows_a_later_factor():
    g = _bars(factor=2.0)                    # the history halved by a bonus filed after the entry at 100
    t = _trade("hold_40d", 100.0)
    paper._step(t, g)
    assert t["entry_adj"] == 50.0
    assert abs((t["last_close_adj"] / t["entry_adj"] - 1) - t["unrealised_ret"]) < 1e-12


def test_nothing_the_walk_decides_changes():
    g = _bars(n=60, factor=2.0)
    for pol in ("hold_5d", "hold_20d", "atr_trail_3", "target_1R", "swing_low_5", "sma_close_10"):
        old, new = _trade(pol, 100.0), _trade(pol, 50.0)   # the stale stored entry, and the entry already on the new basis
        a, b = paper._step(old, g), paper._step(new, g)
        assert a == b, pol
        for k in ("status", "exit_date", "exit_reason", "exit_adj", "net_inr", "gross_ret", "r_net", "unrealised_ret", "entry_adj"):
            assert old.get(k) == new.get(k), (pol, k, old.get(k), new.get(k))


def test_no_factor_no_change():
    g = _bars()
    t = _trade("hold_40d", 100.0)
    before = copy.deepcopy(t)
    paper._step(t, g)
    assert t["entry_adj"] == before["entry_adj"]
