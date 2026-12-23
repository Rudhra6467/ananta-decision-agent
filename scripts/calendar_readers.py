"""23 Dec 2026 (flag 554): every India reader that decides for itself whether a day is a session, driven through the next ten days and
held against the one calendar (india/dayplan.py holidays, as india/morning.py is_session reads it). Read only; prints one line per
disagreement, then 'READERS <n>' with how many readers were driven. Run with the records' own python (the readers need pandas).

  python scripts/calendar_readers.py [YYYY-MM-DD]
"""
from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

DAYS = 10


def readers():
    """name -> (day) -> is it a session? Each one as its own code decides it."""
    from india import managed, morning, movernews, spreads
    return {
        "india/spreads.py (the option recorder)": lambda d: d.weekday() < 5 and spreads._is_session(d),
        "india/movernews.py previous_session": lambda d: movernews.previous_session(d + dt.timedelta(days=1)) == d,
        "india/managed.py next_session": lambda d: managed.next_session(d - dt.timedelta(days=1)) == d,
    }, morning


def disagreements(start: dt.date, days: int = DAYS) -> tuple[list[str], int]:
    rs, morning = readers()
    hol = morning._holidays()
    out = []
    for i in range(days):
        d = start + dt.timedelta(days=i)
        truth = morning.is_session(d, hol)
        for name, f in rs.items():
            try:
                said = bool(f(d))
            except Exception as e:  # noqa: BLE001  a reader that cannot answer is named, never a pass
                out.append(f"{name} could not say whether {d:%a %d %b %Y} is a session ({type(e).__name__})")
                continue
            if said != truth:
                out.append(f"{name} takes {d:%a %d %b %Y} for {'a session' if said else 'no session'}; the calendar says "
                           f"{'a session' if truth else 'no session'}")
    return out, len(rs)


if __name__ == "__main__":
    start = dt.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else dt.date.today()
    bad, n = disagreements(start)
    for x in bad:
        print(x)
    print(f"READERS {n}")
