# ON1 results: the overnight bet, which way to express a view, and how many lots (research years)

Frozen design: `on1_v1.md` (sha256 201ba0a46cba...). Code: `india/on1.py`, `india/on1_run.py`. Ledger study ON1, family overnight_expression, union k 14, bar z 2.914. Generated 2026-11-30T18:38:05+00:00.

## In plain words

Written after the run (30 Nov 2026, 13:55 Toronto, about 2 minutes), from the tables below.

**Part A, the overnight bet.**
- **India's indices and liquid stocks earn their gains overnight and give some back in the day.** It holds in both periods and strongest in falling and between markets.
  - The 100 most-traded stocks: the overnight leg beat the day leg by +0.40% a day (2005-2014) and +0.31% (2015-2023). VALIDATED (t 9.2 and 11.7).
  - Bank Nifty and Fin Nifty: about +0.10% (look) and +0.17% (check) a day. CONDITIONAL.
  - Nifty: +0.03% (look) and +0.21% (check). REJECTED, because the look years are weak.
  - This is a fact about the market. It is why the options line holds its longs to the next open.
- **Holding only the overnight leg does not pass after costs.**
  - Bank Nifty after a 6 bp round trip: +0.04% / +0.06% a day, INCONCLUSIVE.
  - Nifty: negative in the look years.
  - Stocks after a 30 bp delivery round trip: clearly negative, OPPOSITE.
  - So no instrument's overnight leg passes the tradable mark. The stocks100 overnight-against-day row reads "yes" in the table as a fact about the market, not as a leg to trade.
- **The worst nights are large.** The worst 1% of overnight moves runs from -1.45% (Nifty) to -4.5% (Fin Nifty), and the largest single gaps were 9-19%, both shown in the table.

**Part B, which way to express a view (2,542 of SP1's decisions, 2017-2023, 1 lot, after costs).**
- **Buying the option beat every other way.** Buying made +Rs 330 a trade and won 41%. Compared with buying:
  - a debit spread lost Rs 404 / Rs 585 more a trade;
  - a credit spread (selling, loss capped) lost Rs 485 / Rs 642 more;
  - a naked sale lost Rs 383 / Rs 509 more;
  - all with t between -4.9 and -6.7, worse in all three market states.
- **The future was about the same as buying** (-Rs 57 / -Rs 27, t under 1), but its worst trade was -Rs 38,418 against the option's -Rs 13,786.
- **Why selling loses here:** the line's results come from occasional big moves. A spread caps them, and a sale gives them away for the decay. On these decisions the decay did not pay for what was given up. That answers Madhav's question of 27 Nov ("when we predict it to go down, why aren't we looking at sell options?"): on the line's own decisions, selling did worse than buying the put. The registry calls these rows INCONCLUSIVE because its mark expects a positive difference; the difference is clearly negative.
- **No way kept its worst trade inside 5% of Rs 75,000 (Rs 3,750) at one lot.** Buying's worst was -Rs 13,786; a debit spread's -Rs 5,979.
- **Today's margins from Kite's calculator, one lot:**
  - Nifty: credit spread Rs 37,639, naked Rs 1,42,320.
  - Bank Nifty: credit spread Rs 43,473, naked Rs 1,47,087.
  - A naked sale does not fit Rs 75,000 at all.
- **The model is close to the recorded fills.** Against the live line's recorded fills since 26 Oct (25 trades): a median gap of 0% and a mean absolute gap of 1.5%.

**Part C, how many lots as the money grows.**
- **Nothing proposable passes.**
- **One lot of a bought option from Rs 75,000 is already too big.** It fell 22% and hit the pause by 12 Apr 2017.
- **Fixed risk at 2% (a bad night may cost at most 2% of the money) is safe but idle.** It took 11 of 2,542 trades and stayed near Rs 72,000.
- **Fixed risk at 5% grew Rs 75,000 to Rs 52.7 lakh over 2017-2023.** But it fell 23% and hit the pause in Nov 2020. Kelly sizing grew fast and also hit the pause.
- **The debit-spread rules that pass the mark as written do so only by losing less than one lot, or by never trading.** Kelly found no edge to size, so the "proposed" line for the debit means nothing to act on.
- **The honest reading:** at Rs 75,000 the line cannot be sized up the way an institution would. A lot is already a large share of the money. Sizing up needs more capital (SZ2 found Rs 2 lakh is where one lot first fits a 2% risk), a measured edge, and the 22% pause respected.

## Part A: the overnight leg (quarter means, look 2005-2014, check 2015-2023)

| instrument | row | look mean | look t | check mean | check t | above both | between | below both | worst 1% night | largest gap | verdict | passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nifty | on_net | -0.012% | -1.14 | +0.070% | +3.64 | +0.051% | +0.020% | -0.045% | -1.45% | +9.14% | REJECTED | no |
| nifty | on_vs_day | +0.028% | +0.75 | +0.211% | +8.65 | +0.023% | +0.208% | +0.287% | -1.45% | +9.14% | REJECTED | no |
| banknifty | on_net | +0.037% | +2.02 | +0.057% | +2.41 | +0.094% | +0.019% | -0.073% | -2.81% | +16.26% | INCONCLUSIVE | no |
| banknifty | on_vs_day | +0.105% | +2.49 | +0.179% | +5.13 | +0.054% | +0.201% | +0.340% | -2.81% | +16.26% | CONDITIONAL | no |
| finnifty | on_net | +0.035% | +0.77 | +0.051% | +2.32 | +0.155% | -0.010% | -0.250% | -4.47% | +19.49% | REJECTED | no |
| finnifty | on_vs_day | +0.098% | +2.03 | +0.165% | +5.20 | +0.178% | +0.135% | -0.029% | -4.47% | +19.49% | CONDITIONAL | no |
| midcpnifty | on_net | +0.002% | +0.04 | +0.032% | +1.09 | +0.197% | -0.120% | -0.368% | -4.80% | +15.18% | REJECTED | no |
| midcpnifty | on_vs_day | +0.062% | +1.27 | +0.115% | +3.45 | +0.257% | -0.037% | -0.278% | -4.80% | +15.18% | REJECTED | no |
| stocks100 | on_net | -0.063% | -2.56 | -0.120% | -5.63 | -0.033% | -0.118% | -0.248% | -2.50% | +10.87% | OPPOSITE | no |
| stocks100 | on_vs_day | +0.399% | +9.18 | +0.305% | +11.72 | +0.290% | +0.444% | +0.442% | -2.50% | +10.87% | VALIDATED | yes |

## Part B: SP1's decisions (2,542 trades, 2017-2023) expressed five ways, rupees per lot after costs

SP1's trades begin in 2017, so Part B's look is 2017-2019 and its check 2020-2023 (the design's 2005-2014 / 2015-2023 split cannot apply to decisions that do not exist before 2017). Each row: the way minus buying the option, quarter means.

Buying the option: mean Rs +330 a trade, won 41%, worst Rs -13,786; the reprice against SP1's own option result: median gap Rs 355 a trade (SP1 held the entry IV; this run uses the trade day's smile at exit).

| way | mean a trade | won | worst trade | look vs buy | look t | check vs buy | check t | above both | between | below both | inside the 5% day limit (Rs 3,750) | verdict | passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| debit | Rs -183 | 34% | Rs -5,979 | Rs -404 | -6.47 | Rs -585 | -5.79 | Rs -337 | Rs -846 | Rs -742 | no | INCONCLUSIVE | no |
| credit | Rs -252 | 36% | Rs -8,234 | Rs -485 | -6.71 | Rs -642 | -6.59 | Rs -399 | Rs -933 | Rs -813 | no | INCONCLUSIVE | no |
| naked | Rs -138 | 45% | Rs -33,679 | Rs -383 | -5.11 | Rs -509 | -4.88 | Rs -277 | Rs -785 | Rs -780 | no | INCONCLUSIVE | never (naked) |
| future | Rs +271 | 43% | Rs -38,418 | Rs -57 | -0.70 | Rs -27 | -0.24 | Rs -116 | Rs +111 | Rs -75 | no | INCONCLUSIVE | no |

Today's margins (Kite's calculator, one lot, a calculation, no order): NIFTY: credit spread Rs 37,639, naked Rs 142,320 (2026-12-08); BANKNIFTY: credit spread Rs 43,473, naked Rs 147,087 (2026-12-29).
The model against the recorder (the live line since 26 Oct, 25 trades): the recorded entry premium sat a median +0.00% from the model's (mean absolute +1.55%).

## Part C: how many lots, from Rs 75,000 (the bought option and Part B's best way on the look years: debit)

Gap loss for the risk rules: a bought option or debit loses its whole premium; a credit spread its width less the credit (the 99th-percentile overnight move, +3.78%, is above both). The 5% day limit stops a day; the 22% fall stops the run.

### buy

| rule | look end | look deepest fall | check end | check deepest fall | 2017-2023 end | deepest fall | stopped at 22% | trades taken | reshuffled median end | worst 5% end | passes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| one_lot | Rs 72,471 | 22% | Rs 766,370 | 20% | Rs 72,471 | 22% | 2017-04-12 | 129 of 2542 | Rs 82,534 | Rs 57,044 | no |
| share_10 | Rs 89,937 | 23% | Rs 4,378,701 | 23% | Rs 89,937 | 23% | 2017-04-05 | 116 of 2542 | Rs 102,092 | Rs 58,125 | no |
| share_15 | Rs 96,032 | 23% | Rs 110,399 | 23% | Rs 96,032 | 23% | 2017-02-03 | 41 of 2542 | Rs 82,566 | Rs 56,823 | no |
| share_20 | Rs 101,434 | 23% | Rs 138,354 | 23% | Rs 101,434 | 23% | 2017-01-19 | 23 of 2542 | Rs 77,324 | Rs 55,748 | no |
| risk_2 | Rs 72,079 | 4% | Rs 72,685 | 3% | Rs 70,389 | 6% | no | 11 of 2542 | Rs 70,389 | Rs 69,764 | no |
| risk_5 | Rs 455,177 | 17% | Rs 1,043,513 | 22% | Rs 5,272,180 | 23% | 2020-11-19 | 857 of 2542 | Rs 405,409 | Rs 73,812 | no |
| risk_vix | Rs 72,079 | 4% | Rs 72,748 | 3% | Rs 70,452 | 6% | no | 7 of 2542 | Rs 70,452 | Rs 69,827 | no |
| risk_brake | Rs 72,079 | 4% | Rs 72,685 | 3% | Rs 70,389 | 6% | no | 11 of 2542 | Rs 70,389 | Rs 69,764 | no |
| kelly_q | Rs 77,189 | 0% | Rs 391,837 | 23% | Rs 466,229 | 22% | 2023-02-15 | 446 of 2542 | Rs 532,815 | Rs 65,838 | no |
| kelly_h | Rs 124,715 | 8% | Rs 882,908 | 24% | Rs 1,690,213 | 22% | 2020-11-18 | 428 of 2542 | Rs 111,584 | Rs 58,223 | no |

Proposed for buy: none passes.

### debit

| rule | look end | look deepest fall | check end | check deepest fall | 2017-2023 end | deepest fall | stopped at 22% | trades taken | reshuffled median end | worst 5% end | passes |
|---|---|---|---|---|---|---|---|---|---|---|---|
| one_lot | Rs 60,510 | 22% | Rs 67,453 | 23% | Rs 60,510 | 22% | 2017-02-16 | 62 of 2542 | Rs 59,192 | Rs 57,184 | no |
| share_10 | Rs 68,137 | 22% | Rs 69,151 | 23% | Rs 68,137 | 22% | 2017-01-25 | 32 of 2542 | Rs 59,843 | Rs 56,542 | no |
| share_15 | Rs 74,001 | 25% | Rs 68,321 | 28% | Rs 74,001 | 25% | 2017-01-18 | 22 of 2542 | Rs 59,630 | Rs 55,213 | no |
| share_20 | Rs 81,571 | 23% | Rs 84,069 | 23% | Rs 81,571 | 23% | 2017-01-16 | 19 of 2542 | Rs 59,186 | Rs 53,178 | no |
| risk_2 | Rs 74,345 | 7% | Rs 64,444 | 22% | Rs 64,066 | 22% | no | 82 of 2542 | Rs 60,537 | Rs 58,110 | no |
| risk_5 | Rs 62,048 | 23% | Rs 80,336 | 22% | Rs 62,048 | 23% | 2017-02-22 | 53 of 2542 | Rs 59,399 | Rs 57,558 | no |
| risk_vix | Rs 73,272 | 9% | Rs 65,900 | 12% | Rs 65,578 | 17% | no | 37 of 2542 | Rs 61,863 | Rs 59,853 | no |
| risk_brake | Rs 74,345 | 7% | Rs 73,736 | 11% | Rs 73,346 | 10% | no | 50 of 2542 | Rs 68,172 | Rs 66,903 | yes |
| kelly_q | Rs 75,000 | 0% | Rs 75,000 | 0% | Rs 75,000 | 0% | no | 0 of 2542 | Rs 75,000 | Rs 75,000 | yes |
| kelly_h | Rs 75,000 | 0% | Rs 75,000 | 0% | Rs 75,000 | 0% | no | 0 of 2542 | Rs 75,000 | Rs 75,000 | yes |

Proposed for debit: risk_brake.

Nothing here changes a rule, cap, book, pin, gate or the live path. A passing row of Part A or B becomes an India research draft for Madhav's Sunday yes, run as its own shadow paper line; Part C's table is put to him only after the go-live read.
