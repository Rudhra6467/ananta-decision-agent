// Ananta's mark. From 19 Dec 2026 (flag 485): Madhav's own A with the ribbon and three bars (MARK5 and AnantaMark below; the phone's icon and the splash are
// drawn from MARK5). Until then, and still for the website's icons, MARK2: 10 Nov 2026 (Madhav, the redesign:
// "yes for all your recommendations", Icon A): forged bronze. The A comes first, chiselled
// into six facets lit from the top left; the ring second, steel outside and a thin bronze line inside; Shiva's trishul last, as a faint
// engraving behind the A (full mark only: at button size it vanishes, so the small mark leaves it out). Two cuts:
//   AnantaMark            the small mark: the Ask button, the header, the phone icon (Icon A: the small mark on black)
//   AnantaMark full       the full mark: the opening screen and sign-in
// The mark carries its own colours, so it is the same emblem everywhere. scripts/make_icons.py reads MARK2 below to draw the app icon, the
// splash and the website's icons, so the app and the icons can never drift: change the shapes only here. (Before 10 Nov: a flat yellow A
// with steel prongs; its shapes stay below for the classic screens' old imports.)
import { useId } from "react";
import Svg, { Circle, ClipPath, Defs, G, LinearGradient, Path, RadialGradient, Stop } from "react-native-svg";

// MARK2-START (read by scripts/make_icons.py; valid JSON)
export const MARK2 = {
  "facets": {
    "lo": "M50 12 L16 86 L23.2 86 L50 27.2 Z",
    "li": "M50 27.2 L23.2 86 L30.5 86 L37.2 70.5 L43.1 57.5 L50 42.5 Z",
    "ri": "M50 27.2 L50 42.5 L56.9 57.5 L62.8 70.5 L69.5 86 L76.8 86 Z",
    "ro": "M50 12 L50 27.2 L76.8 86 L84 86 Z",
    "bt": "M43.1 57.5 L56.9 57.5 L59.85 64 L40.15 64 Z",
    "bb": "M40.15 64 L59.85 64 L62.8 70.5 L37.2 70.5 Z"
  },
  "small": {"lo": "#EBC896", "li": "#8A5F36", "ri": "#C2925F", "ro": "#7A5330", "bt": "#D9B07C", "bb": "#5A3A1D", "edge": "#FFE9C4"},
  "full": {"lo": "#CDA271", "li": "#6F4A29", "ri": "#A67A4A", "ro": "#5E3E21", "bt": "#B88B59", "bb": "#452C15", "edge": "#F0D2A4"},
  "disc": ["#1A1C20", "#08090B"],
  "steel": ["#C3C8D1", "#6F747D", "#3A3D44"],
  "bronze": ["#E2BC8A", "#A67A4A", "#55371D"],
  "engraving": {"fill": "#1E2125", "stroke": "#4A4E57"},
  "blades": [
    "M50 3 C52.4 10.5 56.6 16.4 58 22.6 C55.4 24.4 53.6 26.6 52.8 30 L47.2 30 C46.4 26.6 44.6 24.4 42 22.6 C43.4 16.4 47.6 10.5 50 3 Z",
    "M45 67.5 C31 67.5 18 61 18 46.5 C18 40.6 19.4 35.6 21 31 L14.6 31.6 C19.4 27 21.4 20.6 22.4 10.5 C27.6 17.6 30.2 26.4 26.8 34.6 C24.6 39.6 23.4 43 23.4 46.8 C23.4 50.8 25.6 53.8 30 56.4 C34.6 59.4 40 61.6 45 61.6 Z",
    "M55 67.5 C69 67.5 82 61 82 46.5 C82 40.6 80.6 35.6 79 31 L85.4 31.6 C80.6 27 78.6 20.6 77.6 10.5 C72.4 17.6 69.8 26.4 73.2 34.6 C75.4 39.6 76.6 43 76.6 46.8 C76.6 50.8 74.4 53.8 70 56.4 C65.4 59.4 60 61.6 55 61.6 Z"
  ],
  "hull": "M0 0 H100 V100 H0 Z M50 22.4 L77.8 82.2 L22.2 82.2 Z",
  "a_transform": "translate(50 52.6) scale(0.8) translate(-50 -49)",
  "engraving_transform": "translate(50 48.5) scale(0.84) translate(-50 -50)",
  "icon_bg": "#08090B",
  "icon_scale": 0.86
};
// MARK2-END

// 19 Dec 2026, afternoon (flag 485; Madhav, with his own drawing: "Once and final. I designed the logo. A, but I want it in boxed color. Logo
// locked now with other changes", the box drawn round the brown Ask button; then his pick of two cuts: "Brown A on cream"). The A is the
// button's own brown (the white theme's gold, #8A5A2B), on the cream of his picture. It replaced the endless line (that morning, never on his
// phone; git bcdf3089 and docs/brand/2026-12-19 keep it). scripts/make_icons.py reads MARK5 for the phone's icon and the splash, so the icon
// and the app's own mark are the same symbol (his 10 Dec ask on build 26). The website's icons keep MARK2.
// MARK5-START (read by scripts/make_icons.py; valid JSON)
export const MARK5 = {
  "about": "Madhav's own A with the ribbon and three rising bars (docs/brand/2026-12-19-a), in the app's button brown, as a vector in a 100 x 100 box",
  "brown": "#8A5A2B",
  "parts": [
    {"name": "right leg, upper, in the fold's shade", "d": "M 50.55 39.81 L 51.5 34.5 L 57 32 L 62.2 32.6 L 63.95 35.05 L 68.62 43.2 C 64.6 43.5 60.4 45.1 55.98 48.78 Z", "fill": {"from": [54.21, 36.71], "to": [64.17, 45.57], "stops": [[0, "#5E3A18"], [1, "#8A5A2B"]]}},
    {"name": "right leg, lower, under the ribbon", "d": "M 76.14 60.6 L 82.45 72.37 C 83.78 74.81 82.11 77.13 79.68 77.13 L 72.81 77.13 C 71.04 77.13 70.15 76.36 69.27 74.81 L 64.9 67.2 C 69.4 65.9 73.1 63.8 76.14 60.6 Z", "fill": {"from": [70.82, 64.95], "to": [76.36, 76.58], "stops": [[0, "#5E3A18"], [1, "#8A5A2B"]]}},
    {"name": "left leg and the top", "d": "M 17.55 71.59 L 40.59 29.18 C 45.13 20.88 56.2 20.88 60.63 29.18 L 63.95 35.05 C 58.08 32.5 52.99 35.27 50.55 39.81 L 37.04 64.73 L 34.16 69.82 L 31.62 74.36 C 30.51 76.36 29.4 77.13 27.41 77.13 L 20.65 77.13 C 17.44 77.13 16.22 74.14 17.55 71.59 Z", "fill": {"from": [49.78, 23.42], "to": [27.63, 75.47], "stops": [[0, "#9A6835"], [0.55, "#8A5A2B"], [1, "#8A5A2B"]]}},
    {"name": "three rising bars", "d": "M 46.79 58.75 C 46.79 58.08 47.12 57.75 47.67 57.53 L 51.11 56.48 C 52.21 56.2 52.99 56.76 52.99 57.75 L 52.99 66.83 L 46.79 66.83 Z M 55.2 54.65 C 55.2 53.99 55.54 53.65 56.09 53.43 L 59.41 52.38 C 60.52 52.1 61.3 52.66 61.3 53.65 L 61.3 66.17 L 55.2 66.83 Z M 63.51 50.44 C 63.51 49.78 63.84 49.45 64.4 49.22 L 67.72 48.17 C 68.83 47.9 69.6 48.45 69.6 49.45 L 69.6 61.96 L 63.51 65.28 Z", "fill": {"from": [49.78, 47.79], "to": [49.78, 66.61], "stops": [[0, "#8A5A2B"], [1, "#8A5A2B"]]}},
    {"name": "the ribbon", "d": "M 17.89 76.02 C 21.65 67.83 28.52 64.73 37.04 64.73 C 43.13 64.73 48.67 65.61 54.87 65.39 C 66.61 64.62 75.58 57.31 75.58 51.99 C 75.58 47.79 72.15 45.13 66.94 45.13 C 63.07 45.13 59.74 46.35 55.98 48.78 C 59.97 44.68 64.17 42.58 69.16 42.58 C 76.13 42.58 81.12 47.01 81.12 52.55 C 81.12 62.4 68.05 70.38 51.22 70.38 C 45.9 70.38 42.03 69.6 37.04 69.6 C 29.29 69.6 24.53 71.93 21.65 77.13 L 20.65 77.13 C 19.44 77.13 18.55 76.69 17.89 76.02 Z", "fill": {"from": [18.77, 75.47], "to": [80.79, 52.21], "stops": [[0, "#B27D48"], [0.3, "#C99A66"], [1, "#B27D48"]]}}
  ],
  "disc": "#FBEBDA",
  "ring": "#D9BC9A",
  "disc_scale": 0.94,
  "disc_lift": 1.6,
  "icon_bg": "#FBEBDA",
  "icon_scale": 1,
  "splash_bg": "#FBEBDA",
  "splash_scale": 0.8
};
// MARK5-END

type Stops = (string | number)[][];
function grad(id: string, from: number[], to: number[], stops: Stops) {
  return (
    <LinearGradient key={id} id={id} gradientUnits="userSpaceOnUse" x1={from[0]} y1={from[1]} x2={to[0]} y2={to[1]}>
      {stops.map((s, i) => <Stop key={i} offset={s[0] as number} stopColor={s[1] as string} />)}
    </LinearGradient>
  );
}
// the symbol alone, in its 100 x 100 box (the icon and the splash draw exactly this, from MARK5)
function Symbol5({ id }: { id: string }) {
  return <>{MARK5.parts.map((p, i) => <Path key={i} d={p.d} fill={`url(#${id}p${i})`} />)}</>;
}
// The mark everywhere in the app (the top-right button, the Ask button in the bottom bar, the side menu, the opening screen): his A on a
// cream disc with a thin tan ring. `full` is kept for older callers; both cuts are the same symbol.
export function AnantaMark({ size = 24 }: { size?: number; full?: boolean; color?: string }) {
  const id = "am" + useId().replace(/[^a-zA-Z0-9]/g, "");          // one set of gradients per mark on the page
  const m = MARK5;
  return (
    <Svg width={size} height={size} viewBox="0 0 100 100" fill="none" accessibilityLabel="Ananta">
      <Defs>{m.parts.map((p, i) => grad(`${id}p${i}`, p.fill.from, p.fill.to, p.fill.stops))}</Defs>
      <Circle cx={50} cy={50} r={48} fill={m.disc} />
      <Circle cx={50} cy={50} r={47} stroke={m.ring} strokeWidth={size < 40 ? 2.4 : 1.6} />
      <G transform={`translate(50 ${50 - m.disc_lift}) scale(${m.disc_scale}) translate(-50 -50)`}><Symbol5 id={id} /></G>
    </Svg>
  );
}

// 14 Nov 2026 to 16 Dec 2026: the forged-bronze A over Shiva's trishul (MARK2 above). Kept, unused in the app, for the website's icons
// (scripts/make_icons.py) until Madhav asks for them to change too.
const SILVER = { fill: "#262A30", stroke: "#AEB4BE" };
export function AnantaMarkBronze({ size = 24, full = true }: { size?: number; full?: boolean; color?: string }) {
  const id = "am" + useId().replace(/[^a-zA-Z0-9]/g, "");          // one set of gradients per mark on the page
  const c = full ? MARK2.full : MARK2.small;
  const small = size < 80;
  const eng = small ? SILVER : MARK2.engraving;
  const order = ["lo", "li", "ri", "ro", "bt", "bb"] as const;
  return (
    <Svg width={size} height={size} viewBox="0 0 100 100" fill="none">
      <Defs>
        <RadialGradient id={id + "d"} cx={50} cy={42} r={52} gradientUnits="userSpaceOnUse">
          <Stop offset={0} stopColor={MARK2.disc[0]} /><Stop offset={1} stopColor={MARK2.disc[1]} />
        </RadialGradient>
        <LinearGradient id={id + "s"} gradientUnits="userSpaceOnUse" x1={20} y1={4} x2={80} y2={96}>
          <Stop offset={0} stopColor={MARK2.steel[0]} /><Stop offset={0.45} stopColor={MARK2.steel[1]} /><Stop offset={1} stopColor={MARK2.steel[2]} />
        </LinearGradient>
        <LinearGradient id={id + "b"} gradientUnits="userSpaceOnUse" x1={20} y1={8} x2={80} y2={92}>
          <Stop offset={0} stopColor={MARK2.bronze[0]} /><Stop offset={0.5} stopColor={MARK2.bronze[1]} /><Stop offset={1} stopColor={MARK2.bronze[2]} />
        </LinearGradient>
        {full ? <ClipPath id={id + "h"}><Path d={MARK2.hull} clipRule="evenodd" /></ClipPath> : null}
      </Defs>
      <Circle cx={50} cy={50} r={48} fill={`url(#${id}d)`} />
      <Circle cx={50} cy={50} r={46.4} stroke={`url(#${id}s)`} strokeWidth={full ? 3 : 3.6} />
      <Circle cx={50} cy={50} r={43.2} stroke={`url(#${id}b)`} strokeWidth={full ? 1.1 : 1.6} />
      {full ? (
        <G clipPath={`url(#${id}h)`}>
          <G transform={MARK2.engraving_transform} fill={eng.fill} stroke={eng.stroke} strokeWidth={small ? Math.min(1.6, 0.45 * 80 / Math.max(size, 24) + 0.3) : 0.45} strokeLinejoin="round">
            {MARK2.blades.map((d, i) => <Path key={i} d={d} />)}
          </G>
        </G>
      ) : null}
      <G transform={MARK2.a_transform}>
        {order.map((k) => <Path key={k} d={MARK2.facets[k]} fill={c[k]} />)}
        <Path d="M50 12 L16 86" stroke={c.edge} strokeWidth={0.875} strokeLinecap="round" opacity={0.85} />
        <Path d="M50 27.2 L76.8 86" stroke={c.edge} strokeWidth={0.5} opacity={0.35} />
      </G>
    </Svg>
  );
}

// ---- before 10 Nov: the flat mark's shapes, kept for old imports (MARK_COLORS.disc is the orb's disc)
// MARK-SHAPES-START
export const TRISHUL = MARK2.blades;
export const LETTER_A = "M50 20 L79 82 L66 82 L60 68 L40 68 L34 82 L21 82 Z M50 41 L56 57 L44 57 Z";
export const MARK_COLORS = { "disc": "#FBEBDA", "ring": "#2C2F35", "steelTop": "#A9AEB8", "steelMid": "#666A73", "steelBottom": "#4C5058", "gold": "#C2925F" };
// MARK-SHAPES-END
