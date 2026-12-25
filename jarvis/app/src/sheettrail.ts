// The trail of sheet pages (flag 582, Thu 24 Dec 2026). Madhav, in chat, with five photos from Home through the options line to one trade:
// "there is no proper way to go back and forth between the sheet pages ... After opening option line and a trade in that. There is no way
// back from that trade page, I can either close it or minimise it ... Only in sheet pages I am encountering it." Then: "have it this Saturday".
//
// A sheet page (a place or a page drawn in the sheet, src/place.tsx PlaceSheet) opened from another sheet page keeps the one it came from,
// so the back arrow, Android's back, a swipe in from the left edge and Escape on the web go back to it, at the stop it rested at and as far
// down as it was read. The X, a drag or a fling down, the dimmed screen, Ask and a tab still close the whole sheet, trail and all.
// Applies to: a sheet page opened from another sheet page that is up. Not to: the open list's cards (ItemSheet), pages pushed as screens,
// a sheet opened from the screen behind while a trade's page is minimised (that one replaces it, as before).
//
// Nothing here draws and nothing here imports React Native, so tests/test_sheet_back_582.py runs this very file with node.

export const TRAIL_MAX = 8;                // past eight steps the oldest is let go, so a long walk never grows without end

export type SheetLike = {
  place?: string; page?: any; key?: string; peek?: any; full?: boolean; mini?: boolean;
  trail?: SheetLike[];                     // the sheet pages it came from, the nearest last
  via?: "push" | "back";                   // how it came: opened from the page before it, or back to it
  at?: number;                             // the stop it rests at now (0 full, the 78% stop between, 1 minimised), kept by the sheet as it moves
  from?: number;                           // the stop of the page it took the place of: it starts there, so the sheet never drops and rises
  y?: number;                              // how far down it was read, kept as it scrolls
  [k: string]: any;
};

export const inStack = (s: any): boolean => !!(s && (s.place || s.page));

/** The same sheet page: the same page by its key or its content (two quick taps on one row carry the same page), or the same place. */
export function samePage(a: any, b: any): boolean {
  if (!a || !b) return false;
  if (a.page || b.page) return (!!a.key && a.key === b.key) || (!!a.page && a.page === b.page);
  return !!a.place && a.place === b.place;
}

const stopOf = (s: SheetLike | null | undefined): number | undefined =>
  s && typeof s.at === "number" && s.at >= 0 && s.at < 1 ? s.at : undefined;

/** What the sheet holds once s is opened over cur: s with the trail when both are sheet pages and cur is up (not the small bar); else s as it is.
    The page that is up already stays, with its trail (25 Dec 2026, 565: a double tap put one trade in the trail twice, and back showed it again). */
export function opened(cur: SheetLike | null | undefined, s: SheetLike): SheetLike {
  if (!cur || !inStack(cur) || !inStack(s) || cur.mini) return s;
  if (samePage(cur, s)) return cur;
  return { ...s, trail: [...(cur.trail || []), cur].slice(-TRAIL_MAX), via: "push", from: stopOf(cur) };
}

/** What the sheet holds after one step back, or null when there is nothing to go back to. */
export function back(cur: SheetLike | null | undefined): SheetLike | null {
  const trail = cur?.trail;
  if (!cur || !trail || !trail.length) return null;
  return { ...trail[trail.length - 1], trail: trail.slice(0, -1), via: "back", from: stopOf(cur), mini: false };
}

/** The stop a sheet page opens at: where it rested when it comes back; a full page full; the stop of the page before when it comes from it. */
export function startStop(s: SheetLike | null | undefined, full: boolean, big: number): number {
  const was = stopOf(s);
  if (s?.via === "back" && was !== undefined) return was;
  if (full) return 0;
  if (s?.via === "push" && typeof s.from === "number" && s.from >= 0 && s.from < 1) return s.from;
  return big;
}

/** Where the sheet starts when a page comes or goes back: the stop of the page it takes the place of; undefined for a sheet rising from below. */
export function startFrom(s: SheetLike | null | undefined): number | undefined {
  return s?.via && typeof s.from === "number" && s.from >= 0 && s.from < 1 ? s.from : undefined;
}

/** The back arrow's words for VoiceOver: "Back to Options trades", or "Back" when the page before has no name yet. */
export function backWords(cur: SheetLike | null | undefined, titleOf?: (s: SheetLike) => string | undefined): string {
  const prev = cur?.trail?.[cur.trail.length - 1];
  const t = prev ? String(prev.page?.title || titleOf?.(prev) || prev.peek?.label || "").trim() : "";
  return t ? `Back to ${t}` : "Back";
}
