// One place on the bar (Home, Markets, Activity, More) and one page under it: the same frame for both markets. The parts come from the
// server (/v3/place/<name>), "Needs you" and the bell from the one open list (/v3/place/needs).
import { useRef } from "react";
import { Platform, Pressable, RefreshControl, ScrollView, Text, View } from "react-native";
import { router, useScrollToTop } from "expo-router";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { C, useThemeVersion } from "./theme";
import { Bell, HideButton, Icon, MarketChip, Parts, Pinned, SearchBox, pinnedAdd, useNeeds, usePlace } from "./place";
import { ThemeToggle } from "./themetoggle";
import { GlassBackdrop, GlassToggle } from "./glass";
import { showToast } from "./blocks";
import { reportScroll } from "./once";
import { NoteSettings } from "./notesettings";
// 11 Nov 2026 (Madhav, 07:51: "there is no need of hide symbol in all the pages right? Only in home tab"): the eye is on Home only.

function Problem({ err, words }: { err?: string | null; words?: string }) {
  return (
    <View style={{ backgroundColor: err ? C.badSoft : C.card, borderRadius: 16, padding: 16, borderWidth: err ? 0 : 1, borderColor: C.line }}>
      <Text style={{ color: C.text, fontSize: 15, lineHeight: 22 }}>{err || words}</Text>
    </View>
  );
}

export function PlaceScreen({ name, title }: { name: string; title: string }) {
  useThemeVersion();
  const ins = useSafeAreaInsets();
  const { data, err, loading, reload } = usePlace(name);
  const needs = useNeeds();
  const ref = useRef<ScrollView>(null);
  useScrollToTop(ref);
  const count = needs.data?.count ?? 0;
  // 10 Dec 2026 (build 26, flag 440; Madhav: "Yes please add and do necessary changes"): on Markets the title and the search box stay
  // pinned at the top, and the page scrolls under them
  const pinSearch = name === "markets" && !!data?.search && data?.ready !== false;
  const head = (
    <View style={{ flexDirection: "row", alignItems: "center", justifyContent: "space-between", minHeight: 44 }}>
      {name === "home" ? <MarketChip /> : <Text accessibilityRole="header" style={{ color: C.text, fontSize: 24, lineHeight: 30, fontWeight: "700", letterSpacing: -0.2 }}>{title}</Text>}
      <View style={{ flexDirection: "row", alignItems: "center" }}>{name === "home" ? <HideButton /> : null}{name === "more" ? <GlassToggle onHeldOff={() => showToast("Glass look is on, but it waits while Reduce Transparency is on in your phone's settings")} /> : null}{name === "more" ? <ThemeToggle /> : null}<Bell count={count} /></View>
    </View>
  );
  return (
    <View style={{ flex: 1, backgroundColor: C.screen }}>
      {pinSearch ? (
        <View style={{ paddingTop: ins.top + 12, paddingHorizontal: 16, paddingBottom: 8, gap: 12, width: "100%", maxWidth: 720, alignSelf: "center", backgroundColor: C.screen, zIndex: 5 }}>
          {head}
          <SearchBox s={data.search} />
        </View>
      ) : null}
      <ScrollView ref={ref} style={{ flex: 1, backgroundColor: C.screen }} onScroll={(e) => reportScroll(e.nativeEvent.contentOffset.y)} scrollEventThrottle={32}
        contentContainerStyle={{ paddingTop: pinSearch ? 8 : ins.top + 12, paddingHorizontal: 16, paddingBottom: 132, gap: 16, width: "100%", maxWidth: 720, alignSelf: "center" }}
        refreshControl={<RefreshControl refreshing={!!loading && !!data} onRefresh={() => { reload(); needs.reload(); }} tintColor={C.dim} />}>
        {pinSearch ? null : head}
        {err && !data ? <Problem err={err} /> : null}
        {data && data.ready === false ? <Problem words={data.words} /> : null}
        {data && data.ready !== false ? <Parts data={data} needs={needs.data} noSearch={pinSearch} /> : null}
        {name === "more" && Platform.OS !== "web" ? <NoteSettings /> : null}
        {!data && !err ? <Text style={{ color: C.dim, fontSize: 15 }}>Loading…</Text> : null}
      </ScrollView>
    </View>
  );
}

export function PageScreen({ page, place, onClose }: { page?: any; place?: string; onClose?: () => void }) {
  useThemeVersion();
  const ins = useSafeAreaInsets();
  const got = usePlace(place ?? null);
  const needs = useNeeds();
  const data = page ?? got.data;
  const close = onClose ?? (() => (router.canGoBack() ? router.back() : router.replace("/new/home" as any)));
  const isClose = data?.bar === "close";
  return (
    <View style={{ flex: 1, backgroundColor: C.bg }}>
      <GlassBackdrop />
      <ScrollView style={{ flex: 1 }} contentContainerStyle={{ paddingTop: ins.top + 12, paddingHorizontal: 16, paddingBottom: 24, gap: 16, width: "100%", maxWidth: 720, alignSelf: "center" }}
        refreshControl={place ? <RefreshControl refreshing={!!got.loading && !!got.data} onRefresh={got.reload} tintColor={C.dim} /> : undefined}>
        <View style={{ flexDirection: "row", alignItems: "center", minHeight: 44 }}>
          <Pressable onPress={close} accessibilityRole="button" accessibilityLabel={isClose ? "Close" : "Back"} style={{ width: 44, height: 44, justifyContent: "center" }}>
            <Icon name={isClose ? "close" : "back"} size={24} color={C.text} />
          </Pressable>
          {!isClose ? <Text style={{ flex: 1, textAlign: "center", color: C.text, fontSize: 15, fontWeight: "600" }} numberOfLines={1}>{data?.title || ""}</Text> : <View style={{ flex: 1 }} />}
          <View style={{ width: 44 }} />
        </View>
        {got.err && !data ? <Problem err={got.err} /> : null}
        {data && data.ready === false ? <Problem words={data.words} /> : null}
        {data && data.ready !== false ? <Parts data={data} needs={needs.data} pinAdd /> : null}
        {!data && !got.err ? <Text style={{ color: C.dim, fontSize: 15 }}>Loading…</Text> : null}
      </ScrollView>
      <View style={{ paddingBottom: Math.max(ins.bottom, 8), width: "100%", maxWidth: 720, alignSelf: "center" }}><Pinned p={data?.pinned} add={data && data.ready !== false ? pinnedAdd(data) : null} /></View>
    </View>
  );
}
