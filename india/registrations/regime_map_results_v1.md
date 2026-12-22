# The regime map v1: results (flag 390), Fri 11 Dec 2026

Run exactly as written in `regime_map_v1.md` (committed 606731c0 and pushed before any number below was computed). Code `regime_map_v1.py` (beside this file), numbers `regime_map_results_v1.json`. Research years only: every read cut at 2023-12-31 at the file filter; nothing sealed read; nothing pinned changed. Run time 13 seconds.

**What this is for.** To adapt, not to predict: day-to-day direction is close to a coin flip. The map describes how each line did in each kind of market, on history. It never predicts. **It is reporting only:** no book, rule, size, gate or call uses it until Madhav decides any use, and any use goes through the change door with his written yes.

## In plain words

1. **The kind of market mostly moves our picks and random picks together; it rarely changes whether a line beats random.** In a strong, panicky or calm market the practice-book families and OHL1 rise or fall with random picks on the same days. The state tells you about the tide, not about the picking.
2. **Only the options line (SP1) beats random across the board.** Nifty: +3.7 bp a trade against random's -1.0 (better by +4.7 bp, 1,440 days, 2017-2023), "full size" in 9 of the 11 states with enough days. Bank Nifty: better by +3.5 bp (1,119 days), "full size" in 6 of 9. No state is clearly worse than random for either index.
3. **The options line's weak spot is the commonest market: a calm, broad uptrend** (trend up, VIX under 15.5, breadth over 76%: 508 of 4,881 market days). There Nifty made -2.8 bp a trade, about level with random (-0.3), band "less". Bank Nifty's weak spots are calm uptrends with middling breadth (-3.0 bp a trade, 138 days), uptrends with mid VIX and strong breadth (-3.3 bp, 64 days) and calm mixed markets (-7.1 bp, 66 days), band "less". None of these is clearly worse than random (all p above 0.3), so they are leanings, not findings.
4. **Breakouts do worst in rough markets.** Against random on the same days: -1.9 points a trade when VIX is over 20, -1.9 when breadth is weak, -1.8 in a downtrend. The only state where they both made money and matched random is the calm, broad uptrend (+0.06% a trade, +0.17 over random). Overall -0.78 points a trade against random (3,605 days, 2005-2023): "pause" on history, as the live practice book also showed.
5. **Reversals are the mirror image: they lose in uptrends and earn in panics.** In uptrends -1.06 points a trade against random; in downtrends +0.62. Best in a down market with VIX over 20 and weak breadth: +6.2% a trade, +1.7 over random (246 days, 10 years). Worst in the pre-2009 strong uptrend: -3.9% a trade, -3.5 against random (225 days).
6. **Pullbacks are close to random everywhere** (-0.22 points a trade overall, not clear). Worst in an uptrend with mid VIX and middling breadth (-1.7% a trade, -1.15 against random, 211 days) and with VIX over 20 and strong breadth (-1.25 against random).
7. **OHL1 loses in every kind of market**, about -0.2% a trade after costs, the same as random entries on the same days (-0.00 overall). "Pause" in 13 of the 15 states with enough days. The two exceptions are small high-VIX, weak-breadth cells (46 and 156 days) that do not change the reading: the registered study failed on costs (flag 389), and no market state rescues it.
8. **The managed book has no history** from 2000-2023 in records. It is listed, not filled in.
9. **Many states are thin.** Downtrends with calm VIX barely happen (Nifty below both averages with VIX under 15.5: 43 market days in the 15 years with VIX on file). Six states have under 40 days for every line (listed below). The intraday lines only have 2015-2023 or 2017-2023, so most of their states rest on 2 to 7 years, often one episode.

**Against chance.** With 9 to 22 state cells per line at a 0.05 bar, about one cell in 20 crosses by luck. Breakouts (6 of 20 cells clearly worse than random), OHL1 (13 of 15 clearly losing) and reversals (6 of 22 clearly losing) cross well above luck; SP1 (0 cells either way), pullbacks (2 of 21 worse) do not. So: the poor results of breakouts, reversals-outside-panics and OHL1 are real on history; the leanings of SP1 and pullbacks by state are not distinguishable from luck.

**The three abilities tests of Wed 9 Dec**, read into the map (`abilities_tests_results_v1.md`, not recomputed): all three FAIL on Bank Nifty 2017-2023. No options shorts against an uptrend (flag 365): +0.34 bp a day, p 0.30. Skip trades whose edge is under its own error (flag 345): -2.81 bp a day. Macro stay-out days (flag 413): -0.01 bp a day. The map agrees: SP1 does not lose to random in uptrends (Nifty +4.2, Bank Nifty +3.4 bp a trade over random), so a trend filter has little to remove.

**Read with care.** The years are SEEN: description, never confirmation. SP1's yardstick is a random choice among every point, exit and direction the line could take that day, which on average loses to its costs; beating it is easier than making money. The stock families' 20-session holds overlap, so their days are not independent. SP1's option returns are synthetic, so the map uses index basis points. "Pause" can come from losing outright even when level with random (OHL1, several breakout cells): both numbers are shown.

## The map

Each cell: the band, then the line's own result / the line against random on the same days (both in the column's unit), then the days. FULL = full size, less = less, PAUSE = pause, few = too few days to say (under 40). Market days = all Nifty sessions in that state, 2003-2023.

| State (trend / VIX / breadth) | Market days | SP1 Nifty (bp) | SP1 Bank Nifty (bp) | Breakouts (%) | Pullbacks (%) | Reversals (%) | OHL1 (%) | Managed book |
|---|---|---|---|---|---|---|---|---|
| all days | 4881 | FULL +3.7 / +4.7 (1440) | FULL +2.8 / +3.5 (1119) | PAUSE -0.30 / -0.78 (3605) | less -0.09 / -0.22 (2955) | PAUSE -0.33 / -0.56 (2603) | PAUSE -0.22 / -0.00 (2189) | no history |
| up / low / strong | 508 | less -2.8 / -0.3 (289) | FULL +0.7 / +3.0 (276) | FULL +0.06 / +0.17 (454) | less -0.65 / -0.29 (320) | less -1.06 / -0.88 (210) | PAUSE -0.22 / -0.00 (388) | no history |
| up / low / middle | 331 | FULL +0.3 / +1.5 (203) | less -3.0 / -2.0 (138) | PAUSE -0.01 / -0.73 (309) | FULL +0.48 / +0.19 (208) | less -0.72 / -1.08 (179) | PAUSE -0.25 / -0.01 (265) | no history |
| up / low / weak | 111 | FULL +6.4 / +7.0 (66) | few -1.1 / -1.1 (7) | PAUSE -2.06 / -1.36 (94) | less -0.84 / -0.30 (62) | less -1.52 / -1.12 (79) | PAUSE -0.20 / -0.01 (108) | no history |
| up / mid / strong | 163 | FULL +8.8 / +10.7 (65) | less -3.3 / -2.0 (64) | less -0.38 / -0.85 (153) | FULL +0.72 / +0.60 (114) | less -0.67 / +0.49 (52) | PAUSE -0.21 / -0.00 (91) | no history |
| up / mid / middle | 387 | FULL +9.0 / +9.3 (114) | FULL +11.0 / +12.0 (88) | PAUSE -1.20 / -0.28 (367) | PAUSE -1.73 / -1.15 (211) | PAUSE -1.49 / -0.74 (187) | PAUSE -0.20 / +0.01 (203) | no history |
| up / mid / weak | 82 | few +1.8 / +2.6 (32) | few +37.2 / +35.3 (8) | PAUSE -1.24 / +0.16 (65) | less -0.16 / +1.43 (43) | FULL +1.33 / +2.97 (55) | PAUSE -0.29 / -0.02 (49) | no history |
| up / high / strong | 284 | FULL +11.0 / +12.6 (60) | FULL +0.9 / +1.9 (57) | PAUSE +0.72 / -1.02 (268) | PAUSE +0.74 / -1.25 (198) | FULL +4.32 / +1.14 (87) | PAUSE -0.33 / -0.02 (77) | no history |
| up / high / middle | 204 | FULL +3.2 / +5.1 (65) | FULL +12.7 / +12.7 (47) | less +1.54 / -0.58 (186) | less +0.81 / -1.92 (134) | less -0.58 / -1.53 (92) | PAUSE -0.27 / +0.01 (96) | no history |
| up / high / weak | 70 | few +29.0 / +30.9 (7) | few -32.4 / -24.1 (4) | PAUSE +0.30 / -5.30 (61) | few +0.75 / -0.73 (17) | few -0.72 / -3.93 (21) | few -0.22 / -0.01 (8) | no history |
| up / no VIX on file / strong | 603 | - | - | less -1.07 / -0.55 (422) | less -0.79 / -0.04 (321) | PAUSE -3.86 / -3.49 (225) | - | no history |
| up / no VIX on file / middle | 163 | - | - | less +1.94 / -0.96 (122) | FULL +3.45 / +0.84 (83) | less +2.24 / -0.29 (62) | - | no history |
| up / no VIX on file / weak | 21 | - | - | few -0.43 / -4.38 (19) | few +8.85 / +7.97 (6) | few +8.86 / +1.56 (10) | - | no history |
| mixed / low / strong | 53 | few +7.1 / +6.5 (22) | few +22.8 / +22.2 (26) | few -1.97 / -0.82 (29) | few -1.36 / -1.43 (28) | few -1.35 / -1.25 (20) | few -0.15 / +0.02 (38) | no history |
| mixed / low / middle | 134 | FULL +1.3 / +1.8 (81) | less -7.1 / -6.5 (66) | PAUSE -2.12 / -0.39 (106) | less -1.83 / -0.16 (98) | less -1.63 / -0.22 (97) | PAUSE -0.31 / -0.03 (112) | no history |
| mixed / low / weak | 44 | few +4.8 / +4.7 (24) | few -3.7 / -0.1 (4) | few -1.09 / +1.87 (29) | few -2.15 / +0.95 (37) | PAUSE -3.34 / +0.03 (40) | few -0.20 / -0.04 (32) | no history |
| mixed / mid / strong | 11 | few -52.5 / -43.8 (1) | few +110.5 / +114.3 (2) | few -2.08 / -3.03 (8) | few -1.92 / -3.35 (10) | few +1.03 / -1.89 (8) | few -0.08 / -0.02 (7) | no history |
| mixed / mid / middle | 191 | FULL +18.7 / +20.7 (61) | FULL +16.7 / +19.0 (58) | PAUSE -2.61 / -0.68 (149) | less -1.53 / +0.46 (154) | PAUSE -2.78 / -1.03 (133) | PAUSE -0.16 / -0.02 (138) | no history |
| mixed / mid / weak | 110 | few +12.3 / +13.6 (37) | few -17.2 / -20.5 (22) | less +0.11 / -1.36 (83) | less +0.12 / -0.24 (65) | less +0.33 / -0.66 (79) | PAUSE -0.20 / -0.01 (74) | no history |
| mixed / high / strong | 60 | few +11.8 / +7.0 (26) | few -20.6 / -27.0 (27) | less +2.37 / -2.56 (45) | FULL +4.98 / +0.05 (59) | few +5.22 / +0.55 (36) | few -0.18 / +0.02 (26) | no history |
| mixed / high / middle | 103 | few -8.2 / -5.9 (29) | few -10.5 / -9.4 (31) | PAUSE -1.13 / +1.58 (65) | PAUSE -2.47 / +0.13 (88) | PAUSE -2.89 / -0.62 (81) | few -0.41 / -0.06 (32) | no history |
| mixed / high / weak | 100 | few +19.2 / +16.2 (39) | few +38.6 / +33.0 (28) | PAUSE +3.88 / -3.76 (80) | less +2.34 / -0.89 (47) | less -0.15 / -3.65 (40) | FULL +0.01 / +0.13 (46) | no history |
| mixed / no VIX on file / strong | 65 | - | - | few +2.11 / +0.99 (38) | FULL +0.17 / +0.38 (44) | few +1.79 / +0.69 (35) | - | no history |
| mixed / no VIX on file / middle | 159 | - | - | few +1.31 / -0.61 (37) | less -2.92 / -1.53 (90) | less -0.95 / -1.12 (81) | - | no history |
| mixed / no VIX on file / weak | 103 | - | - | PAUSE -5.62 / +0.56 (49) | few -5.62 / -0.50 (36) | PAUSE -5.55 / -0.80 (47) | - | no history |
| down / low / middle | 14 | few +22.2 / +13.1 (3) | few -51.8 / -71.0 (3) | few -4.24 / -2.86 (13) | few -0.11 / -0.73 (7) | few +0.39 / +2.20 (7) | few -0.14 / +0.06 (14) | no history |
| down / low / weak | 29 | few -1.1 / +1.6 (21) | few -13.6 / -7.6 (13) | few +5.54 / +3.47 (18) | few +5.95 / +3.61 (21) | few +2.67 / +1.28 (19) | few -0.23 / -0.04 (29) | no history |
| down / mid / middle | 57 | few -6.3 / -2.0 (7) | few -5.0 / -2.2 (7) | few -1.69 / +1.28 (36) | few -1.07 / +1.15 (39) | less -1.18 / +1.51 (44) | PAUSE -0.20 / -0.00 (57) | no history |
| down / mid / weak | 178 | FULL +0.3 / +0.1 (70) | few +19.7 / +18.3 (32) | less -0.01 / -0.49 (112) | FULL +1.14 / +0.42 (111) | less +0.39 / -0.34 (151) | PAUSE -0.30 / -0.07 (133) | no history |
| down / high / middle | 18 | few +27.7 / +23.1 (6) | few -4.8 / -12.6 (6) | few +0.18 / -0.98 (11) | few +3.97 / +1.92 (17) | few +0.80 / -2.43 (16) | few -0.25 / +0.00 (10) | no history |
| down / high / weak | 295 | less -0.4 / -0.6 (112) | FULL +3.9 / +4.5 (105) | PAUSE +0.21 / -4.08 (139) | less +2.96 / -0.36 (205) | FULL +6.24 / +1.69 (246) | less -0.10 / +0.05 (156) | no history |
| down / no VIX on file / weak | 223 | - | - | few -2.85 / -2.45 (38) | PAUSE -3.05 / -0.04 (82) | less -2.69 / -0.18 (164) | - | no history |

## One knob at a time (each line, by trend, by VIX band, by breadth)

| Line | trend up | trend mixed | trend down | VIX low | VIX mid | VIX high | no VIX | breadth strong | breadth middle | breadth weak |
|---|---|---|---|---|---|---|---|---|---|---|
| SP1 Nifty (bp) | FULL +2.7 / +4.2 (901) | FULL +8.6 / +8.7 (320) | FULL +0.7 / +0.7 (219) | FULL +0.2 / +1.6 (709) | FULL +8.2 / +9.2 (387) | FULL +5.9 / +5.9 (344) | - | FULL +1.8 / +3.5 (463) | FULL +4.4 / +5.4 (569) | FULL +4.8 / +4.9 (408) |
| SP1 Bank Nifty (bp) | FULL +2.0 / +3.4 (689) | FULL +4.2 / +3.5 (264) | FULL +3.9 / +4.0 (166) | less -0.8 / +0.7 (533) | FULL +8.8 / +9.5 (281) | FULL +3.6 / +3.0 (305) | - | FULL +0.7 / +1.9 (452) | FULL +2.5 / +3.3 (444) | FULL +7.7 / +7.2 (223) |
| Breakouts (%) | PAUSE -0.19 / -0.65 (2520) | PAUSE -0.71 / -0.72 (718) | PAUSE -0.26 / -1.79 (367) | less -0.42 / -0.25 (1052) | PAUSE -1.07 / -0.48 (973) | PAUSE +1.02 / -1.86 (855) | PAUSE -0.66 / -0.66 (725) | PAUSE -0.12 / -0.48 (1417) | PAUSE -0.48 / -0.44 (1401) | PAUSE -0.29 / -1.92 (787) |
| Pullbacks (%) | less -0.06 / -0.35 (1717) | less -1.08 / -0.22 (756) | FULL +1.31 / +0.24 (482) | less -0.42 / -0.03 (781) | less -0.61 / +0.00 (747) | less +1.47 / -0.77 (765) | less -0.94 / -0.06 (662) | less +0.01 / -0.31 (1094) | less -0.66 / -0.34 (1129) | FULL +0.62 / +0.11 (732) |
| Reversals (%) | PAUSE -0.83 / -1.06 (1259) | PAUSE -1.41 / -0.76 (697) | FULL +1.80 / +0.62 (647) | PAUSE -1.13 / -0.73 (651) | less -0.80 / -0.20 (709) | FULL +2.91 / +0.12 (619) | PAUSE -2.17 / -1.48 (624) | PAUSE -0.77 / -1.25 (673) | PAUSE -1.22 / -0.76 (979) | FULL +0.90 / +0.14 (951) |
| OHL1 (%) | PAUSE -0.23 / -0.00 (1285) | PAUSE -0.20 / -0.01 (505) | PAUSE -0.20 / -0.00 (399) | PAUSE -0.23 / -0.01 (986) | PAUSE -0.22 / -0.01 (752) | PAUSE -0.20 / +0.03 (451) | - | PAUSE -0.22 / -0.00 (627) | PAUSE -0.24 / -0.01 (927) | PAUSE -0.19 / -0.00 (635) |

## Each line in full

### SP1 options line: Nifty

Unit: bp of the index per trade, after futures costs. Years 2017-2023. Days without a state (an input missing): 1.

| Cell | Days | Years | The line | Random | Against random | p worse | p losing | Band |
|---|---|---|---|---|---|---|---|---|
| all days | 1440 | 7 | +3.678 | -0.995 | +4.672 | 1.000 | 0.994 | full size |
| up / low / strong | 289 | 5 | -2.753 | -2.445 | -0.308 | 0.499 | 0.149 | less |
| up / low / middle | 203 | 7 | +0.296 | -1.161 | +1.457 | 0.787 | 0.642 | full size |
| up / low / weak | 66 | 2 | +6.447 | -0.576 | +7.023 | 1.000 | 1.000 | full size |
| up / mid / strong | 65 | 4 | +8.802 | -1.899 | +10.701 | 1.000 | 0.993 | full size |
| up / mid / middle | 114 | 5 | +8.963 | -0.342 | +9.305 | 0.998 | 0.994 | full size |
| up / mid / weak | 32 | 2 | +1.777 | -0.852 | +2.630 | 0.164 | 0.054 | too few to say |
| up / high / strong | 60 | 2 | +10.986 | -1.580 | +12.566 | 1.000 | 0.997 | full size |
| up / high / middle | 65 | 3 | +3.232 | -1.916 | +5.148 | 0.876 | 0.730 | full size |
| up / high / weak | 7 | 3 | +29.021 | -1.837 | +30.858 | 1.000 | 1.000 | too few to say |
| mixed / low / strong | 22 | 2 | +7.090 | +0.629 | +6.461 | 0.895 | 0.779 | too few to say |
| mixed / low / middle | 81 | 5 | +1.323 | -0.509 | +1.832 | 0.636 | 0.593 | full size |
| mixed / low / weak | 24 | 3 | +4.816 | +0.084 | +4.732 | 0.606 | 0.596 | too few to say |
| mixed / mid / strong | 1 | 1 | -52.469 | -8.667 | -43.802 | 0.001 | 0.001 | too few to say |
| mixed / mid / middle | 61 | 6 | +18.699 | -2.010 | +20.709 | 1.000 | 1.000 | full size |
| mixed / mid / weak | 37 | 3 | +12.301 | -1.306 | +13.607 | 1.000 | 1.000 | too few to say |
| mixed / high / strong | 26 | 1 | +11.754 | +4.727 | +7.026 | 1.000 | 1.000 | too few to say |
| mixed / high / middle | 29 | 4 | -8.157 | -2.240 | -5.917 | 0.010 | 0.001 | too few to say |
| mixed / high / weak | 39 | 3 | +19.187 | +2.981 | +16.206 | 0.997 | 1.000 | too few to say |
| down / low / middle | 3 | 2 | +22.221 | +9.101 | +13.120 | 1.000 | 1.000 | too few to say |
| down / low / weak | 21 | 3 | -1.073 | -2.663 | +1.590 | 0.506 | 0.001 | too few to say |
| down / mid / middle | 7 | 3 | -6.342 | -4.328 | -2.014 | 0.001 | 0.001 | too few to say |
| down / mid / weak | 70 | 4 | +0.294 | +0.170 | +0.124 | 0.402 | 0.298 | full size |
| down / high / middle | 6 | 1 | +27.724 | +4.616 | +23.108 | 1.000 | 1.000 | too few to say |
| down / high / weak | 112 | 3 | -0.388 | +0.180 | -0.568 | 0.596 | 0.597 | less |
| by trend: down | 219 | 6 | +0.654 | +0.004 | +0.650 | 0.531 | 0.540 | full size |
| by trend: mixed | 320 | 7 | +8.560 | -0.096 | +8.657 | 0.997 | 0.994 | full size |
| by trend: up | 901 | 7 | +2.678 | -1.556 | +4.234 | 0.995 | 0.951 | full size |
| by VIX band: high | 344 | 5 | +5.851 | -0.029 | +5.880 | 0.902 | 0.899 | full size |
| by VIX band: low | 709 | 7 | +0.159 | -1.459 | +1.618 | 0.912 | 0.635 | full size |
| by VIX band: mid | 387 | 7 | +8.192 | -1.002 | +9.194 | 1.000 | 1.000 | full size |
| by breadth: middle | 569 | 7 | +4.379 | -1.060 | +5.439 | 0.999 | 0.994 | full size |
| by breadth: strong | 463 | 6 | +1.825 | -1.721 | +3.545 | 0.933 | 0.777 | full size |
| by breadth: weak | 408 | 5 | +4.802 | -0.079 | +4.880 | 0.921 | 0.923 | full size |

### SP1 options line: Bank Nifty

Unit: bp of the index per trade, after futures costs. Years 2017-2023. Days without a state (an input missing): 0.

| Cell | Days | Years | The line | Random | Against random | p worse | p losing | Band |
|---|---|---|---|---|---|---|---|---|
| all days | 1119 | 7 | +2.784 | -0.742 | +3.526 | 0.935 | 0.872 | full size |
| up / low / strong | 276 | 5 | +0.742 | -2.226 | +2.968 | 0.718 | 0.473 | full size |
| up / low / middle | 138 | 6 | -3.001 | -0.970 | -2.031 | 0.377 | 0.311 | less |
| up / low / weak | 7 | 1 | -1.074 | +0.029 | -1.103 | 0.001 | 0.001 | too few to say |
| up / mid / strong | 64 | 5 | -3.328 | -1.278 | -2.050 | 0.701 | 0.657 | less |
| up / mid / middle | 88 | 4 | +11.039 | -1.003 | +12.042 | 0.869 | 0.833 | full size |
| up / mid / weak | 8 | 2 | +37.214 | +1.867 | +35.347 | 1.000 | 1.000 | too few to say |
| up / high / strong | 57 | 2 | +0.876 | -1.070 | +1.946 | 0.438 | 0.440 | full size |
| up / high / middle | 47 | 3 | +12.650 | -0.005 | +12.655 | 0.969 | 0.955 | full size |
| up / high / weak | 4 | 2 | -32.406 | -8.334 | -24.072 | 0.001 | 0.001 | too few to say |
| mixed / low / strong | 26 | 2 | +22.797 | +0.598 | +22.199 | 0.981 | 0.981 | too few to say |
| mixed / low / middle | 66 | 5 | -7.099 | -0.621 | -6.478 | 0.311 | 0.276 | less |
| mixed / low / weak | 4 | 3 | -3.716 | -3.658 | -0.058 | 0.001 | 0.001 | too few to say |
| mixed / mid / strong | 2 | 1 | +110.544 | -3.748 | +114.293 | 1.000 | 1.000 | too few to say |
| mixed / mid / middle | 58 | 6 | +16.682 | -2.344 | +19.026 | 1.000 | 1.000 | full size |
| mixed / mid / weak | 22 | 3 | -17.241 | +3.233 | -20.474 | 0.001 | 0.001 | too few to say |
| mixed / high / strong | 27 | 1 | -20.559 | +6.490 | -27.049 | 0.001 | 0.001 | too few to say |
| mixed / high / middle | 31 | 4 | -10.515 | -1.165 | -9.351 | 0.103 | 0.100 | too few to say |
| mixed / high / weak | 28 | 3 | +38.551 | +5.585 | +32.966 | 1.000 | 1.000 | too few to say |
| down / low / middle | 3 | 2 | -51.770 | +19.215 | -70.985 | 0.001 | 0.001 | too few to say |
| down / low / weak | 13 | 3 | -13.641 | -6.071 | -7.570 | 0.001 | 0.001 | too few to say |
| down / mid / middle | 7 | 3 | -5.034 | -2.804 | -2.231 | 0.001 | 0.001 | too few to say |
| down / mid / weak | 32 | 4 | +19.714 | +1.407 | +18.308 | 0.982 | 0.980 | too few to say |
| down / high / middle | 6 | 1 | -4.833 | +7.793 | -12.626 | 0.001 | 0.001 | too few to say |
| down / high / weak | 105 | 3 | +3.910 | -0.631 | +4.541 | 0.711 | 0.601 | full size |
| by trend: down | 166 | 6 | +3.883 | -0.093 | +3.975 | 0.808 | 0.777 | full size |
| by trend: mixed | 264 | 7 | +4.231 | +0.694 | +3.538 | 0.742 | 0.781 | full size |
| by trend: up | 689 | 7 | +1.966 | -1.448 | +3.414 | 0.908 | 0.756 | full size |
| by VIX band: high | 305 | 5 | +3.590 | +0.595 | +2.995 | 0.720 | 0.728 | full size |
| by VIX band: low | 533 | 7 | -0.826 | -1.518 | +0.693 | 0.538 | 0.297 | less |
| by VIX band: mid | 281 | 7 | +8.758 | -0.719 | +9.477 | 0.997 | 0.997 | full size |
| by breadth: middle | 444 | 7 | +2.490 | -0.789 | +3.279 | 0.833 | 0.769 | full size |
| by breadth: strong | 452 | 6 | +0.665 | -1.270 | +1.935 | 0.672 | 0.516 | full size |
| by breadth: weak | 223 | 5 | +7.668 | +0.424 | +7.244 | 0.975 | 0.964 | full size |

### Practice book: breakouts

Unit: % a trade over up to 20 sessions (2 ATR stop), after fees and spread. Years 2005-2023. Days without a state (an input missing): 13.

| Cell | Days | Years | The line | Random | Against random | p worse | p losing | Band |
|---|---|---|---|---|---|---|---|---|
| all days | 3605 | 19 | -0.299 | +0.479 | -0.778 | 0.001 | 0.146 | pause |
| up / low / strong | 454 | 10 | +0.063 | -0.105 | +0.168 | 0.770 | 0.620 | full size |
| up / low / middle | 309 | 13 | -0.010 | +0.723 | -0.733 | 0.015 | 0.428 | pause |
| up / low / weak | 94 | 3 | -2.063 | -0.698 | -1.364 | 0.012 | 0.001 | pause |
| up / mid / strong | 153 | 9 | -0.383 | +0.468 | -0.850 | 0.089 | 0.624 | less |
| up / mid / middle | 367 | 12 | -1.199 | -0.924 | -0.275 | 0.177 | 0.001 | pause |
| up / mid / weak | 65 | 6 | -1.240 | -1.402 | +0.163 | 0.302 | 0.035 | pause |
| up / high / strong | 268 | 7 | +0.715 | +1.732 | -1.016 | 0.029 | 0.725 | pause |
| up / high / middle | 186 | 8 | +1.544 | +2.120 | -0.575 | 0.298 | 0.635 | less |
| up / high / weak | 61 | 7 | +0.303 | +5.602 | -5.299 | 0.001 | 0.206 | pause |
| up / no VIX on file / strong | 422 | 4 | -1.071 | -0.524 | -0.546 | 0.130 | 0.216 | less |
| up / no VIX on file / middle | 122 | 3 | +1.938 | +2.897 | -0.959 | 0.085 | 0.978 | less |
| up / no VIX on file / weak | 19 | 2 | -0.434 | +3.945 | -4.379 | 0.001 | 0.001 | too few to say |
| mixed / low / strong | 29 | 5 | -1.967 | -1.144 | -0.822 | 0.051 | 0.001 | too few to say |
| mixed / low / middle | 106 | 10 | -2.119 | -1.734 | -0.385 | 0.276 | 0.006 | pause |
| mixed / low / weak | 29 | 3 | -1.093 | -2.964 | +1.871 | 0.568 | 0.029 | too few to say |
| mixed / mid / strong | 8 | 4 | -2.082 | +0.953 | -3.034 | 0.001 | 0.001 | too few to say |
| mixed / mid / middle | 149 | 11 | -2.606 | -1.924 | -0.682 | 0.065 | 0.001 | pause |
| mixed / mid / weak | 83 | 9 | +0.112 | +1.471 | -1.359 | 0.100 | 0.441 | less |
| mixed / high / strong | 45 | 3 | +2.372 | +4.934 | -2.563 | 0.108 | 0.716 | less |
| mixed / high / middle | 65 | 6 | -1.126 | -2.710 | +1.584 | 0.852 | 0.003 | pause |
| mixed / high / weak | 80 | 8 | +3.884 | +7.641 | -3.757 | 0.003 | 1.000 | pause |
| mixed / no VIX on file / strong | 38 | 2 | +2.108 | +1.117 | +0.991 | 0.493 | 0.707 | too few to say |
| mixed / no VIX on file / middle | 37 | 4 | +1.305 | +1.912 | -0.607 | 0.039 | 1.000 | too few to say |
| mixed / no VIX on file / weak | 49 | 4 | -5.618 | -6.181 | +0.563 | 0.632 | 0.001 | pause |
| down / low / middle | 13 | 3 | -4.241 | -1.385 | -2.856 | 0.001 | 0.001 | too few to say |
| down / low / weak | 18 | 4 | +5.536 | +2.066 | +3.470 | 1.000 | 1.000 | too few to say |
| down / mid / middle | 36 | 4 | -1.689 | -2.971 | +1.282 | 0.944 | 0.004 | too few to say |
| down / mid / weak | 112 | 9 | -0.014 | +0.477 | -0.491 | 0.262 | 0.655 | less |
| down / high / middle | 11 | 3 | +0.179 | +1.164 | -0.985 | 0.001 | 1.000 | too few to say |
| down / high / weak | 139 | 9 | +0.215 | +4.299 | -4.085 | 0.001 | 0.437 | pause |
| down / no VIX on file / weak | 38 | 2 | -2.851 | -0.399 | -2.451 | 0.126 | 0.001 | too few to say |
| by trend: down | 367 | 14 | -0.257 | +1.528 | -1.785 | 0.001 | 0.299 | pause |
| by trend: mixed | 718 | 19 | -0.713 | +0.010 | -0.723 | 0.027 | 0.065 | pause |
| by trend: up | 2520 | 19 | -0.188 | +0.460 | -0.648 | 0.001 | 0.291 | pause |
| by VIX band: high | 855 | 13 | +1.022 | +2.886 | -1.865 | 0.001 | 0.937 | pause |
| by VIX band: low | 1052 | 13 | -0.416 | -0.165 | -0.250 | 0.176 | 0.170 | less |
| by VIX band: mid | 973 | 14 | -1.066 | -0.585 | -0.481 | 0.025 | 0.004 | pause |
| by VIX band: no VIX on file | 725 | 5 | -0.660 | +0.003 | -0.663 | 0.028 | 0.211 | pause |
| by breadth: middle | 1401 | 19 | -0.479 | -0.040 | -0.439 | 0.021 | 0.085 | pause |
| by breadth: strong | 1417 | 17 | -0.125 | +0.357 | -0.482 | 0.020 | 0.412 | pause |
| by breadth: weak | 787 | 16 | -0.294 | +1.623 | -1.917 | 0.001 | 0.252 | pause |

### Practice book: pullbacks

Unit: % a trade over up to 20 sessions (2 ATR stop), after fees and spread. Years 2005-2023. Days without a state (an input missing): 8.

| Cell | Days | Years | The line | Random | Against random | p worse | p losing | Band |
|---|---|---|---|---|---|---|---|---|
| all days | 2955 | 19 | -0.095 | +0.123 | -0.217 | 0.137 | 0.403 | less |
| up / low / strong | 320 | 10 | -0.645 | -0.359 | -0.287 | 0.234 | 0.154 | less |
| up / low / middle | 208 | 12 | +0.480 | +0.289 | +0.191 | 0.611 | 0.532 | full size |
| up / low / weak | 62 | 2 | -0.841 | -0.544 | -0.297 | 0.366 | 0.155 | less |
| up / mid / strong | 114 | 9 | +0.724 | +0.127 | +0.597 | 0.789 | 0.754 | full size |
| up / mid / middle | 211 | 12 | -1.735 | -0.586 | -1.149 | 0.002 | 0.003 | pause |
| up / mid / weak | 43 | 6 | -0.162 | -1.589 | +1.427 | 0.945 | 0.272 | less |
| up / high / strong | 198 | 6 | +0.737 | +1.989 | -1.252 | 0.021 | 0.782 | pause |
| up / high / middle | 134 | 8 | +0.805 | +2.724 | -1.918 | 0.055 | 0.228 | less |
| up / high / weak | 17 | 7 | +0.750 | +1.477 | -0.727 | 0.001 | 1.000 | too few to say |
| up / no VIX on file / strong | 321 | 4 | -0.793 | -0.755 | -0.038 | 0.480 | 0.395 | less |
| up / no VIX on file / middle | 83 | 3 | +3.447 | +2.610 | +0.837 | 0.861 | 1.000 | full size |
| up / no VIX on file / weak | 6 | 1 | +8.847 | +0.874 | +7.974 | 1.000 | 1.000 | too few to say |
| mixed / low / strong | 28 | 4 | -1.357 | +0.072 | -1.429 | 0.001 | 0.109 | too few to say |
| mixed / low / middle | 98 | 10 | -1.827 | -1.671 | -0.156 | 0.483 | 0.202 | less |
| mixed / low / weak | 37 | 4 | -2.151 | -3.098 | +0.947 | 0.621 | 0.001 | too few to say |
| mixed / mid / strong | 10 | 4 | -1.924 | +1.428 | -3.352 | 0.001 | 0.001 | too few to say |
| mixed / mid / middle | 154 | 12 | -1.533 | -1.995 | +0.462 | 0.871 | 0.101 | less |
| mixed / mid / weak | 65 | 8 | +0.124 | +0.364 | -0.241 | 0.651 | 0.596 | less |
| mixed / high / strong | 59 | 3 | +4.982 | +4.931 | +0.050 | 0.308 | 0.952 | full size |
| mixed / high / middle | 88 | 7 | -2.475 | -2.603 | +0.128 | 0.416 | 0.001 | pause |
| mixed / high / weak | 47 | 6 | +2.340 | +3.229 | -0.889 | 0.903 | 0.869 | less |
| mixed / no VIX on file / strong | 44 | 2 | +0.165 | -0.214 | +0.380 | 0.431 | 0.191 | full size |
| mixed / no VIX on file / middle | 90 | 4 | -2.920 | -1.391 | -1.529 | 0.063 | 0.264 | less |
| mixed / no VIX on file / weak | 36 | 3 | -5.621 | -5.122 | -0.499 | 0.827 | 0.071 | too few to say |
| down / low / middle | 7 | 3 | -0.107 | +0.626 | -0.734 | 0.001 | 0.001 | too few to say |
| down / low / weak | 21 | 4 | +5.946 | +2.336 | +3.610 | 1.000 | 1.000 | too few to say |
| down / mid / middle | 39 | 5 | -1.068 | -2.217 | +1.150 | 0.963 | 0.035 | too few to say |
| down / mid / weak | 111 | 9 | +1.143 | +0.726 | +0.418 | 0.558 | 0.720 | full size |
| down / high / middle | 17 | 4 | +3.965 | +2.048 | +1.918 | 1.000 | 1.000 | too few to say |
| down / high / weak | 205 | 10 | +2.962 | +3.321 | -0.359 | 0.801 | 0.999 | less |
| down / no VIX on file / weak | 82 | 3 | -3.052 | -3.015 | -0.037 | 0.716 | 0.040 | pause |
| by trend: down | 482 | 15 | +1.315 | +1.071 | +0.244 | 0.657 | 0.873 | full size |
| by trend: mixed | 756 | 19 | -1.079 | -0.861 | -0.218 | 0.207 | 0.063 | less |
| by trend: up | 1717 | 19 | -0.057 | +0.290 | -0.347 | 0.058 | 0.429 | less |
| by VIX band: high | 765 | 13 | +1.474 | +2.240 | -0.766 | 0.145 | 0.973 | less |
| by VIX band: low | 781 | 12 | -0.424 | -0.398 | -0.026 | 0.391 | 0.202 | less |
| by VIX band: mid | 747 | 14 | -0.606 | -0.606 | +0.000 | 0.417 | 0.136 | less |
| by VIX band: no VIX on file | 662 | 5 | -0.942 | -0.886 | -0.056 | 0.428 | 0.233 | less |
| by breadth: middle | 1129 | 19 | -0.658 | -0.314 | -0.344 | 0.121 | 0.098 | less |
| by breadth: strong | 1094 | 17 | +0.010 | +0.319 | -0.309 | 0.098 | 0.476 | less |
| by breadth: weak | 732 | 16 | +0.617 | +0.503 | +0.114 | 0.610 | 0.729 | full size |

### Practice book: reversals

Unit: % a trade over up to 20 sessions (2 ATR stop), after fees and spread. Years 2005-2023. Days without a state (an input missing): 7.

| Cell | Days | Years | The line | Random | Against random | p worse | p losing | Band |
|---|---|---|---|---|---|---|---|---|
| all days | 2603 | 19 | -0.330 | +0.230 | -0.559 | 0.006 | 0.253 | pause |
| up / low / strong | 210 | 9 | -1.062 | -0.182 | -0.880 | 0.081 | 0.085 | less |
| up / low / middle | 179 | 13 | -0.717 | +0.367 | -1.083 | 0.066 | 0.220 | less |
| up / low / weak | 79 | 3 | -1.524 | -0.407 | -1.118 | 0.270 | 0.240 | less |
| up / mid / strong | 52 | 7 | -0.669 | -1.159 | +0.490 | 0.600 | 0.286 | less |
| up / mid / middle | 187 | 12 | -1.486 | -0.743 | -0.742 | 0.122 | 0.004 | pause |
| up / mid / weak | 55 | 5 | +1.327 | -1.641 | +2.968 | 0.968 | 0.265 | full size |
| up / high / strong | 87 | 6 | +4.316 | +3.171 | +1.145 | 0.782 | 0.896 | full size |
| up / high / middle | 92 | 6 | -0.576 | +0.953 | -1.529 | 0.100 | 0.184 | less |
| up / high / weak | 21 | 7 | -0.721 | +3.208 | -3.929 | 0.001 | 0.001 | too few to say |
| up / no VIX on file / strong | 225 | 4 | -3.856 | -0.361 | -3.495 | 0.001 | 0.001 | pause |
| up / no VIX on file / middle | 62 | 3 | +2.243 | +2.529 | -0.287 | 0.480 | 0.991 | less |
| up / no VIX on file / weak | 10 | 2 | +8.856 | +7.292 | +1.564 | 1.000 | 1.000 | too few to say |
| mixed / low / strong | 20 | 4 | -1.353 | -0.101 | -1.253 | 0.001 | 0.001 | too few to say |
| mixed / low / middle | 97 | 10 | -1.631 | -1.410 | -0.221 | 0.463 | 0.213 | less |
| mixed / low / weak | 40 | 4 | -3.342 | -3.367 | +0.025 | 0.757 | 0.001 | pause |
| mixed / mid / strong | 8 | 4 | +1.029 | +2.916 | -1.887 | 0.001 | 1.000 | too few to say |
| mixed / mid / middle | 133 | 12 | -2.781 | -1.748 | -1.034 | 0.059 | 0.005 | pause |
| mixed / mid / weak | 79 | 8 | +0.327 | +0.984 | -0.657 | 0.183 | 0.322 | less |
| mixed / high / strong | 36 | 3 | +5.220 | +4.674 | +0.546 | 0.377 | 0.910 | too few to say |
| mixed / high / middle | 81 | 7 | -2.890 | -2.266 | -0.623 | 0.257 | 0.002 | pause |
| mixed / high / weak | 40 | 8 | -0.150 | +3.501 | -3.651 | 0.067 | 0.113 | less |
| mixed / no VIX on file / strong | 35 | 2 | +1.786 | +1.094 | +0.692 | 0.875 | 1.000 | too few to say |
| mixed / no VIX on file / middle | 81 | 4 | -0.948 | +0.168 | -1.115 | 0.431 | 0.517 | less |
| mixed / no VIX on file / weak | 47 | 4 | -5.547 | -4.744 | -0.803 | 0.035 | 0.011 | pause |
| down / low / middle | 7 | 3 | +0.388 | -1.810 | +2.197 | 1.000 | 1.000 | too few to say |
| down / low / weak | 19 | 4 | +2.668 | +1.389 | +1.279 | 1.000 | 1.000 | too few to say |
| down / mid / middle | 44 | 5 | -1.178 | -2.686 | +1.508 | 0.998 | 0.081 | less |
| down / mid / weak | 151 | 9 | +0.390 | +0.726 | -0.336 | 0.426 | 0.766 | less |
| down / high / middle | 16 | 4 | +0.798 | +3.229 | -2.431 | 0.001 | 1.000 | too few to say |
| down / high / weak | 246 | 10 | +6.243 | +4.551 | +1.693 | 0.983 | 0.999 | full size |
| down / no VIX on file / weak | 164 | 3 | -2.691 | -2.513 | -0.178 | 0.516 | 0.152 | less |
| by trend: down | 647 | 15 | +1.805 | +1.181 | +0.624 | 0.955 | 0.916 | full size |
| by trend: mixed | 697 | 19 | -1.409 | -0.647 | -0.761 | 0.021 | 0.021 | pause |
| by trend: up | 1259 | 19 | -0.829 | +0.227 | -1.056 | 0.009 | 0.086 | pause |
| by VIX band: high | 619 | 13 | +2.914 | +2.790 | +0.124 | 0.544 | 0.988 | full size |
| by VIX band: low | 651 | 13 | -1.132 | -0.406 | -0.726 | 0.050 | 0.025 | pause |
| by VIX band: mid | 709 | 14 | -0.802 | -0.606 | -0.196 | 0.330 | 0.086 | less |
| by VIX band: no VIX on file | 624 | 5 | -2.174 | -0.697 | -1.477 | 0.002 | 0.042 | pause |
| by breadth: middle | 979 | 18 | -1.221 | -0.457 | -0.764 | 0.009 | 0.011 | pause |
| by breadth: strong | 673 | 17 | -0.770 | +0.481 | -1.252 | 0.021 | 0.171 | pause |
| by breadth: weak | 951 | 16 | +0.900 | +0.758 | +0.141 | 0.681 | 0.817 | full size |

### OHL1 (open-high / open-low)

Unit: % a trade, intraday, after costs. Years 2015-2023. Days without a state (an input missing): 1.

| Cell | Days | Years | The line | Random | Against random | p worse | p losing | Band |
|---|---|---|---|---|---|---|---|---|
| all days | 2189 | 9 | -0.219 | -0.215 | -0.004 | 0.235 | 0.001 | pause |
| up / low / strong | 388 | 6 | -0.217 | -0.216 | -0.001 | 0.506 | 0.001 | pause |
| up / low / middle | 265 | 9 | -0.246 | -0.232 | -0.014 | 0.081 | 0.001 | pause |
| up / low / weak | 108 | 2 | -0.201 | -0.188 | -0.014 | 0.306 | 0.001 | pause |
| up / mid / strong | 91 | 6 | -0.212 | -0.211 | -0.000 | 0.584 | 0.001 | pause |
| up / mid / middle | 203 | 7 | -0.205 | -0.220 | +0.015 | 0.907 | 0.001 | pause |
| up / mid / weak | 49 | 3 | -0.294 | -0.271 | -0.023 | 0.187 | 0.001 | pause |
| up / high / strong | 77 | 3 | -0.332 | -0.308 | -0.023 | 0.028 | 0.001 | pause |
| up / high / middle | 96 | 4 | -0.268 | -0.275 | +0.006 | 0.499 | 0.001 | pause |
| up / high / weak | 8 | 3 | -0.219 | -0.213 | -0.006 | 0.001 | 0.001 | too few to say |
| mixed / low / strong | 38 | 3 | -0.152 | -0.171 | +0.020 | 1.000 | 0.001 | too few to say |
| mixed / low / middle | 112 | 7 | -0.315 | -0.280 | -0.035 | 0.010 | 0.001 | pause |
| mixed / low / weak | 32 | 3 | -0.198 | -0.159 | -0.038 | 0.001 | 0.001 | too few to say |
| mixed / mid / strong | 7 | 2 | -0.075 | -0.058 | -0.018 | 0.001 | 0.001 | too few to say |
| mixed / mid / middle | 138 | 8 | -0.161 | -0.140 | -0.021 | 0.088 | 0.001 | pause |
| mixed / mid / weak | 74 | 5 | -0.200 | -0.191 | -0.009 | 0.180 | 0.001 | pause |
| mixed / high / strong | 26 | 1 | -0.184 | -0.202 | +0.018 | 0.282 | 0.001 | too few to say |
| mixed / high / middle | 32 | 4 | -0.409 | -0.348 | -0.060 | 0.001 | 0.001 | too few to say |
| mixed / high / weak | 46 | 3 | +0.013 | -0.121 | +0.134 | 1.000 | 0.969 | full size |
| down / low / middle | 14 | 4 | -0.136 | -0.196 | +0.060 | 1.000 | 0.001 | too few to say |
| down / low / weak | 29 | 4 | -0.229 | -0.188 | -0.042 | 0.001 | 0.001 | too few to say |
| down / mid / middle | 57 | 5 | -0.205 | -0.201 | -0.004 | 0.474 | 0.003 | pause |
| down / mid / weak | 133 | 6 | -0.296 | -0.229 | -0.067 | 0.001 | 0.001 | pause |
| down / high / middle | 10 | 3 | -0.250 | -0.252 | +0.002 | 1.000 | 0.001 | too few to say |
| down / high / weak | 156 | 5 | -0.104 | -0.158 | +0.054 | 0.997 | 0.108 | less |
| by trend: down | 399 | 8 | -0.196 | -0.194 | -0.003 | 0.441 | 0.001 | pause |
| by trend: mixed | 505 | 9 | -0.202 | -0.196 | -0.006 | 0.330 | 0.001 | pause |
| by trend: up | 1285 | 9 | -0.233 | -0.229 | -0.004 | 0.292 | 0.001 | pause |
| by VIX band: high | 451 | 7 | -0.198 | -0.224 | +0.026 | 0.974 | 0.001 | pause |
| by VIX band: low | 986 | 9 | -0.231 | -0.220 | -0.011 | 0.062 | 0.001 | pause |
| by VIX band: mid | 752 | 9 | -0.218 | -0.203 | -0.015 | 0.049 | 0.001 | pause |
| by breadth: middle | 927 | 9 | -0.236 | -0.228 | -0.009 | 0.104 | 0.001 | pause |
| by breadth: strong | 627 | 8 | -0.224 | -0.222 | -0.002 | 0.464 | 0.001 | pause |
| by breadth: weak | 635 | 7 | -0.190 | -0.190 | -0.000 | 0.547 | 0.001 | pause |

## How many state cells crossed the 0.05 bar (against about 1 in 20 by chance)

| Line | State cells with 40+ days | Clearly worse than random | Clearly losing | Full | Less | Pause |
|---|---|---|---|---|---|---|
| SP1 Nifty (bp) | 11 | 0 | 0 | 9 | 2 | 0 |
| SP1 Bank Nifty (bp) | 9 | 0 | 0 | 6 | 3 | 0 |
| Breakouts (%) | 20 | 6 | 7 | 1 | 7 | 12 |
| Pullbacks (%) | 21 | 2 | 3 | 6 | 11 | 4 |
| Reversals (%) | 22 | 2 | 6 | 3 | 13 | 6 |
| OHL1 (%) | 15 | 3 | 13 | 1 | 1 | 13 |

## States with too few days to say anything

Under 40 days for every line: up / no VIX on file / weak (21 market days); mixed / low / strong (53 market days); mixed / mid / strong (11 market days); down / low / middle (14 market days); down / low / weak (29 market days); down / high / middle (18 market days).
## Data notes

- States: 5,219 Nifty sessions 2003-2023 on file, 4,881 with all three inputs (the trend needs 200 sessions, from 16 Oct 2003). India VIX on file from 2 Mar 2009; earlier days are the "no VIX on file" column. Breadth cut points from 2000-2023 only; an earlier look at the same breadth input while setting up also took in 1995-1999 rows (state input only, no result), and the cut points written in the method use 2000-2023.
- SP1: 1,441 Nifty and 1,119 Bank Nifty days traded (one trade a day at most), every one with a random value; 1 Nifty day had no state.
- Practice families (SP3 files, the practice book's own entry rules): 72,648 BRK / PULL / REV / ANY candidates, 71,590 kept (status OK, not within 62 sessions of the data's end), each with its `hold_20d` outcome. Mean cost 0.46% a round trip (fees at a Rs 12,000 slot plus the spread by liquidity rank). 8 to 11 signal days a family had no random draw that day and are left out; 7 to 13 had no state.
- OHL1: the registered variant rebuilt, 71,199 trades 2015-2023, mean net -0.217% a trade against the registered -0.221% / -0.213% (build / check); the yardstick was drawn afresh for one variant (seed 7), -0.215%.
- p values under 40 days are not read (the bands say "too few"); with fewer than 20 days the bootstrap has one block and its p is meaningless.

## What waits for Madhav

Whether and how he wants the map used: a YOU item on the open list. Until he decides, the map is reporting only. It goes into the live-ready read of Mon 21 Dec (flag 400).

## Madhav's decision (Fri 11 Dec 2026, ~14:20 Toronto, in chat: "Yes to all"; flag 452)

1. **The options line stays exactly as it is**: no market-state gate, size or pause from the map.
2. **Background on the morning note:** each morning, today's kind of market (trend / VIX / breadth, as in `regime_map_v1.md`) and the options line's history in it, as a fact the words are checked against. Display only: no size, pause or call changes. To land by Fri 18 Dec (before the 19 Dec scope freeze), else after the first live step.
3. **Options trades tagged by kind of market:** the morning fact is each session's tag; after 20-30 live sessions, read the options line by kind of market, watching only (its soft spot on history: the calm, broad uptrend).
4. **Practice book:** no live use of breakouts; picks in their worst markets (VIX over 20, weak breadth, falling Nifty) labelled in the readings. Pullbacks: nothing to adapt. Reversals: the one market-dependent finding, registered as REVP1 (`revp1_v1.md`), run once on the sealed 2024-2026 years after the first live step has settled.
5. **OHL1:** the paper line goes ahead as registered (`ohl1_paper_v1.md`), with no market filter.
6. **Managed book:** replay its rules on history after the first live step, so it gets its own row.

Nothing here changes a rule, size, gate or trading call; the map stays reporting only.

## BD1, big-day odds (flag 436, run 14 Dec)

The map's big-day state comes from `bigday_results_v1.md`: part A PASS on 2017-2023 (big days foreseen in size before the open and at 09:30; direction not), B1 and B2 FAIL. It is a label only ("big-day odds high / low"), written beside the paper decisions from after the first live step (part C); it changes no trade.
