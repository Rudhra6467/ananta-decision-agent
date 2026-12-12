import { Stack, router, usePathname, useRootNavigationState } from "expo-router";
import { StatusBar } from "expo-status-bar";
import { useEffect, useRef } from "react";
import { Platform, Pressable, Text, View } from "react-native";
import { token } from "../src/api";
import { Toast, loadMe } from "../src/visitor";
import { loadNames } from "../src/names";
import { HomeScreenHint } from "../src/homescreen";
import { getVoiceApi, goTab, tourCommand, useHere, useNarrating, useTour, useVoiceLive, useVoicePhase } from "../src/context";
import * as TTS from "../src/tts";
import { C, deviceTheme, setTheme, useThemeVersion } from "../src/theme";
import { ScreenError } from "../src/safe";
import { watchReduceTransparency } from "../src/glass";
import { SheetHost, SheetStage } from "../src/place";
import { useSafeAreaInsets } from "react-native-safe-area-context";
import { useMe } from "../src/visitor";
import { askHome } from "../src/look";
import { BAR_ROOM } from "../src/once";
import { startNoteTaps } from "../src/push";

// 28 Oct (flag 49): a drawing error anywhere shows "Reload conversation" instead of a blank screen (expo-router's route error boundary)
export const ErrorBoundary = ScreenError;

export default function Root() {
  const path = usePathname();
  const nav = useRootNavigationState();                // wait until the app's navigation is ready, or the move to sign-in is lost
  const checked = useRef(false);
  useEffect(() => { watchReduceTransparency(); }, []);   // 22 Nov 2026: the glass look waits while Reduce Transparency is on
  useEffect(() => {
    if (!nav?.key || checked.current) return;
    checked.current = true;
    if (path.startsWith("/join") || path.startsWith("/login") || path.startsWith("/feedback")) return;   // invite link, sign-in, feedback form
    token().then(async (t) => {
      if (!t) { router.replace("/login"); return; }
      loadNames();                                       // display names for internal codes (plan 2.3)
      startNoteTaps();                                   // 10 Dec 2026 (build 26, flag 392): a tapped note opens its own place, also from a closed app
      const m = await loadMe();                          // a visitor who has not finished setup continues it
      const th = m?.profile?.theme;                       // a new device takes the account's theme; this device's own choice wins after that
      if (!deviceTheme() && (th === "bat" || th === "light")) setTheme(th);
      TTS.useAccountVoice(m?.profile?.voice);            // plan 3.7: Deep for Madhav unless this device picked another voice
      if (m?.guest && m.onboard && m.onboard !== "done" && !path.startsWith("/ask") && !path.startsWith("/hello")) {   // Phase 5: the first conversation,
        const { helloSeen } = await import("../src/onboard");                                                            // after hello (1 Nov)
        if (await helloSeen()) goTab("/(tabs)/ask"); else router.replace("/hello" as any);
      }
    });
  }, [nav?.key]);
  const v = useThemeVersion();                           // a theme change redraws everything with the new colours
  if (Platform.OS === "web" && typeof document !== "undefined") document.documentElement.style.background = C.bg;
  return (
    <View key={v} style={{ flex: 1, backgroundColor: C.bg }}>
      <StatusBar style={C.bar} />
      <SheetStage><Stack screenOptions={{ headerShown: false, contentStyle: { backgroundColor: C.bg } }} /></SheetStage>
      <VoicePill />
      <TourBar />
      <Toast />
      <HomeScreenHint />
      <SheetHost />
      {/* the ⚑ Flag button left every screen on 25 Oct (Madhav): flags are said to Ananta, and "show my flags" opens My flags */}
    </View>
  );
}

// While voice mode is on and you are on another screen, this pill shows what Ananta is doing; tap it to return to the
// conversation, or End to stop voice right here (Oct 16: voice can be handled from anywhere in the app).
function VoicePill() {
  const live = useVoiceLive();
  const here = useHere();
  const phase = useVoicePhase();
  const narr = useNarrating();
  const me = useMe();
  const ins = useSafeAreaInsets();
  const onNew = usePathname().startsWith("/new");
  if ((!live && !narr) || here?.screen === "ananta") return null;
  const word = narr ? `Explaining ${narr.label}` : phase === "thinking" ? "Ananta is thinking" : phase === "speaking" ? "Ananta is speaking" : "Ananta is listening";
  const dot = phase === "speaking" ? C.good : phase === "thinking" ? C.warn : C.bad;
  return (
    // 12 Nov 2026: in the redesign the pill sat on the place's top row (the market chip, the bell) and took him to the classic Ask. There it
    // now floats just above the bar, and "tap to return" opens the redesign's Ask.
    <View pointerEvents="box-none" style={[{ position: "absolute", left: 0, right: 0, alignItems: "center" },
      onNew ? { bottom: BAR_ROOM + Math.max(ins.bottom, 12) + 8 } : { top: 56 }]}>
      <View style={{ flexDirection: "row", alignItems: "center", backgroundColor: C.text, borderRadius: 999, paddingLeft: 14, paddingRight: 4,
        shadowColor: "#000", shadowOpacity: 0.2, shadowRadius: 6 }}>
        <Pressable onPress={() => goTab(askHome(!!me?.guest))} accessibilityRole="button" accessibilityLabel={`${word}, tap to return`}
          style={{ flexDirection: "row", alignItems: "center", gap: 8, paddingVertical: 7 }}>
          <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: dot }} />
          <Text style={{ color: C.onInk, fontWeight: "600", fontSize: 13 }}>{word} · tap to return</Text>
        </Pressable>
        <Pressable onPress={() => getVoiceApi()?.end()} accessibilityRole="button" accessibilityLabel="End voice" hitSlop={6}
          style={{ marginLeft: 10, backgroundColor: C.bad, borderRadius: 999, paddingHorizontal: 12, paddingVertical: 5 }}>
          <Text style={{ color: C.onInk, fontWeight: "800", fontSize: 12 }}>End</Text>
        </Pressable>
      </View>
    </View>
  );
}

// Caption bar during a tour: what Ananta is saying, with Skip and Stop.
function TourBar() {
  const t = useTour();
  const ins = useSafeAreaInsets();
  const onNew = usePathname().startsWith("/new");
  if (!t.active) return null;
  return (
    <View pointerEvents="box-none" style={{ position: "absolute", left: 12, right: 12, bottom: onNew ? BAR_ROOM + Math.max(ins.bottom, 12) + 8 : 96 }}>
      <View style={{ backgroundColor: C.ink, borderRadius: 16, padding: 14, gap: 10, shadowColor: "#000", shadowOpacity: 0.25, shadowRadius: 10 }}>
        <Text style={{ color: C.inkDim, fontSize: 11, fontWeight: "700", letterSpacing: 0.6 }}>TOUR · {t.i} OF {t.n}</Text>
        <Text style={{ color: C.onInk, fontSize: 15, lineHeight: 21 }}>{t.text}</Text>
        {t.deeper ? (
          <Pressable onPress={() => { tourCommand("deeper"); TTS.stop(); }} style={{ backgroundColor: C.onInk, borderRadius: 10, padding: 9, alignItems: "center" }}>
            <Text style={{ color: C.ink, fontWeight: "800" }}>Go deeper ›</Text>
          </Pressable>
        ) : null}
        <View style={{ flexDirection: "row", gap: 10 }}>
          <Pressable onPress={() => { tourCommand("next"); TTS.stop(); }} style={{ flex: 1, backgroundColor: C.inkBtn, borderRadius: 10, padding: 9, alignItems: "center" }}>
            <Text style={{ color: C.onInk, fontWeight: "700" }}>Skip ›</Text>
          </Pressable>
          <Pressable onPress={() => { tourCommand("stop"); TTS.stop(); }} style={{ flex: 1, backgroundColor: C.accent, borderRadius: 10, padding: 9, alignItems: "center" }}>
            <Text style={{ color: C.onInk, fontWeight: "700" }}>Stop tour</Text>
          </Pressable>
        </View>
      </View>
    </View>
  );
}
