"""App build 26 (flag 392; Madhav, 3 Dec: "Yes go ahead and complete them") and the screen item of 10 Dec (flag 440; Madhav: "Yes please
add and do necessary changes"): a tapped note opens its own place, also from a closed app; Open and Later; the Notifications box in More; the
time-sensitive permission; search pinned on Markets; a stock or index page at full height while Home's quick numbers keep the 78% sheet."""
import json
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[1] / "jarvis" / "app"
PUSH = (APP / "src" / "push.ts").read_text()
LAYOUT = (APP / "app" / "_layout.tsx").read_text()
PLACE = (APP / "src" / "place.tsx").read_text()
SCREEN = (APP / "src" / "placescreen.tsx").read_text()
WATCH = (APP / "src" / "watch.tsx").read_text()
API = (APP / "src" / "api.ts").read_text()
NOTES = (APP / "src" / "notesettings.tsx").read_text()


def test_a_tapped_note_opens_its_place_also_from_a_closed_app():
    assert "startNoteTaps();" in LAYOUT and 'import { startNoteTaps } from "../src/push";' in LAYOUT
    assert "addNotificationResponseReceivedListener" in PUSH, "a tap while the app runs"
    assert "getLastNotificationResponseAsync()" in PUSH, "the tap that opened a closed app"
    assert "handled.has(id)" in PUSH, "the same tap is not opened twice"
    assert "router.push(t.url as any);" in PUSH


def test_where_a_note_goes_is_only_the_apps_own_route():
    body = PUSH.split("export function noteTarget(", 1)[1].split("\n}\n", 1)[0]
    assert 'if (action === "later") return { skip: true, url: "" };' in body, "Later opens nothing"
    assert 'd.url.startsWith("/") && !d.url.startsWith("//")' in body, "never an outside address"
    assert '"/page?place=notices"' in body, "no destination: Notices"
    assert r"/^flag \d{1,4}$/" in body, "an open-list item by its flag"


def test_open_and_later_and_no_answer_from_the_lock_screen():
    assert 'NOTE_CATEGORY = "ananta_note"' in PUSH
    assert '{ identifier: "open", buttonTitle: "Open", options: { opensAppToForeground: true } }' in PUSH
    assert '{ identifier: "later", buttonTitle: "Later", options: { opensAppToForeground: false } }' in PUSH
    assert not re.search(r'identifier: "(yes|approve|accept)"', PUSH), "never a yes from the lock screen"


def test_time_sensitive_permission_asked_and_entitled():
    assert "allowTimeSensitive: true" in PUSH
    cfg = json.loads((APP / "app.json").read_text())
    assert cfg["expo"]["ios"]["entitlements"]["com.apple.developer.usernotifications.time-sensitive"] is True


def test_notifications_box_in_more_reads_and_saves_the_service_switches():
    assert '"/v3/notes/settings"' in NOTES and 'api("/v3/notes/settings", { kind, on })' in NOTES
    assert '{name === "more" && Platform.OS !== "web" ? <NoteSettings /> : null}' in SCREEN
    assert '"/v3/notes"' in API.split("const SHARED", 1)[1].split("];", 1)[0], "the switches live with the sign-in service, for both markets"


def test_search_is_pinned_on_markets():
    assert 'const pinSearch = name === "markets" && !!data?.search' in SCREEN
    assert "<SearchBox s={data.search} />" in SCREEN and "noSearch={pinSearch}" in SCREEN
    assert "if (data?.search && !noSearch)" in PLACE


def test_stock_and_index_pages_open_at_full_height_and_home_keeps_78():
    body = PLACE.split("function PlaceSheet(", 1)[1].split("\nfunction ", 1)[0]
    # 10 Dec 2026 (build 28): one full-height sheet that rests at full (a stock or index) or at the 78% stop (Home's numbers)
    assert "const H = Math.round(height - ins.top - 8);" in body and "const big = Math.round(Math.min(height * 0.78, H));" in body
    assert "const at = useRef<number>(full ? 0 : BIG);" in body
    assert 'inSheet(b, data?.name === "markets")' in PLACE, "Markets' boxes full, Home's 78%"
    assert 'go({ place: `stock:${sym}`, as: "sheet", full: true })' in WATCH, "a searched stock opens full over Markets"
    assert "PanResponder.create" in body and "keep.current.settle(to, v);" in body, "a swipe moves it between its stops"
