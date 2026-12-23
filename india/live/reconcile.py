"""Reconciliation (design part 6; flag 241): the order ledger against Zerodha's own orders, trades, positions and GTTs, read by GET only.

Any difference turns the kill switch on (and is a HIGH self-check line once joined on the live day):
  - a trade at Zerodha from an order the ledger did not send;
  - a position Zerodha holds in a contract the ledger never entered;
  - a GTT the ledger placed and did not delete, missing at Zerodha while its position is still open;
  - a GTT at Zerodha the ledger does not know;
  - (2 Dec 2026, review H1) a short position, more units than the ledger bought, or an active GTT where no long is held;
  - (3 Dec 2026, review M7, flag 377) a working order in Zerodha's order book (GET /orders) that the ledger did not send.
If Zerodha cannot be read, the kill switch goes on too: what cannot be checked is not trusted.
The comparison is a pure function (differences); run() does the reads through india/kite.py's own GET client.
"""
from __future__ import annotations

from india.live import switches


def _sent(ledger: list[dict], what: tuple[str, ...]) -> list[dict]:
    return [r for r in ledger if r.get("step") == "after" and r.get("ok") and r.get("what") in what]


# 22 Dec 2026 (flag 556): a backstop is the one placed after the fill ('gtt') or one put back on a lot that could not be sold ('gtt_again')
GTTS = ("gtt", "gtt_again")


def differences(ledger: list[dict], trades: list[dict], positions: dict | list, gtts: list[dict], orders: list[dict] | None = None) -> list[str]:
    order_ids = {str((r.get("answer") or {}).get("order_id")) for r in _sent(ledger, ("entry", "exit", "exit_amo"))} | set(fired(ledger, gtts))
    entered = {(r.get("decision") or {}).get("tradingsymbol") for r in _sent(ledger, ("entry",))}
    placed = {int((r.get("answer") or {}).get("trigger_id")): (r.get("decision") or {}).get("tradingsymbol")
              for r in _sent(ledger, GTTS) if (r.get("answer") or {}).get("trigger_id") is not None}
    # 2 Dec 2026 (live-path review H1, flag 368): a GTT counts as deleted only on an ok 'after' line (a failed delete leaves it live),
    # and positions are compared by quantity and sign, not by symbol only: the live path only buys, so any short is a HIGH difference.
    deleted = set()
    for r in ledger:
        if r.get("step") == "after" and r.get("what") == "gtt_delete" and r.get("ok") and r.get("path"):
            deleted.add(int(str(r.get("path")).rsplit("/", 1)[-1]))
    bought: dict[str, int] = {}
    for r in _sent(ledger, ("entry",)):
        sym = (r.get("decision") or {}).get("tradingsymbol")
        bought[sym] = bought.get(sym, 0) + int(r.get("qty") or 0)
    live_gtts = {int(g["id"]): g for g in gtts if str(g.get("status", "active")) == "active"}
    net = positions.get("net", []) if isinstance(positions, dict) else positions
    qty = {p.get("tradingsymbol"): int(p.get("quantity") or 0) for p in net}
    open_syms = {s for s, q in qty.items() if q != 0}
    out = []
    for t in trades:
        if str(t.get("order_id")) not in order_ids:
            out.append(f"a trade at Zerodha the ledger did not send: order {t.get('order_id')} {t.get('tradingsymbol')}")
    for s in sorted(x for x in open_syms if x not in entered):
        out.append(f"a position at Zerodha the ledger never entered: {s}")
    for s in sorted(open_syms):
        if qty[s] < 0:
            out.append(f"a short position at Zerodha: {s} {qty[s]} (the live path only buys; a stop or exit sold what was not held)")
        elif s in bought and bought[s] and qty[s] > bought[s]:
            out.append(f"Zerodha holds {qty[s]} of {s}, more than the ledger bought ({bought[s]})")
    for tid, g in sorted(live_gtts.items()):
        sym = placed.get(tid) or (g.get("condition") or {}).get("tradingsymbol")
        if qty.get(sym, 0) <= 0:
            out.append(f"an active GTT {tid} on {sym} while no long is held: if it fires it sells what is not held")
    # 22 Dec 2026 (flag 556): a backstop Zerodha shows as fired is not missing: it did its job. Whether the lot it guarded still has a stop is
    # the question asked next, for every lot held (the 31 nights of 21 Dec were each a fired or deleted backstop and an exit that did not fill)
    fired_ids = {int(g["id"]) for g in gtts if str(g.get("status") or "").lower() == "triggered"}
    for tid, sym in sorted(placed.items()):
        if tid in deleted or tid in fired_ids:
            continue
        if sym in open_syms and tid not in live_gtts:
            out.append(f"the GTT backstop {tid} for {sym} is missing at Zerodha while the position is open")
    for tid in sorted(live_gtts):
        if tid not in placed:
            out.append(f"a GTT at Zerodha the ledger does not know: {tid} {live_gtts[tid].get('condition', {}).get('tradingsymbol', '')}")
    out += order_differences(ledger, orders or [])
    return out


DONE = ("COMPLETE", "CANCELLED", "REJECTED")


FLOOR_TRIGGER = 0.10            # two price steps; the same line as orders.FLOOR_TRIGGER (a test holds them equal)


def _at_floor(cond: dict) -> bool:
    """A GTT condition whose trigger sits at the price floor while the option was worth more when it was placed (flag 572)."""
    try:
        trig = min(float(v) for v in cond.get("trigger_values") or [])
        return trig <= FLOOR_TRIGGER < float(cond.get("last_price"))
    except (TypeError, ValueError):
        return False


def unguarded(ledger: list[dict], positions: dict | list, gtts: list[dict], orders: list[dict]) -> list[str]:
    """22 Dec 2026 (flag 556): the third truth, read from Zerodha: every lot the ledger entered and Zerodha shows held has a stop there, an
    active trigger or sells working for all of it. Not a difference between the record and Zerodha (both can agree that a lot has no stop),
    so it is kept apart from differences(); run() and the runner's preflight treat it the same way (the kill switch on, Madhav told)."""
    entered = {(r.get("decision") or {}).get("tradingsymbol") for r in _sent(ledger, ("entry",))}
    net = positions.get("net", []) if isinstance(positions, dict) else positions
    qty: dict[str, int] = {}
    for p in net or []:
        qty[p.get("tradingsymbol")] = qty.get(p.get("tradingsymbol"), 0) + int(p.get("quantity") or 0)
    selling: dict[str, int] = {}
    for o in orders or []:
        if str(o.get("transaction_type") or "").upper() == "SELL" and str(o.get("status") or "").upper() not in DONE:
            left = int(o.get("quantity") or 0) - int(o.get("filled_quantity") or 0)
            selling[o.get("tradingsymbol")] = selling.get(o.get("tradingsymbol"), 0) + max(0, left)
    # 23 Dec 2026 (flag 572): a trigger at the price floor (two price steps or less) on an option that was worth more when it was placed
    # never fires, so it is no stop (the first rehearsal night's backstop sat at 0.05 under a Rs 514 option)
    guarded = {(g.get("condition") or {}).get("tradingsymbol") for g in gtts or []
               if str(g.get("status", "active")) == "active" and not _at_floor(g.get("condition") or {})}
    return [f"{s} is held ({q} units) with no stop at Zerodha: no active trigger, and sells working for {selling.get(s, 0)} of them"
            for s, q in sorted(qty.items()) if q > 0 and s in entered and s not in guarded and selling.get(s, 0) < q]


def order_differences(ledger: list[dict], orders: list[dict]) -> list[str]:
    """3 Dec 2026 (live-path review M7, flag 377): Zerodha's order book (GET /orders) against the ledger, so an order that has not traded
    yet is seen too (trades only show fills). A working order (anything not COMPLETE, CANCELLED or REJECTED) that the ledger did not send,
    by order id or by its decision's tag, is a difference: it could still fill. Done orders are already covered by the trades."""
    ids, tags = set(), set()
    for r in ledger:
        a = r.get("answer")
        if r.get("step") == "after" and isinstance(a, dict) and a.get("order_id") is not None:
            ids.add(str(a["order_id"]))
        t = (r.get("data") or {}).get("tag") if isinstance(r.get("data"), dict) else None
        if r.get("step") == "before" and t:
            tags.add(str(t))
    # a backstop the ledger placed makes its own sell order when it fires: that order is ours (a sell of more than is held shows as a short)
    backstops = {(r.get("decision") or {}).get("tradingsymbol") for r in _sent(ledger, GTTS)}
    out = []
    for o in orders:
        st = str(o.get("status") or "").upper()
        if st in DONE:
            continue
        if str(o.get("order_id")) in ids or (o.get("tag") and str(o.get("tag")) in tags):
            continue
        if str(o.get("transaction_type") or "").upper() == "SELL" and o.get("tradingsymbol") in backstops:
            continue
        out.append(f"a working order at Zerodha the ledger did not send: order {o.get('order_id')} {o.get('tradingsymbol')} "
                   f"{o.get('transaction_type')} {o.get('quantity')} ({st or 'no status'})")
    return out


def fired(ledger: list[dict], gtts: list[dict] | None) -> dict[str, dict]:
    """20 Dec 2026 (flag 513): {order id: the ledger's GTT line} for each backstop of ours that Zerodha has fired. GET /gtt/triggers keeps a
    trigger for seven days after it fires, with the order it made (orders[].result.order_result.order_id)."""
    ours = {int((r.get("answer") or {}).get("trigger_id")): r for r in _sent(ledger, GTTS) if (r.get("answer") or {}).get("trigger_id") is not None}
    out = {}
    for g in gtts or []:
        if str(g.get("status") or "").lower() != "triggered" or int(g.get("id") or 0) not in ours:
            continue
        for o in g.get("orders") or []:
            oid = (((o.get("result") or {}).get("order_result")) or {}).get("order_id")
            if oid:
                out[str(oid)] = {**ours[int(g["id"])], "what": "backstop"}
    return out


def fills(ledger: list[dict], trades: list[dict], gtts: list[dict] | None = None) -> list[dict]:
    """8 Dec 2026 (flag 241): the live fills for the yardstick, one row per order the ledger sent that Zerodha shows traded: the decision it
    belongs to, buy or sell, the units and their average price. A pure function; run() keeps them in the live folder (fills.jsonl)."""
    mine = {str((r.get("answer") or {}).get("order_id")): r for r in _sent(ledger, ("entry", "exit", "exit_amo"))}
    mine.update(fired(ledger, gtts))                       # 20 Dec 2026 (flag 513): a backstop's own sell closes its trade in the record
    agg: dict[str, dict] = {}
    for t in trades or []:
        oid = str(t.get("order_id"))
        if oid not in mine:
            continue
        a = agg.setdefault(oid, {"qty": 0, "value": 0.0, "side": str(t.get("transaction_type") or "").upper(), "at": t.get("fill_timestamp") or t.get("exchange_timestamp")})
        q = int(t.get("quantity") or 0)
        a["qty"] += q
        a["value"] += q * float(t.get("average_price") or t.get("price") or 0)
    out = []
    for oid, a in agg.items():
        if a["qty"] <= 0:
            continue
        d = mine[oid].get("decision") or {}
        out.append({"order_id": oid, "date": d.get("date"), "index": d.get("index"), "point": d.get("point"), "tradingsymbol": d.get("tradingsymbol"),
                    "what": mine[oid].get("what"), "side": a["side"], "qty": a["qty"], "price": round(a["value"] / a["qty"], 2), "at": str(a["at"] or "")})
    return out


def trades_today(fill_rows: list[dict], day: str, net: list[dict] | None = None) -> list[dict]:
    """11 Dec 2026 (flag 431, route B's second stop; Madhav confirmed route B on 4 Dec): the day's options trades in entry order, as
    survival.second_entry_blocked reads them: {'tradingsymbol', 'point', 'premium_rs', 'net_rs', 'open'}. From the live fills (fills()):
    an entry's premium is its units times its fill price; a closed trade's result is its sells less its buys; a trade still open counts
    its marked loss at Zerodha's last price (positions 'net', GET). An open trade with no last price counts its whole premium as lost:
    any doubt is a no, so no second entry is made on a day the first trade cannot be valued. Gross of fees (about Rs 100 a lot)."""
    marks = {}
    for r in net or []:
        if str(r.get("exchange") or "NFO").upper() == "NFO" and r.get("last_price") not in (None, ""):
            try:
                marks[r.get("tradingsymbol")] = float(r["last_price"])
            except (TypeError, ValueError):
                pass
    todays = sorted((r for r in fill_rows or [] if str(r.get("date")) == str(day) and str(r.get("index") or "").upper() in ("BANKNIFTY", "NIFTY")),
                    key=lambda r: str(r.get("at") or ""))
    out, seen = [], {}
    for r in todays:                                       # entries first, in fill order; then every sell joins its entry
        key = (r.get("tradingsymbol"), r.get("point"))
        if r.get("what") == "entry" and r.get("side") == "BUY":
            seen[key] = {"tradingsymbol": key[0], "point": key[1], "units": int(r["qty"]), "buy": float(r["price"]), "sold_units": 0, "sold_value": 0.0}
            out.append(seen[key])
    for r in todays:
        key = (r.get("tradingsymbol"), r.get("point"))
        if key in seen and r.get("side") == "SELL":
            seen[key]["sold_units"] += int(r["qty"])
            seen[key]["sold_value"] += int(r["qty"]) * float(r["price"])
    rows = []
    for t in out:
        prem = t["units"] * t["buy"]
        left = t["units"] - t["sold_units"]
        if left <= 0:
            net_rs, is_open = t["sold_value"] - t["sold_units"] * t["buy"], False
        else:
            mark = marks.get(t["tradingsymbol"])
            closed_part = t["sold_value"] - t["sold_units"] * t["buy"]
            net_rs = closed_part + (left * (mark - t["buy"]) if mark is not None else -left * t["buy"])
            is_open = True
        rows.append({"tradingsymbol": t["tradingsymbol"], "point": t["point"], "premium_rs": round(prem, 2), "net_rs": round(net_rs, 2), "open": is_open})
    return rows


def keep_fills(rows: list[dict], path=None) -> int:
    """Add new fills to the live folder's fills.jsonl (by order id; an order already kept is not written twice). Returns how many were added."""
    import json
    path = path or switches.live_dir() / "live" / "fills.jsonl"
    have = set()
    try:
        have = {json.loads(x).get("order_id") for x in path.read_text().splitlines() if x.strip()}
    except FileNotFoundError:
        pass
    new = [r for r in rows if r["order_id"] not in have]
    if new:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as fh:
            for r in new:
                fh.write(json.dumps(r, sort_keys=True) + "\n")
    return len(new)


def run(kite, ledger: list[dict]) -> dict:
    """Read Zerodha (GET) and compare. A difference, or a read that fails, turns the kill switch on."""
    try:
        trades, positions, gtts, orders = kite.trades(), kite.positions(), kite.get("/gtt/triggers"), kite.orders()
    except Exception as e:  # noqa: BLE001
        why = f"reconciliation could not read Zerodha ({type(e).__name__})"
        switches.turn_on(why)
        return {"ok": False, "differences": [why]}
    try:
        keep_fills(fills(ledger, trades or [], gtts or []))            # flag 241: the live yardstick's fills; a record, never a reason to stop
    except Exception:  # noqa: BLE001
        pass
    diffs = differences(ledger, trades or [], positions or {}, gtts or [], orders or [])
    diffs += unguarded(ledger, positions or {}, gtts or [], orders or [])              # 22 Dec 2026 (flag 556): the third truth too
    if diffs:
        switches.turn_on("reconciliation: " + "; ".join(diffs)[:500])
    return {"ok": not diffs, "differences": diffs}
