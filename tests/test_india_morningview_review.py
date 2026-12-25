"""The second reader's answer is read tolerantly (29 Oct 2026 audit): one malformed JSON answer had lost its odds for a session. Since flag 551
(22 Dec 2026) it gives its odds only and no longer judges the note."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("india_morningview", Path(__file__).resolve().parents[1] / "scripts" / "india_morningview.py")
mv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mv)


def test_fenced_json_with_trailing_comma_parses():
    raw = 'Here:\n```json\n{"scenarios": {"bull": 0.3, "bear": 0.4, "neutral": 0.3,}, "basis": "b"}\n```'
    out = mv._parse_odds(raw)
    assert out["basis"] == "b" and out["scenarios"]["bear"] == 0.4


def test_smart_quotes_inside_strings_become_apostrophes():
    raw = '{"scenarios": {"bull": 0.3, "bear": 0.4, "neutral": 0.3}, "basis": "the Nasdaq “jumped”"}'
    assert mv._parse_odds(raw)["basis"] == "the Nasdaq 'jumped'"


def test_unreadable_answer_returns_none():
    assert mv._parse_odds('{"scenarios": {"bull": 0.3, "bear": 0.4, "neutral": 0.3}, "basis": "a "weak" close"}') is None
    assert mv._parse_odds("no json here") is None and mv._parse_odds('{"scenarios": null, "basis": ""}') is None
