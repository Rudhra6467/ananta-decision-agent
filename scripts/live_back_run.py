"""10 Dec 2026, flag 434 (Madhav in chat, 9 Dec ~10:20 Toronto: 'Yes please add. Also make sure everything is organised properly without
disturbing the workflow.'): the live code run over EVERY past Bank Nifty paper decision, not one new session a day. Switched off: nothing is
ever sent, and Zerodha is not asked at all (past contracts have expired, so the margin calculator cannot price them).

For each Bank Nifty decision with a choice (paper/sp1/decisions.jsonl), it runs the morning-after dry run's book checks (scripts/live_dry_run.py
check: the 09:15 ask, a missed fill, the cap at the limit price, the AMO's band) and the live path's own plan-level checks that need no
Zerodha: rules.verdict on the priced plan (held: none) and orders.exit_route (can the exit be placed?). Each way the live code would act
differently from paper is listed by kind, with the paper trade's result beside it.

    python scripts/live_back_run.py [--since YYYY-MM-DD] [--index BANKNIFTY] [--out FILE.json]

What it cannot see: Zerodha's positions and margin at the minute, and a TTL order's acceptance (the real-time form, flag 424)."""
from __future__ import annotations

import collections
import dataclasses
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault("INDIA_LIVE_DIR", str(Path("~/ananta_live/india_dryrun").expanduser()))

from india import orders  # noqa: E402
from india.live import rules  # noqa: E402

_spec = importlib.util.spec_from_file_location("live_dry_run_for_back_run", ROOT / "scripts" / "live_dry_run.py")
dry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dry)
DATA = dry.DATA


def kinds_of(r: dict) -> list[str]:
    """Each way the live code differs from paper for one decision row (empty: it would act as paper did)."""
    k = []
    if r.get("what") == "no book":
        k.append("no book at the minute (cannot judge the fill)")
    if r.get("exit_ok") is False:
        k.append("skip: the exit cannot be placed")
    cap_said = r.get("what") == "checked" and r.get("within_cap") is False
    if r.get("verdict") not in (None, "trade") and not (cap_said and "37,500" in str(r.get("verdict_why"))) \
            and r.get("verdict_why") != orders.SKIP_NO_ASK:
        k.append("skip by the rules: " + str(r.get("verdict_why"))[:80])
    if r.get("what") == "checked":
        if r.get("no_ask_in_minute"):                                         # 15 Dec (flag 478): live reads for a minute, then skips
            k.append("skip: no asks in the book within a minute")
        if r.get("within_cap") is False:
            k.append("skip: over the Rs 37,500 cap at the limit price")
        if r.get("fills_at_once") is False and not r.get("no_ask_in_minute"):
            k.append("would not fill at once (too few asks at the limit)")
        if r.get("amo_inside_band") is False:
            k.append("the AMO's limit is outside the lower band")
    return k


def one(d: dict, outcomes: list[dict], data: Path = DATA, or_range=None) -> dict:
    """or_range: a function of the decision row giving the index's reading for its stop (flag 430: {'or_range': the 09:15-09:29 (low,
    high), 'entry_open': the entry bar's open}); None: not read, and range stops stay 'cannot be placed'."""
    r = dry.check(d, outcomes, data)
    ir = (or_range(d) or {}) if or_range else {}
    plan = rules.plan_from_decision(d, or_range=ir.get("or_range"), entry_open=ir.get("entry_open"))
    if plan is not None and plan.extra.get("index_stop") is not None:
        r["index_stop"], r["index_entry"], r["delta"] = plan.extra["index_stop"], plan.extra["index_entry"], plan.extra.get("delta")
    if plan is None:
        return r
    if r.get("best_ask"):                                                     # 15 Dec (flags 441, 478): every entry off the book's ask
        plan = dataclasses.replace(plan, extra={**plan.extra, "ask_now": r["best_ask"]})
    plan = orders.entry_reference(plan)
    priced = dataclasses.replace(plan, price=orders.limit_price("BUY", plan.price)) if plan.price else plan
    v, why = rules.verdict(priced, []) if r.get("best_ask") or r.get("what") != "checked" else ("skip", orders.SKIP_NO_ASK)
    ok, route = orders.exit_route(plan)
    r.update({"verdict": v, "verdict_why": why, "exit_ok": ok, "exit_route": route})
    paper = next((o for o in outcomes if o.get("kind") == "outcome" and o.get("date") == plan.date and o.get("index") == plan.index
                  and o.get("point") == plan.point), None)
    r["paper_net_rs"] = round(float(((paper or {}).get("legs") or {}).get("option", {}).get("net_rs_realistic")), 0) if paper and ((paper.get("legs") or {}).get("option") or {}).get("net_rs_realistic") is not None else None
    r["differs"] = kinds_of(r)
    return r


def run(since: str = "2026-10-26", index: str = "BANKNIFTY", data: Path = DATA, or_range=None) -> dict:
    decs = [d for d in dry._jsonl(data / "paper" / "sp1" / "decisions.jsonl")
            if d.get("kind") == "decision" and d.get("choice") and d.get("index") == index and str(d.get("date")) >= since]
    outcomes = dry._jsonl(data / "paper" / "sp1" / "outcomes.jsonl")
    rows = [one(d, outcomes, data, or_range) for d in sorted(decs, key=lambda x: (str(x.get("date")), str(x.get("point"))))]
    count = collections.Counter(k for r in rows for k in r.get("differs") or [])
    return {"index": index, "since": since, "decisions": len(rows), "as_paper": sum(1 for r in rows if not r.get("differs")),
            "by_kind": dict(count.most_common()), "rows": rows, "nothing_sent": True,
            "zerodha_asked": "GET only: the index's minute bars, for the index stops (flag 430)" if or_range else False}


def kite_ranges(data: Path = DATA):
    """11 Dec 2026 (flag 430): each decision's index reading (the 09:15-09:29 range, the entry bar's open) by GET from Kite's minute
    bars (index history does not expire)."""
    from india import kite as kite_mod
    k = kite_mod.Kite()

    def get(d: dict):
        return orders.index_reading(k, d, orders.index_token(d["date"], data=data))
    return get


if __name__ == "__main__":
    a = sys.argv[1:]
    since = a[a.index("--since") + 1] if "--since" in a else "2026-10-26"
    index = a[a.index("--index") + 1] if "--index" in a else "BANKNIFTY"
    res = run(since, index, or_range=None if "--no-kite" in a else kite_ranges())
    if "--out" in a:
        Path(a[a.index("--out") + 1]).expanduser().write_text(json.dumps(res, indent=1, default=str))
    print(f"back-run {index} since {since}: {res['decisions']} decisions, {res['as_paper']} as paper; nothing sent; "
          f"Zerodha: {res['zerodha_asked'] or 'not asked'}")
    for k, n in res["by_kind"].items():
        print(f"  {n:3d}  {k}")
    for r in res["rows"]:
        print(f" - {r.get('decided_at', '')[:10]} {r.get('point')} {r.get('exit')} {r.get('tradingsymbol')}: "
              f"{'; '.join(r.get('differs') or []) or 'as paper'} (paper Rs {r.get("paper_net_rs")})")
