"""Read-only ledger snapshot: holdings, positions, funds, today's orders and trades, one JSON per day.

  python -m india.ledger snapshot
Files go to bronze/ledger/YYYY-MM-DD.json (mode 600), and since 29 Nov 2026 (flag 329, Madhav's yes) to the private off-site backup (india/r2sync.py).
Beside them only a heartbeat row with counts is written, never amounts. Nothing here can place an order.
Since 21 Dec 2026 each snapshot also says what the account is and may trade ("account"), for the go-live checks.
"""
from __future__ import annotations

import datetime as dt
import json
import os

from india import catalog, kite, paths


def account_facts(profile: dict, at: str) -> dict:
    """What Zerodha says this account is and may trade (flags 539 and 547, 21 Dec 2026). On that day it was a resident account with no futures and options,
    three weeks before an option order was to go out, and nothing had ever read it. Only these fields: no name, id or address of his."""
    return {"read_at": at, "kind": str(profile.get("user_type") or ""), "exchanges": sorted(map(str, profile.get("exchanges") or [])),
            "products": sorted(map(str, profile.get("products") or []))}


def newest_account() -> dict | None:
    """The account part of the newest snapshot, for the morning hunt (records scripts/pattern_check.py). None when that snapshot has none."""
    files = sorted(paths.bronze("ledger").glob("2*.json"))
    return json.loads(files[-1].read_text()).get("account") if files else None


def snapshot() -> dict:
    paths.ensure()
    k = kite.Kite()
    now = dt.datetime.now(dt.timezone.utc)
    rec = {"taken_at": now.isoformat(timespec="seconds"), "user_id": k.user_id,
           "holdings": k.holdings(), "positions": k.positions(), "margins": k.margins(), "orders": k.orders(), "trades": k.trades()}
    try:                                                          # beside the rest, never instead of it: a failure here costs this one part, not the day's ledger
        rec["account"] = account_facts(k.get("/user/profile"), rec["taken_at"])
    except Exception as e:  # noqa: BLE001
        rec["account"] = {"error": type(e).__name__}
    out = paths.bronze("ledger") / f"{now.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rec, indent=1, default=str))
    os.chmod(out, 0o600)
    counts = {"holdings": len(rec["holdings"]), "positions_net": len(rec["positions"].get("net", [])),
              "orders": len(rec["orders"]), "trades": len(rec["trades"]), "file": out.name}
    if rec["account"].get("error"):
        counts["account"] = f"not read: {rec['account']['error']}"
    catalog.heartbeat("ledger.snapshot", True, json.dumps(counts))
    return counts


if __name__ == "__main__":
    print(snapshot())
