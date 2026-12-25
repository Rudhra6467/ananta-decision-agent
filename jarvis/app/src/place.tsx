// The redesign's twelve building blocks (Madhav, 10 Nov 2026: "yes for all your recommendations. lets complete it and test it as planned").
// The design canvas "Ananta redesign: screens and logo" drew every screen from these twelve, and only these:
//   hero number · summary box · row · section with a chevron · chip line · tile grid · information page · receipt · notice card ·
//   the bell · bottom sheet · floating tab bar (the bar is app/new/_layout.tsx)
// The server writes each place as a list of parts in plain words (jarvis/placekit.py checks the eight rules on it); this file only draws
// them, so a wording fix never needs a new app build. A tap ("to") goes to a tab, a place, a page that rode in with the payload, a bottom
// sheet, a question for Ask, or an older screen. Colours come from C (the theme) so dark and light both work; bronze is the one accent.
import { useEffect, useRef, useState } from "react";
import { Animated, BackHandler, Easing, LayoutAnimation, PanResponder, Platform, Pressable, ScrollView, Text, TextInput, View, useWindowDimensions, type LayoutChangeEvent } from "react-native";
import { router } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import Svg, { Circle, Defs, G, LinearGradient, Path, Rect, Stop } from "react-native-svg";
import * as SecureStore from "expo-secure-store";
import { C, NUM, setTheme, themeName } from "./theme";
import { AnantaMark } from "./logo";
import { goTab } from "./context";
import { type Market, setMarket, useMarket } from "./market";
import { ChevDown, ChoiceSheet } from "./choicesheet";
import { back as trailBack, backWords, inStack, opened, startFrom, startStop } from "./sheettrail";
import { TileArt, hasArt } from "./tileart";
import { useData } from "./useData";
import { soft, tap } from "./haptics";
import { api } from "./api";
import { showToast } from "./visitor";
import { StockSearch, WatchAdd, WatchAddButton, WatchManage, WatchNew } from "./watch";

// ---------------------------------------------------------------------------------------------------- where a tap goes
export type To = { tab?: string; place?: string; page?: any; sheet?: any; ask?: string; route?: string; action?: string; as?: string; peek?: any; full?: boolean } | null | undefined;
const PAGES = new Map<string, any>();
let nextId = 1;
export const pageOf = (id: string) => PAGES.get(id);

export function go(to: To) {
  if (!to) return;
  if (to.place && to.as === "sheet") { openSheet({ place: to.place, peek: to.peek, full: !!to.full }); return; }   // a place drawn in a tall sheet over this screen
  // 25 Dec 2026 (565, the second Claude's S13): "All options trades" on a trade's page, "The options line", "Your stocks" and the like closed the sheet and
  // pushed a full screen, so the trade and the pages before it were gone. From inside a sheet a place opens in the sheet, full, with the way back.
  if (to.place && !to.as && inStack(sheet) && !sheet.mini) { openSheet({ place: to.place, peek: to.peek, full: true }); return; }
  // 10 Dec 2026 (Madhav, build 28): a page one tap down (a trade, a note, a plan) opens in the sheet over this screen, which he can drag up to
  // full, down to a small bar above the tabs, or swipe away; "as": "screen" keeps the old pushed page.
  if (to.page && to.as !== "screen") { openSheet({ page: to.page, key: `p${nextId++}` }); return; }
  if (to.tab || to.place || to.page) closeSheet();                                  // leaving for a tab or a page closes an open sheet
  if (to.tab) { goTab(`/new/${to.tab}`); return; }
  if (to.place) { router.push({ pathname: "/page", params: { place: to.place } } as any); return; }
  if (to.page) {
    const id = String(nextId++);
    PAGES.set(id, to.page);
    if (PAGES.size > 60) PAGES.delete(PAGES.keys().next().value as string);
    router.push({ pathname: "/page", params: { id } } as any);
    return;
  }
  if (to.sheet) { openSheet(to.sheet); return; }
  if (to.ask) { closeSheet(); goTab({ pathname: "/new/ask", params: { q: to.ask, t: String(Date.now()) } }); return; }
  if (to.route) { closeSheet(); router.push(to.route as any); return; }
  if (to.action === "clear_needs") { clearNeeds(); return; }
  if (to.action === "theme") setTheme(themeName() === "bat" ? "light" : "bat");
}

// ---------------------------------------------------------------------------------------------------- data
// after one of his answers every place on screen and the bell read again, quietly (11 Nov 2026)
const refreshSubs = new Set<() => void>();
export function refreshPlaces() { refreshSubs.forEach((f) => { try { f(); } catch { /* a screen that left */ } }); }
function useRefreshable(d: { refresh?: () => void }) {
  const r = useRef(d.refresh);
  r.current = d.refresh;
  useEffect(() => { const f = () => r.current && r.current(); refreshSubs.add(f); return () => { refreshSubs.delete(f); }; }, []);
}
export function usePlace(name: string | null, refreshMs = 60000) {
  const mk = useMarket();
  const d = useData<any>(mk && name ? `/v3/place/${name}?m=${mk}` : null, refreshMs);
  useRefreshable(d);
  return d;
}
// the open list lives with the sign-in service; both markets ask it (src/api.ts SHARED)
export function useNeeds() {
  const mk = useMarket();
  const d = useData<any>(mk ? `/v3/place/needs?m=${mk}` : null, 60000);
  useRefreshable(d);
  return d;
}
async function clearNeeds() {
  try {
    const r: any = await api("/v3/openlist/answer", { key: "all", answer: "later" });
    tap();
    refreshPlaces();
    showToast(r?.words || "Cleared from your notifications.", 3200);
  } catch (e: any) {
    showToast(e?.message || "That did not save. Try again.", 3200);
  }
}

// ---------------------------------------------------------------------------------------------------- type and small pieces
export const T = {
  hero: { fontSize: 40, lineHeight: 46, fontWeight: "700" as const, letterSpacing: -0.8, ...NUM },
  title: { fontSize: 24, lineHeight: 30, fontWeight: "700" as const, letterSpacing: -0.2 },
  today: { fontSize: 20, lineHeight: 26, fontWeight: "600" as const, letterSpacing: -0.2 },
  section: { fontSize: 17, lineHeight: 24, fontWeight: "600" as const },
  row: { fontSize: 15, lineHeight: 22, fontWeight: "600" as const },
  body: { fontSize: 15, lineHeight: 22, fontWeight: "400" as const },
  meta: { fontSize: 13, lineHeight: 18, fontWeight: "600" as const },
  small: { fontSize: 12, lineHeight: 16, fontWeight: "500" as const },
  box: { fontSize: 24, lineHeight: 30, fontWeight: "700" as const, letterSpacing: -0.3, ...NUM },
};
const cap = (s: any) => { const t = String(s ?? ""); return t ? t[0].toUpperCase() + t.slice(1) : t; };
const toneColor = (t?: string | null) => (t === "good" ? C.good : t === "bad" ? C.bad : t === "warn" ? C.warn : undefined);
// 22 Nov 2026 (the glass look): a card's outline is C.edge with a brighter top (C.edgeTop), the thin light rim of glass; both equal
// C.line while the look is off, so nothing changes then
export const card = () => ({ backgroundColor: C.card, borderRadius: 20, borderWidth: 1, borderColor: C.edge, borderTopColor: C.edgeTop });

const ICONS: Record<string, string> = {
  up: "M12 19V5M6 11l6-6 6 6", down: "M12 5v14M6 13l6 6 6-6", note: "M7 4h7l4 4v12H7zM14 4v4h4M10 13h5M10 16h5",
  check: "M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM8.5 12.5l2.5 2.5 4.5-5", pencil: "M5 19l1-4L16 5l3 3L9 18z", moon: "M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z",
  bell: "M6 9a6 6 0 1 1 12 0c0 5 2 6 2 6H4s2-1 2-6M10 19a2 2 0 0 0 4 0", you: "M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM12 8v5M12 16v.5",
  tool: "M14.5 5.5a4 4 0 0 0-5 5L4 16l4 4 5.5-5.5a4 4 0 0 0 5-5l-2.5 2.5-3-3z", clock: "M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM12 8v4l3 2",
  pause: "M9 6v12M15 6v12", play: "M8 5l11 7-11 7z", flask: "M10 4h4M11 4v6l-5 8a1.5 1.5 0 0 0 1.3 2.2h9.4A1.5 1.5 0 0 0 18 18l-5-8V4",
  exam: "M6 5h12v15H6zM9 5V4h6v1M9 13l2 2 4-4", eye: "M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6zM12 9.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5z",
  bars: "M6 19V11M12 19V5M18 19v-6", people: "M9 6a3 3 0 1 0 0 6a3 3 0 1 0 0-6zM3.5 19c.5-3 2.7-5 5.5-5s5 2 5.5 5M17 5.5a2.5 2.5 0 1 0 0 5M16 13.5c2.5 0 4 1.8 4.5 4.5",
  list: "M9 7h10M9 12h10M9 17h10M5 7h.01M5 12h.01M5 17h.01", flag: "M6 21V4M6 5h11l-2 4 2 4H6", phone: "M7 3h10v18H7zM11 18h2",
  sun: "M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8zM12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M18.4 5.6L17 7M7 17l-1.4 1.4",
  person: "M12 5.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7zM5 20c.8-3.6 3.6-5.5 7-5.5s6.2 1.9 7 5.5", info: "M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM12 11v5M12 8v.5",
  dot: "M12 10a2 2 0 1 0 0 4a2 2 0 1 0 0-4z", chev: "M9 6l6 6-6 6", back: "M15 6l-6 6 6 6", close: "M6 6l12 12M18 6L6 18",
  search: "M11 5a6 6 0 1 0 0 12a6 6 0 1 0 0-12zM20 20l-4.5-4.5", swap: "M7 8h11l-3-3M17 16H6l3 3", home: "M4 11l8-7 8 7M6 10v9h12v-9",
  markets: "M4 19h16M5 15l4-4 3 3 6-7", activity: "M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16zM12 8v4l3 2", more: "M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z",
  lock: "M6 11h12v9H6zM9 11V8a3 3 0 0 1 6 0v3", plus: "M12 6v12M6 12h12", arrow: "M5 12h14M13 6l6 6-6 6", chevdown: "M6 9l6 6 6-6", chevup: "M6 15l6-6 6 6",
  ask: "M5 5h14v10h-7l-4 4v-4H5z",
  eyeoff: "M3 12s3.5-6 9-6 9 6 9 6-3.5 6-9 6-9-6-9-6zM12 9.5a2.5 2.5 0 1 0 0 5a2.5 2.5 0 1 0 0-5zM4 4l16 16",
};
export function Icon({ name, size = 22, color, stroke = 1.75 }: { name: string; size?: number; color?: string; stroke?: number }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color ?? C.dim} strokeWidth={stroke} strokeLinecap="round" strokeLinejoin="round">
      <Path d={ICONS[name] ?? ICONS.dot} />
    </Svg>
  );
}
const tintOf = (t?: string) => (t === "bronze" ? [C.bronzeTint, C.gold] : t === "blue" ? [C.blueTint, C.blue] : t === "violet" ? [C.violetTint, C.violet] : [C.card2, C.dim]);
function IconTile({ name, tint, size = 40 }: { name: string; tint?: string; size?: number }) {
  const [bg, fg] = tintOf(tint);
  return <View style={{ width: size, height: size, borderRadius: size * 0.3, backgroundColor: bg, alignItems: "center", justifyContent: "center" }}><Icon name={name} color={fg} size={size > 44 ? 26 : 22} /></View>;
}
function Letter({ ch, grade }: { ch?: string; grade?: string }) {
  const g = (grade || "").toUpperCase();
  const [bg, fg] = g === "C" ? [C.warnSoft, C.warn] : g === "D" ? [C.badSoft, C.bad] : g === "A" ? [C.goodSoft, C.good] : [C.card2, C.text];
  return (
    <View accessibilityLabel={g ? `Grade ${g}` : undefined} style={{ width: 40, height: 40, borderRadius: 999, backgroundColor: bg, alignItems: "center", justifyContent: "center" }}>
      <Text style={{ color: fg, fontSize: 15, fontWeight: "700" }}>{g || ch || "·"}</Text>
    </View>
  );
}
const Chev = () => <Icon name="chev" size={20} />;
function Badge({ n }: { n: number }) {
  return (
    <View style={{ minWidth: 22, height: 22, paddingHorizontal: 6, borderRadius: 11, backgroundColor: C.gold, alignItems: "center", justifyContent: "center" }}>
      <Text style={{ color: C.onGold, fontSize: 13, fontWeight: "700" }}>{n}</Text>
    </View>
  );
}

// ---------------------------------------------------------------------------------------------------- hide the amounts
// Madhav, 10 Nov 2026 19:09: "A hide button next to bell symbol, to hide portfolio numbers from being visible to others". The eye beside the
// bell hides every amount in rupees or Canadian dollars (the account's money) and every signed US-dollar amount (a trade's result), on every
// screen; market prices and percentages stay. This device remembers the choice. 11 Nov 07:51 ("Only in home tab I believe?"): the eye sits
// on Home only; what it hides stays hidden on every screen until he shows it again there.
const HKEY = "ananta_hide_money";
let hiddenNow: boolean | null = null;
const hiddenSubs = new Set<(v: boolean) => void>();
function readHidden(): Promise<string | null> {
  if (Platform.OS === "web") { try { return Promise.resolve(window.localStorage.getItem(HKEY)); } catch { return Promise.resolve(null); } }
  return SecureStore.getItemAsync(HKEY).catch(() => null);
}
function writeHidden(v: boolean) {
  if (Platform.OS === "web") { try { window.localStorage.setItem(HKEY, v ? "1" : "0"); } catch { /* storage blocked */ } return; }
  SecureStore.setItemAsync(HKEY, v ? "1" : "0").catch(() => {});
}
export function useHidden(): [boolean, () => void] {
  const [h, setH] = useState<boolean>(!!hiddenNow);
  useEffect(() => {
    hiddenSubs.add(setH);
    if (hiddenNow === null) {
      hiddenNow = false;
      readHidden().then((v) => { hiddenNow = v === "1"; hiddenSubs.forEach((f) => f(!!hiddenNow)); });
    } else setH(hiddenNow);
    return () => { hiddenSubs.delete(setH); };
  }, []);
  const toggle = () => { hiddenNow = !hiddenNow; writeHidden(hiddenNow); hiddenSubs.forEach((f) => f(!!hiddenNow)); };
  return [h, toggle];
}
const MONEY = /([+−-]?\s?)(₹|C\$|US\$)\s?\d[\d,]*(?:\.\d+)?(?![\d,.]*\s?(?:cr\b|crore))/g;     // market flows in crore stay
const SIGNED_USD = /([+−-])\s?\$\d[\d,]*(?:\.\d+)?/g;
export const maskMoney = (v: any) => (typeof v === "string" ? v.replace(MONEY, "$1$2••••").replace(SIGNED_USD, "$1$$••••") : v);
const same = (v: any) => v;
export function useMask() { const [h] = useHidden(); return h ? maskMoney : same; }
export function HideButton({ round }: { round?: boolean } = {}) {
  const [h, toggle] = useHidden();
  return (
    <Pressable onPress={toggle} accessibilityRole="button" accessibilityLabel={h ? "Show the amounts" : "Hide the amounts"} accessibilityState={{ selected: h }}
      hitSlop={round ? 6 : undefined} style={round ? ROUND() : { width: 44, height: 44, alignItems: "center", justifyContent: "center" }}>
      <Icon name={h ? "eyeoff" : "eye"} size={round ? 19 : 24} color={C.text} />
    </Pressable>
  );
}

// 10 · the bell: its count is the open list's "needs your yes" (never red: red only ever means a loss)
export function Bell({ count }: { count: number }) {
  return (
    <Pressable onPress={() => go({ place: "notices" })} accessibilityRole="button" accessibilityLabel={count ? `Notices: ${count} need you` : "Notices"}
      style={{ width: 44, height: 44, alignItems: "center", justifyContent: "center" }}>
      <Icon name="bell" size={24} color={C.text} />
      {count ? (
        <View style={{ position: "absolute", top: 2, right: 0, minWidth: 18, height: 18, paddingHorizontal: 5, borderRadius: 9, backgroundColor: C.gold, alignItems: "center", justifyContent: "center" }}>
          <Text style={{ color: C.onGold, fontSize: 11, fontWeight: "700" }}>{count}</Text>
        </View>
      ) : null}
    </Pressable>
  );
}
// 14 Nov 2026 (Madhav, a YouTube screenshot: "the account change symbol to move between crypto and Indian like YouTube accounts"): the
// market is an account switch, "India ⌄" at the top left; a tap opens the two accounts in a sheet with a tick on the one in use, and a pick
// switches in place (every screen reads its market's backend again; no trip through the Which-Ananta screen).
export function MarketChip() {
  const mk = useMarket();
  const [open, setOpen] = useState(false);
  return (
    <>
      <Pressable onPress={() => setOpen(true)} accessibilityRole="button" accessibilityLabel={`Account: ${mk === "india" ? "India" : "Crypto"}. Switch account`}
        style={({ pressed }) => ({ flexDirection: "row", alignItems: "center", gap: 8, height: 40, paddingLeft: 16, paddingRight: 12, borderRadius: 999,
          backgroundColor: pressed ? C.card2 : C.card, borderWidth: 1, borderColor: C.line })}>
        <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: mk === "india" ? C.india : C.twin }} />
        <Text style={{ color: C.text, fontSize: 16, fontWeight: "600" }}>{mk === "india" ? "India" : "Crypto"}</Text>
        <ChevDown color={C.text} />
      </Pressable>
      <ChoiceSheet open={open} close={() => setOpen(false)} title="Accounts" on={mk}
        choices={[{ id: "india", label: "India", sub: "NSE stocks and index options · paper", dot: C.india },
                  { id: "crypto", label: "Crypto", sub: "NDAX coins · paper", dot: C.twin }]}
        pick={async (id) => { closeSheet(); await setMarket(id as Market); showToast(`Switched to ${id === "india" ? "India" : "Crypto"}`); }} />
    </>
  );
}

// ---------------------------------------------------------------------------------------------------- 1 · hero number
// 16 Dec 2026 (flag 460; Madhav, 12 Dec, Wealthsimple's Solana page): on a stock or index page the line under the price says the change over
// the range picked on the chart, in words ("+1,234.50 (+12.3%) past year"). The chart tells the price above it through this small store,
// keyed by the chart's symbol, only when the service sends since_words (from 19 Dec); with an older service the day's change stays as before.
const RANGE_CHG = new Map<string, { change: number; pct: number | null; words: string; ccy: string }>();
const RANGE_SUBS = new Set<() => void>();
function setRangeChange(sym: string, v: { change: number; pct: number | null; words: string; ccy: string } | null) {
  if (v) RANGE_CHG.set(sym, v); else RANGE_CHG.delete(sym);
  RANGE_SUBS.forEach((f) => f());
}
function useRangeChange(sym?: string) {
  const [, bump] = useState(0);
  useEffect(() => {
    if (!sym) return;
    const f = () => bump((x) => x + 1);
    RANGE_SUBS.add(f);
    return () => { RANGE_SUBS.delete(f); };
  }, [sym]);
  return sym ? RANGE_CHG.get(sym) : undefined;
}
function Hero({ p, needs, sym }: { p: any; needs?: number; sym?: string }) {
  const m = useMask();
  const [hidden] = useHidden();
  const rc = useRangeChange(sym);
  // 19 Nov 2026 (Madhav): Home's first line is "Paper · Mon, 16 Nov · Close" with "Needs you" on its right while something waits for him
  const wants = !!p.needs_to && !!needs;
  const rcTone = rc ? (rc.change > 0 ? "good" : rc.change < 0 ? "bad" : undefined) : undefined;
  const rcText = rc ? (hidden && (rc.ccy === "₹" || rc.ccy === "C$") ? `${rc.ccy}••••` : fmtAmount(rc.change, rc.ccy || "", true))
                      + (rc.pct != null ? ` (${fmtAmount(rc.pct, "%", true)})` : "") : "";
  return (
    <View style={{ gap: 6, marginTop: 4 }}>
      <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
        <Text style={[T.meta, { color: C.dim, flexShrink: 1 }]}>{p.label}</Text>
        {wants ? (
          <Pressable onPress={() => go(p.needs_to)} accessibilityRole="button" accessibilityLabel={`Needs you: ${needs}`} hitSlop={10}
            style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
            <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: C.warn }} />
            <Text style={[T.meta, { color: C.text, fontWeight: "700" }]}>Needs you · {needs}</Text>
          </Pressable>
        ) : p.status ? (
          <View style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
            <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: p.status.ok ? C.good : C.warn }} />
            <Text style={[T.meta, { color: C.dim }]}>{p.status.words}</Text>
          </View>
        ) : null}
      </View>
      <Text style={[T.hero, { color: C.text }, String(p.value).length > 11 ? { fontSize: 32, lineHeight: 40 } : null]} numberOfLines={1} adjustsFontSizeToFit>{m(p.value)}</Text>
      {rc ? (
        <Text style={[T.row, { color: toneColor(rcTone) ?? C.text, ...NUM }]} accessibilityLabel={`${rcText} ${rc.words}`}>{rcText} <Text style={{ color: C.dim, fontWeight: "500" }}>{rc.words}</Text></Text>
      ) : p.change || p.since ? (
        <Text style={[T.row, { color: toneColor(p.tone) ?? C.text }]}>{p.change ? m(p.change) + " " : ""}<Text style={{ color: C.dim, fontWeight: "500" }}>{m(p.since)}</Text></Text>
      ) : null}
    </View>
  );
}

// the "Today" card: one line, one sentence, a chevron
function TodayCard({ p }: { p: any }) {
  const m = useMask();
  return (
    <Pressable onPress={() => go(p.to)} accessibilityRole="button" style={[card(), { padding: 16, gap: 6 }]}>
      <Text style={[T.meta, { color: C.gold }]}>{p.label}</Text>
      <Text style={[T.today, { color: C.text }]}>{m(p.line)}</Text>
      <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
        <Text style={[T.body, { color: C.dim, flex: 1 }]}>{m(p.sub)}</Text>
        {p.to ? <Chev /> : null}
      </View>
    </Pressable>
  );
}

// ---------------------------------------------------------------------------------------------------- 2 · summary box (and the sliding cards)
function Spark({ values, tone, w, h = 40 }: { values: number[]; tone?: string; w: number; h?: number }) {
  if (!values || values.length < 2 || w < 20) return <View style={{ height: h }} />;
  const lo = Math.min(...values), hi = Math.max(...values), span = hi - lo || 1;
  const pts = values.map((v, i) => [2 + (i * (w - 8)) / (values.length - 1), 3 + (h - 6) * (1 - (v - lo) / span)]);
  const d = "M" + pts.map((q) => `${q[0].toFixed(1)} ${q[1].toFixed(1)}`).join("L");
  const last = pts[pts.length - 1];
  return (
    <Svg width={w} height={h} accessibilityLabel={`A small chart of ${values.length} closes, ending ${values[values.length - 1] >= values[0] ? "higher" : "lower"}`}>
      <Path d={d} stroke={C.dim} strokeWidth={1.5} fill="none" strokeLinejoin="round" strokeLinecap="round" />
      <Circle cx={last[0]} cy={last[1]} r={3} fill={toneColor(tone) ?? C.text} />
    </Svg>
  );
}
function BoxBody({ b, w }: { b: any; w: number }) {
  const m = useMask();
  return (
    <>
      <Text style={[T.meta, { color: C.dim }]} numberOfLines={1}>{cap(b.label)}</Text>
      <Text style={[T.box, { color: C.text }, String(b.value).length > 8 ? { fontSize: 20 } : null]} numberOfLines={1}>{m(b.value)}</Text>
      {b.spark ? <Spark values={b.spark} tone={b.tone} w={w} /> : null}
      {b.bar ? (
        <View accessibilityLabel={`${Math.round(100 * ((b.bar[0] || 0) + (b.bar[1] || 0)))}% of the account`} style={{ height: 40, justifyContent: "center" }}>
          <View style={{ flexDirection: "row", gap: 2, height: 8, borderRadius: 4, overflow: "hidden", backgroundColor: C.card2, borderWidth: 1, borderColor: C.line }}>
            {(b.bar as number[]).map((x, i) => x > 0 ? <View key={i} style={{ width: `${Math.round(100 * x)}%`, backgroundColor: i === 0 ? C.text : C.faint }} /> : null)}
          </View>
        </View>
      ) : null}
      {b.change ? <Text style={[T.meta, { color: toneColor(b.tone) ?? C.dim }]} numberOfLines={1}>{m(b.change)} <Text style={{ color: C.dim, fontWeight: "500" }}>{b.since || ""}</Text></Text> : null}
      {b.caption ? <Text style={[T.meta, { color: C.dim, fontWeight: "500" }]} numberOfLines={b.spark || b.bar ? 1 : 2} adjustsFontSizeToFit={!!(b.spark || b.bar)} minimumFontScale={0.85}>{m(b.caption)}</Text> : null}
    </>
  );
}
const BOX_H = 158;            // one height for every box in a row, so the two boxes line up and a page fits exactly
function Box({ b, width, tall }: { b: any; width?: number; tall?: boolean }) {
  const [w, setW] = useState(0);
  if (b.pages && b.pages.length > 1 && !width) return <PagedBox b={b} />;
  return (
    <Pressable onPress={b.to ? () => go(b.to) : undefined} accessibilityRole={b.to ? "button" : undefined}
      style={[card(), { padding: 16, gap: 4 }, width ? { width } : { flex: 1, minWidth: 0 }, tall ? { minHeight: BOX_H } : null]}
      onLayout={(e: LayoutChangeEvent) => setW(e.nativeEvent.layout.width - 32)}>
      <BoxBody b={b} w={w} />
    </Pressable>
  );
}
// Madhav, 10 Nov 14:46: "like we use to show banknifty and nift 50 in one box. Stock and option value in second box": one box, its numbers
// swiped up inside it (paging, so it always rests on one); the dots on the right show which, and a tap on a dot switches. The first box nudges
// up once, so the second number is found (the old Today tiles, 4 Nov).
let nudged = false;
function PagedBox({ b }: { b: any }) {
  const pages: any[] = b.pages;
  const [at, setAt] = useState(0);
  const [w, setW] = useState(0);
  const ref = useRef<ScrollView>(null);
  const H = BOX_H - 2;                                   // inside the card's 1 px line
  useEffect(() => {
    if (nudged) return;
    nudged = true;
    let seen = false;
    try { seen = Platform.OS === "web" && window.localStorage.getItem("ananta.tiles.hinted") === "1"; } catch { /* storage blocked */ }
    if (seen) return;
    const a = setTimeout(() => ref.current?.scrollTo({ y: 30, animated: true }), 1100);
    const c = setTimeout(() => ref.current?.scrollTo({ y: 0, animated: true }), 1600);
    try { if (Platform.OS === "web") window.localStorage.setItem("ananta.tiles.hinted", "1"); } catch { /* storage blocked */ }
    return () => { clearTimeout(a); clearTimeout(c); };
  }, []);
  return (
    <View style={[card(), { flex: 1, minWidth: 0, height: BOX_H, overflow: "hidden" }]} onLayout={(e) => setW(e.nativeEvent.layout.width - 40)}>
      <ScrollView ref={ref} style={{ height: H }} pagingEnabled nestedScrollEnabled showsVerticalScrollIndicator={false} scrollEventThrottle={16}
        decelerationRate="fast" snapToInterval={H} snapToAlignment="start"
        onScroll={(e) => { const i = Math.max(0, Math.min(pages.length - 1, Math.round(e.nativeEvent.contentOffset.y / H))); if (i !== at) setAt(i); }}>
        {pages.map((x, i) => (
          <Pressable key={(x.label || "") + i} onPress={x.to ? () => go(x.to) : undefined} accessibilityRole="button"
            accessibilityLabel={`${x.label} ${x.value}${x.change ? ", " + x.change : ""}${x.caption ? ", " + x.caption : ""}. ${i + 1} of ${pages.length}, ${i + 1 < pages.length ? "swipe up for more" : "swipe down for the first"}`}
            style={{ height: H, paddingVertical: 15, paddingLeft: 16, paddingRight: 24, gap: 4 }}>
            <BoxBody b={x} w={w} />
          </Pressable>
        ))}
      </ScrollView>
      <View style={{ position: "absolute", right: 10, top: 0, bottom: 0, justifyContent: "center", gap: 6 }}>
        {pages.map((x, i) => (
          <Pressable key={(x.label || "") + "dot" + i} onPress={() => ref.current?.scrollTo({ y: i * H, animated: true })} hitSlop={10} accessibilityRole="button" accessibilityLabel={`Show ${x.label}`}>
            <View style={{ width: 5, height: i === at ? 16 : 5, borderRadius: 3, backgroundColor: i === at ? C.gold : C.faint, opacity: i === at ? 1 : 0.5 }} />
          </Pressable>
        ))}
      </View>
    </View>
  );
}
function Peek({ p }: { p: any }) {
  const m = useMask();
  return (
    <View style={{ gap: 8 }}>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginRight: -16 }} contentContainerStyle={{ gap: 12, paddingRight: 16 }}>
        {(p.items || []).map((b: any, i: number) => <Box key={b.label + i} b={b} width={150} />)}
      </ScrollView>
      {p.note ? <Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{m(p.note)}</Text> : null}
    </View>
  );
}

// ---------------------------------------------------------------------------------------------------- 3 · row, 4 · section with a chevron
export function Row({ r, last }: { r: any; last?: boolean }) {
  const m = useMask();
  const left = r.icon ? <IconTile name={r.icon} tint={r.tint} /> : r.letter || r.grade ? <Letter ch={r.letter} grade={r.grade} /> : null;
  const body = (
    <>
      {left}
      <View style={{ flex: 1, minWidth: 0 }}>
        {/* flag 533: whole words. The server writes a grey line for two lines; the third is room for a larger text size */}
        <Text style={[T.row, { color: C.text }]} numberOfLines={2}>{m(cap(r.title))}</Text>
        {r.sub ? <Text style={[T.meta, { color: C.dim, fontWeight: "500" }]} numberOfLines={3}>{m(r.sub)}</Text> : null}
      </View>
      {r.chip ? <View style={{ paddingHorizontal: 10, paddingVertical: 4, borderRadius: 999, borderWidth: 1, borderColor: C.line }}><Text style={[T.small, { color: C.dim, fontWeight: "600" }]}>{r.chip}</Text></View> : null}
      {/* 16 Dec 2026 (flag 460; Madhav, 12 Dec): Markets' Indian indices, each row with its level, the day's change and a small line */}
      {Array.isArray(r.spark) && r.spark.length > 1 ? <Spark values={r.spark} tone={r.right_tone} w={64} h={30} /> : null}
      {r.right ? (
        <View style={{ alignItems: "flex-end", minWidth: r.spark ? 92 : undefined }}>
          <Text style={[r.right_tone || /[₹$\d]/.test(r.right) ? T.row : T.meta, { color: (r.right_sub ? undefined : toneColor(r.right_tone)) ?? (/[₹$\d]/.test(r.right) ? C.text : C.dim), ...NUM }]} numberOfLines={1}>{m(r.right)}</Text>
          {r.right_sub ? <Text style={[T.meta, { color: toneColor(r.right_tone) ?? C.dim }]}>{m(r.right_sub)}</Text> : null}
        </View>
      ) : null}
      {r.to && !r.right && !r.chip ? <Chev /> : null}
    </>
  );
  const style = { flexDirection: "row" as const, alignItems: "center" as const, gap: 12, minHeight: 64, paddingVertical: 10, borderBottomWidth: last ? 0 : 1, borderBottomColor: C.line2 };
  return r.to ? <Pressable onPress={() => go(r.to)} accessibilityRole="button" style={style}>{body}</Pressable> : <View style={style}>{body}</View>;
}
function CardRow({ r }: { r: any }) {
  const m = useMask();
  const body = (
    <>
      <IconTile name={r.icon || (r.grade ? "check" : "note")} tint={r.tint || "bronze"} size={52} />
      <View style={{ flex: 1, minWidth: 0, gap: 3 }}>
        <Text style={{ color: C.text, fontSize: 17, lineHeight: 22, fontWeight: "700" }} numberOfLines={2}>{m(cap(r.title))}</Text>
        {r.sub ? <Text style={{ color: C.dim, fontSize: 14, lineHeight: 19 }} numberOfLines={3}>{m(r.sub)}</Text> : null}
        {r.right ? <Text style={[T.meta, { color: toneColor(r.right_tone) ?? C.dim, ...NUM }]} numberOfLines={1}>{m(r.right)}{r.right_sub ? `  ${m(r.right_sub)}` : ""}</Text> : null}
      </View>
      {r.to ? <Chev /> : null}
    </>
  );
  const style = [card(), { flexDirection: "row" as const, alignItems: "center" as const, gap: 14, padding: 16, minHeight: 84 }];
  return r.to ? <Pressable onPress={() => go(r.to)} accessibilityRole="button" style={({ pressed }) => [...style, { opacity: pressed ? 0.85 : 1 }]}>{body}</Pressable> : <View style={style}>{body}</View>;
}
function Section({ p, rows, needs }: { p: any; rows?: any[]; needs?: number }) {
  const m = useMask();
  if (p.sub) p = { ...p, sub: m(p.sub) };              // 24 Dec 2026 (flag 582's picture check): the eye hides an amount in a heading's note too
  const rs = rows ?? p.rows ?? [];
  if (!rs.length) return null;
  const n = needs ?? p.count;
  return (
    <View style={{ gap: 4 }}>
      {p.title ? (
        <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", minHeight: 44 }}>
          {/* 21 Dec 2026 (flag 533; Madhav's photo of "stocks you watch · last 5 sessi", run off the screen): a heading's note goes under it and may wrap */}
          {p.badge && n ? (
            <View style={{ flexDirection: "row", alignItems: "baseline", gap: 8, flexShrink: 1 }}>
              <Text style={[T.section, { color: C.text, flexShrink: 1 }]}>{p.title}</Text><Badge n={n} />
            </View>
          ) : (
            <View style={{ flex: 1, minWidth: 0, paddingTop: p.sub ? 6 : 0, paddingBottom: p.sub ? 6 : 0 }}>
              <Text style={[T.section, { color: C.text }]}>{p.title}</Text>
              {p.sub ? <Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{p.sub}</Text> : null}
            </View>
          )}
          {p.more ? (
            <Pressable onPress={() => go(p.more)} accessibilityRole="button" accessibilityLabel={`All of ${p.title}`} style={{ width: 44, height: 44, alignItems: "flex-end", justifyContent: "center" }}><Chev /></Pressable>
          ) : null}
        </View>
      ) : null}
      {p.style === "cards" ? (
        // 19 Nov 2026 (Madhav, the Apple Developer app): each item its own card, a large icon tile, a bold title and its line under it
        <View style={{ gap: 10 }}>{rs.map((r: any, i: number) => <CardRow key={(r.title || "") + i} r={r} />)}</View>
      ) : (
        <View style={[card(), { paddingHorizontal: 16 }]}>
          {rs.map((r: any, i: number) => <Row key={(r.title || "") + i} r={r} last={i === rs.length - 1} />)}
        </View>
      )}
      {p.foot ? <Text style={[T.meta, { color: C.dim, fontWeight: "500", paddingHorizontal: 4, paddingTop: 6 }]}>{p.foot}</Text> : null}
    </View>
  );
}

// ---------------------------------------------------------------------------------------------------- 5 · chip line
function Chips({ p, on, set, order, setOrder, small }: { p: any; on: string; set: (id: string) => void; order?: string; setOrder?: (id: string) => void; small?: boolean }) {
  const [open, setOpen] = useState(false);
  const sorts: any[] = p.sort || [];
  const cur = sorts.find((s) => s.id === order) || sorts[0];
  return (
    <ScrollView horizontal showsHorizontalScrollIndicator={false} style={{ marginRight: -16 }} contentContainerStyle={{ gap: 8, paddingRight: 16 }}>
      {/* 14 Nov 2026 (Madhav, YouTube's "Recents ⌄"): the order first, as a chip with a down arrow that opens a sheet */}
      {cur ? (
        <Pressable onPress={() => setOpen(true)} accessibilityRole="button" accessibilityLabel={`Order: ${cur.label}. Change the order`}
          style={{ height: 36, paddingLeft: 14, paddingRight: 10, borderRadius: 999, flexDirection: "row", alignItems: "center", gap: 6, borderWidth: 1, borderColor: C.line, backgroundColor: C.card2 }}>
          <Text style={{ color: C.text, fontSize: 14, fontWeight: "600" }}>{cur.label}</Text>
          <ChevDown color={C.text} size={16} />
        </Pressable>
      ) : null}
      {cur ? <ChoiceSheet open={open} close={() => setOpen(false)} choices={sorts} on={cur.id} pick={(id) => setOrder && setOrder(id)} /> : null}
      {(p.items || []).map((c: any) => {
        const sel = c.id === on;
        return (
          <Pressable key={c.id} onPress={() => set(c.id)} accessibilityRole="button" accessibilityState={{ selected: sel }}
            style={{ height: small ? 30 : 36, paddingHorizontal: small ? 12 : 14, borderRadius: 999, justifyContent: "center", borderWidth: 1, borderColor: sel ? C.text : C.line,
                     backgroundColor: sel ? (small ? C.card2 : C.text) : C.card }}>
            <Text style={{ color: sel && !small ? C.bg : C.text, fontSize: small ? 13 : 14, fontWeight: "600" }}>{c.label}{c.count ? ` · ${c.count}` : ""}</Text>
          </Pressable>
        );
      })}
    </ScrollView>
  );
}

// ---------------------------------------------------------------------------------------------------- 6 · tile grid (things not set up yet look quieter)
function Tiles({ p, needs }: { p: any; needs?: any }) {
  const m = useMask();
  const items = (p.items || []).map((x: any) => {
    if (x.t === "needs_tile") return { ...x, value: needs ? needs.list_value : "—" };
    if (x.t === "push_tile") return needs && !needs.push?.on ? { ...x, value: "Not set up yet", quiet: true, to: needs.push?.to } : { ...x, value: needs ? "On" : "—" };
    return x;
  });
  return (
    <View style={{ gap: 4 }}>
      {p.title ? <Text style={[T.section, { color: C.text, paddingTop: 8, paddingBottom: 8 }]}>{p.title}</Text> : null}
      <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 12 }}>
        {items.map((x: any) => (
          <Pressable key={x.label} onPress={() => go(x.to)} accessibilityRole="button" accessibilityLabel={`${x.label}${x.value ? ", " + x.value : ""}`}
            style={[{ width: "31%", flexGrow: 1, minHeight: 120, gap: 8, padding: 12, borderRadius: 20, justifyContent: "space-between" },
              x.quiet ? { borderWidth: 1, borderStyle: "dashed", borderColor: C.faint } : { backgroundColor: C.card, borderWidth: 1, borderColor: C.line }]}>
            <View>
              {x.quiet ? (
                <View style={{ width: 36, height: 36, borderRadius: 10, borderWidth: 1, borderColor: C.faint, alignItems: "center", justifyContent: "center" }}>
                  <Icon name={x.icon} size={20} />
                  <View style={{ position: "absolute", right: -7, bottom: -7, width: 18, height: 18, borderRadius: 9, backgroundColor: C.text, alignItems: "center", justifyContent: "center" }}><Icon name="plus" size={12} color={C.bg} stroke={3} /></View>
                </View>
              ) : hasArt(x.icon) ? <TileArt name={x.icon} size={36} /> : <IconTile name={x.icon} tint={x.tint} size={36} />}
            </View>
            <View>
              <Text style={[T.meta, { color: C.text }]} numberOfLines={2}>{x.label}</Text>
              {x.value ? <Text style={[T.small, { color: C.dim }]} numberOfLines={2}>{m(x.value)}</Text> : null}
            </View>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

// ---------------------------------------------------------------------------------------------------- 7 · information page pieces, 8 · receipt
function Pill({ p }: { p: any }) {
  const m = useMask();
  const fg = toneColor(p.tone) ?? C.text;
  return (
    <View style={{ alignSelf: "flex-start", flexDirection: "row", alignItems: "center", gap: 6, height: 28, paddingHorizontal: 12, borderRadius: 999,
      backgroundColor: p.tone === "warn" ? C.warnSoft : p.tone === "good" ? C.goodSoft : p.tone === "bad" ? C.badSoft : C.card2 }}>
      {p.icon ? <Icon name={p.icon} size={14} color={fg} stroke={2.2} /> : null}
      <Text style={[T.meta, { color: fg }]}>{m(p.text)}</Text>
    </View>
  );
}
function Points({ p }: { p: any }) {
  const m = useMask();
  return (
    <View style={{ gap: 12 }}>
      {p.title ? <Text style={[T.section, { color: C.text }]}>{p.title}</Text> : null}
      {(p.items || []).map((x: any, i: number) => (
        <View key={i} style={{ flexDirection: "row", gap: 12, alignItems: "flex-start" }}>
          <Icon name={x.icon || (x.tone === "bad" ? "down" : x.tone === "good" ? "up" : "check")} color={toneColor(x.tone) ?? C.dim} />
          <Text style={[T.body, { color: C.text, flex: 1 }]}>{m(x.text)}</Text>
        </View>
      ))}
    </View>
  );
}
// 16 Dec 2026 (flag 460; Madhav, 12 Dec, Wealthsimple's Solana page): "cols": 2 draws the numbers in two columns, each a small grey name over
// its value, two to a line. An older service sends no cols and gets the one list, as before.
function KV2({ p }: { p: any }) {
  const m = useMask();
  const rs: any[] = p.rows || [];
  const pairs: any[][] = [];
  for (let i = 0; i < rs.length; i += 2) pairs.push(rs.slice(i, i + 2));
  // flag 533: a label may take two lines; its cell's label grows and an empty line stands in for a missing third one, so the two numbers stay in line
  const cell = (r: any, third: boolean) => (
    <View style={{ flex: 1, minWidth: 0, gap: 2 }} accessibilityLabel={`${r.k}: ${r.v}${r.v_sub ? ", " + r.v_sub : ""}`}>
      <Text style={[T.meta, { color: C.dim, fontWeight: "500", flexGrow: 1 }]} numberOfLines={2}>{cap(r.k)}</Text>
      <Text style={{ fontSize: 16, fontWeight: "600", color: toneColor(r.tone) ?? C.text, ...NUM }} numberOfLines={1} adjustsFontSizeToFit>{m(r.v)}</Text>
      {third ? <Text style={[T.small, { color: C.dim }]} numberOfLines={1}>{r.v_sub ? m(r.v_sub) : " "}</Text> : null}
    </View>
  );
  return (
    <View style={{ gap: 4 }}>
      {p.title ? <Text style={[T.section, { color: C.text, minHeight: 32 }]}>{p.title}</Text> : null}
      <View style={[card(), { paddingHorizontal: 16 }]}>
        {pairs.map((two, i) => (
          <View key={i} style={{ flexDirection: "row", gap: 16, paddingVertical: 14, borderBottomWidth: i === pairs.length - 1 ? 0 : 1, borderBottomColor: C.line2 }}>
            {cell(two[0], two.some((x) => x.v_sub))}
            {two[1] ? cell(two[1], two.some((x) => x.v_sub)) : <View style={{ flex: 1 }} />}
          </View>
        ))}
      </View>
      {p.foot ? <Text style={[T.meta, { color: C.dim, fontWeight: "500", paddingHorizontal: 4, paddingTop: 6 }]}>{p.foot}</Text> : null}
    </View>
  );
}
function KV({ p }: { p: any }) {
  const m = useMask();
  if (p.cols === 2) return <KV2 p={p} />;
  return (
    <View style={{ gap: 4 }}>
      {p.title ? <Text style={[T.section, { color: C.text, minHeight: 32 }]}>{p.title}</Text> : null}
      <View style={[card(), { paddingHorizontal: 16 }]}>
        {(p.rows || []).map((r: any, i: number) => (
          <View key={r.k + i} style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12, minHeight: r.k_sub || r.v_sub ? 60 : 50,
            borderBottomWidth: i === p.rows.length - 1 ? 0 : 1, borderBottomColor: C.line2 }}>
            <View style={{ flexShrink: 1 }}>
              <Text style={[r.bold ? { fontSize: 16, fontWeight: "700" } : T.body, { color: r.bold ? C.text : C.dim }]}>{r.k}</Text>
              {r.k_sub ? <Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{m(r.k_sub)}</Text> : null}
            </View>
            <View style={{ alignItems: "flex-end", flexShrink: 1 }}>
              <Text style={[{ fontSize: r.bold ? 16 : 15, fontWeight: r.bold ? "700" : "600", ...NUM }, { color: toneColor(r.tone) ?? C.text, textAlign: "right" }]}>{m(r.v)}</Text>
              {r.v_sub ? <Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{m(r.v_sub)}</Text> : null}
            </View>
          </View>
        ))}
      </View>
      {p.foot ? <Text style={[T.meta, { color: C.dim, fontWeight: "500", paddingHorizontal: 4, paddingTop: 6 }]}>{p.foot}</Text> : null}
    </View>
  );
}
function Bars({ p }: { p: any }) {
  const m = useMask();
  return (
    <View style={[card(), { padding: 16, gap: 18 }]}>
      {p.title ? <Text style={[T.section, { color: C.text }]}>{p.title}</Text> : null}
      {(p.items || []).map((b: any) => {
        const f = Math.max(0, Math.min(1, (b.done || 0) / (b.need || 1)));
        return (
          <View key={b.name} style={{ gap: 8 }}>
            <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "baseline", gap: 12 }}>
              <Text style={[T.row, { color: C.text, flexShrink: 1 }]}>{b.name}</Text>
              <Text style={[T.meta, { color: C.dim, fontWeight: "500", ...NUM }]}>{m(b.right)}</Text>
            </View>
            <View accessibilityLabel={`${b.done} of ${b.need}`} style={{ height: 6, borderRadius: 3, backgroundColor: C.card2 }}>
              {f > 0 ? <View style={{ width: `${Math.round(100 * f)}%`, height: 6, borderRadius: 3, backgroundColor: C.text }} /> : null}
            </View>
            {b.note ? <Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{m(b.note)}</Text> : null}
          </View>
        );
      })}
    </View>
  );
}
function Split({ p }: { p: any }) {
  const m = useMask();
  const shade = (s: string) => (s === "ink" ? C.text : s === "dim" ? C.faint : C.card2);
  return (
    <View style={{ gap: 4 }}>
      {p.title ? <Text style={[T.section, { color: C.text, minHeight: 32 }]}>{p.title}</Text> : null}
      <View style={[card(), { paddingHorizontal: 16, paddingTop: 16 }]}>
        <View style={{ flexDirection: "row", gap: 2, height: 10, borderRadius: 5, overflow: "hidden", marginBottom: 8 }}>
          {(p.parts || []).map((x: any, i: number) => <View key={i} style={{ width: `${Math.round(100 * x.share)}%`, backgroundColor: shade(x.shade) }} />)}
        </View>
        {(p.parts || []).map((x: any, i: number) => (
          <View key={x.label} style={{ flexDirection: "row", alignItems: "center", gap: 10, minHeight: 48, borderBottomWidth: i === p.parts.length - 1 ? 0 : 1, borderBottomColor: C.line2 }}>
            <View style={{ width: 10, height: 10, borderRadius: 3, backgroundColor: shade(x.shade), borderWidth: x.shade === "faint" ? 1 : 0, borderColor: C.faint }} />
            <Text style={[T.body, { color: C.text, flex: 1 }]}>{x.label}</Text>
            <Text style={[T.row, { color: C.text, ...NUM }]}>{m(x.value)}</Text>
          </View>
        ))}
      </View>
    </View>
  );
}
// Before and after (11 Nov 2026: "simple points, graphs or any other structures"): what a screen or a number said, and what it says now.
function BeforeAfter({ p }: { p: any }) {
  const m = useMask();
  const rows: any[] = p.rows || [];
  if (!rows.length) return null;
  return (
    <View style={{ gap: 4 }}>
      {p.title ? <Text style={[T.section, { color: C.text, minHeight: 32 }]}>{p.title}</Text> : null}
      <View style={[card(), { paddingHorizontal: 14, paddingVertical: 2 }]}>
        {rows.map((r: any, i: number) => (
          <View key={i} accessibilityLabel={`${r.label ? r.label + ": " : ""}before, ${r.before}; after, ${r.after}`}
            style={{ paddingVertical: 12, gap: 8, borderBottomWidth: i === rows.length - 1 ? 0 : 1, borderBottomColor: C.line2 }}>
            {r.label ? <Text style={[T.meta, { color: C.dim }]}>{r.label}</Text> : null}
            <View style={{ flexDirection: "row", alignItems: "stretch", gap: 6 }}>
              <View style={{ flex: 1, paddingVertical: 10, paddingHorizontal: 12, borderRadius: 12, backgroundColor: C.card2, gap: 2 }}>
                <Text style={[T.small, { color: C.dim }]}>Before</Text>
                <Text style={[T.body, { color: C.dim, ...NUM }]}>{m(r.before)}</Text>
              </View>
              <View style={{ justifyContent: "center" }}><Icon name="arrow" size={18} color={C.faint} /></View>
              <View style={{ flex: 1, paddingVertical: 10, paddingHorizontal: 12, borderRadius: 12, backgroundColor: C.bronzeTint, gap: 2 }}>
                <Text style={[T.small, { color: C.gold }]}>After</Text>
                <Text style={[T.body, { color: C.text, fontWeight: "600", ...NUM }]}>{m(r.after)}</Text>
              </View>
            </View>
          </View>
        ))}
      </View>
    </View>
  );
}
function Chart({ p }: { p: any }) {
  const m = useMask();
  const [w, setW] = useState(0);
  const h = 138;
  const all = (p.lines || []).flatMap((l: any) => l.values || []).concat(p.baseline != null ? [p.baseline] : []);
  const lo = Math.min(...all), hi = Math.max(...all), span = hi - lo || 1;
  const col = (c?: string) => (c === "bronze" ? C.gold : c === "dim" ? C.faint : C.text);
  const pts = (v: number[]) => v.map((x, i) => [2 + (i * (w - 6)) / Math.max(1, v.length - 1), 6 + (h - 12) * (1 - (x - lo) / span)]);
  const line = (q: number[][]) => q.map((x, i) => `${i ? "L" : "M"}${x[0].toFixed(1)} ${x[1].toFixed(1)}`).join("");
  return (
    <View style={[card(), { padding: 16, gap: 10 }]} onLayout={(e) => setW(e.nativeEvent.layout.width - 32)}>
      {w > 20 ? (
        <Svg width={w} height={h} accessibilityLabel={p.label}>
          {p.baseline != null ? <Path d={`M0 ${(6 + (h - 12) * (1 - (p.baseline - lo) / span)).toFixed(1)}H${w}`} stroke={C.line} strokeDasharray="2 4" /> : null}
          {(p.lines || []).map((l: any, i: number) => {
            const q = pts(l.values || []);
            const cut = l.last_dash ? q.length - l.last_dash : q.length;
            const dash = l.style === "dash" ? "5 4" : l.style === "dot" ? "1 5" : undefined;
            const end = q[q.length - 1];
            return (
              <G key={i}>
                <Path d={line(q.slice(0, cut))} stroke={col(l.color)} strokeWidth={l.style === "main" ? 2 : 1.5} strokeDasharray={dash} fill="none" strokeLinejoin="round" strokeLinecap="round" />
                {l.last_dash ? <Path d={line(q.slice(cut - 1))} stroke={col(l.color)} strokeWidth={2} strokeDasharray="3 4" fill="none" /> : null}
                {l.style === "main" && end ? <Circle cx={end[0]} cy={end[1]} r={4} fill={col(l.color)} stroke={C.card} strokeWidth={2} /> : null}
              </G>
            );
          })}
        </Svg>
      ) : <View style={{ height: h }} />}
      {p.left || p.right ? <View style={{ flexDirection: "row", justifyContent: "space-between" }}><Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{m(p.left)}</Text><Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{m(p.right)}</Text></View> : null}
      {p.legend ? (
        <View style={{ flexDirection: "row", flexWrap: "wrap", gap: 14 }}>
          {p.legend.map((l: any) => (
            <View key={l.label} style={{ flexDirection: "row", alignItems: "center", gap: 6 }}>
              <View style={{ width: 14, height: 0, borderTopWidth: 2, borderStyle: l.style === "main" ? "solid" : l.style === "dot" ? "dotted" : "dashed", borderColor: col(l.color) }} />
              <Text style={[T.meta, { color: l.style === "main" ? C.text : C.dim }]}>{l.label}</Text>
            </View>
          ))}
        </View>
      ) : null}
      {p.caption ? <Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{m(p.caption)}</Text> : null}
    </View>
  );
}
// ---------------------------------------------------------------------------------------------------- 13 · price chart with ranges and timeframes
// Madhav, 10 Nov 2026 19:09: "the 4 objects in 2 boxes from home tab has to show their respective charts ... with more filters like
// 1D,5D,1M,3M,6M and timeframes of 5M,15M,30M,1H,4H,1D". The server says what fits (jarvis/chartkit.py: 4 to 300 candles a chart); this
// draws candles or a line, the two rows of chips, and a finger on the chart reads one candle.
const DAYS3 = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const MON3 = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const TFW: Record<string, string> = { "5M": "5-minute", "15M": "15-minute", "30M": "30-minute", "1H": "Hourly", "4H": "4-hour", "1D": "Daily" };
function group(n: number, dp: number, indian: boolean) {
  const [i, f] = Math.abs(n).toFixed(dp).split(".");
  const g = indian && i.length > 3 ? i.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",") + "," + i.slice(-3) : i.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  return f ? `${g}.${f}` : g;
}
export function fmtAmount(v: number | null | undefined, ccy: string, signed = false) {
  if (v == null || !isFinite(v)) return "—";
  const sign = v < 0 ? "−" : signed && v > 0 ? "+" : "";
  if (ccy === "%") return `${sign}${Math.abs(v).toFixed(2)}%`;
  const dp = ccy === "₹" ? 0 : ccy === "C$" ? 2 : ccy === "$" ? (Math.abs(v) >= 1000 ? 0 : 2) : 2;
  return `${sign}${ccy}${group(v, dp, ccy === "₹")}`;
}
function tLabel(t: number, tz: number, intraday: boolean, withDay: boolean) {
  // 12 Nov 2026 (audit repair 3, G-28): a daily bar that opens at 00:00 UTC (crypto's) is that UTC day's candle; shifted by Toronto's
  // offset, the 10 Nov candle was named Mon 9 Nov. Intraday times, and daily bars that open at another hour (India's), keep the shift.
  const d = new Date((t + (!intraday && t % 86400 === 0 ? 0 : tz * 60)) * 1000);
  const day = `${DAYS3[d.getUTCDay()]} ${d.getUTCDate()} ${MON3[d.getUTCMonth()]}`;
  if (!intraday) return day;
  const hm = `${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")}`;
  return withDay ? `${day}, ${hm}` : hm;
}
const yearOf = (t: number, tz: number, intraday: boolean) => new Date((t + (!intraday && t % 86400 === 0 ? 0 : tz * 60)) * 1000).getUTCFullYear();
function ChipRow({ items, on, set, label }: { items: { id: string; ok?: boolean; text?: string }[]; on?: string; set: (id: string) => void; label: string }) {
  return (
    <View accessibilityLabel={label} style={{ flexDirection: "row", gap: 6 }}>
      {items.map((x) => {
        const sel = x.id === on, ok = x.ok !== false;
        return (
          <Pressable key={x.id} disabled={!ok} onPress={() => set(x.id)} accessibilityRole="button" accessibilityState={{ selected: sel, disabled: !ok }}
            accessibilityLabel={`${label} ${x.text ?? x.id}${ok ? "" : ", not offered for this range"}`}
            style={{ flex: 1, height: 32, borderRadius: 10, alignItems: "center", justifyContent: "center", backgroundColor: sel ? C.text : "transparent",
              borderWidth: sel ? 0 : 1, borderColor: C.line, opacity: ok ? 1 : 0.35 }}>
            <Text style={[T.small, { color: sel ? C.bg : C.text, fontWeight: "700" }]}>{x.text ?? x.id}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}
function PriceChart({ p, toHero }: { p: any; toHero?: boolean }) {
  const [rng, setRng] = useState<string>(p.range ?? "");
  const [tf, setTf] = useState<string>(p.tf ?? "");
  const [mode, setMode] = useState<"candles" | "line">("candles");
  const { data: d, err, loading } = useData<any>(`/v3/candles/${encodeURIComponent(p.sym)}?range=${rng}&tf=${tf}`, rng === "" || rng === "1D" ? 60000 : 300000);
  const [w, setW] = useState(0);
  const [at, setAt] = useState<number | null>(null);
  const [hidden] = useHidden();
  const H = 190;
  const bars: number[][] = d?.bars ?? [];
  const ccy: string = d?.ccy ?? "";
  const veil = hidden && (ccy === "₹" || ccy === "C$");
  const fmt = (v: number, signed = false) => (veil ? `${ccy}••••` : fmtAmount(v, ccy, signed));
  const isLine = d?.kind === "line" || mode === "line";
  const n = bars.length;
  // 16 Dec 2026 (flag 460; Wealthsimple's asset page): a dashed line at the range's starting price; sent from 19 Dec as "first" with since_words
  const base: number | null = d?.since_words && typeof d?.first === "number" && n ? d.first : null;
  const shown = !!(toHero && d?.since_words);            // the price above says the range's change, so the chart's own line does not repeat it
  useEffect(() => {
    if (!toHero || !p.sym) return;
    if (d?.since_words && typeof d?.change === "number") setRangeChange(p.sym, { change: d.change, pct: typeof d.change_pct === "number" ? d.change_pct : null, words: d.since_words, ccy: d.ccy ?? "" });
  }, [d, toHero, p.sym]);
  useEffect(() => () => { if (toHero && p.sym) setRangeChange(p.sym, null); }, []);   // closed: the next opening starts from the day's change
  const lo = n ? Math.min(...bars.map((b) => (isLine ? b[4] : b[3])), ...(base != null ? [base] : [])) : 0;
  const hi = n ? Math.max(...bars.map((b) => (isLine ? b[4] : b[2])), ...(base != null ? [base] : [])) : 1;
  const pad = (hi - lo) * 0.08 || Math.abs(hi) * 0.01 || 1;
  const y0 = lo - pad, y1 = hi + pad;
  const Y = (v: number) => 4 + (H - 8) * (1 - (v - y0) / (y1 - y0));
  const step = n ? w / n : 1;
  const X = (i: number) => step * (i + 0.5);
  const cw = Math.max(1, Math.min(9, step * 0.62));
  const pick = (x: number) => (n ? Math.max(0, Math.min(n - 1, Math.floor(x / step))) : null);
  const cur = at != null && bars[at] ? bars[at] : null;
  const tz = d?.tz_min ?? 0, intra = !!d?.intraday;
  const chg = d?.change, pct = d?.change_pct;
  const tone = chg == null || d?.neutral ? undefined : chg > 0 ? "good" : chg < 0 ? "bad" : undefined;
  const ranges: string[] = d?.ranges ?? (p.kind === "line" ? [] : ["1D", "5D", "1M", "3M", "6M"]);
  const tfs: { id: string; ok: boolean }[] = d?.tfs ?? [];
  const head = d ? `${d.name} · ${d.kind === "line" ? (d.fell_back ? "daily closes" : `one point a ${d.market === "india" ? "session" : "night"}`) : `${TFW[d.tf] ?? d.tf} ${mode === "line" ? "closes" : "candles"}`}` : p.name;
  return (
    <View style={[card(), { padding: 16, gap: 12 }]}>
      <View style={{ flexDirection: "row", alignItems: "flex-start", justifyContent: "space-between", gap: 12, minHeight: 40 }}>
        <View style={{ flex: 1, minWidth: 0 }}>
          <Text style={[T.meta, { color: C.dim }]} numberOfLines={1}>{cur ? tLabel(cur[0], tz, intra, true) : head}</Text>
          {cur ? (
            <Text style={[T.row, { color: C.text, ...NUM }]} numberOfLines={1} adjustsFontSizeToFit>
              {isLine ? fmt(cur[4]) : `O ${fmt(cur[1])}  H ${fmt(cur[2])}  L ${fmt(cur[3])}  C ${fmt(cur[4])}`}
            </Text>
          ) : d && chg != null && !shown ? (
            <Text style={[T.row, { color: toneColor(tone) ?? C.text, ...NUM }]} numberOfLines={1}>
              {ccy === "%" ? fmtAmount(chg, "%", true) : fmt(chg, true)}{pct != null && ccy !== "%" ? ` (${fmtAmount(pct, "%", true)})` : ""}{" "}
              <Text style={{ color: C.dim, fontWeight: "500" }}>{d.over}</Text>
            </Text>
          ) : null}
        </View>
        {d?.kind === "candles" ? (
          <Pressable onPress={() => setMode(mode === "line" ? "candles" : "line")} accessibilityRole="button" accessibilityLabel={mode === "line" ? "Show candles" : "Show a line"}
            style={{ height: 32, paddingHorizontal: 12, borderRadius: 10, borderWidth: 1, borderColor: C.line, alignItems: "center", justifyContent: "center" }}>
            <Text style={[T.small, { color: C.text, fontWeight: "700" }]}>{mode === "line" ? "Candles" : "Line"}</Text>
          </Pressable>
        ) : null}
      </View>
      <View style={{ height: H }} onLayout={(e: LayoutChangeEvent) => setW(e.nativeEvent.layout.width)}
        onStartShouldSetResponder={() => n > 0} onMoveShouldSetResponder={() => n > 0}
        onResponderGrant={(e) => setAt(pick(e.nativeEvent.locationX))} onResponderMove={(e) => setAt(pick(e.nativeEvent.locationX))}
        onResponderRelease={() => setAt(null)} onResponderTerminate={() => setAt(null)}
        accessibilityLabel={d && n ? `${head}: from ${fmt(bars[0][isLine ? 4 : 1])} to ${fmt(bars[n - 1][4])}, high ${fmt(hi)}, low ${fmt(lo)}` : "Chart"}>
        {w > 20 && n ? (
          <Svg width={w} height={H} pointerEvents="none">
            {base != null ? <Path d={`M0 ${Y(base).toFixed(1)}H${w}`} stroke={C.dim} strokeWidth={1} strokeDasharray="3 4" />
              : d.kind === "line" ? <Path d={`M0 ${Y(bars[0][4]).toFixed(1)}H${w}`} stroke={C.line} strokeDasharray="2 4" /> : null}
            {isLine ? (
              <Path d={bars.map((b, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(b[4]).toFixed(1)}`).join("")} stroke={C.gold} strokeWidth={2} fill="none" strokeLinejoin="round" strokeLinecap="round" />
            ) : bars.map((b, i) => {
              const col = b[4] >= b[1] ? C.good : C.bad;
              const top = Y(Math.max(b[1], b[4])), bot = Y(Math.min(b[1], b[4]));
              return (
                <G key={i}>
                  <Path d={`M${X(i).toFixed(1)} ${Y(b[2]).toFixed(1)}V${Y(b[3]).toFixed(1)}`} stroke={col} strokeWidth={1} />
                  <Rect x={X(i) - cw / 2} y={top} width={cw} height={Math.max(1, bot - top)} fill={col} />
                </G>
              );
            })}
            {isLine && n <= 40 ? bars.map((b, i) => <Circle key={i} cx={X(i)} cy={Y(b[4])} r={2.5} fill={C.gold} />) : null}
            {cur ? <Path d={`M${X(at as number).toFixed(1)} 0V${H}`} stroke={C.dim} strokeWidth={1} strokeDasharray="3 3" /> : null}
            {cur ? <Circle cx={X(at as number)} cy={Y(cur[4])} r={4} fill={C.text} stroke={C.card} strokeWidth={2} /> : null}
          </Svg>
        ) : (
          <View style={{ flex: 1, alignItems: "center", justifyContent: "center", paddingHorizontal: 12 }}>
            <Text style={[T.meta, { color: C.dim, fontWeight: "500", textAlign: "center" }]}>{err ? err : loading ? "Loading the chart…" : d?.fell_back || "Nothing to draw yet."}</Text>
          </View>
        )}
        {w > 20 && n ? <Text pointerEvents="none" style={[T.small, { position: "absolute", left: 0, top: 0, color: C.dim, ...NUM }]}>{fmt(hi)}</Text> : null}
        {w > 20 && n ? <Text pointerEvents="none" style={[T.small, { position: "absolute", left: 0, bottom: 0, color: C.dim, ...NUM }]}>{fmt(lo)}</Text> : null}
      </View>
      {n ? (
        <View style={{ flexDirection: "row", justifyContent: "space-between" }}>
          {/* 16 Dec 2026 (flag 460): over a year or five the two ends say their year, or "Fri 12 Dec" to "Mon 14 Dec" reads as two days */}
          <Text style={[T.small, { color: C.dim }]}>{tLabel(bars[0][0], tz, intra, d.range !== "1D")}{d.range === "1Y" || d.range === "5Y" ? ` ${yearOf(bars[0][0], tz, intra)}` : ""}</Text>
          <Text style={[T.small, { color: C.dim }]}>{tLabel(bars[n - 1][0], tz, intra, d.range !== "1D")}{d.range === "1Y" || d.range === "5Y" ? ` ${yearOf(bars[n - 1][0], tz, intra)}` : ""}</Text>
        </View>
      ) : null}
      {ranges.length > 1 ? <ChipRow label="Range" items={ranges.map((r) => ({ id: r, text: r === "ALL" ? "All" : r }))} on={d?.range ?? rng} set={(r) => { setAt(null); setRng(r); }} /> : null}
      {d?.kind === "candles" && tfs.length ? <ChipRow label="Candle" items={tfs.map((x) => ({ id: x.id, ok: x.ok }))} on={d?.tf ?? tf} set={(x) => { setAt(null); setTf(x); }} /> : null}
      {d?.fell_back && n ? <Text style={[T.meta, { color: C.warn, fontWeight: "500" }]}>{d.fell_back}</Text> : null}
      {d?.note ? <Text style={[T.small, { color: C.dim }]}>{d.note}</Text> : null}
    </View>
  );
}
function Counts({ p }: { p: any }) {
  return (
    <Pressable onPress={() => go(p.to)} accessibilityRole="button" style={[card(), { padding: 16, gap: 12 }]}>
      <View style={{ flexDirection: "row", justifyContent: "space-between", alignItems: "center" }}><Text style={[T.row, { color: C.text }]}>{p.title}</Text><Chev /></View>
      <View style={{ flexDirection: "row", gap: 8 }}>
        {(p.items || []).map((x: any) => (
          <View key={x.label} style={{ flex: 1 }}>
            <Text style={{ fontSize: 20, lineHeight: 26, fontWeight: "700", color: x.accent ? C.gold : C.text, ...NUM }}>{x.n}</Text>
            <Text style={[T.small, { color: C.dim }]}>{x.label}</Text>
          </View>
        ))}
      </View>
    </Pressable>
  );
}

// ---------------------------------------------------------------------------------------------------- 9 · notice card (closable; this device remembers)
const DKEY = "ananta_notices_closed";
let closed: string[] | null = null;
const closedSubs = new Set<(v: string[]) => void>();
export function closeNotice(id: string) {
  closed = [...(closed ?? []), id].slice(-80);
  closedSubs.forEach((f) => f(closed!));
  SecureStore.setItemAsync(DKEY, JSON.stringify(closed)).catch(() => {});
}
function useClosed(): [string[], (id: string) => void] {
  const [v, setV] = useState<string[]>(closed ?? []);
  useEffect(() => {
    closedSubs.add(setV);
    if (!closed) SecureStore.getItemAsync(DKEY).then((s) => { closed = s ? JSON.parse(s) : []; setV(closed!); }).catch(() => { closed = []; });
    return () => { closedSubs.delete(setV); };
  }, []);
  return [v, closeNotice];
}
function Notices({ p }: { p: any }) {
  const [gone, close] = useClosed();
  const items = (p.items || []).filter((n: any) => !gone.includes(n.id));
  if (!items.length) return null;
  return (
    <View style={{ gap: 8, marginTop: 4 }}>
      {/* 14 Nov 2026 (Madhav: "aren't these notifications? ... we need a box for it"): a titled section */}
      {p.title ? <Text accessibilityRole="header" style={[T.section, { color: C.text, paddingTop: 4, paddingBottom: 4 }]}>{p.title}</Text> : null}
      {items.map((n: any) => (
        <View key={n.id} style={{ flexDirection: "row", alignItems: "center", gap: 8, paddingLeft: 16, paddingRight: 6, paddingVertical: 6, borderRadius: 16, backgroundColor: C.card, borderWidth: 1, borderColor: C.line }}>
          <Pressable onPress={() => go(n.to)} accessibilityRole="button" style={{ flex: 1, minHeight: 32, justifyContent: "center" }}>
            <View style={{ flexDirection: "row", alignItems: "center", gap: 10 }}>
              <Icon name="info" size={18} color={C.gold} />
              <Text style={{ flex: 1, color: C.text, fontSize: 14, lineHeight: 20, fontWeight: "500" }}>{n.line}</Text>
              {n.to ? <Icon name="chev" size={18} /> : null}
            </View>
          </Pressable>
          <Pressable onPress={() => close(n.id)} accessibilityRole="button" accessibilityLabel="Close this notice" style={{ width: 44, height: 44, alignItems: "center", justifyContent: "center" }}>
            <Icon name="close" size={18} />
          </Pressable>
        </View>
      ))}
    </View>
  );
}

// ---------------------------------------------------------------------------------------------------- 11 · bottom sheet (one thing at a time)
let sheet: any = null;
const sheetSubs = new Set<() => void>();
// 24 Dec 2026 (flag 582; Madhav: "There is no way back from that trade page, I can either close it or minimise it"): a sheet page opened from
// another sheet page that is up keeps the one it came from (src/sheettrail.ts), so it can go back to it; closing the sheet lets the trail go.
export function openSheet(s: any) { sheet = opened(sheet, s); sheetSubs.forEach((f) => f()); }
export function closeSheet() { if (sheet) { sheet = null; sheetSubs.forEach((f) => f()); } }
export function backSheet(): boolean { const b = trailBack(sheet); if (!b) return false; sheet = b; sheetSubs.forEach((f) => f()); return true; }
function minimiseSheet(v: boolean) { if (sheet && !!sheet.mini !== v) { sheet.mini = v; sheetSubs.forEach((f) => f()); } }   // 10 Dec 2026: the small bar above the tabs
export function SheetHost() {
  const [, bump] = useState(0);
  useEffect(() => { const f = () => bump((n) => n + 1); sheetSubs.add(f); return () => { sheetSubs.delete(f); }; }, []);
  if (!sheet) return null;
  const s = sheet;
  if (s.place || s.page) return <PlaceSheet key={s.place || s.key} name={s.place} page={s.page} peek={s.peek} full={!!s.full} mini={!!s.mini} />;
  return <ItemSheet key={String(s.key || s.title || "")} s={s} />;
}

// Madhav, 10 Nov 22:12: a number on Home opens in a sheet over the screen, "up to 75-80% of screen ... easy to close or swipe down to
// continue using in the same screen"; 22:23: Markets' boxes too, and "make sure the design of those sheets looks premium and feel premium".
// The screen behind steps back (as the iPhone's own sheets do) while the sheet springs up. It follows the finger, gives a little at the top,
// ticks as it passes the point where letting go closes it, and closes on a swipe or a fling down, a pull down past the top of its page
// (iPhone), a tap on the dimmed screen, the X, or Escape on the web. The box's number shows at once while the page loads; a page seen
// before opens from memory. It draws the same place as its page (/v3/place/<name>); Ask, a tab or "Show the portfolio" close it.
const NATIVE = Platform.OS !== "web";
const SHEET_Y = new Animated.Value(1);                 // 0: the sheet is up; 1: it is gone. The sheet, the dim and the screen behind follow it.
const SHEET_CACHE = new Map<string, any>();
const LIFT = 48;                                       // the sheet runs on below the screen, so a spring's overshoot never shows a gap
const ROUND = () => ({ width: 36, height: 36, borderRadius: 18, alignItems: "center" as const, justifyContent: "center" as const, backgroundColor: C.card2 });
const OPEN = { stiffness: 240, damping: 26, mass: 1 };
const BACK = { stiffness: 280, damping: 26, mass: 1 };
const SLIDE = { stiffness: 300, damping: 34, mass: 1, overshootClamping: true };   // a sheet page sliding in from the page before it, or back (flag 582)

// The screen behind a tall sheet: it steps back a little, with rounded corners, on black.
export function SheetStage({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  useEffect(() => { const f = () => setOpen(!!(sheet && (sheet.place || sheet.page) && !sheet.mini)); sheetSubs.add(f); return () => { sheetSubs.delete(f); }; }, []);
  const scale = SHEET_Y.interpolate({ inputRange: [0, 1], outputRange: [0.94, 1], extrapolate: "clamp" });
  return (
    <View style={{ flex: 1, backgroundColor: open ? "#000" : C.bg }}>
      <Animated.View style={[{ flex: 1, backgroundColor: C.bg, transform: [{ scale }] }, open ? { borderRadius: 22, overflow: "hidden" } : null]}>{children}</Animated.View>
    </View>
  );
}

function Shimmer({ h }: { h: number }) {
  const o = useRef(new Animated.Value(0.45)).current;
  useEffect(() => {
    const loop = Animated.loop(Animated.sequence([Animated.timing(o, { toValue: 0.8, duration: 700, useNativeDriver: NATIVE }),
                                                  Animated.timing(o, { toValue: 0.45, duration: 700, useNativeDriver: NATIVE })]));
    loop.start();
    return () => loop.stop();
  }, []);
  return <Animated.View style={[card(), { height: h, opacity: o }]} />;
}

function Fade() {
  return (
    <View pointerEvents="none" style={{ position: "absolute", left: 0, right: 0, top: -28, height: 28 }}>
      <Svg width="100%" height={28}>
        <Defs><LinearGradient id="sheetFade" x1="0" y1="0" x2="0" y2="1"><Stop offset="0" stopColor={C.bg} stopOpacity={0} /><Stop offset="1" stopColor={C.bg} stopOpacity={1} /></LinearGradient></Defs>
        <Rect x="0" y="0" width="100%" height={28} fill="url(#sheetFade)" />
      </Svg>
    </View>
  );
}

// 10 Dec 2026 (build 26, flag 440; Madhav: "Yes please add and do necessary changes"): a stock or index page opens at full height, the
// screen behind still stepping back and the same swipe down closing it; the quick numbers (Home's boxes) keep the 75-80% sheet of 10 Nov.
// 10 Dec 2026 (build 28; Madhav, with Wealthsimple's Solana sheet and Claude's View usage sheet: "I should be able to drag it up and down to
// full until close, fully interactive ... close it by going back, minimise it, swipe it away"): the same sheet now carries a page one tap
// down (a trade, a plan, a note) as well as a place, and rests at three stops: full, the 78% sheet, and minimised, a small bar above the
// tabs with the screen behind usable again. It follows the finger between them; a fling down hard closes it; the bar opens again on a tap
// or a swipe up and goes on a swipe down or sideways. The X, a tap on the dimmed screen, Android's back, a swipe in from the left edge and
// Escape on the web close it.
// 11 Dec 2026 (build 29; Madhav, 10 Dec: "doesn't need minimise, when dragged down, it closes. Not everything needs that action"):
// minimising is only for a trade's own page (the server marks it "sheet": "mini"); every other sheet, a stock, an index, a holding, the
// options line, a watchlist, Home's numbers, rests at full or 78% and closes when dragged down past the 78% stop, as on 10 Nov.
// 24 Dec 2026 (flag 582; Madhav: "there is no proper way to go back and forth between the sheet pages"): a sheet page opened from another
// sheet page has a back arrow at the top left (beside a trade's minimise); it, Android's back, a swipe in from the left edge and Escape go
// one step back, to the stop and the place on the page he left; the page slides and the sheet stays up. The X, the dimmed screen and a drag
// or fling down still close the whole sheet.
const MINI_H = 60;
const TABS_UP = 58 + 12;                               // the tab bar's pill (app/new/_layout.tsx BAR_H) and a gap above it
function PlaceSheet({ name, page, peek, full, mini }: { name?: string; page?: any; peek?: any; full?: boolean; mini?: boolean }) {
  const { height } = useWindowDimensions();
  const ins = useSafeAreaInsets();
  const hush = useMask();                               // the small bar's amount hides behind the eye like every other (565, S48)
  const H = Math.round(height - ins.top - 8);           // the sheet's whole height, at the full stop
  const U = H + LIFT;                                   // SHEET_Y is a share of this: 0 full, BIG the 78% stop, 1 off the screen
  const big = Math.round(Math.min(height * 0.78, H));
  const BIG = (H - big) / U;
  const mk = useMarket();
  const key = `${mk}:${name || ""}`;
  const got = usePlace(name ?? null);
  const needs = useNeeds();
  if (name && got.data) SHEET_CACHE.set(key, got.data);
  const data = page ?? got.data ?? (name ? SHEET_CACHE.get(key) : undefined);
  const shown = useRef(new Animated.Value(data ? 1 : 0)).current;
  const miniA = useRef(new Animated.Value(0)).current;
  const edgeX = useRef(new Animated.Value(0)).current;
  const miniX = useRef(new Animated.Value(0)).current;
  // 24 Dec 2026 (flag 582): this sheet page's own entry in the sheet: the pages it came from, how it came, its stop and how far down it was read
  const me = useRef<any>(sheet).current;
  const trail: any[] = me?.trail || [];
  const via: string | undefined = me?.via;
  const W = Math.min(useWindowDimensions().width, 720);
  const slideX = useRef(new Animated.Value(via === "push" ? W : via === "back" ? -Math.round(W * 0.3) : 0)).current;   // the page slides; the sheet stays up
  const slideO = useRef(new Animated.Value(via === "back" ? 0 : 1)).current;
  const scroller = useRef<ScrollView>(null);
  const backY = useRef<number>(via === "back" ? Math.max(0, Number(me?.y) || 0) : 0);   // back where he had read to
  const canMini = page?.sheet === "mini";               // only a trade's own page can be minimised
  const at = useRef<number>(full ? 0 : BIG);            // the stop it rests at (1 when minimised)
  const placed = useRef(false);
  if (!placed.current) { placed.current = true; if (via) at.current = startStop(me, !!full, BIG); }   // coming back: the stop it was left at
  const from = useRef<number>(0);
  const leaving = useRef(false);
  const dismiss = (v = 0) => {
    if (leaving.current) return;
    leaving.current = true;
    if (at.current >= 1) { Animated.timing(miniA, { toValue: 0, duration: 160, useNativeDriver: NATIVE }).start(() => closeSheet()); return; }
    Animated.spring(SHEET_Y, { toValue: 1, velocity: v, stiffness: 320, damping: 34, mass: 1, overshootClamping: true, restDisplacementThreshold: 0.01,
                               restSpeedThreshold: 0.05, useNativeDriver: NATIVE }).start(() => closeSheet());
  };
  const settle = (to: number, v = 0) => {
    if (to >= 1) {                                      // minimised: the sheet goes down, the bar comes up
      at.current = 1;
      if (me) me.at = 1;
      soft();
      Animated.spring(SHEET_Y, { toValue: 1, velocity: v, stiffness: 320, damping: 34, mass: 1, overshootClamping: true, useNativeDriver: NATIVE }).start();
      miniX.setValue(0);
      minimiseSheet(true);
      return;
    }
    if (at.current !== to) soft();
    at.current = to;
    if (me) me.at = to;
    Animated.spring(SHEET_Y, { toValue: to, velocity: v, ...BACK, useNativeDriver: NATIVE }).start();
  };
  const restore = () => {
    if (leaving.current) return;
    tap();
    at.current = BIG;
    if (me) me.at = BIG;
    minimiseSheet(false);
    Animated.spring(SHEET_Y, { toValue: BIG, ...OPEN, useNativeDriver: NATIVE }).start();
  };
  // 24 Dec 2026 (flag 582): one step back along the trail (the arrow, Android's back, a swipe in from the left edge, Escape); false when there is none
  const goBack = (): boolean => {
    if (leaving.current || !trail.length) return false;
    leaving.current = true;
    tap();
    Animated.timing(slideX, { toValue: W, duration: 170, easing: Easing.in(Easing.quad), useNativeDriver: NATIVE }).start(() => backSheet());
    return true;
  };
  const keep = useKeepRef({ dismiss, settle, restore, goBack, back: trail.length > 0, W, U, BIG, canMini, bigPx: big });
  useEffect(() => {
    if (me) me.at = at.current;
    if (via) {                                          // from one sheet page to the next, or back to it: the sheet stays where it was, the page slides
      const was = startFrom(me);
      SHEET_Y.setValue(was ?? at.current);
      if (was !== undefined && was !== at.current) Animated.spring(SHEET_Y, { toValue: at.current, ...BACK, useNativeDriver: NATIVE }).start();
      Animated.parallel([Animated.spring(slideX, { toValue: 0, ...SLIDE, useNativeDriver: NATIVE }),
                         Animated.timing(slideO, { toValue: 1, duration: 200, easing: Easing.out(Easing.quad), useNativeDriver: NATIVE })]).start();
    } else {
      SHEET_Y.setValue(1);
      tap();
      Animated.spring(SHEET_Y, { toValue: at.current, ...OPEN, useNativeDriver: NATIVE }).start();
    }
    const esc = (e: any) => { if (e.key === "Escape" && !keep.current.goBack()) keep.current.dismiss(0); };
    const web = !NATIVE && typeof window !== "undefined";
    if (web) window.addEventListener("keydown", esc);
    const back = BackHandler.addEventListener("hardwareBackPress", () => { if (!keep.current.goBack()) keep.current.dismiss(0); return true; });
    return () => { if (web) window.removeEventListener("keydown", esc); back.remove(); SHEET_Y.stopAnimation(); SHEET_Y.setValue(1); };
  }, []);
  // coming back, the page is read on from where he left it: tried until it is there (its content may still be laying out; the web gives no
  // size at once), and never against his finger (flag 582)
  const restoreY = (h?: number) => {
    const y = backY.current;
    if (y <= 0 || (h !== undefined && h <= y)) return;
    scroller.current?.scrollTo({ y, animated: false });
  };
  useEffect(() => {
    if (backY.current <= 0) return;
    const ts = [0, 60, 160, 320, 640, 1000].map((ms) => setTimeout(() => restoreY(), ms));
    return () => ts.forEach(clearTimeout);
  }, []);
  useEffect(() => { if (got.data) Animated.timing(shown, { toValue: 1, duration: 220, easing: Easing.out(Easing.quad), useNativeDriver: NATIVE }).start(); }, [!!got.data]);
  useEffect(() => { Animated.timing(miniA, { toValue: mini ? 1 : 0, duration: mini ? 220 : 140, easing: Easing.out(Easing.quad), useNativeDriver: NATIVE }).start(); }, [!!mini]);
  const pan = useRef(PanResponder.create({
    onStartShouldSetPanResponder: () => true,
    onMoveShouldSetPanResponder: (_e, g) => Math.abs(g.dy) > 3 && Math.abs(g.dy) > Math.abs(g.dx),
    onPanResponderGrant: () => { SHEET_Y.stopAnimation(); from.current = at.current; },
    onPanResponderMove: (_e, g) => {
      const u = keep.current.U;
      const px = from.current * u + g.dy;
      SHEET_Y.setValue((px >= 0 ? px : -Math.min(LIFT - 12, Math.sqrt(-px) * 4)) / u);   // above full: a little give, then no more
    },
    onPanResponderRelease: (_e, g) => {
      const { U: u, BIG: b, canMini: cm, bigPx } = keep.current;
      const v = (g.vy * 1000) / u;
      const aim = (from.current * u + g.dy + g.vy * 140) / u;                              // where the finger was taking it
      if (cm) {                                                                            // a trade's page: full, 78% or minimised
        if (g.vy > 2.2 && g.dy > 40) { keep.current.dismiss(v); return; }                 // a hard fling down closes it
        const stops = [0, b, 1];
        const to = stops.reduce((best, s) => (Math.abs(s - aim) < Math.abs(best - aim) ? s : best), stops[0]);
        keep.current.settle(to, v);
        return;
      }
      const past = from.current * u + g.dy - b * u;                                         // how far below the 78% stop it was let go
      if (past > bigPx * 0.22 || (g.vy > 0.75 && past > 0) || (g.vy > 1.4 && g.dy > 40)) { keep.current.dismiss(v); return; }   // dragged down: it closes
      keep.current.settle(Math.abs(aim) < Math.abs(aim - b) ? 0 : b, v);
    },
    onPanResponderTerminationRequest: () => false,
    onPanResponderTerminate: () => keep.current.settle(at.current),
  })).current;
  // a swipe in from the left edge is "going back": one step back when the page came from another sheet page (flag 582: the page follows
  // the finger), otherwise it closes the sheet
  const edge = useRef(PanResponder.create({
    onStartShouldSetPanResponder: () => false,
    onMoveShouldSetPanResponder: (_e, g) => g.dx > 6 && Math.abs(g.dx) > Math.abs(g.dy) * 1.5,
    onPanResponderMove: (_e, g) => (keep.current.back ? slideX : edgeX).setValue(Math.max(0, g.dx)),
    onPanResponderRelease: (_e, g) => {
      if (g.dx > 90 || g.vx > 0.6) {
        if (keep.current.back) keep.current.goBack();
        else Animated.timing(edgeX, { toValue: 600, duration: 180, useNativeDriver: NATIVE }).start(() => closeSheet());
      } else Animated.spring(keep.current.back ? slideX : edgeX, { toValue: 0, ...BACK, useNativeDriver: NATIVE }).start();
    },
    onPanResponderTerminate: () => Animated.spring(keep.current.back ? slideX : edgeX, { toValue: 0, ...BACK, useNativeDriver: NATIVE }).start(),
  })).current;
  // the small bar: a tap or a swipe up opens the sheet again; a swipe down or sideways closes it
  const miniPan = useRef(PanResponder.create({
    onStartShouldSetPanResponder: () => false,
    onMoveShouldSetPanResponder: (_e, g) => Math.abs(g.dx) > 6 || Math.abs(g.dy) > 6,
    onPanResponderMove: (_e, g) => { if (Math.abs(g.dx) > Math.abs(g.dy)) miniX.setValue(g.dx); },
    onPanResponderRelease: (_e, g) => {
      if (g.dy < -20 || g.vy < -0.4) { keep.current.restore(); return; }
      if (Math.abs(g.dx) > 90 || Math.abs(g.vx) > 0.7) {
        Animated.timing(miniX, { toValue: g.dx > 0 ? 600 : -600, duration: 160, useNativeDriver: NATIVE }).start(() => closeSheet());
        return;
      }
      if (g.dy > 24 || g.vy > 0.5) { keep.current.dismiss(0); return; }
      Animated.spring(miniX, { toValue: 0, ...BACK, useNativeDriver: NATIVE }).start();
    },
    onPanResponderTerminate: () => Animated.spring(miniX, { toValue: 0, ...BACK, useNativeDriver: NATIVE }).start(),
  })).current;
  const dim = SHEET_Y.interpolate({ inputRange: [0, 1], outputRange: [1, 0], extrapolate: "clamp" });
  const y = SHEET_Y.interpolate({ inputRange: [0, 1], outputRange: [0, U] });
  // the main button stays at the bottom of the screen at the 78% stop (the sheet's own bottom is then below the screen)
  const pinY = SHEET_Y.interpolate({ inputRange: [0, BIG, 1], outputRange: [0, -(H - big), -(H - big)], extrapolate: "clamp" });
  const title = String(data?.title || peek?.label || "");
  const titleOf = (s: any) => (s?.place ? SHEET_CACHE.get(`${mk}:${s.place}`)?.title : undefined);   // the page before, by name, for VoiceOver
  const hero = (data?.parts || []).find((p: any) => p.t === "hero");
  const line = [hero?.value, hero?.label && hero.label !== title ? hero.label : ""].filter(Boolean).join(" · ");
  return (
    <View pointerEvents="box-none" style={{ position: "absolute", left: 0, right: 0, top: 0, bottom: 0 }}>
      <Animated.View pointerEvents={mini ? "none" : "auto"} style={{ position: "absolute", left: 0, right: 0, top: 0, bottom: 0, opacity: dim }}>
        <Pressable onPress={() => dismiss(0)} accessibilityLabel="Close" style={{ flex: 1, backgroundColor: C.overlay }} />
      </Animated.View>
      <Animated.View pointerEvents={mini ? "none" : "auto"} style={{ position: "absolute", left: 0, right: 0, bottom: -LIFT, height: H + LIFT, transform: [{ translateY: y }, { translateX: edgeX }],
        maxWidth: 720, marginHorizontal: "auto", width: "100%", borderTopLeftRadius: 28, borderTopRightRadius: 28, backgroundColor: C.bg, shadowColor: "#000", shadowOpacity: 0.45,
        shadowRadius: 28, shadowOffset: { width: 0, height: -6 }, elevation: 24 }}>
        <View accessibilityViewIsModal={!mini} style={{ flex: 1, paddingBottom: LIFT, borderTopLeftRadius: 28, borderTopRightRadius: 28, overflow: "hidden", backgroundColor: C.bg,
          borderTopWidth: 1, borderLeftWidth: 1, borderRightWidth: 1, borderColor: C.line }}>
          <View {...pan.panHandlers} style={[{ height: 58, paddingTop: 12, paddingHorizontal: 14, flexDirection: "row", alignItems: "center", gap: 10 },
            NATIVE ? null : ({ userSelect: "none", cursor: "grab", touchAction: "none" } as any)]}>
            <View pointerEvents="none" style={{ position: "absolute", top: 8, left: 0, right: 0, alignItems: "center" }}>
              <View style={{ width: 36, height: 5, borderRadius: 3, backgroundColor: C.faint, opacity: 0.7 }} />
            </View>
            {/* 24 Dec 2026 (flag 582): back to the sheet page this one was opened from; the X still closes the whole sheet */}
            {trail.length ? (
              <Pressable onPress={goBack} accessibilityRole="button" accessibilityLabel={backWords(me, titleOf)} hitSlop={6} style={ROUND()}>
                <Icon name="back" size={18} color={C.text} stroke={2} />
              </Pressable>
            ) : null}
            {canMini ? (
              <Pressable onPress={() => settle(1)} accessibilityRole="button" accessibilityLabel="Minimise" hitSlop={6} style={ROUND()}>
                <ChevDown color={C.text} size={18} />
              </Pressable>
            ) : trail.length ? null : <View style={{ width: 36 }} />}
            <Text numberOfLines={1} style={{ flex: 1, textAlign: "center", color: C.text, fontSize: 15, fontWeight: "600" }}>{page || trail.length ? title : ""}</Text>{/* a place opened inside the sheet says its name too (565, S39) */}
            {trail.length && canMini ? <View style={{ width: 36 }} /> : null}
            <Pressable onPress={() => dismiss(0)} accessibilityRole="button" accessibilityLabel="Close" hitSlop={6} style={ROUND()}>
              <Icon name="close" size={17} color={C.text} stroke={2} />
            </Pressable>
          </View>
          <Animated.View style={{ flex: 1, opacity: slideO, transform: [{ translateX: slideX }] }}>
          <ScrollView ref={scroller} style={{ flex: 1 }} contentContainerStyle={{ paddingHorizontal: 16, paddingTop: 2, paddingBottom: 28 + (H - big), gap: 16 }} showsVerticalScrollIndicator={false}
            onContentSizeChange={(_w, h) => restoreY(h)} onScrollBeginDrag={() => { backY.current = 0; }}
            scrollEventThrottle={16} onScroll={(e) => { if (me && me !== sheet) return;   // a late scroll of a page that has gone (the web sends one at 0) changes nothing
              const sy = e.nativeEvent.contentOffset.y; if (me) me.y = sy; if (backY.current > 0 && Math.abs(sy - backY.current) < 2) backY.current = 0;
              if (e.nativeEvent.contentOffset.y > 12 && at.current > 0 && at.current < 1) settle(0); }}   // reading on at 78% takes it to full, as the iPhone's sheets do
            onScrollEndDrag={(e) => {
              if (e.nativeEvent.contentOffset.y >= -64) return;
              if (at.current <= 0 && BIG > 0.01) settle(BIG); else if (canMini) settle(1); else dismiss(0);   // a pull down past the top steps it down, then closes
            }}>
            {data && data.ready !== false ? (
              <Animated.View style={{ gap: 16, opacity: page ? 1 : shown }}><Parts data={data} needs={needs.data} pinAdd /></Animated.View>
            ) : data && data.ready === false ? (
              <Text style={{ color: C.text, fontSize: 15, lineHeight: 22 }}>{data.words}</Text>
            ) : (
              <View style={{ gap: 16 }}>
                {peek ? <Hero p={peek} /> : null}
                {got.err ? <Text style={{ color: C.dim, fontSize: 15, lineHeight: 22 }}>{got.err}</Text> : <><Shimmer h={300} /><Shimmer h={120} /></>}
              </View>
            )}
          </ScrollView>
          <Animated.View style={{ paddingBottom: Math.max(ins.bottom, 8), transform: [{ translateY: pinY }] }}><Fade /><Pinned p={data?.pinned} add={data && data.ready !== false ? pinnedAdd(data) : null} /></Animated.View>
          </Animated.View>
        </View>
        <View {...edge.panHandlers} style={{ position: "absolute", left: 0, top: 58, bottom: LIFT, width: 16 }} />
      </Animated.View>
      <Animated.View pointerEvents={mini ? "auto" : "none"} {...miniPan.panHandlers}
        style={{ position: "absolute", left: 12, right: 12, bottom: Math.max(ins.bottom, 12) + TABS_UP, height: MINI_H, maxWidth: 696, alignSelf: "center",
          opacity: miniA, transform: [{ translateY: miniA.interpolate({ inputRange: [0, 1], outputRange: [24, 0] }) }, { translateX: miniX }],
          borderRadius: 20, backgroundColor: C.card, borderWidth: 1, borderColor: C.line, shadowColor: "#000", shadowOpacity: 0.3, shadowRadius: 16, shadowOffset: { width: 0, height: 6 }, elevation: 12 }}>
        <Pressable onPress={restore} accessibilityRole="button" accessibilityLabel={`Open ${title || "the page"} again`}
          style={{ flex: 1, flexDirection: "row", alignItems: "center", paddingLeft: 16, paddingRight: 10, gap: 10 }}>
          <View style={{ width: 36, height: 5, borderRadius: 3, backgroundColor: C.faint, opacity: 0.7, position: "absolute", top: 6, left: "50%", marginLeft: -18 }} />
          <View style={{ flex: 1, gap: 2 }}>
            <Text numberOfLines={1} style={{ color: C.text, fontSize: 15, fontWeight: "600" }}>{title || "Page"}</Text>
            {line ? <Text numberOfLines={1} style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{hush(line)}</Text> : null}
          </View>
          <Pressable onPress={() => dismiss(0)} accessibilityRole="button" accessibilityLabel="Close" hitSlop={6} style={ROUND()}>
            <Icon name="close" size={15} color={C.text} stroke={2} />
          </Pressable>
        </Pressable>
      </Animated.View>
    </View>
  );
}

// Madhav, 11 Nov 2026 07:51, with Claude's Usage sheet as the example: "Notification sheets like this ... where you can drag up or down
// and also tells the same structurally the same", and on the open list: "I couldn't get to know their status or. Mark it done or postpone
// it." One item at a time: a small label (what kind it is), its name, a status line, small cards (how long it has been open, when it comes
// back, its latest step with a bar when that step says "N of M"), Ananta's advice, and his choices as rows (AnswerList). It opens at the
// height it needs, at most 75% of the screen (his "75-80%" of 10 Nov). Drag the top up to see all of it, down to make it smaller, further down or a fling to close;
// the X, a tap outside, a pull down past the top and Escape close it too.
function SheetCards({ cards }: { cards: any[] }) {
  const m = useMask();
  const small = (c: any) => !c.progress && String(c.value || "").length <= 16;
  const rows: any[][] = [];
  cards.forEach((c) => {
    const last = rows[rows.length - 1];
    if (small(c) && last && last.length === 1 && small(last[0])) last.push(c);
    else rows.push([c]);
  });
  return (
    <View style={{ gap: 10 }}>
      {rows.map((r, i) => (r.length === 1 && small(r[0]) ? (
        <View key={i} style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", gap: 12, minHeight: 48, paddingVertical: 10,
          paddingHorizontal: 14, borderRadius: 16, backgroundColor: C.card2 }}>
          <Text style={[T.meta, { color: C.dim }]}>{r[0].label}</Text>
          <Text style={[T.row, { color: C.text, flexShrink: 1, textAlign: "right" }]}>{m(r[0].value)}
            {r[0].sub ? <Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{`  ·  ${m(r[0].sub)}`}</Text> : null}</Text>
        </View>
      ) : (
        <View key={i} style={{ flexDirection: "row", gap: 10 }}>
          {r.map((c: any, j: number) => {
            const [d, n] = Array.isArray(c.progress) ? c.progress : [0, 0];
            const f = n ? Math.max(0, Math.min(1, d / n)) : 0;
            return (
              <View key={j} style={{ flex: 1, paddingVertical: 12, paddingHorizontal: 14, borderRadius: 16, backgroundColor: C.card2, gap: 6 }}>
                <Text style={[T.meta, { color: C.dim }]}>{c.label}</Text>
                <Text style={[T.row, { color: C.text }]}>{m(c.value)}</Text>
                {n ? (
                  <View accessibilityLabel={`${d} of ${n} done`} style={{ height: 6, borderRadius: 3, backgroundColor: C.line, marginTop: 2 }}>
                    {f > 0 ? <View style={{ width: `${Math.round(100 * f)}%`, height: 6, borderRadius: 3, backgroundColor: C.gold }} /> : null}
                  </View>
                ) : null}
                {n || c.sub ? <Text style={[T.small, { color: C.dim }]}>{m(n ? `${d} of ${n} done${c.sub ? ` · ${c.sub}` : ""}` : c.sub)}</Text> : null}
              </View>
            );
          })}
        </View>
      )))}
    </View>
  );
}

function ItemSheet({ s }: { s: any }) {
  const { height } = useWindowDimensions();
  const ins = useSafeAreaInsets();
  const maxH = Math.round(height - ins.top - 8);
  const restCap = Math.round(Math.min(height * 0.75, maxH));
  const [natural, setNatural] = useState(0);                 // the sheet's own height with nothing cut
  const size = useRef({ head: 56, body: 0 }).current;
  const want = natural ? Math.min(natural, maxH) : restCap;
  const rest = Math.min(want, restCap);
  const Y = useRef(new Animated.Value(maxH + LIFT)).current;   // how far below its place the sheet is, in points (native driver)
  const HA = useRef(new Animated.Value(rest)).current;         // its height, in points (JS driver: a height cannot run natively)
  const big = useRef(false);
  const opened = useRef(false);
  const leaving = useRef(false);
  const past = useRef(false);
  const keep = useKeepRef({ want, rest, maxH });
  const measure = () => {
    const n = Math.round(size.head + size.body);
    setNatural((o) => (Math.abs(n - o) > 2 ? n : o));
  };
  const open = () => {
    if (opened.current) return;
    opened.current = true;
    tap();
    Animated.spring(Y, { toValue: 0, ...OPEN, useNativeDriver: NATIVE }).start();
  };
  const dismiss = (v = 0) => {
    if (leaving.current) return;
    leaving.current = true;
    Animated.spring(Y, { toValue: keep.current.maxH + LIFT, velocity: v, stiffness: 320, damping: 34, mass: 1, overshootClamping: true,
                         restDisplacementThreshold: 0.5, restSpeedThreshold: 5, useNativeDriver: NATIVE }).start(() => closeSheet());
  };
  const keepDismiss = useKeepRef(dismiss);
  useEffect(() => {
    if (!opened.current) { HA.setValue(rest); if (natural) open(); return; }
    Animated.spring(HA, { toValue: big.current ? want : rest, ...BACK, useNativeDriver: false }).start();
  }, [rest, want, natural]);
  useEffect(() => {
    const t = setTimeout(open, 160);                           // a sheet that could not measure itself still opens
    const esc = (e: any) => { if (e.key === "Escape") keepDismiss.current(0); };
    const web = !NATIVE && typeof window !== "undefined";
    if (web) window.addEventListener("keydown", esc);
    return () => { clearTimeout(t); if (web) window.removeEventListener("keydown", esc); Y.stopAnimation(); HA.stopAnimation(); };
  }, []);
  const settle = (goBig: boolean) => {
    big.current = goBig;
    Animated.spring(HA, { toValue: goBig ? keep.current.want : keep.current.rest, ...BACK, useNativeDriver: false }).start();
    Animated.spring(Y, { toValue: 0, ...BACK, useNativeDriver: NATIVE }).start();
  };
  const shape = (dy: number) => {                              // the finger moved dy: the height changes first, then the sheet slides
    const { want: w, rest: r } = keep.current;
    let h = (big.current ? w : r) - dy;
    let t = 0;
    if (h > w) { t = -Math.min(LIFT - 12, Math.sqrt(h - w) * 4); h = w; }   // past its full height: a little give, then no more
    else if (h < r) { t = r - h; h = r; }
    return { h, t };
  };
  const pan = useRef(PanResponder.create({
    onStartShouldSetPanResponder: () => true,
    onMoveShouldSetPanResponder: (_e, g) => Math.abs(g.dy) > 3 && Math.abs(g.dy) > Math.abs(g.dx),
    onPanResponderGrant: () => { Y.stopAnimation(); HA.stopAnimation(); past.current = false; },
    onPanResponderMove: (_e, g) => {
      const { h, t } = shape(g.dy);
      HA.setValue(h);
      Y.setValue(t);
      const over = t > keep.current.rest * 0.25;
      if (over !== past.current) { past.current = over; soft(); }      // a tick where letting go closes it
    },
    onPanResponderRelease: (_e, g) => {
      const { want: w, rest: r } = keep.current;
      const { h, t } = shape(g.dy);
      if (t > r * 0.25 || (t > 0 && g.vy > 0.75)) { keepDismiss.current(g.vy * 1000); return; }
      settle(w > r + 8 && (g.vy < -0.3 || (Math.abs(g.vy) <= 0.3 && h > (r + w) / 2)));
    },
    onPanResponderTerminationRequest: () => false,
    onPanResponderTerminate: () => settle(big.current),
  })).current;
  const dim = Y.interpolate({ inputRange: [0, maxH], outputRange: [1, 0], extrapolate: "clamp" });
  return (
    <View style={{ position: "absolute", left: 0, right: 0, top: 0, bottom: 0 }}>
      <Animated.View style={{ position: "absolute", left: 0, right: 0, top: 0, bottom: 0, opacity: dim }}>
        <Pressable onPress={() => dismiss(0)} accessibilityLabel="Close" style={{ flex: 1, backgroundColor: C.overlay }} />
      </Animated.View>
      <Animated.View style={{ position: "absolute", left: 0, right: 0, bottom: -LIFT, transform: [{ translateY: Y }], maxWidth: 720, marginHorizontal: "auto", width: "100%",
        shadowColor: "#000", shadowOpacity: 0.4, shadowRadius: 24, shadowOffset: { width: 0, height: -6 }, elevation: 24 }}>
        <Animated.View accessibilityViewIsModal style={{ height: Animated.add(HA, LIFT), paddingBottom: LIFT, borderTopLeftRadius: 24, borderTopRightRadius: 24, overflow: "hidden",
          backgroundColor: C.sheet, borderTopWidth: 1, borderLeftWidth: 1, borderRightWidth: 1, borderColor: C.line }}>
          <View {...pan.panHandlers} style={[{ height: 56, paddingHorizontal: 16, paddingTop: 10, flexDirection: "row", alignItems: "center", gap: 10 },
            NATIVE ? null : ({ userSelect: "none", cursor: "grab", touchAction: "none" } as any)]}>
            <View pointerEvents="none" style={{ position: "absolute", top: 8, left: 0, right: 0, alignItems: "center" }}>
              <View style={{ width: 36, height: 5, borderRadius: 3, backgroundColor: C.faint, opacity: 0.7 }} />
            </View>
            <Text style={[T.meta, { color: C.dim, flex: 1 }]} numberOfLines={1}>{s.label || ""}</Text>
            <Pressable onPress={() => dismiss(0)} accessibilityRole="button" accessibilityLabel="Close" hitSlop={6} style={ROUND()}>
              <Icon name="close" size={17} color={C.text} stroke={2} />
            </Pressable>
          </View>
          <ScrollView style={{ flex: 1 }} contentContainerStyle={{ paddingHorizontal: 16, paddingTop: 4, paddingBottom: Math.max(ins.bottom, 14) + 10, gap: 14 }}
            showsVerticalScrollIndicator={false} scrollEventThrottle={16} onContentSizeChange={(_w, h) => { size.body = h; measure(); }}
            onScrollEndDrag={(e) => { if (e.nativeEvent.contentOffset.y < -64) { if (big.current && keep.current.want > keep.current.rest + 8) settle(false); else dismiss(0); } }}>
            {!s.label ? <IconTile name={s.icon || "you"} tint="bronze" size={48} /> : null}
            <Text style={{ color: C.text, fontSize: 22, lineHeight: 28, fontWeight: "700", letterSpacing: -0.2 }} accessibilityRole="header">{s.title}</Text>
            {s.text ? <Text style={[T.body, { color: C.dim }]}>{s.text}</Text> : null}
            {s.status ? (
              <View style={{ flexDirection: "row", alignItems: "center", gap: 12 }}>
                <IconTile name={s.icon || "dot"} tint={s.icon === "you" ? "bronze" : undefined} size={32} />
                <Text style={[T.body, { color: C.text, flex: 1 }]}>{s.status}</Text>
              </View>
            ) : null}
            {s.cards && s.cards.length ? <SheetCards cards={s.cards} /> : null}
            {s.advice ? (
              <View style={{ flexDirection: "row", alignItems: "center", gap: 12, padding: 12, borderRadius: 16, backgroundColor: C.card2 }}>
                <AnantaMark size={32} />
                <Text style={{ color: C.text, fontSize: 14, lineHeight: 20, flex: 1 }}><Text style={{ fontWeight: "600" }}>Ananta's advice: </Text>{s.advice}</Text>
              </View>
            ) : null}
            <AnswerList s={s} onDone={() => dismiss(0)} />
          </ScrollView>
        </Animated.View>
      </Animated.View>
    </View>
  );
}

// Madhav, 10 Nov 22:33: "after reading I can click on that, like it's get approved straight away instead of only asking Ananta", and
// "Even if I click no, like not now, it is still there in the notification": his answer right in the sheet; every answer is logged
// (/v3/openlist/answer, jarvis/service/openlist.py). 11 Nov 08:13, with YouTube's "Ask about this video" sheet: "every notification ...
// gives me the options like this, and upon clicking, I can select any action, or ... have an explanation of the action ... a down arrow
// towards the end". So each choice is a full-width row: tap the row to do it; tap the arrow at its end to read, in a few plain words, what
// it does (nothing happens until the row itself is tapped). Asking Ananta is the last row. An open-list item's postpone days are rows too.
function AnswerList({ s, onDone }: { s: any; onDone?: () => void }) {
  // 14 Nov 2026: a Heads-up sheet's rows go somewhere ("to") or hide the notice ("close_notice"); they need no key
  const ans: any[] = Array.isArray(s.answers) && (s.key || s.answers.every((a: any) => a.to || a.close_notice)) ? s.answers : [];
  const talk = s.primary ? [{ id: "talk", label: s.primary.label, icon: "ask", to: s.primary.to,
                              explain: s.primary.explain || "Opens Ask with this, so you can ask what it means and what happens next." }] : [];
  const rows: any[] = [...ans, ...talk];
  const [open, setOpen] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [said, setSaid] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const rid = (a: any) => `${a.id}:${a.due || ""}`;
  const act = async (a: any) => {
    if (busy || said) return;
    if (a.id === "talk") { const t = a.to; closeSheet(); go(t); return; }
    if (a.to && !s.key) { const t = a.to; closeSheet(); go(t); return; }                 // 14 Nov 2026: a Heads-up row that goes somewhere
    if (a.close_notice) { closeNotice(a.close_notice); tap(); closeSheet(); showToast("Hidden from Home"); return; }
    setBusy(rid(a));
    setErr(null);
    try {
      const r: any = await api("/v3/openlist/answer", a.due ? { key: s.key, answer: a.id, due: a.due } : { key: s.key, answer: a.id });
      tap();
      setSaid(r?.words || "Saved.");
      refreshPlaces();
      setTimeout(() => (onDone ? onDone() : closeSheet()), 1600);
    } catch (e: any) {
      setErr(e?.message || "That did not save. Try again.");
    } finally {
      setBusy(null);
    }
  };
  const toggle = (id: string) => {
    soft();
    if (Platform.OS !== "web") LayoutAnimation.configureNext(LayoutAnimation.create(180, "easeInEaseOut", "opacity"));
    setOpen((o) => (o === id ? null : id));
  };
  if (said) {
    return (
      <View accessibilityLiveRegion="polite" style={{ flexDirection: "row", alignItems: "center", gap: 12, padding: 14, borderRadius: 16, backgroundColor: C.card2 }}>
        <Icon name="check" size={22} color={C.good} />
        <Text style={{ flex: 1, color: C.text, fontSize: 15, lineHeight: 21 }}>{said}</Text>
      </View>
    );
  }
  if (!rows.length) return null;
  return (
    <View style={{ gap: 8, paddingTop: 2 }}>
      {rows.map((a, i) => {
        const id = rid(a);
        const isOpen = open === id;
        const lead = i === 0 && (a.id === "yes" || a.id === "done");
        return (
          <View key={id} style={{ borderRadius: 16, borderWidth: 1, borderColor: isOpen ? C.line2 : C.line, backgroundColor: C.card, overflow: "hidden" }}>
            <View style={{ flexDirection: "row", alignItems: "stretch" }}>
              <Pressable onPress={() => act(a)} disabled={!!busy} accessibilityRole="button" accessibilityLabel={a.label}
                style={({ pressed }) => ({ flex: 1, minHeight: 56, flexDirection: "row", alignItems: "center", gap: 14, paddingLeft: 16, paddingRight: 10,
                                           backgroundColor: pressed ? C.card2 : C.card })}>
                <Icon name={a.icon || "dot"} size={22} color={lead ? C.gold : C.text} />
                <Text style={{ flex: 1, color: C.text, fontSize: 16, lineHeight: 22, fontWeight: lead ? "600" : "500" }}>{busy === id ? "Saving…" : a.label}</Text>
              </Pressable>
              {a.explain ? (
                <Pressable onPress={() => toggle(id)} accessibilityRole="button" accessibilityState={{ expanded: isOpen }}
                  accessibilityLabel={isOpen ? `Hide what ${a.label} does` : `What does ${a.label} do?`}
                  style={({ pressed }) => ({ width: 52, alignItems: "center", justifyContent: "center", borderLeftWidth: 1, borderLeftColor: C.line,
                                             backgroundColor: pressed ? C.card2 : C.card })}>
                  <Icon name={isOpen ? "chevup" : "chevdown"} size={20} color={C.dim} />
                </Pressable>
              ) : null}
            </View>
            {isOpen ? (
              <View style={{ paddingLeft: 52, paddingRight: 16, paddingBottom: 14, paddingTop: 2, borderTopWidth: 1, borderTopColor: C.line, backgroundColor: C.card }}>
                <Text style={{ color: C.dim, fontSize: 14, lineHeight: 20, paddingTop: 10 }}>{a.explain}</Text>
              </View>
            ) : null}
          </View>
        );
      })}
      {err ? <Text style={{ color: C.bad, fontSize: 13, lineHeight: 18, textAlign: "center" }}>{err}</Text> : null}
    </View>
  );
}

export function MainButton({ label, onPress }: { label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button" style={{ height: 52, borderRadius: 16, backgroundColor: C.gold, alignItems: "center", justifyContent: "center" }}>
      <Text style={{ color: C.onGold, fontSize: 16, fontWeight: "600" }}>{label}</Text>
    </Pressable>
  );
}
// 16 Dec 2026 (flag 460): the page's Add to watchlist, when the service marks it to be pinned ("pin": true, from 19 Dec)
export const pinnedAdd = (data: any) => (data?.parts || []).find((x: any) => x && x.t === "watchadd" && x.pin && x.sym) || null;
export function Pinned({ p, add }: { p: any; add?: any }) {
  if (!p && !add) return null;
  if (add) {
    // Wealthsimple's asset page has Trade and Transfer side by side at the bottom; Ananta's are Ask Ananta and Add to watchlist (it places no order)
    return (
      <View style={{ paddingHorizontal: 16, paddingTop: 12, paddingBottom: 12, gap: 4, backgroundColor: C.bg }}>
        <View style={{ flexDirection: "row", gap: 10 }}>
          {p?.ask ? (
            <Pressable onPress={() => go({ ask: p.ask })} accessibilityRole="button" accessibilityLabel="Ask Ananta about this"
              style={({ pressed }) => ({ flex: 1, height: 52, borderRadius: 16, backgroundColor: C.gold, alignItems: "center", justifyContent: "center", opacity: pressed ? 0.9 : 1 })}>
              <Text style={{ color: C.onGold, fontSize: 16, fontWeight: "600" }} numberOfLines={1}>Ask Ananta</Text>
            </Pressable>
          ) : null}
          <WatchAddButton p={add} />
        </View>
      </View>
    );
  }
  return (
    <View style={{ paddingHorizontal: 16, paddingTop: 12, paddingBottom: 12, gap: 4, backgroundColor: C.bg }}>
      {p.ask ? <MainButton label="Ask Ananta about this" onPress={() => go({ ask: p.ask })} /> : null}
      {p.second ? (
        <Pressable onPress={() => go(p.second.ask ? { ask: p.second.ask } : p.second.route ? { route: p.second.route } : p.second.to)} accessibilityRole="button" style={{ height: 48, alignItems: "center", justifyContent: "center" }}>
          <Text style={{ color: C.text, fontSize: 15, fontWeight: "600" }}>{p.second.label}</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

// ---------------------------------------------------------------------------------------------------- the search box on Markets
function Search({ s }: { s: any }) {
  const [q, setQ] = useState("");
  const submit = () => { const v = q.trim().toUpperCase().replace(/[^A-Z0-9&-]/g, ""); if (v) router.push(((s.route || "/coin/") + v) as any); };
  return (
    <View style={{ flexDirection: "row", alignItems: "center", gap: 10, height: 48, paddingHorizontal: 14, borderRadius: 16, backgroundColor: C.card, borderWidth: 1, borderColor: C.line }}>
      <Icon name="search" size={20} />
      <TextInput value={q} onChangeText={setQ} onSubmitEditing={submit} placeholder={s.hint} placeholderTextColor={C.dim} autoCapitalize="characters" autoCorrect={false}
        returnKeyType="search" accessibilityLabel={s.hint} style={{ flex: 1, height: 44, color: C.text, fontSize: 15, ...(Platform.OS === "web" ? ({ outlineStyle: "none" } as any) : {}) }} />
    </View>
  );
}

// ---------------------------------------------------------------------------------------------------- the parts, in order
const SHEET_PLACES = ["home", "markets"];
// 11 Dec 2026 (build 29): on Markets a row that opens a place opens it in the sheet over Markets, at full height, as a holding does
const rowInSheet = (r: any) => (r && r.to && r.to.place && !r.to.as ? { ...r, to: { ...r.to, as: "sheet", full: true } } : r);
const sheetTo = (to: any, b: any, full = false) => (to && to.place ? { ...to, as: "sheet", full, peek: { label: b.label, value: b.value, change: b.change, tone: b.tone, since: b.since } } : to);
// flag 440: on Markets an index or a watchlist opens at full height; on Home the quick numbers keep the 75-80% sheet
const inSheet = (b: any, full = false) => ({ ...b, to: sheetTo(b.to, b, full), pages: b.pages ? b.pages.map((x: any) => ({ ...x, to: sheetTo(x.to, x, full) })) : b.pages });
// 14 Nov 2026 (Madhav, "Recents ⌄"): a dated list read oldest first (the days and the rows in each turned round), or as one A-Z / Z-A list
// with each row's day put in front of its grey line. The day sections are the untagged, titled row sections of a page with a sort chip.
function ordered(parts: any[], chipPart: any, order: string): any[] {
  const sorts: any[] = chipPart?.sort || [];
  if (!sorts.length || order === sorts[0].id) return parts;
  const dated = (p: any) => p.t === "rows" && !p.tags && !!p.title;
  const secs = parts.filter(dated);
  if (!secs.length) return parts;
  let fresh: any[];
  if (order === "oldest") fresh = secs.slice().reverse().map((s) => ({ ...s, rows: (s.rows || []).slice().reverse() }));
  else {
    const all = secs.flatMap((s) => (s.rows || []).map((r: any) => ({ ...r, sub: r.sub ? `${s.title} · ${r.sub}` : s.title })));
    all.sort((a: any, b: any) => String(a.title || "").localeCompare(String(b.title || ""), undefined, { sensitivity: "base" }));
    if (order === "za") all.reverse();
    fresh = [{ ...secs[0], title: (sorts.find((x) => x.id === order) || {}).label || order, rows: all }];
  }
  const out: any[] = [];
  let placed = false;
  parts.forEach((p) => { if (!dated(p)) out.push(p); else if (!placed) { out.push(...fresh); placed = true; } });
  return out;
}

// flag 440: the place's search box on its own, so Markets can pin it at the top while the page scrolls under it
export function SearchBox({ s }: { s: any }) {
  return s.list ? <StockSearch s={s} /> : <Search s={s} />;
}

// a price chart that tells the price above it the range's change: a stock's or an index's own chart, never a private line of his book
const rangeChart = (x: any) => !!x && x.t === "pricechart" && x.kind !== "line" && !x.private && !!x.sym;
export function Parts({ data, needs, noSearch, pinAdd }: { data: any; needs?: any; noSearch?: boolean; pinAdd?: boolean }) {
  const raw: any[] = data?.parts || [];
  const mask = useMask();
  const chipPart = raw.find((p) => p.t === "chips");
  const [order, setOrder] = useState<string>(chipPart?.sort?.[0]?.id || "recent");
  const parts: any[] = ordered(raw, chipPart, order);
  const [on, setOn] = useState<string>(chipPart?.on || chipPart?.items?.[0]?.id || "all");   // 14 Nov 2026: Activity opens on Trades
  const first = chipPart?.items?.[0]?.id || "all";
  // 10 Dec 2026 (Madhav: "in the activity tab, trades sub- we will add sub filter for trade types"): a chip can carry a second row of
  // chips ("sub": {chip id: [{id, label}]}); its rows say their type ("kind") and only that type shows. Picking another chip resets it.
  const [sub, setSub] = useState<string>("all");
  const subs: any[] | undefined = chipPart?.sub?.[on];
  const subOn = subs && sub !== "all" ? sub : null;
  const pick = (id: string) => { setOn(id); setSub("all"); };
  const shown = (p: any) => {
    if (!chipPart || p.t === "chips") return true;
    if (p.tags) return p.tags.includes(on) || (on === first && p.tags.includes("all"));
    return on === first || (p.t === "rows" && (p.rows || []).some((r: any) => r.tag === on));
  };
  const out: React.ReactNode[] = [];
  if (data?.search && !noSearch) out.push(<SearchBox key="search" s={data.search} />);
  parts.forEach((p, i) => {
    if (!shown(p)) return;
    const k = `${p.t}${i}`;
    switch (p.t) {
      case "hero": out.push(<Hero key={k} p={p} needs={needs?.count} sym={rangeChart(parts[i + 1]) ? parts[i + 1].sym : undefined} />); break;
      case "today": out.push(<TodayCard key={k} p={p} />); break;
      case "boxes": {
        const overHome = SHEET_PLACES.includes(data?.name);   // Madhav, 10 Nov 22:12: Home's two boxes open each number in a tall sheet over Home
        out.push(<View key={k} style={{ flexDirection: "row", gap: 12 }}>{(p.items || []).map((b: any, j: number) => <Box key={j} b={overHome ? inSheet(b, data?.name === "markets") : b} tall={(p.items || []).some((x: any) => x.pages && x.pages.length > 1)} />)}</View>);
        break;
      }
      case "peek": out.push(<Peek key={k} p={SHEET_PLACES.includes(data?.name) ? { ...p, items: (p.items || []).map((b: any) => inSheet(b, data?.name === "markets")) } : p} />); break;   // 22:23: Markets' boxes too
      case "rows": {
        let rows = chipPart && on !== first && !p.tags ? (p.rows || []).filter((r: any) => r.tag === on) : p.rows;
        if (data?.name === "markets") rows = (rows || []).map(rowInSheet);   // 11 Dec 2026 (Madhav): Options and the watchlist open in the sheet
        if (subOn) { rows = (rows || []).filter((r: any) => r.kind === subOn); if (!rows.length) break; }
        out.push(<Section key={k} p={p} rows={rows} />);
        break;
      }
      case "needs": out.push(<Section key={k} p={{ ...p, count: needs?.count }} rows={(needs?.rows || []).slice(0, p.tags ? 40 : 3)} needs={needs?.count} />); break;
      case "chips":
        out.push(<Chips key={k} p={p} on={on} set={pick} order={order} setOrder={setOrder} />);
        if (subs) out.push(<Chips key={`${k}sub`} p={{ items: subs }} on={sub} set={setSub} small />);
        break;
      case "tiles": out.push(<Tiles key={k} p={p} needs={needs} />); break;
      case "pill": out.push(<Pill key={k} p={p} />); break;
      case "heading": out.push(<Text key={k} accessibilityRole="header" style={[T.title, { color: C.text }]}>{p.text}</Text>); break;
      // 17 Dec 2026: the eye hides amounts in a plain line too (Home's "Plus ₹… in cash … make ₹…" showed them with the eye on)
      case "line": out.push(<Text key={k} style={[T.body, { color: C.dim }]}>{mask(p.text)}</Text>); break;
      case "points": out.push(<Points key={k} p={p} />); break;
      case "trust": out.push(<Text key={k} style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{p.text}</Text>); break;
      case "kv": out.push(<KV key={k} p={p} />); break;
      case "notices": out.push(<Notices key={k} p={p} />); break;
      case "bars": out.push(<Bars key={k} p={p} />); break;
      case "split": out.push(<Split key={k} p={p} />); break;
      case "ba": out.push(<BeforeAfter key={k} p={p} />); break;
      case "chart": out.push(<Chart key={k} p={p} />); break;
      case "pricechart": out.push(<PriceChart key={`${k}${p.sym}`} p={p} toHero={rangeChart(p) && i > 0 && parts[i - 1]?.t === "hero"} />); break;
      case "counts": out.push(<Counts key={k} p={p} />); break;
      case "watchnew": out.push(<WatchNew key={k} p={p} />); break;
      case "watchmanage": out.push(<WatchManage key={`${k}${(p.symbols || []).join()}`} p={p} />); break;
      case "watchadd":
        // 16 Dec 2026 (flag 460): pinned at the bottom beside Ask where the host draws the pinned bar; the lists it is in stay here as a line
        if (p.pin && pinAdd) { if ((p.in || []).length) out.push(<Text key={k} style={[T.meta, { color: C.dim, fontWeight: "500" }]}>In {(p.in || []).join(", ")}</Text>); }
        else out.push(<WatchAdd key={k} p={p} />);
        break;
      case "link": out.push(<Pressable key={k} onPress={() => go(p.to)} accessibilityRole="link" style={{ minHeight: 44, justifyContent: "center", paddingHorizontal: 4 }}><Text style={[T.row, { color: C.gold }]}>{p.label}</Text></Pressable>); break;
      case "identity": out.push(
        <View key={k} style={[card(), { flexDirection: "row", alignItems: "center", gap: 14, paddingVertical: 14, paddingHorizontal: 16 }]}>
          <AnantaMark size={52} />
          <View style={{ gap: 2, flex: 1 }}><Text style={{ color: C.text, fontSize: 15, fontWeight: "700", letterSpacing: 2.4 }}>ANANTA</Text><Text style={[T.meta, { color: C.dim, fontWeight: "500" }]}>{p.line}</Text></View>
        </View>); break;
      default: break;
    }
  });
  return <>{out}</>;
}

export const useKeepRef = <T,>(v: T) => { const r = useRef(v); r.current = v; return r; };
