"""Flag 363, the wiring: the weekly loss review is written on the week's last session by the reconstruction's evening run, and on no other
day; a failure in it never stops the evening run."""
import datetime as dt
import json

from india import lossreview


def test_last_session_of_the_week():
    assert lossreview.last_of_week(dt.date(2026, 12, 11), hol=set())                      # Friday
    assert not lossreview.last_of_week(dt.date(2026, 12, 10), hol=set())                  # Thursday
    assert lossreview.last_of_week(dt.date(2026, 12, 10), hol={dt.date(2026, 12, 11)})    # Thursday before a Friday holiday


def test_weekly_writes_only_on_the_last_session(tmp_path, monkeypatch):
    fake = {"end": "2026-12-11", "week": ["2026-12-11"], "losing_trades": 0, "rows": [], "pattern_counts": {},
            "groups": {"FOLLOWED": 0, "SLIP": 0, "PATTERN": 0}}
    monkeypatch.setattr(lossreview, "review", lambda day: {**fake, "end": day})
    monkeypatch.setattr(lossreview, "last_of_week", lambda d: d.weekday() == 4)
    assert lossreview.weekly("2026-12-10", out=tmp_path) is None
    assert list(tmp_path.iterdir()) == []
    p = lossreview.weekly("2026-12-11", out=tmp_path)
    assert p.name == "lossreview_2026-12-11.md" and "Weekly loss review, week ending 2026-12-11" in p.read_text()
    assert json.loads((tmp_path / "lossreview_2026-12-11.json").read_text())["end"] == "2026-12-11"


def test_the_evening_run_guards_it():
    src = (lossreview.Path(lossreview.__file__).with_name("reconstruct.py")).read_text()
    tail = src[src.index('if cmd == "evening":'):]
    assert "lossreview.weekly(c[\"day\"])" in tail and "except Exception" in tail
