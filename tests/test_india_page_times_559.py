"""Flag 559 (found by the India morning review, 22 Dec): jarvis/india/views.py fixed Toronto at UTC-4, so from 1 November (EST, UTC-5)
every time on the India pages was an hour late, and they did not say whose clock they were. Toronto is now read by its own rules."""
import datetime as dt
from pathlib import Path

from jarvis.india import views

ROOT = Path(__file__).resolve().parents[1]


def test_a_winter_time_is_eastern_standard_and_says_toronto():
    # 09:15 IST on Tue 22 Dec 2026 is 03:45 UTC, 10:45 pm on Mon 21 Dec in Toronto (EST); the fixed UTC-4 said 11:45 pm
    assert views._when("2026-12-22T09:15:00+05:30") == "Dec 21, 10:45 PM Toronto"


def test_a_summer_time_is_eastern_daylight():
    assert views._when("2026-07-15T09:15:00+05:30") == "Jul 14, 11:45 PM Toronto"


def test_no_india_page_fixes_toronto_at_one_offset():
    """The break this guards (and the morning hunt's P1:clocks): a fixed UTC-4 or UTC-5 for Toronto in the app's own code."""
    import re
    bad = [str(p.relative_to(ROOT)) for p in (ROOT / "jarvis").rglob("*.py")
           if re.search(r"timedelta\(\s*hours\s*=\s*-\s*[45]\s*\)", p.read_text(errors="ignore"))]
    assert bad == []
