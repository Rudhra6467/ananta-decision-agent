# Reconstruction, session 2026-12-09 (rules rx-in-v2-2026-11-06, built 2026-12-10T02:30Z)

9 Dec: Nifty in an uptrend. Ananta picked 5 stocks; of the day's 22 biggest rises it held 17 and missed 1 that no rule was watching, and it held 19 of the 24 biggest falls. 15 closed trades reviewed (9 clean, 1 left on table, 2 lost small, 2 gave back, 1 never worked). Nothing went to the repair shop; 1 new idea tonight; 2 drafts wait for your yes or skip. Value since 22 Oct: 0 findings changed a rule; 30 approved and 2 skipped drafts started 4 studies (RX1, RX2, RX3, K02-R1).

## A. The market
Nifty 25,911, uptrend: above its 50- and 200-day averages (+7.5% vs 50-day, +7.9% vs 200-day); 65% of the liquid 250 above their 200-day; VIX 14.46.
- Up: OLAELEC +8.2% (caught); NAUKRI +6.8% (caught_by_control); PWL +6.7% (caught); TATAELXSI +6.4% (caught); ETERNAL +6.0% (caught); CUPID +5.9% (caught)
- Down: DIXON -5.6% (held_into_fall); PFOCUS -4.4% (missed, class b); DATAPATTNS -4.2% (held_into_fall); ADANIENSOL -4.0% (missed, class b); BHARATFORG -4.0% (held_into_fall); RAYMOND -3.7% (held_into_fall)

## B. What people did (public records, stamped at their public time; yardstick only)
FII net bought ₹3,412 crore; DII net sold ₹654 crore; 33 bulk/block deals in our universe (largest: SAIF III MAURITIUS COMPANY LIMITED SELL PAYTM ₹1307.6 crore); 77 announcements on universe names, 1 on today's movers (the news read (FinBERT): 4 positive, 0 negative, 73 neutral announcements; a note, never a reason to trade).
- League: Of the day's 20 best one-day trades, Ananta held 17, passed on 0 and had no rule for 1. Its 154 positions did +0.2% against -0.0% for the average stock (better than 78% of random picks); the best possible was +4.6%.

## C. What Ananta did
Chose 5 research signals and 5 random controls from 189 candidates; 179 rejected (most often: PULL outside_liq_top x54, REV outside_liq_top x45); 10 fills, 10 exits at the reference exit; called the next session BEARISH; index line: 9 decisions, 0 error; allocation: no row.

## D. What it did not do, and was that right
Of the top 22 rises the book held 17 (plus 4 by the random control), missed 0 after a family fired (class a), 1 with no family positioned (b), 0 untradeable (c); it held into 19 of the top 24 falls (₹66,468 against it so far). 

## E. Trade reviews (15 trades closed 3 sessions ago, exit day 2026-12-04)
- CLEAN: CDSL (20-session breakout on volume): exit time, +7.4% net; a win that kept at least half of its best move
- LEFT_ON_TABLE: BOSCHLTD (20-session breakout on volume): exit time, +7.2% net; a win, and the price went another risk unit past the exit within three sessions (sold too early)
- CLEAN: MCX (20-session breakout on volume): exit time, +18.7% net; a win that kept at least half of its best move
- CLEAN: GROWW (20-session breakout on volume): exit time, +11.3% net; a win that kept at least half of its best move
- CLEAN: DLF (20-session breakout on volume): exit time, +12.7% net; a win that kept at least half of its best move
- CLEAN: BSE (20-session breakout on volume): exit time, +10.2% net; a win that kept at least half of its best move
- LOST_SMALL: PCJEWELLER (pullback in an uptrend): exit time, -3.6% net; a loss smaller than a risk unit with no better path on record
- CLEAN: DIVISLAB (random control): exit time, +25.7% net; a win that kept at least half of its best move
- CLEAN: APOLLOHOSP (random control): exit time, +11.3% net; a win that kept at least half of its best move
- CLEAN: ADANIPORTS (random control): exit time, +3.0% net; a win that kept at least half of its best move
- LOST_SMALL: AEROFLEX (random control): exit time, -1.5% net; a loss smaller than a risk unit with no better path on record
- CLEAN: PINELABS (random control): exit time, +9.4% net; a win that kept at least half of its best move

## F. Findings
- [DECISION · EXIT_LESSON · DRAFT] 5 closed 20-session breakout on volume trades in the last 20 sessions were tagged GAVE_BACK: was up one and a half risk units at some point and still closed at or under the entry (no plan to protect a winner). Question for the G01 exit book cell BRK: does the registered exit that fixes this hold up on the development and validation years?

## G. The staircase
No rule has proved itself yet. The stock rules have 35 of 20 trial sessions; the options line has 30; Ananta beat chance and the average stock on 19 of the 10 days needed.
- stock:BRK: SHADOW · shadow 30/20 sessions · beats RANDOM and MARKET on 19/10 independent sessions
- stock:PULL: SHADOW · shadow 21/20 sessions · beats RANDOM and MARKET on 19/10 independent sessions
- stock:REV: SHADOW · shadow 18/20 sessions · beats RANDOM and MARKET on 19/10 independent sessions
- options:SP1: SHADOW · shadow 30/20 sessions · beats RANDOM and MARKET on 0/10 independent sessions
- queue: {'to_file': 15, 'APPROVED': 30, 'SKIPPED': 2, 'NOTE': 1, 'DRAFT': 2}
