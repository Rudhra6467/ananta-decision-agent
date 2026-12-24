# Made ready for Sunday's live-ready read (Sat 19 Dec 2026)

Inputs, not the read. Sunday checks every line again and adds tonight's exam and replay. Nothing here is decided.

## Flag 400: after how many live trades does the cost rule judge the line?

From the paper line's 31 Bank Nifty trades (26 Oct to 16 Dec), one lot, after costs:

- A trade made Rs 2,685 on average, but a typical trade swings Rs 14,350 either way. The middle trade made Rs 429. Without its best trade the total falls from Rs 83,245 to Rs 22,322.
- In index points it made +25 bp a trade; always buying on the same trades made +33 bp.
- **Showing that it makes money would take about 80 to 115 trades**, if the paper average is true. So no short live test can prove it.
- Redrawing those trades at random, 20,000 times (the sleeve pause counted as Rs 30,000 under its high):

| After | If paper is right: in profit | If there is no edge: in profit | If paper is right: the sleeve pause was reached | If there is no edge: the pause was reached |
|---|---|---|---|---|
| 10 trades | 69% | 44% | 17% | 53% |
| 20 trades | 80% | 46% | 42% | 86% |
| 30 trades | 85% | 47% | 60% | 96% |

**What I would recommend:**
1. At 10 and 20 trades the review asks only whether live matched paper. It does not judge profit.
2. **At 30 live trades the cost rule judges the line.** If its total after costs is below zero, or it is behind "always buy" on the same trades, it goes back to paper.
3. A pass at 30 means "carry on at one lot". It never means "proven".
4. Madhav should expect the 40% pause: it comes in more than half of the 30-trade runs even when the line is good. The money stops can end the test before 30 trades.

**Corrected 24 Dec 2026.** The pause was counted here as Rs 30,000 under the high, whatever the high. The live code reads it as 40% of the high, and the high grows with what is won. By that rule, the same 31 trades redrawn 400,000 times: after 20 trades the pause was reached in 25% of the runs if paper is right and in 69% if there is no edge; after 30 trades in 31% and 79%. So the pause says more than this page thought: if it comes, no edge is the likelier reason.

Limits: 31 trades in two months of mostly one kind of market, and redrawing at random ignores losing streaks that come together. Script: `~/ananta_runs/rr19_cost_rule2.py`.

## Flag 253: Claude and Ananta side by side

17 sessions graded, 26 Nov to 18 Dec; `claude_compare.jsonl`, corrections and carried grades counted. Ananta's trade of 18 Dec is still open.

- Claude traded 4 times, -33 bp in all: +113, -30, -69, -49.
- Ananta traded 15 times, -163 bp in all.
- Neither shows an edge. Claude lost less because it traded less.

## Flag 444: wait for five clean days?

- **No clean day yet.** Each morning note from 14 to 18 Dec had a fault; the made-up "bad day" line was in all five. The causes were fixed today (471, 494).
- **What I would recommend: yes, wait for five.** The first note with the fixes is Mon 21 Dec. Christmas Day has no session, so five clean days can be done by Mon 28 Dec, well before the aimed live day of about 12 Jan. It costs no time.

## The two watches

- **209, the service freeze:** the 15-minute loop has run without a gap since 26 Nov.
- **210, the Zerodha sign-in:** it failed on the nights of 18 and 19 Nov with the same reason, and no try has failed since. The flag names only 18 Nov; the read should name both.

## The pre-live tests that still read FAIL

- T2, T7 and T12 were run again today: `rerun_T2_T7_T12_2026-12-19.md`.
- T3, T4, T5, T6, T9, T11 and T13 were not. Their findings are closed, each with its own test.

## Still to come before a live day

- NSE's 2027 holiday list (flag 501's note).
- The company list (flag 500): Madhav's yes or no.
