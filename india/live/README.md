# The live path, built switched off (flag 239; design `india/registrations/live_path_design_v1.md`, Madhav's yes on flag 287)

Built Fri 27 Nov 2026 on the `live-path` branch in its own worktree (`~/code/ananta-records-live`). Never merged before the live day (design part 7). Nothing running imports it; `india/kite.py` and every pinned file are unchanged.

| Part of the design | File | Tests |
|---|---|---|
| 1. The order module | `india/orders.py` (the only file that builds order or GTT requests; one gate, `send`) | `tests/test_live_path_orders.py` |
| 2. The options rules | `india/live/rules.py` | `tests/test_live_path_rules.py` (T1's 23 decisions as fixtures) |
| 3. The exits | `india/orders.py` (AMO next open, GTT backstop, index-stop watch, the 09:20 re-price, the step for Madhav) | `tests/test_live_path_orders.py` |
| 5. Survival check (record mode), switches, kill switch | `india/live/survival.py`, `india/live/switches.py` | `tests/test_live_path_switches.py`, `tests/test_live_path_reconcile_survival.py` |
| 6. Reconciliation | `india/live/reconcile.py` | `tests/test_live_path_reconcile_survival.py` |
| Safety: off means off | all of the above | `tests/test_live_path_never_reaches_orders.py` |

**Off means off.** `LIVE_ORDERS = False` and `ENFORCE = False` are constants in code. The kill switch is a file in the live folder (`INDIA_LIVE_DIR`, default `~/ananta_live/india`, refused if it sits inside the India data folder); missing or unreadable counts as on, and only Madhav turns it off. The safety test scans the code (the one network call is `orders._http`, reached only from `orders.send` after `switches.require_send()`) and calls every public function with a fake Kite, proving nothing reaches an order or GTT endpoint, nor any POST, PUT or DELETE but the margin calculator.

## Zerodha facts the build relies on (read 27 Nov 2026 from Zerodha's own pages)

- **AMO for F&O: confirmed.** AMOs can be placed, changed or cancelled for F&O from 3:45 PM to 9:11 AM IST, and are sent to the exchange at 09:15 AM. No AMO can be placed, modified or cancelled between 1:00 AM and 5:30 AM IST (maintenance). Orders with the GTT box ticked are not accepted as AMOs, and auto-slicing is not available for AMOs. Source: [What is After Market Order (AMO) & its timings?](https://support.zerodha.com/category/trading-and-markets/charts-and-orders/order/articles/auto-amo). In code: `orders.amo_window_open`; the next-open exit is placed after 15:45 IST (about 05:15 Toronto), which is outside the 01:00-05:30 IST shut.
- **GTT on option contracts: confirmed.** GTTs are available for F&O contracts; they stay valid only until the contract expires; index F&O GTTs are cancelled when the contract's lot size changes. Source: [Are GTT orders available for F&O contracts?](https://support.zerodha.com/category/trading-and-markets/charts-and-orders/gtt/articles/gtt-fno). The API places a GTT with `POST /gtt/triggers` (`type`, `condition` with the instrument's own `tradingsymbol` and `trigger_values`, `orders` with LIMIT orders); it triggers on that instrument's own last price, which is why an index-level stop needs the Mac watching plus a wider option backstop. Source: [Kite Connect GTT orders](https://kite.trade/docs/connect/v3/gtt/).
- **Orders API.** `POST /orders/:variety` (regular, amo), `DELETE /orders/:variety/:order_id`; `validity` DAY, IOC or TTL with `validity_ttl` in minutes. The entry uses TTL 1 minute, so Zerodha itself cancels an unfilled entry even if the Mac is gone, and the module also cancels after 60 s. Source: [Kite Connect orders](https://kite.trade/docs/connect/v3/orders/).

## Not built here, by design or for later

- Part 4 (stocks, a week after options): the GTT stop on each stock fill and the survival rules on enforce reuse `orders.gtt_request` and `survival.actions`; the stock side's own entry is built after options go live and Madhav names the book.
- Part 7 (the join): the leak check's `no_order_rule` change through the repair door, the merge, the phone alert path for the kill switch and `alert_step`, and the daily survival job that writes its rows (today `survival.record` only reads a file). All need Madhav's written yes on the live day.
- To check by hand on the live day's dry run: that Zerodha takes a TTL of 1 minute on NFO LIMIT orders, and the tick of each contract (0.05 assumed, as T1 found on every decision).

## Changes of 29 Nov 2026 (pre-live T13 and flag 305; Madhav's yes in chat, flags 338 and 340)

- **The next-open AMO is priced to fill on a gap down.** Its sell limit is 30% under its reference (`AMO_FLOOR_PCT`; a sell limit still fills at the best bid above it). Before it is used, check on the live day's dry run that the exchange's price band takes it.
- **An exit deletes the position's GTT backstop** (`exit_now(..., trigger_id)`, `delete_backstop`). Before this, a backstop left at Zerodha after the Mac's own exit could fire later and sell an option Ananta no longer holds. If the delete fails, Madhav gets the exact step.
- **The AMO deadline** (`amo_deadline`): if the next-open AMO is not at Zerodha by 18:00 IST, Madhav is told, with the step, while he can still act.
- **The morning check's words:** "not filled, and no new price to re-price with", where it used to say a re-price had been tried.
- **A 09:15 entry is priced off the 09:15 book's ask** (`entry_reference`, `plan.extra['ask_0915']`). The cap and the margin check see that price too. D1-D3 keep the decision's quote.
- **Not built here, and waiting:** an alert that does not depend on the Mac (flag 337: something on another machine must notice the Mac going quiet while a live position is open). There is also a GTT backstop for overnight positions, which Madhav said yes to. It is held back, because without a link to the AMO it could sell the lot a second time (see the run's message of 29 Nov).

## Changes of 2 Dec 2026 (the outside review; records `india/registrations/prelive/live_path_review_2026-12-02.md`)

A separate agent that did not build this read the design and the code and found three HIGH faults. Each is fixed here, switched off, with the reviewer's scenario as a test (`tests/test_live_path_review_2dec.py`).

- **H1, flag 368: reconciliation sees quantity and sign.** A short position, more units than the ledger bought, or an active GTT where no long is held is a difference (kill switch on). A GTT counts as deleted only on an ok "after" line, so a failed delete is no longer hidden. Ledger lines now carry the path and the quantity.
- **H2, flag 369: a send whose answer is lost is settled, and never sent twice.** Each order carries a tag for its decision and step (`order_tag`). If a send raises, `settle` reads Zerodha by GET (`/orders`, `/gtt/triggers`, the order's history) before anything else: found means sent; not found is a failure that may be tried again; unreadable turns the kill switch on and raises `Unknown`, and Madhav gets the step. An entry, exit, next-open AMO or GTT already sent (or unsettled) for a decision is refused.
- **H3, flag 370: the 09:20 re-price never sells twice.** After the cancel, the AMO's history is read; it re-sells only when Zerodha shows CANCELLED with nothing filled. COMPLETE means the exit is done; anything else (part-filled, cancel pending) gives Madhav the step and sends nothing.
- **Still open from the review** (flags 371-379): the kill switch blocking exits, rejected orders unseen, the TTL/cancel clash, the switch's write race, positions instead of dates, the cap on the limit price, the parts of the design not built, stocks' GTT, and the LOW ones.
- **Flag 339: the daily survival rows** (`india/live/daily.py`, `tests/test_live_path_daily_rows_339.py`). Each session of the options line under the live rules gets its start, its worst moment inside the session (realised plus open, open trades marked at each 1-minute bar's low before exit costs) and its end; `survival.check` marks the lines; `record` writes the rows to the live folder only. T15 re-ran on them on 2 Dec (records `india/registrations/prelive/T15_2026-12-02.md`).
- **Same day, four MEDIUM fixes** (same test file): M2, flag 372, an order Zerodha REJECTED after accepting it is read once after each entry and exit, counted as a failure, frees the step to be sent again, and a rejected exit keeps its backstop; M3, flag 373, the 60-second cancel reads the order first (a TTL-expired entry needs no cancel, a part fill is said with the step, a failed cancel gives the step); M4, flag 374, the failure count has its own file, so only turn_on and turn_off write the kill switch; M6, flag 376, the margin calculator sees the limit price actually sent (the cap's own reading is Madhav's).
- **Madhav's yes in chat, 2 Dec ("Yes to all", flag 381).** (1) While the kill switch is on, an exit (a LIMIT sell, next-open or now) of no more than the units Zerodha shows held passes the gate as reduce-only; nothing else passes, an unreadable position never passes, and LIVE_ORDERS off still refuses everything (`switches.require_send(reduce_only)`, `orders.held_units`). (2) The Rs 37,500 cap, the Rs 75,000 money and the margin calculator read the 1-lot premium at the limit price sent, not the quote. `rules.walk`, the T1 rehearsal over past decisions, keeps the quote, so T1's table is unchanged. Tests: `test_381_*` in `tests/test_live_path_review_2dec.py`.

## Changes of 3 Dec 2026 (the outside review's M5 and M7; still switched off)

- **M5, flag 375: what is held is what Zerodha shows.** Before the rules, `enter` reads Zerodha's positions (GET) and `rules.held_now` builds what is held from them: an option still held that today's own entries do not account for (a next-open sell that did not fill, a 15:15 exit that failed) counts as held tonight at its own units and average price, so it blocks a second overnight position and uses the money; with no price it counts as all Rs 75,000. Positions that cannot be read mean no entry (`SKIP_POSITIONS`). Tests: `tests/test_live_path_positions_375.py`.
- **M7, flag 377: the design's unbuilt parts** (tests: `tests/test_live_path_design_parts_377.py`):
  - **The phone is told when the kill switch turns on** (`switches.turn_on`, through `india/live_alerts.py`: at once, a STEP note, tried twice, its result in the live folder's `alerts.jsonl`). Once per turn-on; a note that fails never undoes the switch.
  - **An unreadable survival check turns the kill switch on** (`survival.guard`): a missing, unreadable or empty file, or no row for the session the caller names.
  - **Reconciliation reads Zerodha's order book** (GET `/orders`): a working order the ledger did not send (by order id or its decision's tag) is a difference before it can fill; a sell made by our own backstop firing is not.
  - **A dry-run mode** (`orders.dry_run`): every check of a real entry (positions, rules, exit route, the margin calculator) and every request the entry and its exit would send, built, tagged and validated, and nothing sent, whatever the switches say. It writes one `dry_run` note, which never counts as sent. The live day's dry run uses it for the hand checks above (TTL, the price step, the AMO's band).
  - Not here, by their own items: the live/paper/random yardstick line (flag 241, after going live) and the daily survival job's schedule (flag 339; the rows are built, the job joins on the live day).

## Changes of 7 Dec 2026 (flag 337, the off-Mac alarm; Madhav's yes in chat 29 Nov; still switched off)

- **The worker Mac is told when a live position is open.** A live entry placed (`orders.enter`, done) writes `~/ananta_worker/live.json` on the worker as open, with the exact step (`alert_step`); an exit that Zerodha shows filled (`orders.exit_now` reads the order once, COMPLETE) or a next-open exit that filled (`orders.morning_check`) writes it closed. Until the fill shows, the alarm stays armed. While `LIVE_ORDERS` is off nothing is written. The writer is `india/live_alerts.watch` (SSH to `ananta-worker`, the same host the app's `jarvis/service/worker.mark_live` uses; the body holds open, the time and the step, no figure and no key); it never raises, and each result is a `WATCH` line in the live folder's `alerts.jsonl`. The worker's collector v1.2 (app branch `offmac-337`) pages Madhav at top priority after 3 minutes down while it reads open. Tests: `tests/test_live_path_offmac_watch_337.py`. The install, the test note and the Wi-Fi drill are with Madhav, Tue 8 Dec 10:00 Toronto (records `india/registrations/prelive/offmac_alarm_steps_337.md`).

## The outside review's LOW finds, 7 Dec 2026 (flag 379; still switched off)

Tests: `tests/test_live_path_review_low_379.py`.

- **The safety scan reads more.** `live_alerts.py` reaches only the phone (`requests.post` in `_post`) and the worker (`ssh` in `_watch_run`), and imports nothing of India's or Kite's; no `getattr`, `setattr`, `eval`, `exec` or `__import__` in the live path names a network call or a switch; no file under `india/` or `scripts/` but `switches.py` sets `LIVE_ORDERS` or `ENFORCE`.
- **One India clock.** `orders.ist_clock(now)` gives the India time from an aware clock and refuses a naive one (the Toronto-for-IST mistake); tested across both Toronto clock changes.
- **Refused inside `_http` is not sent.** An `OrdersOff` there is written `sent: false`, as at the gate.
- **Only what we sent is cancelled.** A cancel or a GTT delete goes only for an order id or trigger id this ledger's own sends got back.
- **The phone's two tries are 3 seconds apart.**
- **Not closed here:** "only Madhav turns it off" is a recorded word, not a proof of who typed it. Its own item (flag on the open list), with a proposal.

## Changes of 16 Dec 2026: the capital plan's rules (flag 461; INDIA_LOCK "Decision of 12 Dec"; still switched off)

`india/live/capital.py`, used by `orders.capital_money` in `_prepare` for the options book; tests `tests/test_live_path_capital_plan_461.py`; the rehearsal's own four checks (C1-C4, `scripts/rehearsal_30.py capital_plan`). With `ENFORCE` off (as now) the entry path reads nothing new and the money stays Rs 75,000.

- **The sleeve is Ananta's own record.** The options money an entry may use is the sleeve on the live record: Rs 75,000, plus the one refill once made, plus every live trade's result from the live folder's `fills.jsonl` and today's fills read fresh (the ledger's own orders joined to Zerodha's trades by GET, as route B's second stop reads them; checked after route B, before the money) (each open trade at Zerodha's last price; with none, its whole premium counts as lost), less Rs 136 a trade in fees (the top of the 4 Dec measure). The cash Zerodha shows is never read. A record that cannot be read refuses the entry (no fills on file while the ledger shows an entry sent counts as unreadable).
- **The whole-test stop.** When what is left of the Rs 1,00,000 (sleeve plus the reserve not yet moved) has been Rs 40,000 or less at any moment, the entry is refused and the kill switch goes on (the phone is told; only Madhav turns it off). It stays: going live again is his decision.
- **Route B's high on the live record.** The sleeve 40% or more under its high-water mark refuses the entry, read on the live record as well as on the survival rows (either says no); the high starts again at the one refill.
- **The one refill** (`capital.record_refill`): refused unless no refill is on file, the latest written review's verdict is "ordinary", Madhav's written yes and when he said it are given, the change door's commit is named, and the amount is more than nothing and no more than the Rs 25,000 reserve. Nothing in the entry path, `india/live` or `scripts/` calls it but the rehearsal, on made-up records in its own temporary folder (a test holds that); on the day it is called as the change door's step.
- **The review after every 10 live trades** (`capital.record_review`): its verdict ("ordinary" or "fault") and where it is filed; `capital.state` says when one is due.
- **Order of the stops:** route B's 40% sleeve stop comes first (about Rs 30,000 lost); the whole-test stop at Rs 40,000 left is reached only after the refill. It is checked before each entry, so the last trade can take the total a little past Rs 60,000 lost.

## Same day: the minute watch judges the touch (flag 486, found by the rehearsal's read; still switched off)

`orders.index_stop_touched(option_type, bar, stop)`: the Mac's minute watch of an index stop judges each completed minute, (open, high, low) as `index_minutes` gives it, on its low (a bought call) or high (a bought put), as SP1 stops on the touch (`ocstudy.simulate`). Judged on the minute's close, the rehearsal's days 2 and 6 exited 2 and 6 minutes after paper and day 16 not at all. Tests: `tests/test_live_path_watch_touch_486.py` (400 made-up paths: the watch stops in the same minute as the paper rule on every one). The rehearsal now reads 69 PASS, 0 FAIL, 1 WATCH (day 20, flag 450). The watch's loop itself, and its use for the next-open trades' same-day stop, is flag 449.
