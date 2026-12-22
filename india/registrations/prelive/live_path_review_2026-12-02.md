# Live path: the outside review, Wed 2 Dec 2026

Flag 239, Track A step (c) of golive_plan_v1.md. A separate agent that did not build the live path was given only the design (india/registrations/live_path_design_v1.md) and the code on branch live-path (commits d1051f94..455bab38, worktree ~/code/ananta-records-live), not the builder's conclusions. It read the code, ran the 60 live-path tests (all pass), edited nothing and called no network endpoint.

## Verdict

The switch-off holds: LIVE_ORDERS and ENFORCE are False constants, no environment variable or file overrides them, the only order or GTT call (orders._http) checks the gate twice, and a missing or unreadable kill-switch file counts as on. Nothing running imports the live path; kite.py is unchanged.

But the live path is NOT ready to join. Three HIGH findings could leave a naked short option or an unprotected position on the live day. None can fire today (everything is off).

## HIGH (each its own open-list item, topic live-review-*)

- H1 reconcile.py 24-43: reconciliation compares symbols only, never quantity or sign, and counts a GTT as deleted from its "before" line even when the delete failed. A GTT left after a failed delete could later sell 30 units not held (a -30 short) and reconciliation would see nothing. Fix: expected net quantity per symbol from confirmed fills against Zerodha's quantity (negative = HIGH); a GTT is deleted only on an ok "after" line; flag any active GTT where no long is held.
- H2 orders.py 183-357: a timed-out send has an unknown outcome; enter() lets the exception escape, so no GTT is placed; a GTT POST that timed out but was created is orphaned; nothing stops a second send for the same decision (an evening job run twice places two sells). Fix: one tag per decision and step; on any exception read /orders and /gtt/triggers before anything else; refuse a send when the ledger already has a successful or unknown send for that step.
- H3 orders.py 359-376: the 09:20 re-price cancels the AMO and re-sells at once; if the AMO filled first, the second sell opens a short. Fix: after the cancel read the order history; re-sell only on CANCELLED with zero filled, for the quantity still open.

## MEDIUM

- M1 the kill switch blocks exits too (switches.py 100): one false positive (a GTT that fired legitimately looks like an unsent trade) leaves positions open. Let a validated sell of a quantity actually held through; match GTT-fired orders to their trigger.
- M2 rejected orders are never seen (no order-status read); REJECTED must count as a failure.
- M3 the entry's 1-minute validity clashes with the 60-second cancel (orders.py 78-80, 281-291); read the status first, cancel only an OPEN order.
- M4 kill-switch read-modify-write race (switches.py 83-98) can overwrite "on" with "off"; keep the failure count in its own file or lock.
- M5 the overnight rule and the money check trust dates, not positions (rules.py 68-76); build "held" from Zerodha positions.
- M6 the premium cap is checked on the reference price, not the limit price (1250 x 30 passes; the limit 1256.35 risks Rs 37,690.50).
- M7 design parts not built: kill switch on when survival cannot be read; the phone told when the kill switch turns on; reconciliation reading /orders; the live/paper/random yardstick line (flag 241); the daily survival job (flag 339); a dry-run mode.
- M8 stocks cannot reuse the GTT code as written (NFO and NRML hard-coded); ENFORCE has no hook in enter().

## LOW (one item)

The safety scan skips `.send`, `getattr` and live_alerts.py, and no test proves no non-test file assigns LIVE_ORDERS; "only Madhav turns it off" is a string check; no tested helper builds IST time from the Toronto clock; an OrdersOff inside _http is logged as sent; cancels are not checked against the ledger; the two phone tries have no pause.

## Verified as matching the design

Rs 75,000 money, Rs 37,500 cap (inclusive), exactly 1 lot, NRML, LIMIT only, the paper decision's contract only; Bank Nifty first (flag 308); margin calculator before entry, any doubt is a no; never enter without an exit route; the AMO window and the 01:00-05:30 shut; the 30%-under AMO sell; the 18:00 IST deadline alert; index-stop direction and the backstop; tick rounding; survival lines on the expected days in record mode; reconciliation turns the kill switch on for each planted difference; the order ledger's before-and-after lines; phone notes at once, tried twice, each result written.

## What follows

The H and M items are fixed on the live-path branch, switched off, each with a test, before the go-live read; the reviewer's scenarios become tests. Rule A of the join (step 2) is not met until H1-H3 are closed.
