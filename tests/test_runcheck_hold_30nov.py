"""The run checker under the crypto hold (Madhav, 23 Nov 2026: crypto's paid work weekly; jarvis/service/crypto_hold.py).
On 30 Nov it called the planned Monday-only morning review 'no run Nov 24 to Nov 30, 6 runs' (medium) and the Sunday-only brief
'no run'; under the hold those days are skipped, not missed. With no hold the old daily judgement stands."""
import calendar
from datetime import date, timedelta
from pathlib import Path

from jarvis.service import runcheck
from jarvis.service.runcheck_parts import PARTS

NOW = calendar.timegm((2026, 11, 30, 16, 0, 0))            # Mon 30 Nov, 11:00 Toronto (past the review's grace)
HOLD = {"on": True, "since": "2026-11-23"}


def _paths(tmp: Path) -> dict:
    p = {k: str(tmp / k) for k in ("agent", "runs", "repo", "worker", "backups", "india")}
    for v in p.values():
        Path(v).mkdir(parents=True, exist_ok=True)
    return p


def _part(pid: str) -> dict:
    return dict(next(x for x in PARTS if x["id"] == pid))


def _pages(paths: dict, days: list[date]) -> None:
    d = Path(paths["repo"]) / "docs" / "repair_shop" / "daily"
    d.mkdir(parents=True, exist_ok=True)
    for day in days:
        (d / f"{day.isoformat()}.md").write_text("# Review\n\n## Overnight\n\n- fine\n")


def _review_days() -> list[date]:
    days = [date(2026, 11, 16) + timedelta(days=i) for i in range(8)]   # daily up to Mon 23 Nov (the hold's day)
    return days + [date(2026, 11, 30)]                                  # then Mondays only


def test_hold_skips_the_planned_days(tmp_path):
    paths = _paths(tmp_path)
    _pages(paths, _review_days())
    out = runcheck.run(paths=paths, now=NOW, parts=[_part("morning_review")], hold=HOLD)
    assert out["windows"]["7d"]["misses"] == []
    assert out["windows"]["7d"]["by_part"]["morning_review"]["expected"] >= 1          # Mon 30 Nov is still expected


def test_a_missed_monday_is_still_a_miss(tmp_path):
    paths = _paths(tmp_path)
    _pages(paths, _review_days()[:-1])                                                 # no page on Mon 30 Nov
    out = runcheck.run(paths=paths, now=NOW, parts=[_part("morning_review")], hold=HOLD)
    assert len(out["windows"]["24h"]["misses"]) == 1


def test_no_hold_keeps_the_daily_judgement(tmp_path):
    paths = _paths(tmp_path)
    _pages(paths, _review_days())
    out = runcheck.run(paths=paths, now=NOW, parts=[_part("morning_review")], hold={})
    assert out["windows"]["7d"]["misses"], "with no hold the six empty days are misses"


def test_brief_under_hold_is_weekly_and_needs_one():
    p = runcheck.held(_part("briefs"), HOLD, NOW)
    assert p["min_work"] == 1
    assert "2026-11-29" not in p["cadence"]["skip"] and "2026-11-28" in p["cadence"]["skip"]
    assert "2026-11-23" not in p["cadence"]["skip"]                                    # the hold's own day is judged as before
    assert runcheck.held(_part("briefs"), {}, NOW) == _part("briefs")
