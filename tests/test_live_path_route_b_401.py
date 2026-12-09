"""Flag 401, route B (Madhav, 4 Dec 2026): the options sleeve's own stops, built switched off. The 40% sleeve line fires on exactly the right
day and stays on; no second entry after a first trade that lost more than half its premium; while ENFORCE is off nothing acts."""
import pytest

from india.live import survival, switches


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    switches.turn_off(by="Madhav")


DAYS = [{"date": "2026-12-01", "start": 75000, "low": 74000, "end": 80000},
        {"date": "2026-12-02", "start": 80000, "low": 60000, "end": 62000},     # 25% under the high: the 22% pause, not the sleeve line
        {"date": "2026-12-03", "start": 62000, "low": 47900, "end": 50000},     # 40.1% under 80,000: the sleeve line
        {"date": "2026-12-04", "start": 50000, "low": 49500, "end": 51000}]


def test_sleeve_line_fires_on_the_right_day_and_stays():
    rows = survival.sleeve_stop(survival.check(DAYS))
    assert [r["sleeve_line"] for r in rows] == [False, False, True, False]
    assert [r["sleeve_stopped"] for r in rows] == [False, False, True, True]
    assert [r["paused"] for r in rows] == [False, True, True, True]


def test_exactly_forty_percent_counts():
    rows = survival.sleeve_stop(survival.check([{"date": "d1", "start": 100000, "low": 60000, "end": 60000}]))
    assert rows[0]["sleeve_line"]


@pytest.mark.parametrize("net,blocked", [(-18_751, True), (-18_750, False), (-5_000, False), (3_000, False)])
def test_second_entry_after_half_the_premium(net, blocked):
    assert survival.second_entry_blocked([{"premium_rs": 37_500, "net_rs": net}, {"premium_rs": 30_000, "net_rs": -29_000}]) is blocked
    assert survival.second_entry_blocked([]) is False


def test_nothing_acts_while_enforce_is_off():
    rows = survival.sleeve_stop(survival.check(DAYS))
    assert switches.ENFORCE is False
    assert survival.actions(rows, [{"premium_rs": 37_500, "net_rs": -30_000}]) == ["record only (ENFORCE is off)"]


def test_enforce_words_name_route_b_for_options_only(monkeypatch):
    monkeypatch.setattr(switches, "ENFORCE", True)
    rows = survival.check(DAYS)
    acts = survival.actions(rows, [{"premium_rs": 37_500, "net_rs": -30_000}], book="options")
    assert any("40% under its high" in a for a in acts) and any("half its premium" in a for a in acts)
    assert not any("until Madhav resumes" == a for a in acts)                 # the 22% pause does not act on the options sleeve
    assert survival.actions(rows) == ["no new entry until Madhav resumes"]    # stocks keep 5% and 22%


def _write(p, rows):
    import json
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def test_entry_path_reads_route_b_for_options(tmp_path, monkeypatch):
    from india import orders
    assert orders.enforce_block(tmp_path / "missing.jsonl", book="options") is None      # off: not even read
    monkeypatch.setattr(switches, "ENFORCE", True)
    monkeypatch.setattr(switches, "turn_on", lambda why: None)
    p = tmp_path / "s.jsonl"
    _write(p, DAYS[:2])                                                       # 25% under the high: stocks pause, options go on
    assert orders.enforce_block(p, book="options") is None
    assert "5% day line" in orders.enforce_block(p, book="stocks")             # that day also lost 25% in the day
    _write(p, DAYS)
    assert "40% or more" in orders.enforce_block(p, book="options")
    _write(p, DAYS[:1])
    assert "half its premium" in orders.enforce_block(p, book="options", trades_today=[{"premium_rs": 37_500, "net_rs": -20_000}])
    assert orders.enforce_block(p, book="options", trades_today=[{"premium_rs": 37_500, "net_rs": -10_000}]) is None
