"""Flag 562 (23 Dec 2026): the US figures stood still from 11 Dec. FRED stopped answering india/macro.py's browser name, each of 13 series
timed out after a minute, and the freshness check of 29 Oct (india/datacheck.py) was run by no job, so nobody was told for 11 days.
Also the F&O ban list's day (the same morning's facts said '3-DEC-2026:' for 23 December)."""
import json

from india import macro, morning, premarket


class _Fail:
    def __init__(self):
        self.calls = []

    def __call__(self, req, timeout=None):
        self.calls.append((req, timeout))
        raise TimeoutError("FRED did not answer")


def test_pull_sends_no_browser_name_and_stops_after_two_failures(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))
    fake = _Fail()
    monkeypatch.setattr(macro.urllib.request, "urlopen", fake)
    monkeypatch.setattr(macro.time, "sleep", lambda s: None)
    monkeypatch.setattr(macro.paths, "ensure", lambda: None)
    monkeypatch.setattr(macro.paths, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(macro.paths, "manifest_dir", lambda: tmp_path)
    res = macro.pull()
    assert len(fake.calls) == macro.STOP_AFTER == 2
    for req, timeout in fake.calls:
        assert not req.has_header("User-agent")
        assert timeout <= 30
    skipped = [s for s in res.values() if str(s).startswith("skipped")]
    assert len(skipped) == len(macro.SERIES) - 2
    rows = [json.loads(x) for x in (tmp_path / "macro.jsonl").read_text().splitlines()]
    assert len(rows) == len(macro.SERIES)                 # every series has its line, none is silent


def test_the_morning_names_the_us_figures_in_one_line():
    rows = [{"input": "market context: DCOILBRENTEU", "as_of": "2026-12-08", "age_days": 15, "expected": 3, "ok": False},
            {"input": "market context: DEXINUS", "as_of": "2026-12-04", "age_days": 19, "expected": 7, "ok": False},
            {"input": "market context: SP500", "as_of": "2026-12-22", "age_days": 1, "expected": 3, "ok": True},
            {"input": "GIFT Nifty", "as_of": None, "age_days": None, "expected": 1, "ok": False},
            {"input": "AMFI NAVs", "as_of": "2026-12-18", "age_days": 5, "expected": 2, "ok": False}]
    lines = morning.stale_inputs(rows)
    assert lines[0].startswith("US figures from FRED past their usual wait (2): ")
    assert "DCOILBRENTEU newest 2026-12-08" in lines[0] and "SP500" not in lines[0]
    assert lines[1].startswith("an input past its usual wait: AMFI NAVs")
    assert len(lines) == 2                                 # an input with no day on file is a different question, not this one


def test_fresh_inputs_say_nothing_and_a_broken_check_says_so(monkeypatch):
    assert morning.stale_inputs([{"input": "market context: DGS10", "as_of": "2026-12-22", "age_days": 1, "expected": 3, "ok": True}]) == []
    from india import datacheck
    monkeypatch.setattr(datacheck, "freshness", lambda: 1 / 0)
    assert morning.stale_inputs()[0].startswith("the freshness check could not run")


def test_the_morning_build_runs_the_freshness_check():
    import inspect
    assert "stale_inputs()" in inspect.getsource(morning.build)


def test_ban_list_day_is_read_whole():
    assert premarket.ban_day("Securities in Ban For Trade Date 23-DEC-2026:") == "23-DEC-2026"
    assert premarket.ban_day("Securities in Ban For Trade Date 3-DEC-2026") == "3-DEC-2026"
    assert premarket.ban_day("") is None
