// 10 Dec 2026 (build 26, flag 392; Madhav, 3 Dec: "Yes go ahead and complete them"): the Notifications box in More. Which kinds of phone
// note come (India, Crypto, System), read from and saved to the service (GET/POST /v3/notes/settings, flag 391, 5 Dec), and the service's
// own words for the rule: an urgent note always comes; routine notes are quiet, and every note that is not urgent is quiet at night.
import { useState } from "react";
import { Platform, Switch, Text, View } from "react-native";
import * as Notifications from "expo-notifications";
import { api } from "./api";
import { C } from "./theme";
import { T, card } from "./place";
import { showToast } from "./visitor";
import { useData } from "./useData";

export function NoteSettings() {
  const { data: d, reload } = useData<any>("/v3/notes/settings", 0);
  const [busy, setBusy] = useState<string | null>(null);
  const kinds: any[] = d?.kinds || [];
  if (!d || !kinds.length) return null;                     // a guest, or the service has not answered: nothing to switch
  const flip = async (kind: string, on: boolean) => {
    setBusy(kind);
    try { await api("/v3/notes/settings", { kind, on }); reload(); }
    catch (e: any) { showToast(e?.message ?? "Not changed"); }
    finally { setBusy(null); }
  };
  const openPhoneSettings = async () => {
    if (Platform.OS === "web") return;
    try { const { Linking } = await import("react-native"); await Linking.openSettings(); } catch { /* the phone's own Settings, Ananta */ }
  };
  return (
    <View style={[card(), { paddingHorizontal: 16, paddingVertical: 12, gap: 4 }]} accessibilityLabel="Notifications">
      <Text accessibilityRole="header" style={[T.title, { color: C.text, marginBottom: 4 }]}>Notifications</Text>
      {kinds.map((k, i) => (
        <View key={k.kind} style={{ flexDirection: "row", alignItems: "center", gap: 12, minHeight: 52, borderTopWidth: i ? 1 : 0, borderTopColor: C.line2 }}>
          <Text style={[T.row, { color: C.text, flex: 1 }]}>{k.label} notes</Text>
          <Switch value={!!k.on} disabled={busy === k.kind} onValueChange={(v) => flip(k.kind, v)} accessibilityLabel={`${k.label} notes`}
            trackColor={{ true: C.accent, false: C.line }} />
        </View>
      ))}
      {d.rule ? <Text style={[T.meta, { color: C.dim, fontWeight: "500", paddingTop: 6 }]}>{d.rule}</Text> : null}
      {Platform.OS !== "web" ? (
        <Text onPress={openPhoneSettings} accessibilityRole="link" style={[T.meta, { color: C.gold, paddingTop: 8, paddingBottom: 4 }]}>
          Sounds, banners and urgent notes in a Focus: the phone's Settings › Ananta
        </Text>
      ) : null}
    </View>
  );
}

// for a quick check from the app's own tests: the permission the phone gave, including time-sensitive where iOS supports it
export async function notePermission(): Promise<string> {
  try {
    const p: any = await Notifications.getPermissionsAsync();
    const ts = p?.ios?.allowsTimeSensitive;
    return `${p.status}${ts === true ? " · urgent notes allowed in a Focus" : ""}`;
  } catch { return "unknown"; }
}
