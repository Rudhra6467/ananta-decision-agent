"""ON1's run (india/on1.py has the method; registrations/on1_v1.md the frozen design): the 14 registered rows of Parts A and B into the ledger
(family overnight_expression, union k 14), Part C's sizing table, today's margins from Kite's calculator, the model against the recorder's
real fills, and registrations/on1_results_v1.md and .json. Research years only; nothing changes.

Pass marks (copied from on1_v1.md before any outcome):
  A: the overnight leg is above costs in both periods and in at least two of the three market states, at the ledger's bar for its family.
  B: a way of expressing the view beats buying the option outright after costs in both periods and in at least two of the three market
     states; its worst night stays inside the 5% day limit of the book; its margin fits the Rs 75,000. Naked selling never passes.
  C: a rule beats one lot always on growth per unit of its deepest fall, in both periods; it never reaches the 22% pause in the real order;
     its worst 5% of reshuffled paths stays above half the starting money. If more than one passes, the simplest one is proposed.
Read here as: A and B need the registry verdict VALIDATED (|t| >= z in both periods, expected sign) plus the state and limit checks.
Part C's rows are a sizing comparison with its own marks; they are reported in the results, not in the ledger.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json

import numpy as np
import pandas as pd

from india import on1, registry

TITLE = "ON1: the overnight leg across indices and liquid stocks, and which way to express the options line's view"
HYP = ("A: the overnight leg (previous close to open) is above a round trip's cost, and above the same day's open-to-close leg (expect +). "
       "B: each way (debit spread, credit spread, naked sale, future) beats buying the option outright on the same decisions (expect +).")
SIMPLE = ("one_lot", "share_10", "share_15", "share_20", "risk_2", "risk_5", "risk_brake", "risk_vix", "kelly_q", "kelly_h")   # simplest first


def _f(x, nd=2, pct=True):
    if x is None or (isinstance(x, float) and x != x):
        return "-"
    return f"{100 * x:+.{nd}f}%" if pct else f"Rs {x:+,.0f}"


def margins_today(log=print) -> dict:
    """Kite's margin calculator for one lot of today's at-the-money credit spread and naked sale (calls), Nifty and Bank Nifty."""
    try:
        from india import dayplan, kite, sp1paper, sz2
        k = kite.Kite()
        nfo = sp1paper._instruments(k, "NFO")
        hol, day = dayplan.holidays(), dayplan.next_session()
        q = k.get("/quote/ltp", params=[("i", f"NSE:{sz2.SPOT[s]}") for s in sz2.SPOT])
        out = {}
        for sym in ("NIFTY", "BANKNIFTY"):
            spot = float(q[f"NSE:{sz2.SPOT[sym]}"]["last_price"])
            e = sz2.expiry_for(nfo, sym, day, hol)
            rows = [r for r in nfo if r["name"] == sym and r["expiry"] == e and r["instrument_type"] == "CE"]
            strikes = sorted(float(r["strike"]) for r in rows)
            k1 = min(strikes, key=lambda x: abs(x - spot))
            k2 = min(x for x in strikes if x >= k1 + on1.WIDTH[sym])
            leg = {K: next(r for r in rows if float(r["strike"]) == K) for K in (k1, k2)}
            lot = int(leg[k1]["lot_size"])
            def o(K, side):
                return {"exchange": "NFO", "tradingsymbol": leg[K]["tradingsymbol"], "transaction_type": side, "variety": "regular", "product": "NRML",
                        "order_type": "MARKET", "quantity": lot, "price": 0, "trigger_price": 0}
            credit = k.basket_margin([o(k1, "SELL"), o(k2, "BUY")])
            naked = k.basket_margin([o(k1, "SELL")])
            out[sym] = {"expiry": e, "lot": lot, "spot": spot, "short": leg[k1]["tradingsymbol"], "long": leg[k2]["tradingsymbol"],
                        "credit_spread_rs": float((credit.get("final") or {}).get("total", 0.0)), "naked_rs": float((naked.get("final") or {}).get("total", 0.0))}
            log(f"ON1 margin {sym} {e}: credit spread Rs {out[sym]['credit_spread_rs']:,.0f}, naked Rs {out[sym]['naked_rs']:,.0f}")
        return out
    except Exception as exc:  # noqa: BLE001  the margin read is a report line, never a stop
        return {"error": f"{type(exc).__name__}: {str(exc)[:160]}"}


def recorder_gap() -> dict:
    """The live options line since 26 Oct: the study (model) entry premium against the realistic (recorded) one, per trade."""
    from india import paths
    p = paths.data_dir() / "paper" / "sp1" / "outcomes.jsonl"
    gaps = []
    for line in p.read_text().splitlines():
        r = json.loads(line)
        o = ((r.get("legs") or {}).get("option") or {})
        if o.get("entry_study") and o.get("entry_realistic"):
            gaps.append(o["entry_realistic"] / o["entry_study"] - 1)
    g = np.array(gaps)
    return {"trades": int(len(g)), "median_gap": float(np.median(g)) if len(g) else None, "mean_abs_gap": float(np.mean(np.abs(g))) if len(g) else None}


def run() -> dict:
    sha = hashlib.sha256(on1.SPEC.read_bytes()).hexdigest()
    if sha != on1.SPEC_SHA:
        raise RuntimeError(f"on1_v1.md changed since the freeze ({sha[:12]}): the design is void")
    t0 = dt.datetime.now(dt.timezone.utc)
    ix, tr = on1.trend_table()
    A = on1.part_a(ix, tr)
    print("ON1: part A built " + ", ".join(f"{k} {len(v):,} days" for k, v in A.items()), flush=True)
    B = on1.part_b()
    B = B.merge(tr, left_on="date", right_index=True, how="left")
    for w in on1.WAYS + ("buy",):
        B[f"{w}_vs_buy"] = B[f"{w}_net"] - B["buy_net"]
    reg = registry.register("ON1", family="overnight_expression", title=TITLE, hypothesis=HYP, variants=on1.variants(), note="registrations/on1_v1.md",
                            bar_families=["overnight_expression"], union_k=len(on1.variants()))
    rows = {}
    for k, a in A.items():
        for m in ("on_net", "on_vs_day"):
            dev, val = on1.quarter_split(a, m, on1.SPLIT)
            st = on1.by_state(a, m)
            line = registry.record(reg, f"A|{k}|{m}", dev, val, expect=1, extra={"states": st, "days": int(a[m].notna().sum())})
            good = sum(1 for v in st.values() if v["mean"] > 0)
            rows[f"A|{k}|{m}"] = {"verdict": line["verdict"], "z": line["z"], "dev": dev, "val": val, "states": st,
                                  "worst_1pct": float(a["on"].quantile(0.01)), "largest_gap": float(a["on"].abs().max()),
                                  "pass": line["verdict"] == "VALIDATED" and dev[0] > 0 and val[0] > 0 and good >= 2}
            print(f"ON1 A|{k:10s}|{m:9s} {line['verdict']:12s} dev {_f(dev[0], 3)} t {dev[1]:+.2f} | val {_f(val[0], 3)} t {val[1]:+.2f}", flush=True)
    limit = on1.DAY_LIMIT * on1.MONEY
    for w in on1.WAYS:
        dev, val = on1.quarter_split(B, f"{w}_vs_buy", on1.B_SPLIT)
        st = on1.by_state(B, f"{w}_vs_buy")
        line = registry.record(reg, f"B|{w}", dev, val, expect=1, extra={"states": st, "trades": int(len(B))})
        worst = float(B[f"{w}_net"].min())
        good = sum(1 for v in st.values() if v["mean"] > 0)
        rows[f"B|{w}"] = {"verdict": line["verdict"], "z": line["z"], "dev": dev, "val": val, "states": st, "worst_trade": worst,
                          "mean_net": float(B[f"{w}_net"].mean()), "win_share": float((B[f"{w}_net"] > 0).mean()), "inside_day_limit": worst >= -limit,
                          "pass": (w != "naked") and line["verdict"] == "VALIDATED" and good >= 2 and worst >= -limit}
        print(f"ON1 B|{w:7s} {line['verdict']:12s} dev Rs {dev[0]:+,.0f} t {dev[1]:+.2f} | val Rs {val[0]:+,.0f} t {val[1]:+.2f} | worst Rs {worst:,.0f}", flush=True)
    rows["B|buy"] = {"mean_net": float(B["buy_net"].mean()), "worst_trade": float(B["buy_net"].min()), "win_share": float((B["buy_net"] > 0).mean()),
                     "sp1_check": float((B["buy_net"] - B["opt_net_rs_sp1"]).abs().median())}
    registry.mirror_to_catalog()
    # Part C: the bought option and Part B's best way on the look years only (debit or credit, by its look-period mean against buying)
    look = B[B["date"].dt.year < on1.B_SPLIT]
    best = max(("debit", "credit"), key=lambda w: float((look[f"{w}_net"] - look["buy_net"]).mean()))
    g99 = max(on1.gap99(A["nifty"]), on1.gap99(A["banknifty"]))
    vix = ix[ix["index_name"] == "INDIA VIX"].set_index("date")["close"].sort_index()
    hot = (vix > vix.rolling(50).mean()).to_dict()
    C = {}
    for way in ("buy", best):
        kel = on1.kelly_by_year(B, way, g99)
        C[way] = {"kelly_by_year": kel, "rules": {}}
        periods = {"look": B[B["date"].dt.year < on1.B_SPLIT], "check": B[B["date"].dt.year >= on1.B_SPLIT], "all": B}
        res = {}
        for rule in on1.RULES:
            res[rule] = {}
            for pname, sub in periods.items():
                Arr = on1.arrays(sub, way, g99, hot, kel)
                s = on1.simulate(Arr, rule)
                res[rule][pname] = {"end": float(s["end"][0]), "growth": float(s["growth"][0]), "max_dd": float(s["max_dd"][0]),
                                    "paused": s["paused"][0] or None, "taken": int(s["taken"][0]), "seen": int(len(sub))}
            res[rule]["reshuffled"] = on1.reshuffle(on1.arrays(B, way, g99, hot, kel), rule)
            print(f"ON1 C|{way}|{rule:10s} all end Rs {res[rule]['all']['end']:,.0f} dd {res[rule]['all']['max_dd']:.1%} "
                  f"p05 Rs {res[rule]['reshuffled']['p05_end']:,.0f}", flush=True)
        def gpd(x):
            return x["growth"] / x["max_dd"] if x["max_dd"] > 0 else (float("inf") if x["growth"] > 0 else 0.0)
        for rule in on1.RULES:
            r_ = res[rule]
            beats = all(gpd(r_[p]) > gpd(res["one_lot"][p]) for p in ("look", "check")) if rule != "one_lot" else False
            r_["pass"] = bool(beats and not r_["all"]["paused"] and r_["reshuffled"]["p05_end"] > on1.MONEY / 2)
        C[way]["rules"] = res
        C[way]["proposed"] = next((r for r in SIMPLE if res[r].get("pass")), None)
    out = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "started_at": t0.isoformat(timespec="seconds"),
           "spec": "registrations/on1_v1.md", "spec_sha256": sha, "z": rows["A|nifty|on_net"]["z"], "rows": rows, "best_way_for_C": best, "gap99": g99,
           "trades_B": int(len(B)), "C": C, "margins_today": margins_today(), "recorder": recorder_gap()}
    on1.RESULTS_JSON.write_text(json.dumps(out, indent=1, default=str))
    write_md(out)
    return out


def write_md(out: dict) -> None:
    r, C = out["rows"], out["C"]
    st = lambda v, k: _f((v["states"].get(k) or {}).get("mean"), 3)
    L = ["# ON1 results: the overnight bet, which way to express a view, and how many lots (research years)", "",
         f"Frozen design: `on1_v1.md` (sha256 {out['spec_sha256'][:12]}...). Code: `india/on1.py`, `india/on1_run.py`. Ledger study ON1, family "
         f"overnight_expression, union k 14, bar z {out['z']}. Generated {out['generated_at']}.", "",
         "## In plain words", "", "(written after the run, from the tables below)", "",
         "## Part A: the overnight leg (quarter means, look 2005-2014, check 2015-2023)", "",
         "| instrument | row | look mean | look t | check mean | check t | above both | between | below both | worst 1% night | largest gap | verdict | passes |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in on1.INSTR:
        for m in ("on_net", "on_vs_day"):
            v = r[f"A|{k}|{m}"]
            L.append(f"| {k} | {m} | {_f(v['dev'][0], 3)} | {v['dev'][1]:+.2f} | {_f(v['val'][0], 3)} | {v['val'][1]:+.2f} | {st(v, 'above_both')} | "
                     f"{st(v, 'mixed')} | {st(v, 'below_both')} | {_f(v['worst_1pct'])} | {_f(v['largest_gap'])} | {v['verdict']} | {'yes' if v['pass'] else 'no'} |")
    b = r["B|buy"]
    L += ["", f"## Part B: SP1's decisions ({out['trades_B']:,} trades, 2017-2023) expressed five ways, rupees per lot after costs", "",
          "SP1's trades begin in 2017, so Part B's look is 2017-2019 and its check 2020-2023 (the design's 2005-2014 / 2015-2023 split cannot apply to "
          "decisions that do not exist before 2017). Each row: the way minus buying the option, quarter means.", "",
          f"Buying the option: mean Rs {b['mean_net']:+,.0f} a trade, won {b['win_share']:.0%}, worst Rs {b['worst_trade']:,.0f}; the reprice against "
          f"SP1's own option result: median gap Rs {b['sp1_check']:,.0f} a trade (SP1 held the entry IV; this run uses the trade day's smile at exit).", "",
          "| way | mean a trade | won | worst trade | look vs buy | look t | check vs buy | check t | above both | between | below both | inside the 5% day limit (Rs 3,750) | verdict | passes |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for w in on1.WAYS:
        v = r[f"B|{w}"]
        sr = lambda k: (f"Rs {(v['states'].get(k) or {}).get('mean', float('nan')):+,.0f}")
        L.append(f"| {w} | Rs {v['mean_net']:+,.0f} | {v['win_share']:.0%} | Rs {v['worst_trade']:,.0f} | Rs {v['dev'][0]:+,.0f} | {v['dev'][1]:+.2f} | "
                 f"Rs {v['val'][0]:+,.0f} | {v['val'][1]:+.2f} | {sr('above_both')} | {sr('mixed')} | {sr('below_both')} | {'yes' if v['inside_day_limit'] else 'no'} | "
                 f"{v['verdict']} | {'yes' if v['pass'] else ('never (naked)' if w == 'naked' else 'no')} |")
    m = out["margins_today"]
    L += ["", "Today's margins (Kite's calculator, one lot, a calculation, no order): " +
          ("; ".join(f"{s}: credit spread Rs {x['credit_spread_rs']:,.0f}, naked Rs {x['naked_rs']:,.0f} ({x['expiry']})" for s, x in m.items())
           if "error" not in m else f"not read ({m['error']})") + ".",
          f"The model against the recorder (the live line since 26 Oct, {out['recorder']['trades']} trades): the recorded entry premium sat a median "
          f"{_f(out['recorder']['median_gap'])} from the model's (mean absolute {_f(out['recorder']['mean_abs_gap'])}).", "",
          f"## Part C: how many lots, from Rs 75,000 (the bought option and Part B's best way on the look years: {out['best_way_for_C']})", "",
          f"Gap loss for the risk rules: a bought option or debit loses its whole premium; a credit spread its width less the credit (the 99th-percentile "
          f"overnight move, {_f(out['gap99'])}, is above both). The 5% day limit stops a day; the 22% fall stops the run.", ""]
    for way, c in C.items():
        L += [f"### {way}", "", "| rule | look end | look deepest fall | check end | check deepest fall | 2017-2023 end | deepest fall | stopped at 22% | trades taken | reshuffled median end | worst 5% end | passes |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for rule in on1.RULES:
            x = c["rules"][rule]
            L.append(f"| {rule} | Rs {x['look']['end']:,.0f} | {x['look']['max_dd']:.0%} | Rs {x['check']['end']:,.0f} | {x['check']['max_dd']:.0%} | "
                     f"Rs {x['all']['end']:,.0f} | {x['all']['max_dd']:.0%} | {x['all']['paused'] or 'no'} | {x['all']['taken']} of {x['all']['seen']} | "
                     f"Rs {x['reshuffled']['median_end']:,.0f} | Rs {x['reshuffled']['p05_end']:,.0f} | {'yes' if x['pass'] else 'no'} |")
        L += ["", f"Proposed for {way}: {c['proposed'] or 'none passes'}.", ""]
    L += ["Nothing here changes a rule, cap, book, pin, gate or the live path. A passing row of Part A or B becomes an India research draft for "
          "Madhav's Sunday yes, run as its own shadow paper line; Part C's table is put to him only after the go-live read."]
    on1.RESULTS_MD.write_text("\n".join(L) + "\n")
