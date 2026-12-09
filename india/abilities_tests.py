"""The three abilities tests (flags 365, 345, 413), as registered in india/registrations/abilities_tests_v1.md on Mon 7 Dec 2026, before any
result was computed. Research years only (2017-2023, SP1's walk-forward test years); nothing from the sealed folders is read. Every result is
exploratory evidence on SEEN years, never a confirmation, and none of it changes SP1 (a pass enters a live rule only through the change door).

  1a (365)  no short on a day the index's trend state is 'up'                     (as-is: SP1's frozen per-fold c)
  1b (345)  the bar fixed at c = 1.0 against c = 0.5 in every year               (both fixed; the comparison is the bar alone)
  4  (413)  no trade on a stay-out day: a scheduled RBI / Budget / counting day, |QQQ| >= 2% overnight, India VIX up >= 15% at the last close

The filtered policy drops the filtered candidates before SP1's run_policy, so it takes the next qualifying action that day, as registered.
Pass (all): Bank Nifty mean daily difference > 0 with one-sided p under Holm's bar (p from sp1.boot_t's block-bootstrap t, 20-day blocks,
2,000 draws, seed 7, normal tail), positive in >= 5 of 7 years, and worst year and deepest drop no worse than as-is.

  ~/ananta_venvs/lake/bin/python -m india.abilities_tests          writes india/registrations/abilities_tests_results_v1.{md,json}
"""
from __future__ import annotations

import datetime as dt
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from india import paths, sp1

REPO = Path(__file__).resolve().parents[1]
OUT_MD = REPO / "india/registrations/abilities_tests_results_v1.md"
OUT_JSON = REPO / "india/registrations/abilities_tests_results_v1.json"
YEARS = list(range(2017, 2024))
LIVE = "BANKNIFTY"
QQQ_MOVE = 0.02
VIX_JUMP = 0.15


# ------------------------------------------------------------------------------------------------------------------------------ filters
def stay_out_days(st: pd.DataFrame) -> pd.DataFrame:
    """Per (index, date): the three stay-out parts and the combined switch, from columns known before the open."""
    s = st.sort_values(["index", "date"]).copy()
    prev_vix = s.groupby("index")["vix_prev"].shift(1)
    s["so_event"] = s["event_scheduled"].fillna(False).astype(bool)
    s["so_qqq"] = s["us_qqq_ret"].abs() >= QQQ_MOVE
    s["so_vix"] = (s["vix_prev"] / prev_vix - 1) >= VIX_JUMP
    s["so_vix"] = s["so_vix"].fillna(False)
    s["stay_out"] = s["so_event"] | s["so_qqq"] | s["so_vix"]
    return s[["index", "date", "trend", "so_event", "so_qqq", "so_vix", "stay_out"]]


def drop_shorts_in_uptrend(pred: pd.DataFrame, states: pd.DataFrame) -> pd.DataFrame:
    up = set(states.loc[states["trend"] == "up", "date"])
    return pred[~((pred["dir"] < 0) & pred["date"].isin(up))]


def drop_days(pred: pd.DataFrame, days: set) -> pd.DataFrame:
    return pred[~pred["date"].isin(days)]


# ------------------------------------------------------------------------------------------------------------------------------ measures
def max_drop(daily: pd.Series) -> float:
    c = daily.cumsum()
    return float((c - c.cummax()).min()) if len(c) else 0.0


def one_sided_p(t: float) -> float:
    if t is None or (isinstance(t, float) and math.isnan(t)):
        return float("nan")
    return 0.5 * math.erfc(t / math.sqrt(2))


def holm(pvals: dict, alpha: float = 0.05) -> dict:
    """Holm's step-down: the smallest p against alpha/k, the next against alpha/(k-1), ...; once one fails, the rest fail."""
    k = len(pvals)
    order = sorted(pvals, key=lambda n: (pvals[n] if not math.isnan(pvals[n]) else 9.0))
    out, still = {}, True
    for i, n in enumerate(order):
        bar = alpha / (k - i)
        ok = still and not math.isnan(pvals[n]) and pvals[n] < bar
        out[n] = {"p": pvals[n], "bar": bar, "ok": bool(ok)}
        still = still and ok
    return out


def compare(base: pd.Series, filt: pd.Series, base_opt: pd.Series, filt_opt: pd.Series, n_base: dict, n_filt: dict) -> dict:
    d = (filt - base).astype(float)
    mean, t, n = sp1.boot_t(d)
    per_year = {y: round(float(d[[x.year == y for x in d.index]].mean()), 3) for y in YEARS}
    yb = {y: float(base[[x.year == y for x in base.index]].sum()) for y in YEARS}
    yf = {y: float(filt[[x.year == y for x in filt.index]].sum()) for y in YEARS}
    od = (filt_opt - base_opt).astype(float)
    return {"mean_diff_bps": round(float(mean), 3), "boot_t": round(float(t), 3), "days": n, "p_one_sided": round(one_sided_p(t), 4),
            "years_positive": int(sum(1 for v in per_year.values() if v > 0)), "per_year_diff": per_year,
            "as_is_mean": round(float(base.mean()), 3), "filtered_mean": round(float(filt.mean()), 3),
            "worst_year_as_is": round(min(yb.values()), 1), "worst_year_filtered": round(min(yf.values()), 1),
            "max_drop_as_is": round(max_drop(base), 1), "max_drop_filtered": round(max_drop(filt), 1),
            "trades_as_is": n_base, "trades_filtered": n_filt,
            "option_diff_bps_premium": round(float(od.mean()), 3)}


# ------------------------------------------------------------------------------------------------------------------------------ run
def load(D: Path):
    o = pd.read_parquet(D / "gold/studies/SP1_outcomes.parquet")
    o["date"] = pd.to_datetime(o["date"]).dt.date
    o = o[o["year"] <= 2023]
    o["pcost"] = sp1.planned_cost_bps(o)
    st = pd.read_parquet(D / "gold/scenario/index_states.parquet")
    st["date"] = pd.to_datetime(st["date"]).dt.date
    st = st[[d.year <= 2023 for d in st["date"]]]
    man = json.loads((D / "manifests/sp1_results.json").read_text())
    c_fold = {(f["index"], int(f["test_year"])): float(f["c"]) for f in man["folds"]}
    return o, st, c_fold, man


def run(log=print, write: bool = True) -> dict:
    D = paths.data_dir()
    o, st, c_fold, man = load(D)
    so = stay_out_days(st)
    tests = {"1a": {}, "1b": {}, "4": {}}
    parts = {"so_event": {}, "so_qqq": {}, "so_vix": {}}
    check = {}
    frozen = pd.read_parquet(D / "gold/studies/SP1_policy_trades.parquet")
    frozen["date"] = pd.to_datetime(frozen["date"]).dt.date
    for sym in sp1.IDX:
        s_sym = so[so["index"] == sym]
        acc = {k: {"base": [], "filt": [], "bo": [], "fo": [], "nb": {}, "nf": {}} for k in list(tests) + list(parts)}
        same = 0
        for y in YEARS:
            days = [d for d in st.loc[st["index"] == sym, "date"] if d.year == y]
            pr, _ = sp1.fold_predictions(o, st, sym, y)
            c = c_fold[(sym, y)]
            asis = sp1.run_policy(pr, c)
            fz = frozen[(frozen["index"] == sym) & frozen["date"].map(lambda d: d.year == y)]
            same += int(len(asis) == len(fz) and set(asis["date"]) == set(fz["date"]))
            runs = {"1a": (asis, sp1.run_policy(drop_shorts_in_uptrend(pr, s_sym), c)),
                    "1b": (sp1.run_policy(pr, 0.5), sp1.run_policy(pr, 1.0)),
                    "4": (asis, sp1.run_policy(drop_days(pr, set(s_sym.loc[s_sym["stay_out"], "date"])), c))}
            for p in parts:
                runs[p] = (asis, sp1.run_policy(drop_days(pr, set(s_sym.loc[s_sym[p], "date"])), c))
            for k, (b, f) in runs.items():
                a = acc[k]
                a["base"].append(sp1.daily(b, days)); a["filt"].append(sp1.daily(f, days))
                a["bo"].append(sp1.daily(b, days, col="opt_ret") * 1e4); a["fo"].append(sp1.daily(f, days, col="opt_ret") * 1e4)
                a["nb"][y] = int(len(b)); a["nf"][y] = int(len(f))
            log(f"{sym} {y}: c={c} as-is {len(asis)} trades (frozen file {len(fz)})")
        check[sym] = f"{same} of {len(YEARS)} years match SP1_policy_trades.parquet trade for trade (dates)"
        for k, a in acc.items():
            r = compare(*(pd.concat(a[x]) for x in ("base", "filt", "bo", "fo")), a["nb"], a["nf"])
            (tests if k in tests else parts)[k][sym] = r
    pv = {k: tests[k][LIVE]["p_one_sided"] for k in tests}
    h = holm(pv)
    verdicts = {}
    for k in tests:
        r = tests[k][LIVE]
        crit = {"1_mean_and_p": r["mean_diff_bps"] > 0 and h[k]["ok"],
                "2_years": r["years_positive"] >= 5,
                "3_worst_year_and_drop": r["worst_year_filtered"] >= r["worst_year_as_is"] and r["max_drop_filtered"] >= r["max_drop_as_is"]}
        nifty_other_way = tests[k]["NIFTY"]["mean_diff_bps"] < 0
        verdicts[k] = {"verdict": "PASS" if all(crit.values()) else "FAIL", "criteria": crit, "holm": h[k], "nifty_other_way": nifty_other_way}
    res = {"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "commit": _commit(), "registration": "india/registrations/abilities_tests_v1.md",
           "data": "gold/studies/SP1_outcomes.parquet and gold/scenario/index_states.parquet, 2017-2023 only (SEEN; exploratory)",
           "sp1_spec_sha": sp1.spec_sha(), "reproduction": check, "tests": tests, "stay_out_parts": parts, "verdicts": verdicts,
           "sp1_null_mean_trades_val": {s: man["rows"].get(f"{s}|future_proxy|policy", {}).get("extra", {}).get("null_mean_trades_val") for s in sp1.IDX},
           "stay_out_days": {s: {p: int(so.loc[(so["index"] == s) & np.array([d.year >= 2017 for d in so["date"]]), p].sum()) for p in ("so_event", "so_qqq", "so_vix", "stay_out")} for s in sp1.IDX}}
    if write:
        OUT_JSON.write_text(json.dumps(res, indent=1, default=str))
        OUT_MD.write_text(report(res))
    return res


def _commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        return "unknown"


NAMES = {"1a": "Test 1a (flag 365): no shorts against the uptrend", "1b": "Test 1b (flag 345): the bar at c = 1.0 against c = 0.5",
         "4": "Test 4 (flag 413): macro as a stay-out switch"}


def report(r: dict) -> str:
    L = ["# The three abilities tests: results (flags 365, 345, 413)", "",
         f"Run {r['at']} by the readiness run, code `india/abilities_tests.py` on records base {r['commit']} (the code lands with this file in one commit), as registered in `{r['registration']}` (7 Dec, before any result).",
         f"Data: {r['data']}. SP1 spec {r['sp1_spec_sha']}. Reproduction of the frozen line: NIFTY {r['reproduction']['NIFTY']}; BANKNIFTY {r['reproduction']['BANKNIFTY']}.",
         "", "**What a result can do.** A pass enters the live rule only through the change door with Madhav's written yes and the record split that day (read with him Thu 10 Dec, flag 414). A fail changes nothing. These years are SEEN: exploratory evidence, never a confirmation.",
         "", "p-value: one-sided, from `sp1.boot_t`'s block-bootstrap t (20-day blocks, 2,000 draws, seed 7) read against the normal tail; Holm's bars across the three tests.", ""]
    for k, name in NAMES.items():
        v, b, n = r["verdicts"][k], r["tests"][k]["BANKNIFTY"], r["tests"][k]["NIFTY"]
        L += [f"## {name}: **{v['verdict']}**", "",
              f"- Bank Nifty (decides): filtered minus as-is **{b['mean_diff_bps']:+.2f} bp a day** (as-is {b['as_is_mean']:+.2f}, filtered {b['filtered_mean']:+.2f}), p {b['p_one_sided']:.4f} against Holm's bar {v['holm']['bar']:.4f}; positive in {b['years_positive']} of 7 years.",
              f"- Worst year (bp, summed): as-is {b['worst_year_as_is']:+.0f}, filtered {b['worst_year_filtered']:+.0f}. Deepest drop: as-is {b['max_drop_as_is']:+.0f}, filtered {b['max_drop_filtered']:+.0f}.",
              f"- By year (bp a day): " + ", ".join(f"{y} {d:+.2f}" for y, d in b["per_year_diff"].items()) + ".",
              f"- Trades as-is / filtered by year: " + ", ".join(f"{y} {b['trades_as_is'][y]}/{b['trades_filtered'][y]}" for y in YEARS) + ".",
              f"- Criteria: mean and p {'met' if v['criteria']['1_mean_and_p'] else 'not met'}; 5 of 7 years {'met' if v['criteria']['2_years'] else 'not met'}; worst year and drop {'met' if v['criteria']['3_worst_year_and_drop'] else 'not met'}.",
              f"- Nifty beside it: {n['mean_diff_bps']:+.2f} bp a day, p {n['p_one_sided']:.4f}, positive in {n['years_positive']} of 7 years" + (" (the other direction, said plainly)." if v["nifty_other_way"] else "."),
              f"- Option-return version (exploratory, bp of premium a day): Bank Nifty {b['option_diff_bps_premium']:+.1f}, Nifty {n['option_diff_bps_premium']:+.1f}.", ""]
    L += ["## Test 4's parts on their own (descriptive only; the pass is on the combined switch)", ""]
    for p, lab in (("so_event", "scheduled RBI / Budget / counting day"), ("so_qqq", "QQQ moved 2% or more overnight"), ("so_vix", "India VIX up 15% or more")):
        b = r["stay_out_parts"][p]["BANKNIFTY"]
        L.append(f"- {lab}: {r['stay_out_days']['BANKNIFTY'][p]} Bank Nifty days 2017-2023; filtered minus as-is {b['mean_diff_bps']:+.2f} bp a day (p {b['p_one_sided']:.3f}), positive in {b['years_positive']} of 7 years.")
    L += ["", "Not in test 4, said plainly: US Fed and US CPI days (no sourced calendar in the research data).", "",
          "Where this goes: flags 365, 345 and 413 point here; Thu 10 Dec with Madhav (flag 414); the regime map (flag 390, Fri 11 Dec) reads it."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    run()
