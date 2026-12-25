"""The gate (Madhav, 2 Nov 2026: "everything has to be mapped perfectly to the voice agent ... I'm not sure if it is not gonna miss again").

A new feature that writes a file nothing Ananta reads, and that is not marked internal with a reason, fails the suite: it cannot be committed
(the pre-commit hook runs the tests) until its facts have a route into the Ask, the voice and the screens, or a written reason not to."""
import os
import time
from pathlib import Path

import pytest

from jarvis.india import factmap


def _make(root: Path, rel: str) -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("{}")


def test_a_new_unread_file_has_no_route(tmp_path, monkeypatch):
    monkeypatch.setattr(factmap, "DATA", tmp_path)
    _make(tmp_path, "paper/newbook/view.json")                      # a feature nobody wired into the Ask
    _make(tmp_path, "manifests/cm_bhavcopy.jsonl")                  # an ingest log: internal with its reason
    rows = {r["pattern"]: r for r in factmap.routes(factmap.producers(time.time()))}
    assert rows["paper/newbook/view.json"]["route"] == "NONE"
    assert rows["manifests/cm_bhavcopy.jsonl"]["route"] == "internal"


def test_a_daytime_file_read_only_at_night_is_a_today_gap():
    rows = [{"pattern": "paper/sp1/decisions.jsonl", "route": "nightly", "daytime": True, "mtime": time.time()}]
    out = factmap.behind(rows, "2026-11-02T12:00:00+00:00")
    assert out and out[0]["state"] == "FAIL" and "today gap" in out[0]["check"]


@pytest.mark.skipif(not (Path(os.path.expanduser("~/ananta_data/india")) / "paper").exists(), reason="the India data lives on Madhav's Mac")
def test_every_file_the_india_jobs_write_has_a_route():
    rows = factmap.routes(factmap.producers())
    none = [r["pattern"] for r in rows if r["route"] == "NONE"]
    gaps = [c["check"] for c in factmap.behind(rows, "1970-01-01T00:00:00+00:00") if c["state"] == "FAIL"]
    assert not none, f"files with no route into what Ananta says (wire them into the Ask or mark them internal with a reason): {none}"
    assert not gaps, f"written during the Indian session but read only at night: {gaps}"


def test_a_summary_built_before_its_inputs_fails(tmp_path):
    """Independent audit, 2 Nov: market_context.json was built 9-12 minutes before the P/E, futures positions and flows it summarises."""
    import os
    import time
    from jarvis.india import factmap
    (tmp_path / "manifests").mkdir()
    for n in ("market_context.json", "valuation.jsonl", "flows_participant_oi.jsonl", "fii_dii_cash.jsonl", "quotebook.json", "cm_bhavcopy.jsonl"):
        (tmp_path / "manifests" / n).write_text("{}")
    t = time.time()
    os.utime(tmp_path / "manifests" / "market_context.json", (t - 900, t - 900))
    rows = {r["check"]: r for r in factmap.stale_summaries(tmp_path)}
    assert rows["fresh: manifests/market_context.json"]["state"] == "FAIL" and "valuation.jsonl" in rows["fresh: manifests/market_context.json"]["words"]
    assert rows["fresh: manifests/quotebook.json"]["state"] == "PASS"


def test_sf1_shadow_files_are_internal_with_a_reason(tmp_path, monkeypatch):
    """16 Nov 2026 morning review: SF1's sealed shadow (records india/sf1.py) wrote three files with no route, and the fact map failed."""
    monkeypatch.setattr(factmap, "DATA", tmp_path)
    for n in (".lock", "rows.jsonl", "score.json"):
        _make(tmp_path, f"paper/shadow/sf1/{n}")
    rows = {r["pattern"]: r for r in factmap.routes(factmap.producers(time.time()))}
    for n in (".lock", "rows.jsonl", "score.json"):
        assert rows[f"paper/shadow/sf1/{n}"]["route"] == "internal"


def test_the_20_nov_studies_have_a_route(tmp_path, monkeypatch):
    """21 Nov 2026 morning review: the sizing study, the boosting test and the variable map (records, 20 Nov) wrote reports with no
    route, and the fact map failed. The first two are research results (internal, with a reason); the variable map's Nasdaq finding is
    copied into the morning view by hand, so a re-run must update those words."""
    monkeypatch.setattr(factmap, "DATA", tmp_path)
    for n in ("sizingstudy", "boosttest", "variablemap"):
        _make(tmp_path, f"reports/{n}_2026-11-20.json")
    rows = {r["pattern"]: r for r in factmap.routes(factmap.producers(time.time()))}
    assert rows["reports/sizingstudy_DATE.json"]["route"] == "internal"
    assert rows["reports/boosttest_DATE.json"]["route"] == "internal"
    assert rows["reports/variablemap_DATE.json"]["route"] in ("copied", "internal")
    assert all(rows[f"reports/{n}_DATE.json"]["why"] for n in ("sizingstudy", "boosttest", "variablemap"))



def test_the_stress_test_files_are_internal_with_a_reason(tmp_path, monkeypatch):
    """25 Nov 2026 morning review: the 24 Nov stress test (records india/registrations/stress_v1.md) wrote five run files with no route,
    and the fact map exited 1 from 25 Nov 00:30. They are the go-live benchmark; the records report is what Madhav reads."""
    monkeypatch.setattr(factmap, "DATA", tmp_path)
    names = ("2026-11-24/machine.json", "2026-11-24/money.json", "2026-11-24/options.json", "2026-11-24/summary.json",
             "2026-11-24-check/money_benchmark_book.json")
    for n in names:
        _make(tmp_path, f"reports/stress/{n}")
    rows = factmap.routes(factmap.producers(time.time()))
    stress = [r for r in rows if r["pattern"].startswith("reports/stress/")]
    assert len(stress) == 5
    assert all(r["route"] == "internal" and r["why"] for r in stress)


def test_the_8_dec_close_watch_and_fill_check_have_a_route(tmp_path, monkeypatch):
    """9 Dec 2026 morning review: flag 351's close watch and flag 306's fill check (records, 8 Dec) wrote files with no route, and the
    fact map exited 1 from 8 Dec 13:35. The close watch feeds the morning view; the fill check is a check only (internal, with a reason)."""
    monkeypatch.setattr(factmap, "DATA", tmp_path)
    _make(tmp_path, "manifests/index_close_watch.json")
    _make(tmp_path, "manifests/sp1_fillcheck.json")
    rows = {r["pattern"]: r for r in factmap.routes(factmap.producers(time.time()))}
    assert rows["manifests/index_close_watch.json"]["route"] not in ("NONE", None)
    assert rows["manifests/sp1_fillcheck.json"]["route"] == "internal" and rows["manifests/sp1_fillcheck.json"]["why"]


def test_a_kept_copy_and_a_file_lock_are_nobodys_news(tmp_path, monkeypatch):
    """23 Dec 2026 (flag 566): the repair of the closing price (flag 550) left a kept copy and a lock file beside its record, and the fact map
    failed from 00:30 that night. Whatever they stand beside, they are internal; a plain new file is still one that Ananta cannot say."""
    monkeypatch.setattr(factmap, "DATA", tmp_path)
    for n in ("index_close_watch.json.before_550", "kite_index.lock", "something_new.json.before_601", "a_new_view.json"):
        _make(tmp_path, f"manifests/{n}")
    rows = {r["pattern"]: r for r in factmap.routes(factmap.producers(time.time()))}
    for n in ("index_close_watch.json.before_550", "kite_index.lock", "something_new.json.before_601"):
        assert rows[f"manifests/{n}"]["route"] == "internal" and rows[f"manifests/{n}"]["why"], n
    assert rows["manifests/a_new_view.json"]["route"] == "NONE"
