# Ananta logo, designed by Madhav (15 Dec 2026)

Madhav shared these in chat on Tue 15 Dec 2026 ("New logo I designed for ananta"). He said yes to building them after the first live step ("Yes add to the list, let's get this done"), as flag 485 on the open list.

| File | What it is | Use |
|---|---|---|
| `logo-primary-bars-inside-appicon.jpg` | Infinity loop (purple to blue) with green rising bars inside the right loop, "Ananta" below | **The app icon** (submark, without the word) and the primary logo: the most compact, reads at icon size |
| `logo-primary-bars-outside.jpg` | Infinity whose right stroke rises into green bars outside the loop, "Ananta" below | Large placements (website hero, decks); too wide for a square icon |
| `logo-horizontal-white.jpg` | White infinity with small green bars inside, "Ananta" to the right | One-colour uses: notifications, headers, the watch, dark backgrounds |
| `logo-suite-sheet.jpg` | Madhav's suite sheet: primary, secondary, submark, and where each is used | Reference |

## Agreed in chat (15 Dec)

- **App icon:** the bars-inside version, symbol only. It replaces build 26's bright A in its ring.
- **The white (light) theme** needs a dark-text version of the wordmark: the white "Ananta" disappears on white.
- **A third theme beside dark titanium ("bat") and white ("light"):** based on the logo's purple-to-blue, not a green tint. In a trading app, green means "up" or "profit", so a green-tinted app blurs gains and losses. Green stays for gains only. If Madhav still wants green, use a teal or mint clearly apart from the gain green.
- **Timing:** after the first live step. From Sat 19 Dec the scope freeze lets only fixes land, and the Markets redesign is the one exception. Its own app build follows the app change checklist (`claude/guide-2026-12-12-app-change-checklist.md`), with pictures to Madhav before it lands.

Themes live in `jarvis/app/src/theme.ts` (ThemeName `bat` and `light`; glass in `src/glass.tsx`).
