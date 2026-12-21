# What going live needs, from every page that ever said so (v1, 21 Dec 2026)

Madhav, 21 Dec 2026, in chat: "Look out for dependencies and other possible patterns of errors we might encounter." Claude read what the plans of 16 to 23 October said real orders would need, asked Zerodha (read only) what the connected account may do, and compared both with the open list, the go-live checklist and the live path's design. **Four things had reached none of them** (rows 11, 14, 15 and 16), and row 14 or row 15 alone would have stopped the first real order. Everything built so far was tested against a stand-in Zerodha, so no test could show it.

This page holds every requirement in one place. The check of Sun 10 Jan reads every row, a new requirement gets its row and its flag the day it is found, and `tests/test_golive_needs_536.py` refuses a row that is neither done nor on the open list. Not legal, tax or financial advice: rows 11 to 13 are for Zerodha and an accountant to confirm.

| # | What it needs | First written | Where it stands | Flag |
|---|---|---|---|---|
| 1 | Madhav's written yes on the live day (Rule A) | Oct, `docs/INDIA_LOCK.md` | his, after the check of 10 Jan | 238 |
| 2 | A separate order module, reviewed by someone who did not build it | 19 Oct | built, switched off; reviewed 2 Dec; the second review Wed 30 Dec, later changes Sat 9 Jan | 239, 514, 532 |
| 3 | A stop at Zerodha with every entry | 19 Oct | built, switched off; driven in the storms | 510 |
| 4 | Orders, fills and positions compared with Ananta's own record | 19 Oct | built, switched off; driven in the storms | 510 |
| 5 | A kill switch only Madhav turns off | 19 Oct | done, switched off; tested again on the live day | 239 |
| 6 | The money stops on before the first order | 20 Dec | done: the live code refuses a buy while they are off | 511 |
| 7 | An alarm when live results fall below what history says | 19 Oct | replaced by a written review every 10 live trades, the cost rule at 30 live trades and the Rs 40,000 stop (12 and 20 Dec) | - |
| 8 | 60 paper sessions | 19 Oct | replaced by 30 clean sessions in a row (Madhav, 23 Nov): done, 42 on 20 Dec | - |
| 9 | Paper fills checked against live quotes | 19 Oct | done (306, 404) | - |
| 10 | The 5% day line and the 22% pause on enforce | 20 Oct | for live stocks, which wait until the options test is settled; the options money has its own stops (row 6) | 277 |
| 11 | **Whose account makes the first real trade** (his father's consent and Zerodha's family rule; the residential-status answer, `research_tracker.md` D28) | 16 to 22 Oct | **open.** The connected account is his father's, a resident account (Madhav in chat, 21 Dec; Zerodha's own answer the same day). His plan: start the Rs 1,00,000 trial there, move to his own later. The choice and its conditions are below | 547 |
| 12 | A tax note from an accountant: options profit is business income of the account's owner; the sale of the stocks; two countries | 19 and 20 Oct | not on file; read at the check | 547, 400 |
| 13 | The costs of the account that trades: Rs 20 an order on his father's, Rs 50 on his own NRO account (about Rs 70 more a trade with GST), which also holds back 31.2% of options profit each day as tax; a later loss does not bring it back until his return | 20 Oct | follows row 11; the cost table holds Rs 20. On an NRO account the money stops (row 6) must count the tax held back apart from losses, before the live day | 547 |
| 14 | **Futures and options switched on** in the account that trades | never, until 21 Dec | **open.** Zerodha lists NSE, BSE and MF for the connected account, no NFO (read 21 Dec); its owner's step | 539 |
| 15 | **One fixed internet address, registered with Zerodha, for a program's orders** | 16, 19 and 20 Oct | **open.** None on file (only Madhav can see the Kite developer profile). A small server in his name, his yes on 21 Dec (16:39, in the app); Sun 27 Dec, about 20 minutes with Claude | 537 |
| 16 | **Who signs in.** Only the account's owner may, and the exchange wants it done by hand once a day | 19 Oct ("a one-minute daily login remains") | **open.** Ananta signs in by itself since late October (his yes, for data and paper) | 538 |
| 17 | The live code asks before every entry whether rows 11, 14, 15 and 16 hold | 21 Dec | open: before the second outside review; `live_path_design_v1.md` part 9 | 540 |
| 18 | Registering the program with the exchange | 16 and 20 Oct | not needed at up to 10 orders a second; Ananta sends a few a day | - |
| 19 | Market protection on market orders (Zerodha, since 1 Apr 2026) | 16 Oct | not needed: the live code sends limit orders only and refuses any other kind | - |
| 20 | Power or internet at home failing | 19 Oct | the backup stop and the next-open order stand at Zerodha without the Mac, and the old MacBook's alarm is drilled; the phone's hotspot as the second road is open, and works for orders only with row 15's server | 537 |
| 21 | The money: Rs 75,000 in the account that trades, from its owner's own bank account | 12 Dec | his step, only after the check says ready. The stocks to be sold are in his father's account | 462, 547 |
| 22 | NSE's 2027 holidays on file | 26 Nov | asked every day; not published on 21 Dec | 516 |
| 23 | The step-by-step sheet for the live day | 20 Dec | written for the check of 10 Jan | 400 |

## Whose account: the possibilities (for Madhav, 21 Dec 2026; flag 547)

| | His own account (NRO) | His father's account | Paper until one is ready |
|---|---|---|---|
| Is it allowed? | His money, his program, his sign-in: no rule in doubt. To ask: may a program place option orders on an NRO account | SEBI lets a person's own program be used for "self, spouse, dependent children and dependent parents". So only if his father depends on him | Nothing to ask |
| Who signs in | Madhav, by hand, each trading evening in Toronto | His father himself, each trading morning in India. Zerodha's terms let nobody else in, and a consent letter or a power of attorney does not change that | As now |
| What it needs | The income tax site shows non-resident; an NRO bank account; passport and visa, address and income proof; a video call. All online since 3 Dec | Futures and options switched on by his father; the family set-up in the Kite developer profile; Zerodha's yes in writing | Nothing |
| How long | Active within a working day after the checks; the NRO bank account and the papers decide the rest | About a week, plus Zerodha's answer | - |
| Costs | Rs 50 an order; about 31% of options profit held back as tax, settled in his return | Rs 20 an order; the profit, the loss and the tax are his father's | None |
| The risk | It may miss the January window | If his father does not depend on him, or Madhav signs in for him, the rules are broken. If the money is really Madhav's, holding it in a parent's name alone has a law of its own (the Benami Act): for the accountant | No live learning yet |

**Advice:** open his own account now and make the first real trade there. The first live step tests the plumbing, and it should test the account he will keep: the address, the sign-in, the first order and the tax are all tied to it, and starting on his father's would mean doing them twice. Until it is ready the paper line goes on exactly as now. Ready by about Fri 8 Jan means the January window (about Thu 14 to Fri 22 Jan); if not, about Wed 10 to Mon 22 Feb. His father's account only if all three hold: he depends on Madhav, he signs in himself, and Zerodha says yes in writing.

**Two more roads, looked at and put aside.** His father places each order by hand on Ananta's word: allowed, but it tests none of the automatic part, and an exit cannot wait for a phone call. The way it runs today, with orders added (Ananta signs in with his father's password): against Zerodha's terms, with or without a letter.

**What moves with the account, and what does not (checked in the code, 21 Dec).** It moves: the sign-in, the app key with its market-data subscription, and the daily snapshot of holdings and funds (the stock screens read the newest one, so each account gets its own folder, and the last snapshot of his father's account stays the paper books' base). It does not: the price history, the recorded option prices, the paper books, the scorecards, the tests. They are on the Mac.

## What the rules say (read 21 Dec 2026)

- **Your own program, and family:** "'Family' for this purpose would mean self, spouse, dependent children and dependent parents." ([SEBI circular, 4 Feb 2025](https://www.sebi.gov.in/sebi_data/attachdocs/feb-2025/1738665456458.pdf)) Zerodha has a family set-up for it: one developer account, one app and client id for each person, one shared address. ([static IP](https://support.zerodha.com/category/trading-and-markets/general-kite/kite-api/articles/static-ip))
- **Who may use an account:** only its owner; sharing the password is not permitted; money comes only from the owner's registered bank account. ([Zerodha's policies](https://zerodha.com/policies-and-procedures/))
- **Orders by a program:** "Order requests from unregistered IPs will be rejected." Two addresses at most, one change a calendar week; from an internet provider, a cloud provider or a VPN. Reading prices, positions and the order book works from anywhere. ([FAQs](https://support.zerodha.com/category/trading-and-markets/general-kite/kite-api/articles/kite-connect-api-faqs)) Staff on the forum add changing and cancelling an order to placing one.
- **Signing in:** "a user is required to log in manually at least once a day", and they do not recommend automating it. ([Zerodha's staff, 26 Aug 2026](https://kite.trade/forum/discussion/16212/batch-automating-kite-login))
- **An account of one's own from abroad:** a resident account is for stays of under 6 months; after that, NRO. ([page](https://support.zerodha.com/category/account-opening/nri-account-opening/oq-nri/articles/can-use-my-account-if-i-move-abroad)) A new one opens fully online, active within one working day after the checks. ([steps](https://support.zerodha.com/category/account-opening/nri-account-opening/process-nri/articles/how-to-open-an-account-as-a-nri)) An old resident account of his own can be changed instead: by courier, up to 7 working days without Kite on that account. ([page](https://support.zerodha.com/category/account-opening/nri-account-opening/process-nri/articles/convert-resident-account-to-nri-account)) Neither touches his father's account or the paper line.
- **What an NRO account may trade:** futures and options yes, without the old custodian code; currency and commodities no. ([page](https://support.zerodha.com/category/account-opening/nri-account-opening/trading/articles/segments-in-which-nris-are-allowed-to-trade)) Tax is held back from options profit. ([page](https://support.zerodha.com/category/account-opening/nri-account-opening/oq-nri/articles/tds-calculation-non-pis))
- **Switching on futures and options:** the account page, Segments, with a bank statement, a holding statement over Rs 10,000 or another income proof. ([page](https://support.zerodha.com/category/console/segments/segment-addition/articles/how-do-i-enable-trading-futures-and-options))
