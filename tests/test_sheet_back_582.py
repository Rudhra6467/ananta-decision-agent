"""Flag 582 (Thu 24 Dec 2026). Madhav, in chat, about 08:45 Toronto, with five photos: Home, the Options P&L sheet, its "Trades on
paper", the "Options trades" list and one trade (the Mon 21 Dec Bank Nifty put): "This the flow from Home Screen I went through and I found
there is no proper way to go back and forth between the sheet pages. As you can see from home page, After opening option line and a trade in
that. There is no way back from that trade page, I can either close it or minimise it. It is not the proper flow to follow I guess. Something
to work on. Only in sheet pages I am encountering it." Then: "have it this Saturday".

Applies to: a sheet page (a place or a page drawn in the sheet) opened from another sheet page that is up. Not to: the open list's cards,
pages pushed as screens, the tab screens. It gets a back arrow at the top left (beside a trade's minimise); the arrow, Android's back, a swipe
in from the left edge and Escape go one step back, to the stop it rested at and as far down as it was read. The X, the dimmed screen and a
drag or fling down still close the whole sheet. Minimise stays on trade pages only (build 29).

The trail lives in jarvis/app/src/sheettrail.ts, which has no React Native in it, so these tests run that very file with node and drive the
whole journey from the pages the service builds (the pattern book's P3: parts tested, the whole journey never driven)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from jarvis.india import places as IP
from jarvis.india import screenmap as SM
from tests.test_places_india import HOLD, india  # noqa: F401  (the fixture: fixed inputs, no live data; spelled as the other tests do,
#                                                   so the sealed-data firewall's import check never reads it as the India package)

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "jarvis" / "app" / "src"
TRAIL = SRC / "sheettrail.ts"
PLACE = (SRC / "place.tsx").read_text()
BODY = PLACE.split("function PlaceSheet(", 1)[1].split("\nfunction ", 1)[0]
NODE = shutil.which("node")

# go() and Home's box-to-sheet line as src/place.tsx has them; the driver below does the same, and the first test keeps the two in step
GO_PLACE = 'if (to.place && to.as === "sheet") { openSheet({ place: to.place, peek: to.peek, full: !!to.full }); return; }'
GO_INSIDE = 'if (to.place && !to.as && inStack(sheet) && !sheet.mini) { openSheet({ place: to.place, peek: to.peek, full: true }); return; }'
GO_PAGE = 'if (to.page && to.as !== "screen") { openSheet({ page: to.page, key: `p${nextId++}` }); return; }'
SHEET_TO = ('const sheetTo = (to: any, b: any, full = false) => (to && to.place ? { ...to, as: "sheet", full, peek: { label: b.label, value: b.value, '
            'change: b.change, tone: b.tone, since: b.since } } : to);')

DRIVER = r"""
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";
const [trailPath, dataPath] = process.argv.slice(2);
const T = await import(pathToFileURL(trailPath).href);
const J = JSON.parse(readFileSync(dataPath, "utf8"));
const BIG = 0.2;                                   // the 78% stop, as a share of the sheet (any number between 0 and 1)
const inStack = T.inStack;
const out = {};
let sheet = null, nextId = 1;
const open = (s) => { sheet = T.opened(sheet, s); };                       // openSheet
const close = () => { sheet = null; };                                     // closeSheet
const back = () => { const b = T.back(sheet); if (!b) return false; sheet = b; return true; };   // backSheet
const sheetTo = (to, b, full = false) => (to && to.place ? { ...to, as: "sheet", full, peek: { label: b.label, value: b.value, change: b.change, tone: b.tone, since: b.since } } : to);
const go = (to) => {                                                       // go(), the two sheet lines
  if (to.place && to.as === "sheet") { open({ place: to.place, peek: to.peek, full: !!to.full }); return; }
  if (to.place && !to.as && inStack(sheet) && !sheet.mini) { open({ place: to.place, peek: to.peek, full: true }); return; }
  if (to.page && to.as !== "screen") { open({ page: to.page, key: `p${nextId++}` }); return; }
  if (to.place) { close(); out.pushed = [...(out.pushed || []), to.place]; return; }        // router.push: a full screen, the sheet gone
  throw new Error("not a sheet: " + JSON.stringify(to).slice(0, 120));
};
const mount = () => { if (sheet && (sheet.place || sheet.page)) sheet.at = T.startStop(sheet, !!sheet.full, BIG); };   // PlaceSheet, as it opens
const name = (s) => (s ? (s.page ? s.page.title : s.place || s.title) : null);
const titleOf = (s) => J.titles[s.place];
const snap = (what) => ({ what, on: name(sheet), trail: (sheet?.trail || []).map(name), via: sheet?.via ?? null, at: sheet?.at ?? null,
  y: sheet?.y ?? null, starts: T.startFrom(sheet) ?? null, words: T.backWords(sheet, titleOf), mini_page: sheet?.page?.sheet === "mini" });

// A. the journey of the photos: Home, Options P&L, Options trades, one trade, then back, back
let L = (out.journey = []);
go(sheetTo(J.home_box.to, J.home_box)); mount(); L.push(snap("home box"));
sheet.at = 0; sheet.y = 640;                                               // he drags it to full and reads down to Trades on paper
go(J.list_to); mount(); L.push(snap("trades on paper"));
sheet.y = 300;                                                             // he scrolls the list
go(J.trade_to); mount(); L.push(snap("a trade"));
L.push({ what: "back", ok: back() }); mount(); L.push(snap("after back"));
L.push({ what: "back", ok: back() }); mount(); L.push(snap("after back twice"));
L.push({ what: "back", ok: back() }); L.push(snap("nothing before"));
close(); L.push(snap("closed"));

// B. minimised: a sheet opened from the screen behind takes its place, with no trail
L = (out.minimised = []);
go(sheetTo(J.home_box.to, J.home_box)); mount(); go(J.list_to); mount(); go(J.trade_to); mount();
sheet.mini = true; sheet.at = 1;                                           // the small bar above the tabs
go(sheetTo(J.other_box.to, J.other_box)); mount(); L.push(snap("other box from behind"));
L.push({ what: "back", ok: back() });
close();

// C. the X closes the whole sheet; the next sheet remembers nothing
L = (out.closed = []);
go(sheetTo(J.home_box.to, J.home_box)); mount(); go(J.list_to); mount(); go(J.trade_to); mount();
close(); L.push(snap("x"));
go(sheetTo(J.home_box.to, J.home_box)); mount(); L.push(snap("opened again"));
close();

// D. the same place again is not a step
L = (out.same = []);
go(sheetTo(J.home_box.to, J.home_box)); mount(); go(sheetTo(J.home_box.to, J.home_box)); mount(); L.push(snap("same box twice"));
close();

// E. a long walk keeps the last eight
L = (out.long = []);
go(sheetTo(J.home_box.to, J.home_box)); mount();
for (let i = 0; i < 12; i++) { go({ page: { ...J.list_to.page, title: `P${i}` } }); mount(); }
L.push(snap("twelve pages on"));
let n = 0; while (back()) n++;
L.push({ what: "backs", n }); L.push(snap("at the start"));
close();

// F. a card of the open list is not a sheet page: nothing is kept across it
L = (out.card = []);
go(sheetTo(J.home_box.to, J.home_box)); mount();
open({ key: "flag 1", title: "a card" }); L.push(snap("card over a sheet"));
go(J.list_to); mount(); L.push(snap("page over a card"));
close();

// G. the 78% stop comes back as the 78% stop; H. a full page opened from a 78% sheet starts there and rises to full
L = (out.stops = []);
go(sheetTo(J.home_box.to, J.home_box)); mount(); L.push(snap("at 78%"));
go(J.list_to); mount(); L.push(snap("list from 78%"));
back(); mount(); L.push(snap("back at 78%"));
go({ place: "nifty", as: "sheet", full: true }); mount(); L.push(snap("full page from 78%"));
close();

// I. a row inside a sheet that opens a place: it opens in the sheet, and back brings the page he came from (565, S13)
L = (out.inside = []);
go(sheetTo(J.home_box.to, J.home_box)); mount(); go(J.trade_to); mount(); L.push(snap("a trade from the P&L sheet"));
go({ place: "option_trades" }); mount(); L.push(snap("all options trades"));
L.push({ what: "back", ok: back() }); mount(); L.push(snap("back at the trade"));
sheet.mini = true; sheet.at = 1;
go({ place: "option_trades" }); L.push(snap("from the screen behind a minimised trade"));
close(); go({ place: "options" }); L.push(snap("from a screen, no sheet up"));

// J. two quick taps on one row: one step, and the trail stays (565, S13)
L = (out.twice = []);
go(sheetTo(J.home_box.to, J.home_box)); mount(); go(J.trade_to); mount(); go(J.trade_to); mount(); L.push(snap("the same trade twice"));
L.push({ what: "back", ok: back() }); mount(); L.push(snap("one step back"));
go({ place: "nifty", as: "sheet", full: true }); mount(); go({ place: "nifty", as: "sheet", full: true }); mount(); L.push(snap("the same place twice"));
close();
console.log(JSON.stringify(out));
"""


def test_go_and_the_home_box_still_open_sheets_as_the_driver_does():
    assert GO_PLACE in PLACE and GO_PAGE in PLACE and GO_INSIDE in PLACE and SHEET_TO in PLACE
    assert PLACE.index(GO_PLACE) < PLACE.index(GO_INSIDE) < PLACE.index(GO_PAGE) < PLACE.index("closeSheet();                                  // leaving")
    for line in (GO_PLACE, GO_PAGE, GO_INSIDE):
        assert line.replace("openSheet", "open") in DRIVER, "the driver's go() must be the app's"
    assert SHEET_TO.replace("(to: any, b: any, full = false)", "(to, b, full = false)").replace("const sheetTo", "const sheetTo") in DRIVER


def test_the_trail_has_no_react_native_and_the_sheet_uses_it():
    src = TRAIL.read_text()
    assert "import " not in src and "require(" not in src, "node runs this file as it is"
    assert 'import { back as trailBack, backWords, inStack, opened, startFrom, startStop } from "./sheettrail";' in PLACE
    assert "export function openSheet(s: any) { sheet = opened(sheet, s); sheetSubs.forEach((f) => f()); }" in PLACE
    assert "export function backSheet(): boolean { const b = trailBack(sheet); if (!b) return false; sheet = b;" in PLACE
    assert "export function closeSheet() { if (sheet) { sheet = null; sheetSubs.forEach((f) => f()); } }" in PLACE, "closing lets the trail go"


def test_the_back_arrow_shows_only_with_a_trail_and_minimise_stays_on_trade_pages():
    head = BODY.split("{/* 24 Dec 2026 (flag 582)", 1)[1].split("<ScrollView", 1)[0]
    assert head.index("{trail.length ? (") < head.index('<Icon name="back"') < head.index("{canMini ? (") < head.index('accessibilityLabel="Close"')
    assert "accessibilityLabel={backWords(me, titleOf)}" in head and "onPress={goBack}" in head
    assert ") : trail.length ? null : <View style={{ width: 36 }} />}" in head, "the title stays in the middle"
    assert "{trail.length && canMini ? <View style={{ width: 36 }} /> : null}" in head, "back and minimise on the left, a spacer beside the X"
    assert 'const canMini = page?.sheet === "mini";' in BODY, "build 29: minimise only on a trade's page"
    assert BODY.count('accessibilityLabel="Minimise"') == 1


def test_the_phones_back_the_edge_swipe_and_escape_go_back_first():
    assert 'BackHandler.addEventListener("hardwareBackPress", () => { if (!keep.current.goBack()) keep.current.dismiss(0); return true; });' in BODY
    assert 'if (e.key === "Escape" && !keep.current.goBack()) keep.current.dismiss(0);' in BODY
    edge = BODY.split("const edge = useRef(PanResponder.create(", 1)[1].split("})).current;", 1)[0]
    assert "if (g.dx > 90 || g.vx > 0.6) {" in edge and "if (keep.current.back) keep.current.goBack();" in edge
    assert "(keep.current.back ? slideX : edgeX).setValue(Math.max(0, g.dx))" in edge, "with a page before, the page follows the finger"
    assert ".start(() => closeSheet());" in edge, "with none, the swipe still closes the sheet"


def test_the_x_the_dimmed_screen_and_a_drag_down_still_close_everything():
    assert 'onPress={() => dismiss(0)} accessibilityRole="button" accessibilityLabel="Close"' in BODY
    assert '<Pressable onPress={() => dismiss(0)} accessibilityLabel="Close" style={{ flex: 1, backgroundColor: C.overlay }} />' in BODY
    assert "if (past > bigPx * 0.22 || (g.vy > 0.75 && past > 0) || (g.vy > 1.4 && g.dy > 40)) { keep.current.dismiss(v); return; }" in BODY
    dismiss = BODY.split("const dismiss = (v = 0) => {", 1)[1].split("};", 1)[0]
    assert "backSheet" not in dismiss and "closeSheet()" in dismiss


def test_the_page_slides_the_sheet_stays_up_and_the_place_comes_back():
    assert "const me = useRef<any>(sheet).current;" in BODY
    assert "if (via) at.current = startStop(me, !!full, BIG);" in BODY
    assert "const at = useRef<number>(full ? 0 : BIG);" in BODY, "build 26: a stock or index page still opens full"
    mount = BODY.split("useEffect(() => {\n    if (me) me.at = at.current;", 1)[1].split("const esc", 1)[0]
    assert "SHEET_Y.setValue(was ?? at.current);" in mount and "Animated.spring(slideX, { toValue: 0, ...SLIDE" in mount
    assert "SHEET_Y.setValue(1);" in mount.split("} else {", 1)[1], "a sheet opened from the screen still rises from below"
    assert "if (me) me.y = sy;" in BODY and "scroller.current?.scrollTo({ y, animated: false })" in BODY
    # found 24 Dec in the picture check: when a page goes, the web sends one late scroll at 0, which wrote over the place it was read to
    assert "onScroll={(e) => { if (me && me !== sheet) return;" in BODY, "only the page that is showing keeps its place or moves the sheet"
    assert "const ts = [0, 60, 160, 320, 640, 1000].map((ms) => setTimeout(() => restoreY(), ms));" in BODY, "the web gives no size at once"
    assert "onScrollBeginDrag={() => { backY.current = 0; }}" in BODY, "never against his finger"
    assert BODY.count("if (me) me.at = ") == 4, "the stop is kept wherever it changes: opened, settled, minimised, opened again"
    assert "<Animated.View style={{ flex: 1, opacity: slideO, transform: [{ translateX: slideX }] }}>" in BODY


def test_the_eye_hides_the_amounts_the_pictures_showed():
    """Found 24 Dec in this flag's picture check, with the eye on: a trade page's first line still said "one lot, on paper, after costs;
    63,300 Dec, paid ₹16,230". The 17 Dec fix (the plain line and the boxes' note) left the page's top line and four notes. Each goes
    through the eye now."""
    hero = PLACE.split("function Hero(", 1)[1].split("\nfunction ", 1)[0]
    assert '<Text style={{ color: C.dim, fontWeight: "500" }}>{m(p.since)}</Text>' in hero
    sec = PLACE.split("function Section(", 1)[1].split("\nfunction ", 1)[0]
    assert "const m = useMask();\n  if (p.sub) p = { ...p, sub: m(p.sub) };" in sec, "a heading's note (the 533 line itself stays as it is)"
    assert sec.index("const m = useMask();") < sec.index("if (!rs.length) return null;"), "the hook before the early return"
    assert "{m(b.note)}" in PLACE and "{m(p.caption)}" in PLACE
    cards = PLACE.split("function SheetCards(", 1)[1].split("\nfunction ", 1)[0]
    assert "${m(r[0].sub)}" in cards and "{m(n ? `${d} of ${n} done${c.sub ? ` · ${c.sub}` : \"\"}` : c.sub)}" in cards


def test_the_screen_map_names_the_back_step():
    m = SM.load()
    assert m["back"]["flag"] == 582 and "sheet page opened from another sheet page" in m["back"]["where"]
    assert m["minimise"]["only"] == "trade pages", "unchanged"


def _outcome(day: str, net: float, i: int) -> dict:
    return {"date": day, "index": "BANKNIFTY", "dir": -1 if i % 2 else 1, "exit": "NEXTOPEN", "exit_day": day,
            "legs": {"option": {"tradingsymbol": f"BANKNIFTY26DEC{59000 + 100 * i}{'PE' if i % 2 else 'CE'}", "lot": 30.0,
                                "entry_realistic": 400.0 + i, "exit": 400.0 + i + net / 30, "net_rs_realistic": net}}}


def _journey_pages(monkeypatch) -> dict:
    """The pages of the photos, as the service builds them: Home's Options P&L box, its Trades on paper list, one trade."""
    outs = [_outcome(d, n, i) for i, (d, n) in enumerate([("2026-11-02", -6053.6), ("2026-11-10", 2502.0), ("2026-11-18", -4483.0),
                                                           ("2026-12-01", 14259.0), ("2026-12-21", 2502.0)])]
    monkeypatch.setattr(IP.IS, "_sp1_outcomes", lambda: outs)
    mb = {**IP.IS._managed(), "value_inr": 253785.0}                    # a value, so Home draws its two profit/loss boxes, as on his phone
    monkeypatch.setattr(IP.IS, "_managed", lambda: mb)
    home = IP.PLACES["home"](full=True)
    boxes = [b for x in home["parts"] for b in (x.get("items") or []) for b in ([b] + list(b.get("pages") or []))]
    box = next(b for b in boxes if b.get("label") == "Options P&L")
    other = next(b for b in boxes if b.get("label") == "Stocks P&L")
    assert box["to"] == {"place": "options_pnl"} and other["to"] == {"place": "stocks_pnl"}
    pnl = IP.PLACES[box["to"]["place"]](full=True)
    sec = next(x for x in pnl["parts"] if x.get("t") == "rows" and x.get("title") == "Trades on paper")
    list_to = sec["more"]
    assert list_to["page"]["title"] == "Options trades"
    row = next(r for x in list_to["page"]["parts"] if x.get("t") == "rows" for r in x.get("rows") or [] if (r.get("to") or {}).get("page"))
    trade_to = row["to"]
    assert trade_to["page"]["title"] == "Options trade" and trade_to["page"]["sheet"] == "mini"
    return {"home_box": box, "other_box": other, "list_to": list_to, "trade_to": trade_to, "titles": {"options_pnl": pnl["title"]}}


def _drive(tmp_path, pages) -> dict:
    (tmp_path / "pages.json").write_text(json.dumps(pages, default=str))
    (tmp_path / "drive.mjs").write_text(DRIVER)
    r = subprocess.run([NODE, str(tmp_path / "drive.mjs"), str(TRAIL), str(tmp_path / "pages.json")], capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.mark.skipif(not NODE, reason="node is on the Mac; the app's own check runs there")
def test_the_whole_journey_of_the_photos_goes_back_step_by_step(india, monkeypatch, tmp_path):
    out = _drive(tmp_path, _journey_pages(monkeypatch))
    j = {s["what"]: s for s in out["journey"] if "on" in s}
    assert j["home box"]["on"] == "options_pnl" and j["home box"]["trail"] == [] and j["home box"]["words"] == "Back"
    assert j["trades on paper"]["on"] == "Options trades" and j["trades on paper"]["trail"] == ["options_pnl"]
    assert j["trades on paper"]["words"] == "Back to Options profit/loss"
    assert j["trades on paper"]["at"] == 0 and j["trades on paper"]["starts"] == 0, "opened from a full sheet: it stays full, no drop and rise"
    assert j["a trade"]["on"] == "Options trade" and j["a trade"]["trail"] == ["options_pnl", "Options trades"] and j["a trade"]["mini_page"]
    assert j["a trade"]["words"] == "Back to Options trades", "the arrow on the trade page of his photo"
    assert j["after back"]["on"] == "Options trades" and j["after back"]["via"] == "back" and j["after back"]["trail"] == ["options_pnl"]
    assert j["after back"]["y"] == 300 and j["after back"]["at"] == 0, "back where he had read the list to"
    assert j["after back twice"]["on"] == "options_pnl" and j["after back twice"]["trail"] == [] and j["after back twice"]["y"] == 640
    backs = [s["ok"] for s in out["journey"] if s.get("what") == "back"]
    assert backs == [True, True, False], "two steps back, then nothing before the first sheet"
    assert j["nothing before"]["on"] == "options_pnl" and j["closed"]["on"] is None


def test_every_trade_row_opens_its_trade_the_pnl_sheet_too(india, monkeypatch):
    """Found 24 Dec drawing the journey of his photos: the three rows under the Options P&L sheet's "Trades on paper" opened nothing (flags
    445 and 457, the never-again list: every trade row opens its own trade page). Now every "Bought a ..." row on every India place does."""
    _journey_pages(monkeypatch)
    titles = set(SM.load()["row_kinds"]["trade"]["titles"])
    seen = 0
    for name in sorted(IP.PLACES):
        p = IP.PLACES[name](full=True)
        for x in p.get("parts") or []:
            for r in x.get("rows") or []:
                if str(r.get("title") or "").startswith("Bought a "):
                    seen += 1
                    assert ((r.get("to") or {}).get("page") or {}).get("title") in titles, (name, x.get("title"), r.get("title"))
    pnl = IP.PLACES["options_pnl"](full=True)
    rows = next(x for x in pnl["parts"] if x.get("t") == "rows" and x.get("title") == "Trades on paper")["rows"]
    assert len(rows) == 3 and all(r["to"]["page"]["title"] == "Options trade" and r["to"]["page"]["sheet"] == "mini" for r in rows)
    assert seen >= 3


@pytest.mark.skipif(not NODE, reason="node is on the Mac; the app's own check runs there")
def test_closing_minimising_cards_and_long_walks(india, monkeypatch, tmp_path):
    out = _drive(tmp_path, _journey_pages(monkeypatch))
    m = out["minimised"]
    assert m[0]["on"] == "stocks_pnl" and m[0]["trail"] == [] and m[1] == {"what": "back", "ok": False}, "the screen behind replaces the bar"
    assert out["closed"][0]["on"] is None and out["closed"][1]["trail"] == [], "the X lets the trail go"
    assert out["same"][0]["trail"] == [], "the same place again is not a step"
    long = out["long"]
    assert len(long[0]["trail"]) == 8 and long[0]["trail"][0] == "P3" and long[0]["on"] == "P11"
    assert long[1] == {"what": "backs", "n": 8} and long[2]["on"] == "P3", "eight steps back, the oldest let go"
    card = out["card"]
    assert card[0]["on"] == "a card" and card[0]["trail"] == [] and card[1]["trail"] == [], "an open-list card keeps nothing"
    st = {s["what"]: s for s in out["stops"]}
    assert st["at 78%"]["at"] == 0.2 and st["list from 78%"]["at"] == 0.2 and st["back at 78%"]["at"] == 0.2
    assert st["full page from 78%"]["at"] == 0 and st["full page from 78%"]["starts"] == 0.2, "a stock page still opens full, from where the sheet was"


@pytest.mark.skipif(not NODE, reason="node is on the Mac; the app's own check runs there")
def test_565_a_row_inside_a_sheet_never_loses_the_page_he_came_from(india, monkeypatch, tmp_path):
    """The second Claude's S13 (25 Dec): Home, Options P&L, a trade, "All options trades": the sheet closed, a full screen opened, and its back went Home."""
    out = _drive(tmp_path, _journey_pages(monkeypatch))
    s = {x["what"]: x for x in out["inside"] if "on" in x}
    assert s["all options trades"]["on"] == "option_trades" and s["all options trades"]["trail"] == ["options_pnl", "Options trade"]
    assert s["all options trades"]["at"] == 0, "a place opens full"
    assert s["back at the trade"]["on"] == "Options trade" and s["back at the trade"]["trail"] == ["options_pnl"]
    assert s["from the screen behind a minimised trade"]["on"] is None and s["from a screen, no sheet up"]["on"] is None
    assert out["pushed"] == ["option_trades", "options"], "from a screen a place is still a screen"


@pytest.mark.skipif(not NODE, reason="node is on the Mac; the app's own check runs there")
def test_565_two_quick_taps_are_one_step(india, monkeypatch, tmp_path):
    t = {x["what"]: x for x in _drive(tmp_path, _journey_pages(monkeypatch))["twice"] if "on" in x}
    assert t["the same trade twice"]["on"] == "Options trade" and t["the same trade twice"]["trail"] == ["options_pnl"]
    assert t["one step back"]["on"] == "options_pnl" and t["one step back"]["trail"] == []
    assert t["the same place twice"]["on"] == "nifty" and t["the same place twice"]["trail"] == ["options_pnl"]


def test_565_a_place_in_the_sheet_says_its_name_and_the_eye_hides_the_small_print():
    """The second Claude's round 2 (25 Dec): "All options trades" opened in the sheet with nothing between the arrow and the X (S39); and with the eye closed
    "held: ..." and "NIFTYBEES: ..." on Your account still showed their amounts (S41)."""
    src = (ROOT / "jarvis" / "app" / "src" / "place.tsx").read_text()
    assert "{page || trail.length ? title : \"\"}" in src and "{m(r.k_sub)}" in src and "{r.k_sub}</Text>" not in src
    small = src[src.index("function PlaceSheet("):src.index("function PlaceSheet(") + 30_000]                 # round 3, S48: a trade made small, the eye closed
    assert "const hush = useMask();" in small and "{hush(line)}</Text>" in small and "{line}</Text>" not in small
