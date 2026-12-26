# Reconstruction, session 2026-12-24 (rules rx-in-v2-2026-11-06, built 2026-12-26T02:30Z)

24 Dec: Nifty in an uptrend. Ananta picked 5 stocks; of the day's 23 biggest rises it held 12 and missed 5 that no rule was watching, and it held 21 of the 24 biggest falls. 19 closed trades reviewed (5 clean, 5 lost small, 1 costs ate, 7 never worked, 1 gave back). Nothing went to the repair shop; 1 new idea tonight; 1 draft waits for your yes or skip. Value since 22 Oct: 0 findings changed a rule; 33 approved and 2 skipped drafts started 4 studies (RX1, RX2, RX3, K02-R1).

## A. The market
Nifty 25,264, uptrend: above its 50- and 200-day averages (+1.9% vs 50-day, +5.2% vs 200-day); 55% of the liquid 250 above their 200-day; VIX 12.7.
- Up: YESBANK +6.6% (caught); LICHSGFIN +5.8% (missed, class a); AEROFLEX +5.8% (caught); PFOCUS +5.0% (caught_by_control); UJJIVANSFB +4.2% (caught); SHREEJISPG +3.0% (missed, class a)
- Down: RATNAVEER -10.0% (held_into_fall); BBOX -5.7% (missed, class b); LODHA -4.9% (held_into_fall); COFORGE -4.7% (held_into_fall); SAGILITY -4.7% (missed, class b); CARTRADE -4.7% (held_into_fall)

## B. What people did (public records, stamped at their public time; yardstick only)
FII net sold ₹1,855 crore; DII net bought ₹2,211 crore; 8 bulk/block deals in our universe; 105 announcements on universe names, 7 on today's movers (the news read (FinBERT): 3 positive, 4 negative, 98 neutral announcements; a note, never a reason to trade).
- League: Of the day's 20 best one-day trades, Ananta held 10, passed on 3 and had no rule for 5. Its 157 positions did -1.2% against -1.1% for the average stock (better than 42% of random picks); the best possible was +2.4%.

## C. What Ananta did
Chose 5 research signals and 5 random controls from 323 candidates; 313 rejected (most often: REV outside_liq_top x160, PULL outside_liq_top x79); 6 fills, 11 exits at the reference exit; called the next session NEUTRAL; index line: 9 decisions, 0 error; allocation (autonomous): 0 paper move(s).

## D. What it did not do, and was that right
Of the top 23 rises the book held 12 (plus 1 by the random control), missed 5 after a family fired (class a), 5 with no family positioned (b), 0 untradeable (c); it held into 21 of the top 24 falls (₹60,353 against it so far). 

## E. Trade reviews (19 trades closed 3 sessions ago, exit day 2026-12-21)
- CLEAN: WOCKPHARMA (20-session breakout on volume): exit time, +9.4% net; a win that kept at least half of its best move
- CLEAN: SHADOWFAX (20-session breakout on volume): exit time, +6.9% net; a win that kept at least half of its best move
- LOST_SMALL: UNITDSPR (20-session breakout on volume): exit time, -1.7% net; a loss smaller than a risk unit with no better path on record
- CLEAN: MPHASIS (pullback in an uptrend): exit time, +2.1% net; a win that kept at least half of its best move
- COSTS_ATE: ENGINERSIN (random control): exit time, -0.5% net; the price moved less than the round-trip costs (the trade could not pay)
- LOST_SMALL: KEI (random control): exit time, -4.2% net; a loss smaller than a risk unit with no better path on record
- LOST_SMALL: GODREJPROP (random control): exit time, -1.8% net; a loss smaller than a risk unit with no better path on record
- CLEAN: TORNTPHARM (random control): exit time, +14.0% net; a win that kept at least half of its best move
- CLEAN: GLAND (random control): exit time, +0.8% net; a win that kept at least half of its best move
- LOST_SMALL: GODREJCP (random control): exit stop, -5.5% net; a loss smaller than a risk unit with no better path on record
- NEVER_WORKED: IIFL (pullback in an uptrend): exit stop, -11.0% net; never got a quarter of a risk unit above the entry (the entry timing was poor)
- GAVE_BACK: DRREDDY (random control): exit stop, -4.2% net; was up one and a half risk units at some point and still closed at or under the entry (no plan to protect a winner)

## F. Findings
- [DECISION · LEAGUE_GAP · DRAFT] The reference traders' best trips were 'extending a run of +26% in 20 sessions' with no Ananta rule on 3 of 7 sessions. Question for a registered study: which rule, if any, would have been positioned, and would it have beaten RANDOM at our costs?

## G. The staircase
No rule has proved itself yet. The stock rules have 46 of 20 trial sessions; the options line has 41; Ananta beat chance and the average stock on 22 of the 10 days needed.
- stock:BRK: SHADOW · shadow 34/20 sessions · beats RANDOM and MARKET on 22/10 independent sessions
- stock:PULL: SHADOW · shadow 30/20 sessions · beats RANDOM and MARKET on 22/10 independent sessions
- stock:REV: SHADOW · shadow 26/20 sessions · beats RANDOM and MARKET on 22/10 independent sessions
- options:SP1: SHADOW · shadow 41/20 sessions · beats RANDOM and MARKET on 0/10 independent sessions
- queue: {'to_file': 15, 'APPROVED': 33, 'SKIPPED': 2, 'NOTE': 1, 'DRAFT': 1}
