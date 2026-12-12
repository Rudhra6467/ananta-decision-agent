"""Flag 234 (audit 23 Nov, AI1, AI9, AI13): asked what changed, the India Ask left out the day's changes. Now said in code from the change
book itself, both markets, each change in its plain words. Tested without the model."""
import time

from jarvis import selfknow
from jarvis.india import ask

NOW = time.mktime((2026, 12, 12, 10, 0, 0, 0, 0, -1))
ROWS = [
    {"date": "2026-12-11", "market": "india", "status": "built", "plain": "The 30-day rehearsal is built. More detail.", "words": "x"},
    {"date": "2026-12-12", "market": "both", "status": "live", "plain": ["Notices come in two tabs, For you and What's new."], "words": "x"},
    {"date": "2026-12-12", "market": "crypto", "status": "live", "plain": "Crypto stays on hold until India is live.", "words": "x"},
    {"date": "2026-12-05", "market": "india", "status": "live", "plain": "The weekly replay runs on Saturday nights.", "words": "x"},
]


def _rows(monkeypatch):
    monkeypatch.setattr(selfknow, "changes", lambda: sorted(ROWS, key=lambda r: r["date"]))


def test_today_lists_the_days_real_changes_both_markets(monkeypatch):
    _rows(monkeypatch)
    a = ask.changed_flow("What changed today?", now=NOW)["answer"]
    assert "12 Dec 2 changes" in a and "two tabs" in a and "Crypto stays on hold" in a
    assert "rehearsal" not in a and "['" not in a   # plain is a list: said as words, never as a list


def test_this_week(monkeypatch):
    _rows(monkeypatch)
    a = ask.changed_flow("Ananta, what's changed this week?", now=NOW)["answer"]
    assert "this week 4 changes" in a and "weekly replay" in a


def test_not_for_other_questions():
    for t in ("What's new in the market?", "Has anything changed since the morning view?", "What changed in Bank Nifty today?"):
        assert ask.changed_flow(t, now=NOW) is None, t
