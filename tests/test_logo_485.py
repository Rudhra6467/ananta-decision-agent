"""Flag 485. Madhav's own logo in the app. 16 Dec 2026: "we should also go with logo changes along with this. In the same build" (logo only:
the phone's icon, the splash and the mark inside the app; the website's icons are untouched). 19 Dec 2026, with a picture of an open infinity in
brown: "This looks more simple and cool", and on the drawn cuts: "Let's go with your pick. Looks good. Lock it and replace the item from today's
plan": the brown endless line, flat and a little thicker, replaces the loop with bars before build 30."""
import json
import struct
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "jarvis" / "app"
LOGO = (APP / "src" / "logo.tsx").read_text()
ICONS = (APP / "scripts" / "make_icons.py").read_text()


def _mark4() -> dict:
    block = LOGO[LOGO.index("MARK4-START"):LOGO.index("MARK4-END")]
    return json.loads(block[block.index("{"):block.rindex("}") + 1])


def test_his_symbol_lives_in_one_place():
    m = _mark4()
    assert "endless line" in m["about"]
    assert m["line"]["d"].count("M") == 1 and m["line"]["d"].count("A12.78 12.78") == 2, "one open line, two equal loops"
    assert 5.5 <= m["line"]["width"] <= 6.5, "his yes was to the thicker cut"
    assert "mark4()" in ICONS and "symbol4_svg()" in ICONS, "the icon and the splash are drawn from MARK4, as the app's mark is"


def test_the_loop_with_bars_is_gone():
    """Two logos in one app was his complaint of 10 Dec ("The new icon is not the same as inside the app, why?")."""
    for f in list((APP / "src").rglob("*.ts*")) + list((APP / "app").rglob("*.tsx")) + [APP / "scripts" / "make_icons.py"]:
        t = f.read_text()
        assert not any(x in t for x in ("MARK3", "mark3(", "Symbol3", "#07061A", "#8E5CFF")), f.name


def test_the_splash_sits_on_its_own_colour():
    cfg = json.loads((APP / "app.json").read_text())["expo"]
    splash = next(p[1] for p in cfg["plugins"] if isinstance(p, list) and p[0] == "expo-splash-screen")
    assert splash["backgroundColor"] == _mark4()["splash_bg"], "no square shows around the mark on the opening screen"


def test_the_app_shows_the_same_symbol_everywhere():
    mark = LOGO.split("export function AnantaMark(", 1)[1].split("\n}\n", 1)[0]
    assert "<Symbol4 id={id} />" in mark and "MARK4" in mark
    assert "AnantaMarkBronze" in LOGO, "the old mark is kept only for the website's icons"


def test_logo_only_the_website_and_the_theme_untouched():
    assert '"--phone" in sys.argv' in ICONS, "the phone's two files are drawn without redrawing the website's icons"
    theme = (APP / "src" / "theme.ts").read_text()
    assert "MARK4" not in theme, "the third theme waits until after the first live step"


def test_the_phone_icon_is_square_and_has_no_alpha():
    b = (APP / "assets" / "icon.png").read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    w, h = struct.unpack(">II", b[16:24])
    colour_type = b[25]
    assert (w, h) == (1024, 1024) and colour_type in (0, 2), "the App Store refuses an icon with an alpha channel"
