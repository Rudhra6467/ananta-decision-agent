"""Pre-live test T10's yardsticks (flags 268 and 346; Madhav's yes 25 Nov and 30 Nov 2026): the live index opens and closes are read only
by india/yardstick.py, through sealed.read_yardstick with its own purpose and a constant start; the three yardsticks are worked out right."""
from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
import pytest

from india import leakcheck, sealed, yardstick

HERE = Path(__file__).resolve().parents[1] / "india"


def test_leak_check_allows_only_the_yardstick_to_read_live_index_days():
    ok, note = leakcheck.check_paper_review()
    assert ok, note
    assert "yardstick.py" in leakcheck.REVIEW_MODULES and leakcheck.REVIEW_MODULES["yardstick.py"] == ("yardstick_gap", "read_yardstick")


def test_another_module_naming_the_purpose_or_calling_the_reader_fails(tmp_path):
    for f in HERE.glob("*.py"):
        shutil.copy(f, tmp_path / f.name)
    (tmp_path / "planted.py").write_text('from india import sealed\n\ndef f():\n    return sealed.read_yardstick("yardstick_gap", "2026-10-16")\n')
    ok, note = leakcheck.check_paper_review(tmp_path)
    assert not ok and "planted.py (names the yardstick_gap purpose)" in note and "planted.py (calls read_yardstick)" in note


def test_the_yardstick_start_must_stay_a_constant(tmp_path):
    for f in HERE.glob("*.py"):
        shutil.copy(f, tmp_path / f.name)
    src = (tmp_path / "yardstick.py").read_text().replace('sealed.read_yardstick("yardstick_gap", GAP_START)', 'sealed.read_yardstick("yardstick_gap", "2025-01-01")')
    (tmp_path / "yardstick.py").write_text(src)
    ok, note = leakcheck.check_paper_review(tmp_path)
    assert not ok and "read_yardstick start '2025-01-01'" in note


def test_reader_refuses_other_purposes_and_earlier_starts():
    with pytest.raises(PermissionError):
        sealed.read_yardstick("paper_context", "2026-10-16")
    with pytest.raises(PermissionError):
        sealed.read_yardstick("yardstick_gap", "2026-10-15")
    with pytest.raises(PermissionError):
        sealed.read_yardstick("yardstick_gap", "2026-11-02", "2026-11-01")


def test_the_three_yardsticks_are_worked_out_right():
    ix = pd.DataFrame([
        {"index_name": "NIFTY 50", "date": "2026-10-23", "open": 100.0, "close": 100.0},
        {"index_name": "NIFTY 50", "date": "2026-10-26", "open": 101.0, "close": 102.01},   # gap up 100 bp, open to close +100 bp
        {"index_name": "NIFTY 50", "date": "2026-10-27", "open": 100.98, "close": 99.97},   # gap down 100 bp, open to close -100 bp
        {"index_name": "NIFTY 50", "date": "2026-10-28", "open": 99.97, "close": 100.97},   # flat open: no gap trade; open to close +100 bp
    ])
    r = yardstick.gap_yardsticks(ix, cost_bps={"NIFTY": 6.0})["NIFTY"]
    assert r["sessions"] == 3 and r["gap_days"] == 2 and r["follow_right"] == 2
    assert r["follow_bps"] == pytest.approx(100 - 6, abs=0.2)          # both gap days went the gap's way
    assert r["fade_bps"] == pytest.approx(-100 - 6, abs=0.2)
    assert r["open_to_close_bps"] == pytest.approx((100 - 100 + 100.03) / 3 - 6, abs=0.3)
    assert r["coin_bps"] == -6.0 and r["from"] == "2026-10-26" and r["to"] == "2026-10-28"


def test_days_before_the_options_line_are_not_scored():
    ix = pd.DataFrame([{"index_name": "NIFTY BANK", "date": d, "open": 100.0, "close": 101.0} for d in ("2026-10-20", "2026-10-21", "2026-10-23")])
    assert yardstick.gap_yardsticks(ix, cost_bps={}) is None
