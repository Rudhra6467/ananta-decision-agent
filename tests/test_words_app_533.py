"""Flag 533. Madhav, 21 Dec 2026, with a photo of Top movers where "stocks you watch · last 5 sessi" ran off the screen: "Some places  has these
type of issues in wordings here and there". Measured on real data in the phone's own font: 5 headings ran off the edge and about 130 lines were
cut. A heading's note goes under it, names and grey lines wrap, and the server sends whole sentences. The picture he said yes to: the note under
the heading, long lines on more than one line."""
import re
from pathlib import Path

PLACE = (Path(__file__).resolve().parents[1] / "jarvis" / "app" / "src" / "place.tsx").read_text()


def _fn(name: str) -> str:
    return re.split(rf"\n(?:export )?function {name}\(", PLACE, maxsplit=1)[1].split("\n}\n", 1)[0]


def test_a_headings_note_sits_under_it_and_may_wrap():
    sec = _fn("Section")
    under = sec.split("flex: 1, minWidth: 0", 1)[1].split("</View>", 1)[0]
    assert under.index("{p.title}</Text>") < under.index("{p.sub}</Text>"), "the note comes after the heading, in a column"
    assert "numberOfLines" not in under and 'flexDirection: "row"' not in under


def test_a_rows_words_wrap_and_are_not_cut_at_one_line():
    row = _fn("Row")
    assert re.search(r"numberOfLines=\{2\}>\{m\(cap\(r\.title\)\)\}", row) and re.search(r"numberOfLines=\{3\}>\{m\(r\.sub\)\}", row)
    tiles = _fn("Tiles")
    assert "minHeight: 120" in tiles and " height: 120" not in tiles and tiles.count("numberOfLines={2}") == 2


def test_a_stock_pages_two_numbers_stay_in_line():
    """Seen on the picture of 21 Dec: a two-line label pushed its number a line below the one beside it."""
    kv = _fn("KV2")
    assert "flexGrow: 1 }]} numberOfLines={2}>{cap(r.k)}" in kv and kv.count("two.some((x) => x.v_sub)") == 2
