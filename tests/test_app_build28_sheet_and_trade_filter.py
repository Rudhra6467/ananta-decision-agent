"""10 Dec 2026 (Madhav, 09:00 photos; build 28): a page one tap down opens in the sheet over the screen; it drags between full, 78% and a
minimised bar above the tabs; it closes on a hard fling, the X, the dimmed screen, Android's back, a swipe in from the left edge or Escape;
the bar opens again on a tap or a swipe up and goes on a swipe down or sideways. Activity's Trades chip carries a sub-filter by trade type."""
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "jarvis" / "app"
PLACE = (APP / "src" / "place.tsx").read_text()
BODY = PLACE.split("function PlaceSheet(", 1)[1].split("\nfunction ", 1)[0]


def test_a_page_opens_in_the_sheet():
    assert 'if (to.page && to.as !== "screen") { openSheet({ page: to.page, key: `p${nextId++}` }); return; }' in PLACE
    assert "const data = page ?? got.data ?? (name ? SHEET_CACHE.get(key) : undefined);" in BODY


def test_three_stops_and_the_minimised_bar():
    assert "const stops = [0, b, 1];" in BODY
    assert "minimiseSheet(true);" in BODY and "minimiseSheet(false);" in BODY
    assert 'accessibilityLabel="Minimise"' in BODY, "a button that minimises it"
    assert "bottom: Math.max(ins.bottom, 12) + TABS_UP" in BODY, "the bar sits above the tab bar"
    assert '<View pointerEvents="box-none"' in BODY and 'pointerEvents={mini ? "none" : "auto"}' in BODY, "the screen behind works while minimised"
    assert "if (g.dy < -20 || g.vy < -0.4) { keep.current.restore(); return; }" in BODY, "a swipe up on the bar opens it again"
    assert "<Pressable onPress={restore}" in BODY, "a tap on the bar opens it again"
    assert "setOpen(!!(sheet && (sheet.place || sheet.page) && !sheet.mini))" in PLACE, "the screen behind is full size while minimised"


def test_every_way_to_close():
    assert 'BackHandler.addEventListener("hardwareBackPress"' in BODY, "Android's back"
    assert "const edge = useRef(PanResponder.create(" in BODY and "if (g.dx > 90 || g.vx > 0.6)" in BODY, "a swipe in from the left edge"
    assert "if (g.vy > 2.2 && g.dy > 40) { keep.current.dismiss(v); return; }" in BODY, "a hard fling down"
    assert 'e.key === "Escape"' in BODY


def test_the_main_button_stays_on_screen_at_78():
    assert "const pinY = SHEET_Y.interpolate({ inputRange: [0, BIG, 1], outputRange: [0, -(H - big), -(H - big)], extrapolate: \"clamp\" });" in BODY
    assert "paddingBottom: 28 + (H - big)" in BODY


def test_trades_sub_filter():
    assert "const subs: any[] | undefined = chipPart?.sub?.[on];" in PLACE
    assert "rows = (rows || []).filter((r: any) => r.kind === subOn)" in PLACE
    assert "<Chips key={`${k}sub`} p={{ items: subs }} on={sub} set={setSub} small />" in PLACE
    assert "const pick = (id: string) => { setOn(id); setSub(\"all\"); };" in PLACE
