"""Flag 460, the app part (Wed 16 Dec 2026). Madhav in chat, Sat 12 Dec, with photos of India Markets and Wealthsimple's Solana page:

  "Example ETH and solana pages from wealth simple for an asset page should look like ..." and "And then watchlists, only name ... upon
  clicking we show what it has."

The stock and index pages: the range's change in words under the price, a dashed line at the range's start, the numbers in two columns, Ask
Ananta and Add to watchlist pinned at the bottom (never Trade or Transfer). Markets' index rows carry their small line. The checklist's point 9:
the old app with the new service and the new app with the old service both still work; every new field is optional on both sides."""
import json
from pathlib import Path

from jarvis import chartkit as CK
from jarvis import placekit as K

APP = Path(__file__).resolve().parents[1] / "jarvis" / "app" / "src"
PLACE = (APP / "place.tsx").read_text()
WATCH = (APP / "watch.tsx").read_text()
SCREEN = (APP / "placescreen.tsx").read_text()


def _fn(src: str, head: str) -> str:
    return src.split(head, 1)[1].split("\nfunction ", 1)[0].split("\nexport function ", 1)[0]


def test_the_numbers_in_two_columns_only_when_the_service_asks():
    assert "if (p.cols === 2) return <KV2 p={p} />;" in PLACE, "Wealthsimple's two columns, from the service's cols: 2"
    kv2 = _fn(PLACE, "function KV2(")
    assert "i += 2" in kv2 and 'flexDirection: "row"' in kv2
    assert K.kv([K.kvrow("a", "1")])["rows"] and "cols" not in K.kv([K.kvrow("a", "1")]), "an older page: one list, as before"
    assert K.kv([K.kvrow("a", "1")], cols=2)["cols"] == 2


def test_the_range_change_in_words_under_the_price():
    hero = _fn(PLACE, "function Hero(")
    assert "const rc = useRangeChange(sym);" in hero and "{rc.words}" in hero, "the chart's range in words under the price"
    assert "p.change || p.since" in hero, "without the new service, the day's change as before"
    chart = _fn(PLACE, "function PriceChart(")
    assert "if (d?.since_words && typeof d?.change === \"number\") setRangeChange(p.sym," in chart, "only the new service's charts say it"
    assert "const shown = !!(toHero && d?.since_words);" in chart and "chg != null && !shown" in chart, "said once, not twice"
    assert CK.SINCE_WORDS["1Y"] == "past year" and CK.SINCE_WORDS["5Y"] == "past 5 years"


def test_only_a_stock_or_index_chart_tells_the_price_above_it():
    assert 'const rangeChart = (x: any) => !!x && x.t === "pricechart" && x.kind !== "line" && !x.private && !!x.sym;' in PLACE
    assert K.pricechart("STOCKS", "Your stocks", kind="line", private=True)["kind"] == "line", "his own book's line keeps its hero"
    assert 'sym={rangeChart(parts[i + 1]) ? parts[i + 1].sym : undefined}' in PLACE
    assert 'toHero={rangeChart(p) && i > 0 && parts[i - 1]?.t === "hero"}' in PLACE


def test_a_dashed_line_at_the_ranges_start():
    chart = _fn(PLACE, "function PriceChart(")
    assert 'const base: number | null = d?.since_words && typeof d?.first === "number" && n ? d.first : null;' in chart
    assert 'strokeDasharray="3 4"' in chart and "Y(base)" in chart
    out = CK.shape("Nifty 50", "india", "1Y", "1D", ["1D"], [[1, 10, 11, 9, 10], [2, 10, 12, 10, 12]])
    assert out["first"] == 10 and out["since_words"] == "past year", "the service sends the range's start and its words"
    crypto = CK.shape("BTC", "crypto", "1M", "1D", ["1D"], [[1, 10, 11, 9, 10], [2, 10, 12, 10, 12]])
    assert "since_words" not in crypto, "crypto, frozen since 5 Dec, is drawn as before"


def test_a_year_or_five_says_the_year_at_both_ends():
    chart = _fn(PLACE, "function PriceChart(")
    assert chart.count('d.range === "1Y" || d.range === "5Y" ? ` ${yearOf(') == 2, "Fri 12 Dec 2025 to Mon 14 Dec 2026, not two days apart"


def test_ask_ananta_and_add_to_watchlist_pinned_never_trade():
    pinned = _fn(PLACE, "export function Pinned(")
    assert "<WatchAddButton p={add} />" in pinned and ">Ask Ananta<" in pinned
    for word in ("Trade", "Transfer", "Buy", "Sell"):
        assert f">{word}<" not in pinned and f'label="{word}' not in pinned, f"no {word} button: Ananta places no order"
    btn = _fn(WATCH, "export function WatchAddButton(")
    assert ">Add to watchlist<" in btn and "ChoiceSheet" in btn
    assert 'export const pinnedAdd = (data: any) => (data?.parts || []).find((x: any) => x && x.t === "watchadd" && x.pin && x.sym) || null;' in PLACE
    assert "if (p.pin && pinAdd)" in PLACE and "else out.push(<WatchAdd key={k} p={p} />);" in PLACE, "unpinned or an older host: drawn in place"
    assert PLACE.count("<Parts data={data} needs={needs.data} pinAdd />") == 1 and SCREEN.count("pinAdd />") == 1, "both hosts of the pinned bar"
    assert PLACE.count("add={data && data.ready !== false ? pinnedAdd(data) : null}") == 1 and SCREEN.count("pinnedAdd(data)") == 1


def test_the_old_app_still_draws_the_new_stock_page():
    """An older app (build 29) ignores pin and cols: the watchadd part is still in the page, so its button still shows, and kv is a list."""
    page = {"parts": [{"t": "watchadd", "sym": "TCS", "in": [], "pin": True}, K.kv([K.kvrow("a", "1")], cols=2)]}
    assert any(p["t"] == "watchadd" for p in page["parts"]) and page["parts"][1]["rows"]


def test_watchlists_found_in_the_old_and_the_new_markets():
    fn = _fn(WATCH, "export function watchlistsIn(")
    assert 'add(part.more?.place, part.title)' in fn, "before 19 Dec: each list its own section"
    assert "for (const r of part.rows || []) add(r?.to?.place, r?.title);" in fn, "from 19 Dec: one Watchlists section, its rows by name"
    assert WATCH.count("watchlistsIn(lists.data?.parts || [])") == 2


def test_index_rows_carry_their_small_line():
    row = _fn(PLACE, "export function Row(")
    assert "Array.isArray(r.spark) && r.spark.length > 1 ? <Spark values={r.spark}" in row
    assert json.dumps(K.row("Sensex", right="1")).count("spark") == 0, "a row without a line draws as before"
