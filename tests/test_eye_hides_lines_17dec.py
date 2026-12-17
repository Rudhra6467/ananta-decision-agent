"""17 Dec 2026: with the eye on (amounts hidden), Home's line "Plus Rs ... in cash: stocks, options and cash make Rs ..." still showed both
amounts, seen in the white-theme pictures for Madhav. A plain "line" part and the boxes' note now go through the same mask as every other
amount on the screen."""
from pathlib import Path

PLACE = (Path(__file__).resolve().parents[1] / "jarvis" / "app" / "src" / "place.tsx").read_text()


def test_a_plain_line_is_masked():
    parts = PLACE.split("export function Parts(", 1)[1]
    assert "const mask = useMask();" in parts
    assert 'case "line": out.push(<Text key={k} style={[T.body, { color: C.dim }]}>{mask(p.text)}</Text>); break;' in parts


def test_the_boxes_note_is_masked():
    peek = PLACE.split("function Peek(", 1)[1].split("\nfunction ", 1)[0]
    assert "const m = useMask();" in peek and "{m(p.note)}" in peek
