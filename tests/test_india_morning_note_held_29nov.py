"""Flag 151 (29 Nov 2026): a morning note that is cut off or empty does not go to the phone as if it were fine. The cut endings below are the real
ones of 11, 12, 16, 20, 26 and 27 Nov. Since flag 551 (22 Dec 2026) the note is written by code and checked by code (note_problems); the reviewer
no longer judges it."""
import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("india_morningview", ROOT / "scripts" / "india_morningview.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_cut_and_empty_notes_are_not_fit():
    mv = _load()
    for end in ("practice buys averaged −", ".3%, and foreign institut", "kets are not visible. The", "\nGuardrails: a 5% loss st",
                "or the open: Nifty, no tr", "r long-term average.\nLong"):
        assert "the note ends in the middle of a sentence" in mv.note_problems("Good morning, sir. " + end, {})
    assert mv.note_problems("", {}) == ["the note is empty"]
    assert mv.note_problems("Stay with the levels and the trend.", {}) == []


def test_a_cut_note_sends_only_the_headline(monkeypatch, capsys):
    mv = _load()
    pushed, posted = [], []
    monkeypatch.setattr(mv, "_get", lambda path: {"session": "2026-11-27", "lines": {"headline": "Nifty flat into the open."}, "words": posted[-1]["words"] if posted else None})
    monkeypatch.setattr(mv, "_ist_now", lambda: __import__("datetime").datetime(2026, 11, 27, 8, 30))
    monkeypatch.setattr(sys, "argv", ["india_morningview", "morning"])
    monkeypatch.setattr(mv, "note_by_code", lambda f, **k: "Good morning, sir. Long")
    monkeypatch.setattr(mv, "claude", lambda *a, **k: '{"scenarios": {"bull": 0.4, "bear": 0.3, "neutral": 0.3}, "basis": "b"}')
    monkeypatch.setattr(mv, "_post", lambda url, body, *a, **k: posted.append(body) or {})
    monkeypatch.setattr(mv, "_push", lambda t, b: pushed.append((t, b)))
    assert mv.morning() == 0
    assert pushed == [("Morning view · Fri 27 Nov", "Note held back (the note ends in the middle of a sentence). Nifty flat into the open.")]
    assert posted[0]["review"].startswith("Held back from the phone (only the headline went): the note ends in the middle of a sentence.")
    out = capsys.readouterr().out
    assert "held back from the phone" in out and "characters" in out   # flag 341's measure
