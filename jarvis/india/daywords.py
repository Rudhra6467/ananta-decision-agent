"""When a day is said with its year: "Fri 18 Dec" in 2026, "Fri 18 Dec 2026" from January. The five places that say a day ask here (answerguide,
surfaces, ask, livesession, views), so the tests can hold the year (tests/conftest.py) and one test can turn it.

21 Dec 2026 (flag 544): both test suites were run with the clock moved into January. The words were right, and about 50 of the app's own tests would have
failed from 1 January for that reason alone: they were written in 2026 and expect no year. A real fault would have hidden among them."""
from __future__ import annotations

import datetime as dt


def quiet_years() -> set[int]:
    """The years a day is said without: this one."""
    return {dt.date.today().year}


def year_note(year) -> str:
    """' 2026' beside a day of another year, nothing beside a day of this one."""
    return "" if int(year) in quiet_years() else f" {int(year)}"
