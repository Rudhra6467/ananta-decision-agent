"""HS1's run (india/hs1.py has the method; registrations/hs1_v1.md the frozen design): the 26 registered rows into the ledger (family
holdings_lag, union k 26), the pass marks of the design applied on top, and registrations/hs1_results_v1.md and .json. Research years only.

Pass marks (copied from hs1_v1.md before any outcome):
  Part A: a measure's weakest fifth lags its strongest fifth by more than costs (0.5% a round trip) over 60 sessions, in both periods and in at
  least two of the three market states, at the ledger's bar for its family, and better than the random control and the full grade.
  Part B: a ranker beats the index fund after costs over 60 sessions in both periods and in at least two of the three market states.
Read here as: the registry verdict VALIDATED on the 60-session row (|t| >= z in both periods, expected sign), its mean above 0.005 in both
periods, a positive mean in at least two of the three states, and (Part A) a 60-session mean above both the random row's and the outlook
row's (the full grade) in both periods. The 20-session rows are recorded and reported; they do not decide.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math

import numpy as np
import pandas as pd

from india import hs1, registry

TITLE = "HS1: which measures tell a liquid-250 holding will lag the market, and does any stock ranker beat the index fund as a replacement"
HYP = ("Part A: for each measure, the strongest fifth beats the weakest fifth over the next 20 and 60 sessions, beyond the Nifty 500 "
       "(expect +). Part B: each ranker's top pick, held 60 sessions with a 7% stop after 0.5% costs, beats the Nifty 50 index fund (expect +).")


def _f(x, nd=2):
    return "-" if x is None or (isinstance(x, float) and (x != x)) else f"{100 * x:+.{nd}f}%"


def _passes(dev, val, verdict, states, extra_ok=True) -> bool:
    good_states = sum(1 for v in states.values() if v["mean"] > 0)
    return verdict == "VALIDATED" and dev[0] > 0.005 and val[0] > 0.005 and good_states >= 2 and extra_ok


def run() -> dict:
    sha = hashlib.sha256(hs1.SPEC.read_bytes()).hexdigest()
    if sha != hs1.SPEC_SHA:
        raise RuntimeError(f"hs1_v1.md changed since the freeze ({sha[:12]}): the design is void")
    t0 = dt.datetime.now(dt.timezone.utc)
    from india import managed
    c, sectors = managed.cfg(), managed.nifty500()
    px, ix = hs1.load()
    it = hs1.index_table(ix)
    sessions = pd.DatetimeIndex(sorted(px["date"].unique()))
    mdays, qdays = hs1.sample_dates(sessions, "M"), hs1.sample_dates(sessions, "Q")
    print(f"HS1: {px['sid'].nunique():,} stocks, {len(sessions):,} sessions, {len(mdays)} month-ends, {len(qdays)} quarter-ends", flush=True)
    xm = hs1.measures(px, it, mdays, sectors, with_results=True)
    xq = xm[xm["date"].isin(qdays)].copy()
    print(f"HS1: measures built, {len(xm):,} stock-months", flush=True)
    reg = registry.register("HS1", family="holdings_lag", title=TITLE, hypothesis=HYP, variants=hs1.variants(), note="registrations/hs1_v1.md",
                            bar_families=["holdings_lag"], union_k=len(hs1.variants()))
    rows, sp = {}, {}
    for m in hs1.MEASURES:
        for h in hs1.HORIZONS:
            s = hs1.spreads(xm if h == 20 else xq, m, h)
            dev, val = hs1.split_stats(s)
            st = hs1.by_state(s)
            line = registry.record(reg, f"A|{m}|{h}", dev, val, expect=1, extra={"states": st, "samples": int(len(s))})
            rows[f"A|{m}|{h}"] = {"verdict": line["verdict"], "z": line["z"], "dev": dev, "val": val, "states": st}
            sp[(m, h)] = s
            print(f"HS1 A|{m:8s}|{h} {line['verdict']:12s} dev {_f(dev[0])} t {dev[1]:+.2f} n{dev[2]} | val {_f(val[0])} t {val[1]:+.2f} n{val[2]}", flush=True)
    rnd, out60 = rows["A|random|60"], rows["A|outlook|60"]
    passing = []
    for m in hs1.MEASURES:
        if m == "random":
            continue
        r = rows[f"A|{m}|60"]
        better = (r["dev"][0] > rnd["dev"][0] and r["val"][0] > rnd["val"][0]
                  and (m == "outlook" or (r["dev"][0] > out60["dev"][0] and r["val"][0] > out60["val"][0])))
        r["pass"] = _passes(r["dev"], r["val"], r["verdict"], r["states"], better)
        if r["pass"]:
            passing.append(m)
    best = max(passing, key=lambda m: min(rows[f"A|{m}|60"]["dev"][0], rows[f"A|{m}|60"]["val"][0])) if passing else None
    trades = hs1.part_b(px, xq, it, c, best)
    for r_name in hs1.RANKERS:
        t = trades.get(r_name)
        if t is None or not len(t):
            rows[f"B|{r_name}"] = {"verdict": "NOT RUN" if r_name == "bestA" else "INCONCLUSIVE", "pass": False,
                                   "why": "no Part A measure passed" if r_name == "bestA" else "no trades"}
            continue
        dev, val = hs1.split_stats(t, "excess")
        st = hs1.by_state(t, "excess")
        line = registry.record(reg, f"B|{r_name}", dev, val, expect=1, extra={"states": st, "trades": int(len(t)), "stopped": int(t["stopped"].sum())})
        rows[f"B|{r_name}"] = {"verdict": line["verdict"], "z": line["z"], "dev": dev, "val": val, "states": st, "trades": int(len(t)),
                               "stopped": int(t["stopped"].sum()), "mean_ret": float(t["ret"].mean()), "mean_index": float(t["index"].mean()),
                               "pass": _passes(dev, val, line["verdict"], st)}
        print(f"HS1 B|{r_name:8s} {line['verdict']:12s} dev {_f(dev[0])} t {dev[1]:+.2f} n{dev[2]} | val {_f(val[0])} t {val[1]:+.2f} n{val[2]}", flush=True)
    registry.mirror_to_catalog()
    out = {"generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "started_at": t0.isoformat(timespec="seconds"),
           "spec": "registrations/hs1_v1.md", "spec_sha256": sha, "z": rows["A|outlook|60"]["z"], "rows": rows, "passing_A": passing, "bestA": best,
           "trades": {k: v.assign(date=v["date"].astype(str), entry_day=v["entry_day"].astype(str), exit_day=v["exit_day"].astype(str)).to_dict("records")
                      for k, v in trades.items() if len(v)},
           "samples": {"month_ends": len(mdays), "quarter_ends": len(qdays), "stock_months": int(len(xm))}}
    hs1.RESULTS_JSON.write_text(json.dumps(out, indent=1, default=str))
    write_md(out)
    return out


def write_md(out: dict) -> None:
    r = out["rows"]
    L = ["# HS1 results: what tells a holding will lag, and what should replace a cut (research years, after costs where said)", "",
         f"Frozen design: `hs1_v1.md` (sha256 {out['spec_sha256'][:12]}...). Code: `india/hs1.py`, `india/hs1_run.py`. Ledger study HS1, family "
         f"holdings_lag, union k 26, bar z {out['z']}. Look 2005-2014, check 2015-2023. Generated {out['generated_at']}.", "",
         "## In plain words", "", "(written after the run, from the tables below)", "",
         "## Part A: strongest fifth minus weakest fifth, beyond the Nifty 500 (expect +)", "",
         "60-session rows decide (quarter-ends, windows never overlap); 20-session rows are reported (month-ends). On history the full grade ranks "
         "exactly as its outlook part, so the outlook row is also the full-grade control.", "",
         "| measure | horizon | look mean | look t | check mean | check t | above both | between | below both | verdict | passes the mark |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for m in hs1.MEASURES:
        for h in hs1.HORIZONS:
            v = r[f"A|{m}|{h}"]
            st = v["states"]
            L.append(f"| {m} | {h} | {_f(v['dev'][0])} | {v['dev'][1]:+.2f} | {_f(v['val'][0])} | {v['val'][1]:+.2f} | "
                     f"{_f((st.get('above_both') or {}).get('mean'))} | {_f((st.get('mixed') or {}).get('mean'))} | {_f((st.get('below_both') or {}).get('mean'))} | "
                     f"{v['verdict']} | {'yes' if v.get('pass') else ('-' if h == 20 else 'no')} |")
    L += ["", "## Part B: the replacement rankers against the index fund (60 sessions, 7% stop, costs taken)", "",
          "| ranker | trades | stopped | mean trade | mean index | look excess | look t | check excess | check t | above both | between | below both | verdict | passes |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in hs1.RANKERS:
        v = r[f"B|{k}"]
        if "dev" not in v:
            L.append(f"| {k} | - | - | - | - | - | - | - | - | - | - | - | {v['verdict']} ({v.get('why', '')}) | no |")
            continue
        st = v["states"]
        L.append(f"| {k} | {v['trades']} | {v['stopped']} | {_f(v['mean_ret'])} | {_f(v['mean_index'])} | {_f(v['dev'][0])} | {v['dev'][1]:+.2f} | "
                 f"{_f(v['val'][0])} | {v['val'][1]:+.2f} | {_f((st.get('above_both') or {}).get('mean'))} | {_f((st.get('mixed') or {}).get('mean'))} | "
                 f"{_f((st.get('below_both') or {}).get('mean'))} | {v['verdict']} | {'yes' if v.get('pass') else 'no'} |")
    L += ["", f"Part A measures that pass: {', '.join(out['passing_A']) or 'none'}. Best: {out['bestA'] or 'none'}.", "",
          "Nothing here changes a rule, book, pin or gate. A passing row becomes an India research draft for Madhav's Sunday yes; a change to the "
          "managed book's cut or replacement rules needs its own written yes through the repair door."]
    hs1.RESULTS_MD.write_text("\n".join(L) + "\n")
