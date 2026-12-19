"""Flag 485. Madhav's own logo in the app. 16 Dec 2026: "we should also go with logo changes along with this. In the same build" (logo only:
the phone's icon, the splash and the mark inside the app; the website's icons are untouched). 19 Dec 2026, with a picture of an open infinity in
brown: "This looks more simple and cool", and on the drawn cuts: "Let's go with your pick. Looks good. Lock it and replace the item from today's
plan": the brown endless line replaced the loop with bars. The same afternoon, with his own drawing: "Once and final. I designed the logo. A, but
I want it in boxed color. Logo locked now with other changes" (the box round the brown Ask button), and his pick: "Brown A on cream"."""
import json
import struct
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "jarvis" / "app"
LOGO = (APP / "src" / "logo.tsx").read_text()
ICONS = (APP / "scripts" / "make_icons.py").read_text()


def _mark5() -> dict:
    block = LOGO[LOGO.index("MARK5-START"):LOGO.index("MARK5-END")]
    return json.loads(block[block.index("{"):block.rindex("}") + 1])


def test_his_symbol_lives_in_one_place():
    m = _mark5()
    assert "Madhav's own A" in m["about"]
    assert [p["name"] for p in m["parts"]][-2:] == ["three rising bars", "the ribbon"], "the ribbon is drawn last, over the bars"
    assert m["parts"][3]["d"].count("M") == 3, "three bars"
    assert "mark5()" in ICONS and "symbol5_svg()" in ICONS, "the icon and the splash are drawn from MARK5, as the app's mark is"


def test_the_a_is_the_brown_of_the_button_he_boxed():
    m = _mark5()
    light = (APP / "src" / "theme.ts").read_text()
    assert m["brown"] == "#8A5A2B" and f'gold: "{m["brown"]}"' in light, "the Ask button's colour in the white theme"
    for p in m["parts"][:4]:
        assert p["fill"]["stops"][-1][1] == m["brown"], p["name"]
    assert m["icon_bg"] == m["splash_bg"] == m["disc"] == "#FBEBDA", "his pick: brown A on cream"


def test_the_older_logos_are_gone():
    """Two logos in one app was his complaint of 10 Dec ("The new icon is not the same as inside the app, why?")."""
    for f in list((APP / "src").rglob("*.ts*")) + list((APP / "app").rglob("*.tsx")) + [APP / "scripts" / "make_icons.py"]:
        t = f.read_text()
        assert not any(x in t for x in ("MARK3", "mark3(", "Symbol3", "#07061A", "#8E5CFF", "MARK4", "mark4(", "Symbol4")), f.name


def test_the_splash_sits_on_its_own_colour():
    cfg = json.loads((APP / "app.json").read_text())["expo"]
    splash = next(p[1] for p in cfg["plugins"] if isinstance(p, list) and p[0] == "expo-splash-screen")
    assert splash["backgroundColor"] == _mark5()["splash_bg"], "no square shows around the mark on the opening screen"


def test_the_app_shows_the_same_symbol_everywhere():
    mark = LOGO.split("export function AnantaMark(", 1)[1].split("\n}\n", 1)[0]
    assert "<Symbol5 id={id} />" in mark and "MARK5" in mark
    assert "AnantaMarkBronze" in LOGO, "the old mark is kept only for the website's icons"


def test_logo_only_the_website_and_the_theme_untouched():
    assert '"--phone" in sys.argv' in ICONS, "the phone's two files are drawn without redrawing the website's icons"
    theme = (APP / "src" / "theme.ts").read_text()
    assert "MARK5" not in theme, "the third theme waits until after the first live step"


def test_the_phone_icon_is_square_and_has_no_alpha():
    b = (APP / "assets" / "icon.png").read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n"
    w, h = struct.unpack(">II", b[16:24])
    colour_type = b[25]
    assert (w, h) == (1024, 1024) and colour_type in (0, 2), "the App Store refuses an icon with an alpha channel"
