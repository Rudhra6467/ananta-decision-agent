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
// with this. In the same build", logo only). His pick, the same evening, with the bars-outside picture: "This looks more good". The infinity's
// left loop in purple; the strand from its lower left sweeps over the crossing to the top right, blue to cyan, tapering to a point; three bars,
// mint to teal, rise in place of the right loop, their bottoms on its curve; the strand from the loop's top passes under the crossing and ends
// at the first bar. Drawn here as a vector from his file, so it is sharp at every size. scripts/make_icons.py reads MARK3 for the phone's icon
// and the splash, so the icon and the app's own mark are the same symbol (his 10 Dec ask on build 26). The website's icons keep MARK2.
// MARK3-START (read by scripts/make_icons.py; valid JSON)
export const MARK3 = {
  "about": "Madhav's logo, the bars-outside cut (docs/brand/2026-12-15/logo-primary-bars-outside.jpg), as a vector in a 100 x 100 box",
  "grads": {
    "loop": {"from": [14, 42], "to": [40, 68], "stops": [[0, "#A060FF"], [0.6, "#6A3CF5"], [0.8, "#4A34EC"], [1, "#2436B8"]]},
    "sweep": {"from": [30, 66], "to": [82, 31], "stops": [[0, "#5237EE"], [0.3, "#3A6CFF"], [0.62, "#22B4FA"], [1, "#2ED3F7"]]},
    "bars": {"from": [0, 31], "to": [0, 68], "stops": [[0, "#6FF3A8"], [0.45, "#1FD08A"], [1, "#11708C"]]}
  },
  "clips": {
    "under": {"d": "M0 0 H100 V100 H0 Z M56.8 40 L100 40 L100 100 L56.8 100 Z", "rule": "evenodd"},
    "lobe": {"d": "M51.5 59.2 C59 50.6 68 42.2 76.6 37.2 L77.6 26 L90 26 L90 55.5 C90 63.2 84.6 68.6 76.4 68.6 C67.5 68.6 60.4 67.4 55.4 64.6 Z", "rule": "nonzero"}
  },
  "loop": {"d": "M56.4 63.2 C55 60 53 56.5 50 53.6 C44 48 38 43.1 30 43.1 C22 43.1 16.2 48 16.2 54.2 C16.2 60.4 22 65.3 30 65.3", "width": 6.6, "grad": "loop", "clip": "under"},
  "bars": {"rects": [[57, 49, 8.2, 24], [67.6, 41.8, 8.4, 30], [78.4, 31.9, 8.6, 40]], "rx": 2.4, "grad": "bars", "clip": "lobe"},
  "sweep": {"d": "M28.6 61.95 C37 61.95 41 59.3 48.05 51 C56 42 67.5 34.6 82 31.4 C72 39.5 61 48.8 51.95 56.2 C44.5 64.2 38 68.65 28.6 68.65 Z", "grad": "sweep"},
  "disc": "#07061A",
  "ring": [[0, "#8E5CFF"], [0.55, "#3D5AFE"], [1, "#2ED3F7"]],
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
  return (
    <>
      <G clipPath={`url(#${id}c${m.loop.clip})`}>
        <Path d={m.loop.d} stroke={`url(#${id}g${m.loop.grad})`} strokeWidth={m.loop.width} fill="none" />
      </G>
      <G clipPath={`url(#${id}c${m.bars.clip})`} fill={`url(#${id}g${m.bars.grad})`}>
        {m.bars.rects.map((r, i) => <Rect key={i} x={r[0]} y={r[1]} width={r[2]} height={r[3]} rx={m.bars.rx} />)}
      </G>
      <Path d={m.sweep.d} fill={`url(#${id}g${m.sweep.grad})`} />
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
        {Object.entries(m.grads).map(([k, g]) => grad(`${id}g${k}`, g.from, g.to, g.stops))}
        {grad(`${id}r`, [10, 50], [90, 50], m.ring)}
        {Object.entries(m.clips).map(([k, c]) => <ClipPath key={k} id={`${id}c${k}`}><Path d={c.d} clipRule={c.rule as "evenodd" | "nonzero"} /></ClipPath>)}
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
