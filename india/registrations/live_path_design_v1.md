# The live path, design v1 (written Thu 26 Nov 2026, for Madhav's yes before anything is built)

Flag 239. Route: `golive_plan_v1.md`, Track A. Checklist: `pass_marks_v1.md`, "Going live", items 5-7. Decisions it follows: INDIA_LOCK.md, "Decisions of 25 Nov" (Rs 75,000 of options money, a Rs 37,500 cap on a 1-lot premium, at most one options position overnight, live in two steps).

**What this page is.** How Ananta India would place real orders, written before a line of it is built. Nothing here is switched on by this page. The paper line (SP1 v2) and every paper rule stay exactly as frozen; the live path follows the paper line's decisions, it never makes its own.

**What exists today (read on 26 Nov).** Zerodha is read-only: `india/kite.py` sends GET plus Kite's margin calculator, and the nightly leak check (`kite_calls`, the pinned `no_order_rule`) fails if any order or GTT word appears there. The survival rules (5% day, 22% pause) are written in `paper_config.json` and used by the research simulations, but no daily job computes them for the paper books yet, and India has no kill switch. So the live path must build three things that do not exist: the order module, the survival check in record mode, and the kill switch.

## Where it is built, and why the running system cannot see it

- Its own folder and branch: the git worktree `~/code/ananta-records-live`, branch `live-path`, pushed to origin and never merged until the live day.
- No running job imports it. The nightly leak check reads `india/kite.py` in the main checkout, which does not change, so G02's clean count is not touched.
- Every call that could place, change or cancel an order sits behind one master switch, `LIVE_ORDERS`, that is **off** in code (a constant, not a setting a job can flip), plus the kill switch.
- **Tested by:** a test that the master switch is off; a test that walks every code path (AST scan plus calling each public function with a fake Kite) and proves none reaches `/orders`, `/gtt` or any POST/PUT/DELETE other than the margin calculator while it is off; T15.

## Part 1. The order module (`india/orders.py`, used only from the live day)

- One small file is the only place that may talk to Kite's order and GTT endpoints. Everything else keeps using `kite.py` read-only.
- What it can do: place a LIMIT buy for the paper line's chosen contract, 1 lot, NRML; place the exit (a LIMIT sell); place, read and cancel one GTT per position (the broker-side stop); read orders, trades and positions (GET).
- What it cannot do: market orders on options (Zerodha restricts them and they fill badly at the open), more than 1 lot, a contract the paper line did not choose, a second position the rules forbid, any order while the kill switch is on.
- Every call writes one line first (what, why, which paper decision) and one line after (Kite's answer), in its own ledger `live/orders.jsonl`, apart from the paper records.
- Limit price: the paper line's decision price plus a fixed band (proposed: 2 ticks plus 0.5%, the same slippage the realistic-fill rule uses); unfilled after 60 seconds, it is cancelled and the decision is logged "not filled live". It never chases.
- **Tested by:** unit tests with a fake Kite (each refusal above is a test); a dry run on the live day's first session in which every order is built and logged but not sent; T15.

## Part 2. The options rules in code

- Rs 75,000 of options money; the 1-lot premium at the decision must be Rs 37,500 or less, or the trade is skipped and logged "over the cap".
- At most one options position held overnight: a second index's decision is skipped while one is held (pre-live T1: this skipped all 4 Nifty trades so far; the rule is Madhav's and stays).
- Before every entry, Kite's margin calculator must confirm the money covers it (T1: it asks for the premium and nothing more).
- The paper line runs beside it, unchanged, for at least 10 live sessions; each live fill is compared with the paper fill of the same decision (Part 6).
- **Tested by:** T1 re-run on the live day (and whenever a live rule changes); unit tests on the cap, the one-overnight rule and the margin check, using the 23 decisions of T1 as fixtures (18 of 22 scored trades must come out "trade", the rest "skip" with T1's reason).

## Part 3. The exits

The paper line's exits are: the next open (19 of 23 decisions), a stop on the index (ATRSTOP, ORSTOP: 4 of 23), and time exits at 11:30 or 15:15 IST (none chosen so far).

- **The next open.** After the close (from 15:45 IST, about 05:15 Toronto), the module places the exit as an after-market order (AMO, LIMIT) so Zerodha sends it at 09:15 IST the next session without the Mac. The 09:15 job checks it filled; if not filled by 09:20 IST it re-prices once, then alerts.
- **Index-level stops (flag 270).** A broker order triggers on the option's own price, not the index. Two layers: (1) the Mac watches the index each minute and exits when the index stop is hit, as on paper; (2) a GTT on the option as a backstop, set at entry at the option price that matches the index stop (from the option's delta at entry), placed a little wider so it fires only if the Mac has missed it. Live may exit a little differently from paper on these days; every such difference is logged and read in Part 6.
- **Time exits.** The Mac places a LIMIT sell at the time; the GTT backstop stays until it fills.
- **When the Mac or the sign-in is down.** The AMO and the GTT already sit at Zerodha, so the next-open exit and the backstop need no Mac and no new token. If neither can be placed (the Mac was down at entry time), no entry is made: the module never enters a trade whose exit it cannot place. If a position is open and the morning check cannot run, the phone gets a HIGH alert with the exact step for Madhav ("open Kite, Positions, exit BANKNIFTY 26DEC 63400 CE, 1 lot").
- **How the phone is told (added 1 Dec 2026, pre-live T14, flags 355-356; Madhav's yes in chat 1 Dec).** Every live-path note goes at once, never into the night digest; a note with a step for Madhav goes at the top priority, is tried twice, and leaves its result ("sent" or why not) in the live folder's `alerts.jsonl`, so a note that did not go is seen (`india/live_alerts.py` on the live-path branch, kept outside `india/live` so the order code keeps its one gated network call). The routine morning note keeps the digest. The off-Mac watcher for a sleeping Mac is flag 337.
- **Tested by:** T13 (the missed exit: Mac asleep, sign-in failed, the 09:15 job crashed, each walked through with its fallback written down); unit tests for the AMO and GTT order shapes with a fake Kite. Two facts to confirm from Zerodha's own documentation before the build, not from memory: the AMO window for F&O, and GTT triggers on option contracts.

## Part 4. Stocks, the second step (one week after options)

- Which stock book goes live, and with how much, is named in Madhav's written yes on that day (the plan says "stocks one week later"; the book's 8 original holdings carry no stop, noted, not changed on paper).
- Every live stock position gets a Zerodha GTT stop at its paper stop the moment it is filled, so a stop does not wait for the next morning.
- The survival rules switch from record to enforce for the live money: a 5% loss in a day (realised plus open, from the session's start) closes every live position and blocks new entries that day; 22% below the high-water mark blocks new entries until Madhav resumes. Paper keeps recording both paths as now.
- **Tested by:** T15 (the rules in record mode over the paper record fire on exactly the expected days; the enforce switch exists and is off); unit tests for the GTT placed on each fill.

## Part 5. The survival check and the kill switch

- **Survival check, record mode, built first.** A daily job writes, for each paper book, the day's start equity, the high-water mark, the worst moment of the day, and whether the 5% or 22% line was crossed. It changes nothing. This is what T15 reads, and it is what enforce mode will act on.
- **Enforce switch.** Off in code. On the live day, for the live money only.
- **Kill switch.** One flag, read before every order call: when on, no new order of any kind is sent, and the phone is told. Madhav can turn it on from the app or by voice; the module turns it on by itself when reconciliation finds a mismatch, when the survival check cannot be read, or when an order call fails twice. Only Madhav turns it off. If the flag itself cannot be read, the answer is "on".
- **Tested by:** T15; unit tests (kill switch on blocks every call; unreadable flag counts as on; two failures turn it on); the monthly India risk rehearsal after go-live.

## Part 6. Reconciliation: live against paper against random (flag 241)

- Each night: read Zerodha's orders, trades and positions (GET) and compare with the module's own ledger. Any difference (a fill the ledger does not know, a position Zerodha holds that the ledger does not, a GTT missing) turns the kill switch on and is a HIGH self-check line.
- The yardstick gets a third line from the same scoring code: live fills, the paper line, and random, so the checks follow real money. The live-against-paper gap per trade (entry, exit, costs) is shown for the 10-session comparison.
- **Tested by:** unit tests with planted differences (each must turn the kill switch on); the first live week's read.

## Part 7. The join on the live day

Before step 1 the account itself is ready: flags 537 to 540 are closed (part 9; `golive_requirements_v1.md`). Then in this order, each step only after the one before is confirmed, and none on a session night:
1. Madhav's written yes in chat, confirming the figures (Rs 75,000, Rs 37,500 cap, one overnight position) and that options go first.
2. The separate review of this code (Rule A: the order module reviewed) has no open finding at the top two severities.
3. Through the repair door, with his words in the pin history: the leak check's `no_order_rule` is changed to allow the order and GTT endpoints in `india/orders.py` only (still none in `kite.py`), and its test is updated to match.
4. The `live-path` branch is merged into records.
5. T1 re-run on the live rules; the kill switch tested on, then off by Madhav.
6. **The money stops first (corrected 20 Dec 2026, flag 511; Madhav in chat: "Yes, stops on"):** the survival rows written and read for the last session, then `ENFORCE` on. With it the 40% stop, the no-second-entry stop and the Rs 40,000 stop act. Before 20 Dec this page turned it on only with live stocks, a week later.
7. Only when step 6 is confirmed: `LIVE_ORDERS` on, for options only. The live code itself refuses a buy while the money stops are off (`orders.SKIP_STOPS_OFF`).
8. Live stocks wait until the options test is settled (12 Dec); the stops are already on by then.

## Part 8. The runner (flag 510, written 20 Dec 2026, before it is built)

**Why.** Parts 1 to 6 are steps. Until 20 Dec nothing called them in order, and every fault found since 10 Dec (441, 449, 486, 512, 513, 518, 520) sat between two steps that were right alone. The runner is one program for one live night. It makes no decision of its own: it follows the paper line's.

**What it does, in order.**
1. **Before the open:** the money stops on, the kill switch off, the survival rows there for the last session, today a session, positions, orders and triggers at Zerodha read and compared with its own record, the old MacBook answering. Any "no" means no entry tonight, and Madhav is told once.
2. **Each decision of the paper line** (within its 180 seconds): the entry, its fill watched for 60 seconds, a part fill handled, and after the fill the backup stop and the old MacBook's alarm.
3. **The watch** to the exit, every minute that is there judged.
4. **The exit until it is filled (520).** One sell order. If it does not fill, the same order is changed to a lower price, never a second order. Not filled in a minute: Madhav is paged with the step.
5. **After the close:** the next-open order from 15:45 IST, the 18:00 IST deadline note, the 09:15 check and one re-price at 09:20.
6. **Every night:** the comparison with Zerodha, the fills kept, the survival rows for the next session.

**It can be stopped at any point and started again.** At each start it reads its own record and Zerodha, and goes on from the step that is really next. A step already sent is never sent again. Only one runner can run at a time.

**The storm drives (its test, before any dry session).** Whole made-up nights through the real runner with a stand-in Zerodha, each with one trouble put in, and then pairs of them:

| Trouble | Must show |
|---|---|
| The Mac asleep for 5, 30 and 200 minutes, with the stop touched meanwhile; asleep through the close and the next open | at most one sell; nothing left open without a stop or a page |
| The runner killed between any two steps, and started again | the next step, once |
| An answer lost on each kind of send | settled by reading, never sent twice |
| One minute missing; ten missing; none readable | the stop still judged, or the backup stop stands and one page |
| The backup stop fires while the Mac is away | no second sell; the trade closed at its real result |
| The exit does not fill; fills in part | re-priced until sold; the rest never forgotten |
| The sign-in dies in the session; positions, orders or triggers unreadable | no entry; a page with the step |
| The Wi-Fi gone 40 seconds every 10 minutes (seen 15 to 20 Dec) | the same night as without it |
| Two runners at once; a late decision; a second decision after a bad first; a holiday; a clock change | refused, each with its reason |

After every storm four things must be true: never short, never more than one lot, never an open lot without a stop at Zerodha or a page to Madhav, and the record equal to Zerodha. The result is written to `prelive/storms_latest.json` with the commit it ran on, and `scripts/pattern_check.py` asks for a new drive whenever the live path changes.

**Then** ten sessions dry in real time (Mon 28 Dec to Fri 8 Jan), and the second outside review on the finished code (514).

## Part 9. The account itself (flag 540, written 21 Dec 2026, before it is built)

**Why.** Parts 1 to 8 were built and driven against a stand-in Zerodha. On 21 Dec the real one was asked, read only, what the connected account may do: a resident account (his father's), no futures and options, and no address on file for a program's orders. The first live order would have been refused, and no storm could show it (`golive_requirements_v1.md`, rows 11 to 17).

**First** (found 22 Dec, written here 23 Dec): the live path is brought up to date with the records. It holds older copies of ten shared files, and the question "is yesterday's close the official one?" needs the newer ones. The morning hunt names every shared file that stands older for more than two days (`P2:copies`).

**Before every entry**, after the money stops and before the margin check, four questions. Any "no", or no answer, is no entry, and one note to Madhav with the step:
1. Zerodha's profile answer lists NFO for this account.
2. The account is of the decided kind (`patterns_v1.json`, decided, live_account).
3. The sign-in was made as decided for live days (538).
4. The address the order will leave from is the registered one, read over the same road the order will take. The address is kept on the Mac (`~/.ananta/order_address.json`), never in git; the record holds only the day it was registered.

**While a lot is held**, question 4 again every five minutes. If it changed: one page to Madhav with the hand step in the Kite app, where his own orders are not bound to the address. The backup stop and the next-open order already stand at Zerodha and need neither.

**One road for one order.** Only order calls (place, change, cancel, triggers) go through the small server (537, his yes on 21 Dec); reads go as now. The road is chosen before an order is sent and stays for that order's life. An answer lost on the way is settled by reading the order book, which works from any address, and never by sending again on the other road: that would buy or sell twice, the fault of 518 by another door. Zerodha allows one change of address a calendar week, so the spare (the home address) is registered from the start.

**Storms to add to part 8's table:** futures and options off; the wrong kind of account; the address changed before the entry, and while a lot is held; the server gone before the entry, while holding, and after it passed an order on but before its answer came back; the stand-in refusing an order from an unknown address the way Zerodha does.

**What only the live day can prove.** Zerodha looks at the address only when an order arrives. So the live day's sheet (400) puts one small order far below the market before the first entry, placed and cancelled, with Madhav's yes that day: it passes the address or shows Zerodha's refusal while nothing is at stake.

## What waits for Madhav

- **The account itself (21 Dec):** whose account makes the first real trade (547; the connected one is his father's), futures and options switched on in it (539), and its owner's sign-in on live days (538). Answered the same afternoon: a small server gives Ananta's orders one fixed address (537).
- His yes to this design before it is built (the open list item "live-path-design").
- On the live day: his written yes (step 1) and the leak check's change (step 3).
- To name in that yes: which stock book goes live a week later, and with how much.
