// Registers this phone for Ananta push alerts. Needs an Expo project id (set once with `eas init`);
// until then it quietly reports why it could not register.
//
// 10 Dec 2026 (build 26, flag 392; Madhav, 3 Dec: "Yes go ahead and complete them"): a tapped note opens its own place, also when the app
// was closed. The service sends each note's destination in its data since 5 Dec (flag 391, src/intelligence/paper_watch.py note_shape):
// {kind: india | crypto | system, url: the app's own route, item: "flag 430" when the note is about one open-list item}. A note has two
// buttons, Open and Later (category "ananta_note"); Later opens nothing and the note stays in Notices. Nothing here answers anything: a yes on
// a rule or on live money is never given from the lock screen, only inside the app.
import * as Notifications from "expo-notifications";
import * as Device from "expo-device";
import Constants from "expo-constants";
import { Platform } from "react-native";
import { router } from "expo-router";
import { api } from "./api";
import { getMarket, setMarket, type Market } from "./market";

export const NOTE_CATEGORY = "ananta_note";

export async function registerPush(): Promise<string> {
  if (!Device.isDevice) return "push needs a real phone";
  const projectId = (Constants.expoConfig as any)?.extra?.eas?.projectId ?? (Constants as any).easConfig?.projectId;
  if (!projectId) return "push not set up yet (needs an Expo project id)";
  // the time-sensitive ask (urgent notes come through a Focus); iOS ignores it where the app has no such entitlement
  const perm = await Notifications.requestPermissionsAsync({ ios: { allowAlert: true, allowBadge: true, allowSound: true, allowTimeSensitive: true } } as any);
  if (perm.status !== "granted") return "notifications not allowed";
  await noteButtons();
  const t = (await Notifications.getExpoPushTokenAsync({ projectId })).data;
  await api("/push/register", { token: t, device: Device.modelName ?? "phone" });
  return "push registered";
}

// The two buttons under a note. "Open" brings the app forward on the note's place; "Later" does not open the app.
export async function noteButtons(): Promise<void> {
  if (Platform.OS === "web") return;
  try {
    await Notifications.setNotificationCategoryAsync(NOTE_CATEGORY, [
      { identifier: "open", buttonTitle: "Open", options: { opensAppToForeground: true } },
      { identifier: "later", buttonTitle: "Later", options: { opensAppToForeground: false } },
    ]);
  } catch { /* the note still comes without its buttons */ }
}

// Where a tapped note goes, as pure data (tested in tests/test_app_note_taps_392.py by reading this file's rules).
export function noteTarget(data: any, action?: string): { skip: boolean; market?: Market; item?: string; url: string } {
  if (action === "later") return { skip: true, url: "" };
  const d = data && typeof data === "object" ? data : {};
  const kind = String(d.kind || "");
  const market = kind === "india" || kind === "crypto" ? (kind as Market) : undefined;
  const url = typeof d.url === "string" && d.url.startsWith("/") && !d.url.startsWith("//") ? d.url : "/page?place=notices";
  const item = typeof d.item === "string" && /^flag \d{1,4}$/.test(d.item) ? d.item : undefined;
  return { skip: false, market, item, url: item ? "/page?place=notices" : url };
}

// One open-list item's sheet, found in the open list's own page (each item's sheet is labelled "... · flag 430").
export function findItemSheet(page: any, item: string): any | null {
  const want = item.toLowerCase();
  for (const p of page?.parts || []) {
    for (const r of p?.rows || []) {
      const s = r?.to?.sheet;
      if (s && String(s.label || "").toLowerCase().endsWith(want)) return s;
    }
  }
  return null;
}

const handled = new Set<string>();
export async function openNote(resp: Notifications.NotificationResponse | null | undefined): Promise<void> {
  if (!resp) return;
  const id = resp.notification?.request?.identifier || "";
  if (id && handled.has(id)) return;                          // the same tap seen by the listener and by the cold-start read
  if (id) handled.add(id);
  const t = noteTarget(resp.notification?.request?.content?.data, resp.actionIdentifier);
  if (t.skip) return;
  if (t.market && t.market !== getMarket()) { try { await setMarket(t.market); } catch { /* stays on this market */ } }
  router.push(t.url as any);
  if (!t.item) return;
  try {
    const page = await api(`/v3/place/openlist?m=${t.market || getMarket() || "india"}`);
    const s = findItemSheet(page, t.item);
    if (s) { const { openSheet } = await import("./place"); openSheet(s); }
  } catch { /* Notices is open; the item is on it */ }
}

// Started once after sign-in (app/_layout.tsx): taps while the app runs, and the tap that opened a closed app.
let started = false;
export function startNoteTaps(): void {
  if (started || Platform.OS === "web") return;
  started = true;
  noteButtons();
  Notifications.addNotificationResponseReceivedListener((r) => { openNote(r); });
  Notifications.getLastNotificationResponseAsync().then((r) => openNote(r)).catch(() => {});
}
