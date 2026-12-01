# Reconstruction, session 2026-11-30 (rules rx-in-v2-2026-11-06, built 2026-12-01T02:30Z)

30 Nov: Nifty in an uptrend. Ananta picked 12 stocks; of the day's 24 biggest rises it held 19 and missed 1 that no rule was watching, and it held 15 of the 22 biggest falls. 29 closed trades reviewed (15 clean, 4 left on table, 4 gave back, 1 costs ate, 5 never worked). Nothing went to the repair shop; 1 new idea tonight; 1 draft waits for your yes or skip. Value since 22 Oct: 0 findings changed a rule; 27 approved and 2 skipped drafts started 4 studies (RX1, RX2, RX3, K02-R1); in a paper trial: relative strength (RS) 18/20.

## A. The market
Nifty 25,972, uptrend: above its 50- and 200-day averages (+9.3% vs 50-day, +8.2% vs 200-day); 66% of the liquid 250 above their 200-day; VIX 16.21.
- Up: FCL +12.2% (caught); BOSCHLTD +8.0% (caught); CUPID +7.8% (caught); AVALON +7.8% (caught); PARAS +7.5% (caught); ENRIN +7.4% (caught)
- Down: NAM-INDIA -5.4% (held_into_fall); KARURVYSYA -5.3% (held_into_fall); MANAPPURAM -4.8% (held_into_fall); PFOCUS -4.8% (missed, class b); HDFCAMC -4.2% (missed, class b); ADANIGREEN -4.0% (held_into_fall)

## B. What people did (public records, stamped at their public time; yardstick only)
FII net bought ₹6,305 crore; DII net sold ₹2,306 crore; 16 bulk/block deals in our universe (largest: INTEGRATED CORE STRATEGIES (ASIA) PTE. LTD SELL COFORGE ₹1350.1 crore); 102 announcements on universe names, 3 on today's movers (the news read (FinBERT): 2 positive, 5 negative, 95 neutral announcements; a note, never a reason to trade).
- League: Of the day's 20 best one-day trades, Ananta held 16, passed on 0 and had no rule for 3. Its 151 positions did +0.9% against +0.8% for the average stock (better than 50% of random picks); the best possible was +6.3%.

## C. What Ananta did
Chose 12 research signals and 5 random controls from 193 candidates; 176 rejected (most often: PULL outside_liq_top x48, BRK outside_liq_top x42); 8 fills, 18 exits at the reference exit; called the next session BEARISH; index line: 6 decisions, 0 error; allocation: no row.

## D. What it did not do, and was that right
Of the top 24 rises the book held 19 (plus 1 by the random control), missed 3 after a family fired (class a), 1 with no family positioned (b), 0 untradeable (c); it held into 15 of the top 22 falls (₹17,825 against it so far). 

## E. Trade reviews (29 trades closed 3 sessions ago, exit day 2026-11-25)
- CLEAN: MOTILALOFS (pullback in an uptrend): exit time, +35.2% net; a win that kept at least half of its best move
- CLEAN: KALYANKJIL (pullback in an uptrend): exit time, +29.3% net; a win that kept at least half of its best move
- CLEAN: NAVINFLUOR (pullback in an uptrend): exit time, +32.4% net; a win that kept at least half of its best move
- CLEAN: APOLLO (pullback in an uptrend): exit time, +9.8% net; a win that kept at least half of its best move
- LEFT_ON_TABLE: MCX (pullback in an uptrend): exit time, +20.6% net; a win, and the price went another risk unit past the exit within three sessions (sold too early)
- CLEAN: LGEINDIA (pullback in an uptrend): exit time, +10.7% net; a win that kept at least half of its best move
- GAVE_BACK: SOLARINDS (pullback in an uptrend): exit time, -0.3% net; was up one and a half risk units at some point and still closed at or under the entry (no plan to protect a winner)
- CLEAN: IDFCFIRSTB (oversold reversal): exit time, +18.0% net; a win that kept at least half of its best move
- CLEAN: NAM-INDIA (oversold reversal): exit time, +12.7% net; a win that kept at least half of its best move
- CLEAN: WABAG (oversold reversal): exit time, +8.2% net; a win that kept at least half of its best move
- LEFT_ON_TABLE: NTPC (oversold reversal): exit time, +5.5% net; a win, and the price went another risk unit past the exit within three sessions (sold too early)
- CLEAN: OLAELEC (oversold reversal): exit time, +7.6% net; a win that kept at least half of its best move

## F. Findings
- [DECISION · EXIT_LESSON · DRAFT] 5 closed oversold reversal trades in the last 20 sessions were tagged GAVE_BACK: was up one and a half risk units at some point and still closed at or under the entry (no plan to protect a winner). Question for the G01 exit book cell REV: does the registered exit that fixes this hold up on the development and validation years?

## G. The staircase
No rule has proved itself yet. The stock rules have 28 of 20 trial sessions; the options line has 23; Ananta beat chance and the average stock on 13 of the 10 days needed.
- stock:BRK: SHADOW · shadow 24/20 sessions · beats RANDOM and MARKET on 13/10 independent sessions
- stock:PULL: SHADOW · shadow 18/20 sessions · beats RANDOM and MARKET on 13/10 independent sessions
- stock:REV: SHADOW · shadow 16/20 sessions · beats RANDOM and MARKET on 13/10 independent sessions
- options:SP1: SHADOW · shadow 23/20 sessions · beats RANDOM and MARKET on 0/10 independent sessions
- queue: {'to_file': 14, 'APPROVED': 27, 'SKIPPED': 2, 'NOTE': 1, 'DRAFT': 1}
