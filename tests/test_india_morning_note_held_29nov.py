"""Flag 151 (29 Nov 2026): a morning note that is cut off, empty, or marked unfair by its reviewer does not go to the phone as if it were
fine. The cut endings below are the real ones of 11, 12, 16, 20, 26 and 27 Nov; the verdicts are the reviewer's real words."""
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
        assert mv.note_fit("Good morning, sir. " + end, "Mostly faithful on numbers.") == (False, "the note was cut off")
    assert mv.note_fit("", "x") == (False, "the note came back empty")
    assert mv.note_fit("A whole note.", "Mostly fair.", stop="max_tokens") == (False, "the note was cut off")


def test_whole_notes_with_the_usual_verdicts_go():
    mv = _load()
    for v in ("Mostly faithful on numbers, but it adds an invented good-day/bad-day line.", "Largely fair and accurate to the facts.",
              "No major issues; the note is fair.", "Mostly faithful to the facts: it wrongly calls the US session shut."):
        assert mv.note_fit("Stay with the levels and the trend.", v) == (True, "")
    assert mv.note_fit("Watch the open.", "The note is misleading: it reverses the gap.")[0] is False


def test_a_cut_note_sends_only_the_headline(monkeypatch, capsys):
    mv = _load()
    pushed, posted = [], []
    monkeypatch.setattr(mv, "_get", lambda path: {"session": "2026-11-27", "lines": {"headline": "Nifty flat into the open"}})
    monkeypatch.setattr(mv, "_ist_today", lambda: "2026-11-27")
    monkeypatch.setattr(sys, "argv", ["india_morningview", "morning"])
    answers = iter(["Good morning, sir. Long", '{"scenarios": {"bull": 0.4, "bear": 0.3, "neutral": 0.3}, "basis": "b", "verdict": "Mostly fair.", '
                    '"corrections": [], "missing": []}'])
    monkeypatch.setattr(mv, "claude", lambda *a, **k: next(answers))
    monkeypatch.setattr(mv, "_post", lambda url, body, *a, **k: posted.append(body) or {})
    monkeypatch.setattr(mv, "_push", lambda t, b: pushed.append((t, b)))
    assert mv.morning() == 0
    assert pushed == [("Morning view · 11-27", "Note held back (the note was cut off). Nifty flat into the open")]
    assert posted[0]["review"].startswith("Held back from the phone (only the headline went): the note was cut off.")
    out = capsys.readouterr().out
    assert "held back from the phone" in out and "writer stopped on" in out and "characters" in out   # flag 341's measure
