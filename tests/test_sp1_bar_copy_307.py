"""Flag 307 (pre-live T5): the options line's score keeps a copy of each minute candle a leg was priced from; the price used is unchanged."""
from __future__ import annotations

import datetime as dt
import inspect

import numpy as np

from india import sp1paper


def _arrays():
    d1, d2 = dt.date(2026, 11, 4), dt.date(2026, 11, 5)
    a = {f: np.full((2, 375), np.nan) for f in ("open", "high", "low", "close")}
    a["open"][0, 5], a["high"][0, 5], a["low"][0, 5], a["close"][0, 5] = 1000.0, 1010.0, 995.0, 1005.0
    a["open"][1, 1], a["high"][1, 1], a["low"][1, 1], a["close"][1, 1] = 1352.6, 1360.0, 1350.0, 1355.0
    return {"dates": [d1, d2], **a}


def test_the_copy_is_the_candle_the_price_came_from():
    a = _arrays()
    b = sp1paper._bar_copy(a, dt.date(2026, 11, 5), 1)
    assert b == {"day": "2026-11-05", "minute": 1, "open": 1352.6, "high": 1360.0, "low": 1350.0, "close": 1355.0}
    assert sp1paper._leg_price(a, dt.date(2026, 11, 5), 1, "open") == b["open"]


def test_a_missing_day_or_minute_is_said_not_invented():
    a = _arrays()
    assert sp1paper._bar_copy(a, dt.date(2026, 11, 6), 1) is None
    assert sp1paper._bar_copy(a, dt.date(2026, 11, 4), 7)["open"] is None
    assert sp1paper._bar_copy(None, dt.date(2026, 11, 4), 5) is None


def test_the_scorer_writes_the_copy_with_each_leg():
    src = inspect.getsource(sp1paper.score)
    assert '"bars": {"entry": _bar_copy(a, d, e0)' in src and '"exit": _bar_copy(a, day_out, 1) if next_day else _bar_copy(a, d, tx)' in src
