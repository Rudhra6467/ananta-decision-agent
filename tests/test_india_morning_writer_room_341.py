"""Flag 341 (Madhav in chat, 4 Dec ~13:20 Toronto: "Yes to all"): India's morning note came back cut off on 7 of 12 sessions in November
because the writer's room was 3,000 tokens and the model thinks inside it. The writer's room is now 5,000 tokens; the reviewer and the
opening line keep theirs."""
import importlib.util
import inspect
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _mod():
    spec = importlib.util.spec_from_file_location("india_morningview_341", ROOT / "scripts" / "india_morningview.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_the_writer_gets_5000_tokens():
    m = _mod()
    assert m.WRITER_TOKENS == 5000
    src = inspect.getsource(m)
    assert "write_note(WRITER.format(lessons=lessons, facts=_facts_for_prompt(f)))" in src and "note = claude(prompt, MODEL, WRITER_TOKENS)" in src   # flag 494


def test_the_writer_call_passes_the_room_to_the_api(monkeypatch):
    m = _mod()
    seen = {}

    def fake_post(url, body, headers=None, timeout=30):
        seen["max_tokens"] = body["max_tokens"]
        return {"content": [{"type": "text", "text": "A whole note."}], "stop_reason": "end_turn", "usage": {}}

    from jarvis.india import costlog

    monkeypatch.setattr(costlog, "record", lambda *a, **k: None)          # nothing lands in the real cost log
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-not-a-key")
    monkeypatch.setattr(m, "_post", fake_post)
    assert m.claude("facts", "a-model", m.WRITER_TOKENS) == "A whole note."
    assert seen["max_tokens"] == 5000 and m.LAST_STOP == "end_turn"
