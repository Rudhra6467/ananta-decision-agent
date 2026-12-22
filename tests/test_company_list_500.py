"""Flag 500: the weekly rebuild of the company list swaps in only when no listed company changes, and never fails the nightly build."""
import datetime as dt
import os
import time

import pandas as pd
import pytest

from india import catalog, nightly, paths, secmaster


def _write(d, names, linked=2):
    d.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([{"isin": i, "symbol": i, "entity": e} for i, e in names]).to_parquet(d / "names.parquet")
    pd.DataFrame({"isin": ["x"] * linked + [None]}).to_parquet(d / "kite.parquet")


@pytest.fixture()
def lake(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(paths, "manifest_dir", lambda: tmp_path / "manifests")
    monkeypatch.setattr(catalog, "heartbeat", lambda *a, **k: None)
    _write(secmaster.live_dir(), [("A", "A"), ("B", "B")])
    return tmp_path


def _isins():
    return sorted(pd.read_parquet(secmaster.live_dir() / "names.parquet")["isin"])


def test_new_names_are_swapped_in_and_the_old_list_is_kept(lake, monkeypatch):
    monkeypatch.setattr(secmaster, "build", lambda out: _write(out, [("A", "A"), ("B", "B"), ("C", "B")]) or {})
    r = secmaster.refresh()
    assert r["swapped"] and r["new_isins"] == 1 and _isins() == ["A", "B", "C"]
    assert len(pd.read_parquet(lake / "manifests/security_master_previous/names.parquet")) == 2
    assert not list(lake.glob(".secmaster_*"))


@pytest.mark.parametrize("names, linked, word", [([("A", "A")], 2, "vanish"), ([("A", "A"), ("B", "A")], 2, "another company"),
                                                 ([("A", "A"), ("B", "B")], 1, "broker")])
def test_a_list_that_changes_a_listed_company_is_refused(lake, monkeypatch, names, linked, word):
    monkeypatch.setattr(secmaster, "build", lambda out: _write(out, names, linked) or {})
    r = secmaster.refresh()
    assert not r["swapped"] and word in r["why"] and _isins() == ["A", "B"]


def test_nightly_runs_it_on_sunday_or_when_old_and_a_failure_is_said_not_raised(lake, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(secmaster, "refresh", lambda: calls.append(1) or {"swapped": True})
    f = secmaster.live_dir() / "names.parquet"
    sunday = dt.date(2026, 12, 27)

    def aged(today, days):
        t = time.mktime((today - dt.timedelta(days=days)).timetuple()) + 43200
        os.utime(f, (t, t))
        return nightly._company_list(today)

    assert "not due" in aged(sunday + dt.timedelta(days=2), 2) and "not due" in aged(sunday, 0) and not calls
    aged(sunday, 7)
    aged(sunday + dt.timedelta(days=2), 9)
    assert len(calls) == 2

    def boom():
        raise RuntimeError("no dump")

    monkeypatch.setattr(secmaster, "refresh", boom)
    r = aged(sunday, 7)
    assert not str(r).startswith("FAILED") and "no dump" in r["why"] and "FAILED" in capsys.readouterr().err
