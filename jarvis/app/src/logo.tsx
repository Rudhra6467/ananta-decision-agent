// Ananta's mark. From 16 Dec 2026 (flag 485): Madhav's own logo, the infinity with rising bars (MARK3 and AnantaMark below; the phone's
// icon and the splash are drawn from MARK3). Until then, and still for the website's icons, MARK2: 10 Nov 2026 (Madhav, the redesign:
// "yes for all your recommendations", Icon A): forged bronze. The A comes first, chiselled
// into six facets lit from the top left; the ring second, steel outside and a thin bronze line inside; Shiva's trishul last, as a faint
// engraving behind the A (full mark only: at button size it vanishes, so the small mark leaves it out). Two cuts:
//   AnantaMark            the small mark: the Ask button, the header, the phone icon (Icon A: the small mark on black)
//   AnantaMark full       the full mark: the opening screen and sign-in
// The mark carries its own colours, so it is the same emblem everywhere. scripts/make_icons.py reads MARK2 below to draw the app icon, the
// splash and the website's icons, so the app and the icons can never drift: change the shapes only here. (Before 10 Nov: a flat yellow A
// with steel prongs; its shapes stay below for the classic screens' old imports.)
import { useId } from "react";
import Svg, { Circle, ClipPath, Defs, G, LinearGradient, Path, RadialGradient, Rect, Stop } from "react-native-svg";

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

// 16 Dec 2026 (flag 485; Madhav's own logo of 15 Dec, docs/brand/2026-12-15, and on 16 Dec: "we should also go with logo changes along
// with this. In the same build", logo only): the infinity, purple to blue, with three green bars rising inside its right loop. Drawn here as
// a vector from his app-icon file, so it is sharp at every size. Four strands whose colours meet where they join (blue at the lower left,
// cyan at the top right, purple below, violet on the left); the strand from the lower left to the top right passes over the other, with a
// soft shadow under it; the bars are clipped by the loop's inside. scripts/make_icons.py reads MARK3 for the phone's icon and the splash,
// so the icon and the app's own mark are the same symbol (his 10 Dec ask on build 26). The website's icons keep MARK2 until he asks.
// MARK3-START (read by scripts/make_icons.py; valid JSON)
export const MARK3 = {
  "width": 8,
  "base": {"d": "M50 50 C40 38 35 35 28 35 C19 35 13 42 13 50 C13 58 19 65 28 65 C35 65 40 62 50 50 C60 38 65 35 72 35 C81 35 87 42 87 50 C87 58 81 65 72 65 C65 65 60 62 50 50 Z", "color": "#5A4CF2"},
  "strands": [
    {"d": "M72 65 C65 65 60 62 50 50 C40 38 35 35 28 35", "from": [72, 65], "to": [28, 35], "stops": [[0, "#7B3FF2"], [0.5, "#3F32C8"], [1, "#8E5CFF"]]},
    {"d": "M72 35 C81 35 87 42 87 50 C87 58 81 65 72 65", "from": [72, 35], "to": [72, 65], "stops": [[0, "#52C6FA"], [0.45, "#3D5AFE"], [1, "#7B3FF2"]]},
    {"d": "M28 35 C19 35 13 42 13 50 C13 58 19 65 28 65", "from": [28, 35], "to": [28, 65], "stops": [[0, "#8E5CFF"], [0.5, "#6A4BF7"], [1, "#3D4BF5"]]}
  ],
  "shadow": {"d": "M41 60.4 C44 57.6 46.6 54.2 50 50 C53.4 45.8 56 42.4 59 39.6", "color": "#04030F", "opacity": 0.6, "width": 11},
  "over": {"d": "M28 65 C35 65 40 62 50 50 C60 38 65 35 72 35", "from": [28, 65], "to": [72, 35], "stops": [[0, "#3D4BF5"], [0.5, "#4482FF"], [1, "#52C6FA"]]},
  "bars": {"clip": [72, 50, 10.9], "rects": [[62.8, 54, 4.2, 14], [68.6, 47.4, 4.2, 20], [74.4, 40.8, 4.2, 27]], "rx": 0.7,
           "from": [0, 40], "to": [0, 62], "stops": [[0, "#8CF57E"], [1, "#12B556"]]},
  "disc": "#07061A",
  "ring": [[0, "#8E5CFF"], [0.55, "#3D5AFE"], [1, "#52C6FA"]],
  "disc_scale": 0.8,
  "icon_bg": "#07061A",
  "icon_scale": 0.7,
  "splash_bg": "#08090B"
};
// MARK3-END

type Stops = (string | number)[][];
function grad(id: string, from: number[], to: number[], stops: Stops) {
  return (
    <LinearGradient key={id} id={id} gradientUnits="userSpaceOnUse" x1={from[0]} y1={from[1]} x2={to[0]} y2={to[1]}>
      {stops.map((s, i) => <Stop key={i} offset={s[0] as number} stopColor={s[1] as string} />)}
    </LinearGradient>
  );
}
// the symbol alone, in its 100 x 100 box (the icon and the splash draw exactly this, from MARK3)
function Symbol3({ id }: { id: string }) {
  const m = MARK3;
  const b = m.bars;
  return (
    <>
      <G fill="none" strokeWidth={m.width} strokeLinecap="butt">
        {/* one plain loop under the four strands, so where they join no seam or overlap shows */}
        <Path d={m.base.d} stroke={m.base.color} strokeLinejoin="round" />
        {m.strands.map((s, i) => <Path key={i} d={s.d} stroke={`url(#${id}s${i})`} />)}
        <Path d={m.shadow.d} stroke={m.shadow.color} strokeOpacity={m.shadow.opacity} strokeWidth={m.shadow.width} strokeLinecap="butt" />
        <Path d={m.over.d} stroke={`url(#${id}o)`} />
      </G>
      <G clipPath={`url(#${id}c)`} fill={`url(#${id}b)`}>
        {b.rects.map((r, i) => <Rect key={i} x={r[0]} y={r[1]} width={r[2]} height={r[3]} rx={b.rx} />)}
      </G>
    </>
  );
}
// The mark everywhere in the app (the top-right button, the Ask button in the bottom bar, the side menu, the opening screen): his symbol on
// a dark disc with a thin purple-to-cyan ring. `full` is kept for older callers; both cuts are the same symbol now.
export function AnantaMark({ size = 24 }: { size?: number; full?: boolean; color?: string }) {
  const id = "am" + useId().replace(/[^a-zA-Z0-9]/g, "");          // one set of gradients per mark on the page
  const m = MARK3;
  return (
    <Svg width={size} height={size} viewBox="0 0 100 100" fill="none" accessibilityLabel="Ananta">
      <Defs>
        {m.strands.map((s, i) => grad(`${id}s${i}`, s.from, s.to, s.stops))}
        {grad(`${id}o`, m.over.from, m.over.to, m.over.stops)}
        {grad(`${id}b`, m.bars.from, m.bars.to, m.bars.stops)}
        {grad(`${id}r`, [10, 50], [90, 50], m.ring)}
        <ClipPath id={`${id}c`}><Circle cx={m.bars.clip[0]} cy={m.bars.clip[1]} r={m.bars.clip[2]} /></ClipPath>
      </Defs>
      <Circle cx={50} cy={50} r={48} fill={m.disc} />
      <Circle cx={50} cy={50} r={47} stroke={`url(#${id}r)`} strokeWidth={size < 40 ? 2.4 : 1.6} />
      <G transform={`translate(50 50) scale(${m.disc_scale}) translate(-50 -50)`}><Symbol3 id={id} /></G>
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
export const MARK_COLORS = { "disc": "#07061A", "ring": "#2C2F35", "steelTop": "#A9AEB8", "steelMid": "#666A73", "steelBottom": "#4C5058", "gold": "#C2925F" };
// MARK-SHAPES-END
