"""Flag 341 (4 Dec 2026) gave the morning note's writer 5,000 tokens because the model thinks inside its room and the note came back cut off. Since
flag 551 (22 Dec 2026) no model writes the note (tests/test_india_note_by_code_551.py), so nothing can be cut that way; this keeps the one call
that is left, the second reader's, asking the API for the room it is given."""
import importlib.util
import inspect
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("india_morningview_341", ROOT / "scripts" / "india_morningview.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_there_is_no_writer():
    src = inspect.getsource(_mod())
    assert "WRITER" not in src and "write_note" not in src and "max_tokens\": max_tokens" in src


def test_the_second_reader_s_room_reaches_the_api(monkeypatch):
    m = _mod()
    seen = {}

    def fake_post(url, body, headers=None, timeout=30):
        seen["max_tokens"] = body["max_tokens"]
        return {"content": [{"type": "text", "text": '{"scenarios": {"bull": 0.4, "bear": 0.3, "neutral": 0.3}, "basis": "b"}'}], "stop_reason": "end_turn", "usage": {}}

    from jarvis.india import costlog

    monkeypatch.setattr(costlog, "record", lambda *a, **k: None)          # nothing lands in the real cost log
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")
    monkeypatch.setattr(m, "_post", fake_post)
    assert m.second_reader({"session": "2026-12-23"})[0] == {"bull": 0.4, "bear": 0.3, "neutral": 0.3}
    assert seen["max_tokens"] == 4000
