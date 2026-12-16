"""Flag 485, 16 Dec 2026. Madhav's own logo (15 Dec, docs/brand/2026-12-15: "New logo I designed for ananta"), and on 16 Dec, after his yes
to the Markets pictures: "All looks good, we should also go with logo changes along with this. In the same build". Logo only (his answer):
the phone's icon, the splash and the mark inside the app; the third theme waits; the website's icons are untouched."""
import json
import struct
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "jarvis" / "app"
LOGO = (APP / "src" / "logo.tsx").read_text()
ICONS = (APP / "scripts" / "make_icons.py").read_text()


def _mark3() -> dict:
    block = LOGO[LOGO.index("MARK3-START"):LOGO.index("MARK3-END")]
    return json.loads(block[block.index("{"):block.rindex("}") + 1])


def test_his_symbol_lives_in_one_place():
    # his pick on 16 Dec, with the bars-outside picture: "This looks more good"
    m = _mark3()
    assert "bars-outside" in m["about"]
    assert m["loop"]["d"] and m["sweep"]["d"] and len(m["bars"]["rects"]) == 3, "the loop, the sweep to the top right and the three rising bars"
    tops = [r[1] for r in m["bars"]["rects"]]
    assert tops == sorted(tops, reverse=True), "the bars rise from left to right"
    assert set(m["grads"]) == {"loop", "sweep", "bars"} and set(m["clips"]) == {"under", "lobe"}
    assert "mark3()" in ICONS and "symbol3_svg()" in ICONS, "the icon and the splash are drawn from MARK3, as the app's mark is"


def test_the_app_shows_the_same_symbol_everywhere():
    mark = LOGO.split("export function AnantaMark(", 1)[1].split("\n}\n", 1)[0]
    assert "<Symbol3 id={id} />" in mark and "MARK3" in mark
    assert "AnantaMarkBronze" in LOGO, "the old mark is kept only for the website's icons"


def test_logo_only_the_website_and_the_theme_untouched():
    assert '"--phone" in sys.argv' in ICONS, "the phone's two files are drawn without redrawing the website's icons"
    theme = (APP / "src" / "theme.ts").read_text()
    assert "MARK3" not in theme, "the third theme waits until after the first live step"


def test_the_phone_icon_is_square_and_has_no_alpha():
    b = (APP / "assets" / "icon.png").read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    w, h = struct.unpack(">II", b[16:24])
    colour_type = b[25]
    assert (w, h) == (1024, 1024) and colour_type in (0, 2), "the App Store refuses an icon with an alpha channel"
