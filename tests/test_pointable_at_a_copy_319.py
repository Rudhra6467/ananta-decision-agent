"""Pre-live T3 (28 Nov 2026), flag 319: three checks were awkward to point at a copy of the data. The fact map wrote into the app checkout
with no setting to move it; the self-check's India folders were fixed paths; and the fact map's 'same number' crashed on a read-model build
time without a zone. Now: ANANTA_FACTMAP_DIR moves the fact map (and the self-check reads it there), the self-check's India folders follow
ANANTA_INDIA_DATA like the rest of the India app, and a zoneless build time is read as UTC. Display and reporting code only."""
import datetime as dt
import importlib
import json


def test_the_fact_map_and_the_self_check_follow_their_settings(tmp_path, monkeypatch):
    monkeypatch.setenv("ANANTA_FACTMAP_DIR", str(tmp_path / "fm"))
    monkeypatch.setenv("ANANTA_INDIA_DATA", str(tmp_path / "india"))
    from jarvis import selfcheck
    from jarvis.india import factmap
    fm, sc = importlib.reload(factmap), importlib.reload(selfcheck)
    try:
        assert fm.OUT == tmp_path / "fm"
        assert sc.INDIA_MANIFESTS == tmp_path / "india" / "manifests" and sc.INDIA_PAPER == tmp_path / "india" / "paper"
    finally:
        monkeypatch.delenv("ANANTA_FACTMAP_DIR")
        monkeypatch.undo()
        importlib.reload(factmap)
        importlib.reload(selfcheck)


def test_a_build_time_without_a_zone_does_not_crash_the_health_line():
    from jarvis.india import views
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    naive = (now - dt.timedelta(minutes=5)).replace(tzinfo=None).isoformat()
    h = views._health({"built_at": naive, "jobs": {"jobs": [{"label": "nightly", "ok": True}]}})
    assert 290 <= h["checked_s_ago"] <= 400
    h = views._health({"built_at": (now - dt.timedelta(minutes=5)).isoformat(), "jobs": {"jobs": []}})
    assert 290 <= h["checked_s_ago"] <= 400
    assert views._health({"built_at": "not a time", "jobs": {}})["checked_s_ago"] is None
