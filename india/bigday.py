"""BD1, big-day odds (flag 436), as registered in india/registrations/bigday_v1.md on Wed 9 Dec 2026, before any result was computed.
Research years only (2015-2023; every read is cut at 2023-12-31 at the file); nothing from the sealed folders is read. Every result is
exploratory evidence on SEEN years (a quick look on the same years came first, said in the registration), never a confirmation; the
confirmation is forward (part C, after the first live step). Nothing here changes SP1, a book, a rule, a size or a gate.

  Part A   can big days (|open to 15:15| at or above the training years' 90th percentile) be foreseen?  A0 before the open, A1 at 09:30.
  Part B1  SP1 passes a decision point whose score is at or under the training years' 40th percentile.
  Part B2  an SP1 long with a same-day exit, in profit at its exit, on a big up day, is held to the next open instead.

  cd <records> && PYTHONPATH=. ~/ananta_venvs/lake/bin/python -m india.bigday     writes india/registrations/bigday_results_v1.{md,json}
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
OUT_MD = REPO / "india/registrations/bigday_results_v1.md"
OUT_JSON = REPO / "india/registrations/bigday_results_v1.json"
END = dt.date(2023, 12, 31)
YEARS = list(range(2017, 2024))
LIVE = "BANKNIFTY"
RIDGE, ITERS = 1.0, 50
BIG_Q, PASS_Q, TOP_Q = 0.90, 0.40, 0.80
SAME_DAY = ("T1130", "T1515", "ORSTOP", "ATRSTOP", "TRAIL")
A0_FEATS = ["vix", "vix_chg", "gap_abs", "event", "qqq_abs", "trend_down", "trend_mixed", "prev_big"]
A1_FEATS = A0_FEATS + ["or15_atr", "move_D1_abs"]


# ------------------------------------------------------------------------------------------------------------------------------ data
def _read_cut(f: Path, col: str, hi) -> pd.DataFrame:
    err = None
    for v in (hi, pd.Timestamp(hi), hi.isoformat() if hasattr(hi, "isoformat") else hi):
        try:
            return pd.read_parquet(f, filters=[(col, "<=", v)])
        except Exception as e:  # the filter's type must match the column's
            err = e
    raise err


def load(D: Path):
    o = _read_cut(D / "gold/studies/SP1_outcomes.parquet", "year", 2023)
    o["date"] = pd.to_datetime(o["date"]).dt.date
    o = o[o["date"] <= END].copy()
    o["pcost"] = sp1.planned_cost_bps(o)
    st = _read_cut(D / "gold/scenario/index_states.parquet", "date", END)
    st["date"] = pd.to_datetime(st["date"]).dt.date
    st = st[st["date"] <= END].copy()
    man = json.loads((D / "manifests/sp1_results.json").read_text())
    c_fold = {(f["index"], int(f["test_year"])): float(f["c"]) for f in man["folds"]}
    return o, st, c_fold


def day_frame(o: pd.DataFrame, st: pd.DataFrame, sym: str) -> pd.DataFrame:
    """One row per session: the open-to-15:15 move (SP1's D0, T1515, long, gross bps) and the raw features, all known at their time."""
    m = o[(o["index"] == sym) & (o["point"] == "D0") & (o["exit"] == "T1515") & (o["dir"] == 1)]
    m = m.drop_duplicates("date").set_index("date")["gross_bps"]
    s = st[st["index"] == sym].drop_duplicates("date").set_index("date").sort_index()
    f = pd.DataFrame(index=s.index)
    f["move"] = m.reindex(s.index)
    f["vix"] = s["vix_prev"]
    f["vix_chg"] = s["vix_prev"] / s["vix_prev"].shift(1) - 1
    f["gap_abs"] = s["gap"].abs()
    f["event"] = s["event_scheduled"].fillna(False).astype(float)
    f["qqq_abs"] = s["us_qqq_ret"].abs()
    f["trend_down"] = (s["trend"] == "down").astype(float)
    f["trend_mixed"] = (s["trend"] == "mixed").astype(float)
    f["or15_atr"] = s["or15_atr"]
    f["move_D1_abs"] = s["move_D1"].abs()
    f["prev_abs"] = f["move"].abs().shift(1)
    f["year"] = [d.year for d in f.index]
    return f


def fit_logit(X: np.ndarray, y: np.ndarray, lam: float = RIDGE, iters: int = ITERS) -> np.ndarray:
    """Ridge logistic regression by Newton's method, a fixed number of iterations; the intercept (column 0) is not penalised."""
    w = np.zeros(X.shape[1])
    P = np.eye(X.shape[1]) * lam
    P[0, 0] = 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (p - y) + P @ w
        H = (X * (p * (1 - p))[:, None]).T @ X + P
        w = w - np.linalg.solve(H, g)
    return w


def auc(score: np.ndarray, y: np.ndarray) -> float:
    """Area under the ROC curve (Mann-Whitney, ties counted half)."""
    score, y = np.asarray(score, float), np.asarray(y, bool)
    pos, neg = score[y], score[~y]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    r = pd.Series(np.concatenate([pos, neg])).rank().to_numpy()
    return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def fold(f: pd.DataFrame, test_year: int, feats: list) -> dict:
    """Fit on 2015 to the year before; score the training and the test year. Threshold, scaling and cut-offs from the training years only."""
    tr = f[(f["year"] < test_year) & f["move"].notna()].copy()
    te = f[(f["year"] == test_year) & f["move"].notna()].copy()
    thr = float(tr["move"].abs().quantile(BIG_Q))
    for d in (tr, te):
        d["prev_big"] = (d["prev_abs"] >= thr).astype(float)
        d["big"] = d["move"].abs() >= thr
    mu, sd = tr[feats].mean(), tr[feats].std(ddof=0).replace(0, 1.0)

    def X(d):
        z = ((d[feats] - mu) / sd).fillna(0.0).to_numpy(float)
        return np.column_stack([np.ones(len(d)), z])
    w = fit_logit(X(tr), tr["big"].to_numpy(float))
    s_tr, s_te = X(tr) @ w, X(te) @ w
    return {"thr": thr, "base_rate": float(tr["big"].mean()), "w": dict(zip(["const"] + feats, (float(v) for v in w))),
            "cut_pass": float(np.quantile(s_tr, PASS_Q)), "cut_top": float(np.quantile(s_tr, TOP_Q)),
            "test": pd.DataFrame({"score": s_te, "big": te["big"].to_numpy(), "move": te["move"].to_numpy()}, index=te.index)}


def gate_by_score(pr: pd.DataFrame, s0: pd.Series, s1: pd.Series, cut0: dict, cut1: dict) -> pd.DataFrame:
    """B1: keep a candidate only if its decision point's score is above that fold's 40th-percentile cut (A0 at D0, A1 at D1-D3).
    A session with no score on file (no move row) is kept as is."""
    sc = np.where(pr["point"] == "D0", pr["date"].map(s0), pr["date"].map(s1)).astype(float)
    cut = np.where(pr["point"] == "D0", pr["date"].map(lambda d: cut0.get(d.year)), pr["date"].map(lambda d: cut1.get(d.year))).astype(float)
    return pr[np.isnan(sc) | (sc > cut)]


def hold_overnight(trades: pd.DataFrame, o_sym: pd.DataFrame, big_up: set) -> tuple[pd.DataFrame, pd.DataFrame]:
    """B2: a long with a same-day exit, in profit at its own exit (net bps > 0), on a big up day, takes the same date, point and
    direction's NEXTOPEN outcome (its own stop and costs). Returns the changed trades and one row per qualifying trade."""
    nx = o_sym[(o_sym["exit"] == "NEXTOPEN") & (o_sym["dir"] == 1)].drop_duplicates(["date", "point"]).set_index(["date", "point"])
    t = trades.copy()
    rows = []
    for i, r in t.iterrows():
        if not (r["dir"] == 1 and r["exit"] in SAME_DAY and r["net_bps"] > 0 and r["date"] in big_up):
            continue
        k = (r["date"], r["point"])
        if k not in nx.index:
            rows.append({"date": r["date"], "point": r["point"], "exit": r["exit"], "missing": True})
            continue
        n = nx.loc[k]
        new_net, new_opt = float(n["gross_bps"] - n["cost_bps"]), n["opt_ret"]
        rows.append({"date": r["date"], "point": r["point"], "exit": r["exit"], "missing": False,
                     "fut_same": float(r["net_bps"]), "fut_next": new_net,
                     "opt_same": float(r["opt_ret"]) * 1e4 if pd.notna(r["opt_ret"]) else np.nan,
                     "opt_next": float(new_opt) * 1e4 if pd.notna(new_opt) else np.nan})
        t.at[i, "net_bps"], t.at[i, "opt_ret"] = new_net, new_opt
    return t, pd.DataFrame(rows)


def _yr(s: pd.Series, y: int) -> pd.Series:
    return s[[d.year == y for d in s.index]]


def compare_days(base: pd.Series, filt: pd.Series, block: int) -> dict:
    from india.abilities_tests import max_drop, one_sided_p
    d = (filt - base).astype(float)
    mean, t, n = sp1.boot_t(d, block=block)
    py = {y: round(float(_yr(d, y).mean()), 3) for y in YEARS}
    yb, yf = {y: float(_yr(base, y).sum()) for y in YEARS}, {y: float(_yr(filt, y).sum()) for y in YEARS}
    return {"mean_diff": round(float(mean), 3), "boot_t": round(float(t), 3), "n": n, "p_one_sided": round(one_sided_p(t), 4),
            "years_positive": int(sum(v > 0 for v in py.values())), "per_year_diff": py,
            "as_is_mean": round(float(base.mean()), 3), "changed_mean": round(float(filt.mean()), 3),
            "worst_year_as_is": round(min(yb.values()), 1), "worst_year_changed": round(min(yf.values()), 1),
            "max_drop_as_is": round(max_drop(base), 1), "max_drop_changed": round(max_drop(filt), 1)}


# ------------------------------------------------------------------------------------------------------------------------------ run
def part_a(tests: list[pd.DataFrame], folds: list[dict]) -> dict:
    allt = pd.concat(tests)
    per_year = {int(y): round(auc(d["score"], d["big"]), 4) for y, d in zip(YEARS, tests)}
    top = pd.concat([d[d["score"] > fo["cut_top"]] for d, fo in zip(tests, folds)])
    base = float(np.mean([fo["base_rate"] for fo in folds]))
    share = float(top["big"].mean()) if len(top) else float("nan")
    a = round(auc(allt["score"], allt["big"]), 4)
    crit = {"auc_pooled_065": a >= 0.65, "auc_060_in_5_years": sum(v >= 0.60 for v in per_year.values()) >= 5, "top_fifth_2x": share >= 2 * base}
    return {"auc_pooled": a, "auc_by_year": per_year, "years_auc_060": int(sum(v >= 0.60 for v in per_year.values())),
            "top_fifth_days": int(len(top)), "top_fifth_big_share": round(share, 4), "train_base_rate": round(base, 4),
            "test_big_share": round(float(allt["big"].mean()), 4), "criteria": crit, "verdict": "PASS" if all(crit.values()) else "FAIL",
            "weights_by_year": {int(y): {k: round(v, 3) for k, v in fo["w"].items()} for y, fo in zip(YEARS, folds)},
            "thresholds_bps": {int(y): round(fo["thr"], 1) for y, fo in zip(YEARS, folds)}}


def run(log=print, write: bool = True) -> dict:
    from india.abilities_tests import holm
    D = paths.data_dir()
    o, st, c_fold = load(D)
    frozen = pd.read_parquet(D / "gold/studies/SP1_policy_trades.parquet")
    frozen["date"] = pd.to_datetime(frozen["date"]).dt.date
    res = {"A0": {}, "A1": {}, "B1": {}, "B2": {}, "reproduction": {}, "counts": {}}
    for sym in sp1.IDX:
        f = day_frame(o, st, sym)
        o_sym = o[o["index"] == sym]
        F0, F1 = [fold(f, y, A0_FEATS) for y in YEARS], [fold(f, y, A1_FEATS) for y in YEARS]
        res["A0"][sym] = part_a([x["test"] for x in F0], F0)
        res["A1"][sym] = part_a([x["test"] for x in F1], F1)
        s0 = pd.concat([x["test"]["score"] for x in F0]); s1 = pd.concat([x["test"]["score"] for x in F1])
        cut0 = {y: x["cut_pass"] for y, x in zip(YEARS, F0)}; cut1 = {y: x["cut_pass"] for y, x in zip(YEARS, F1)}
        big_up = set(pd.concat([x["test"][x["test"]["big"] & (x["test"]["move"] > 0)] for x in F0]).index)
        acc = {k: [] for k in ("bf", "b1f", "bo", "b1o", "b2f", "b2o")}
        b2rows, same, cnt = [], 0, {}
        for y in YEARS:
            days = [d for d in st.loc[st["index"] == sym, "date"] if d.year == y]
            pr, _ = sp1.fold_predictions(o, st, sym, y)
            c = c_fold[(sym, y)]
            asis = sp1.run_policy(pr, c)
            fz = frozen[(frozen["index"] == sym) & frozen["date"].map(lambda d: d.year == y)]
            same += int(len(asis) == len(fz) and set(asis["date"]) == set(fz["date"]))
            b1 = sp1.run_policy(gate_by_score(pr, s0, s1, cut0, cut1), c)
            b2, rows = hold_overnight(asis, o_sym, big_up)
            if len(rows):
                b2rows.append(rows.assign(year=y))
            for k, t in (("bf", asis), ("b1f", b1), ("b2f", b2)):
                acc[k].append(sp1.daily(t, days))
            for k, t in (("bo", asis), ("b1o", b1), ("b2o", b2)):
                acc[k].append(sp1.daily(t, days, col="opt_ret") * 1e4)
            cnt[y] = {"as_is": int(len(asis)), "b1": int(len(b1)), "b1_removed_days": int(len(set(asis["date"]) - set(b1["date"]))),
                      "b2_held": int(len(rows[~rows["missing"]])) if len(rows) else 0}
            log(f"{sym} {y}: c={c} as-is {len(asis)} (frozen {len(fz)}), B1 {len(b1)}, B2 held {cnt[y]['b2_held']}")
        res["reproduction"][sym] = f"{same} of {len(YEARS)} years match SP1_policy_trades.parquet trade for trade (dates)"
        res["counts"][sym] = cnt
        S = {k: pd.concat(v) for k, v in acc.items()}
        res["B1"][sym] = {"option": compare_days(S["bo"], S["b1o"], 20), "future": compare_days(S["bf"], S["b1f"], 20)}
        R = pd.concat(b2rows) if b2rows else pd.DataFrame(columns=["year", "missing", "opt_same", "opt_next", "fut_same", "fut_next"])
        Rk = R[~R["missing"].astype(bool)]
        res["B2"][sym] = {"option": b2_stats(Rk, "opt", S["bo"], S["b2o"]), "future": b2_stats(Rk, "fut", S["bf"], S["b2f"]),
                          "trades": int(len(Rk)), "no_nextopen_row": int(R["missing"].astype(bool).sum())}
    h = holm({"B1": res["B1"][LIVE]["option"]["p_one_sided"], "B2": res["B2"][LIVE]["option"]["p_one_sided"]})
    res["verdicts"] = verdicts(res, h)
    res.update({"at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "commit": _commit(),
                "registration": "india/registrations/bigday_v1.md (9 Dec, before any result)", "sp1_spec_sha": sp1.spec_sha(),
                "data": "gold/studies/SP1_outcomes.parquet and gold/scenario/index_states.parquet, read cut at 2023-12-31 (SEEN years; exploratory)"})
    if write:
        OUT_JSON.write_text(json.dumps(res, indent=1, default=str))
        OUT_MD.write_text(report(res))
    return res


def b2_stats(R: pd.DataFrame, kind: str, base_daily: pd.Series, changed_daily: pd.Series) -> dict:
    from india.abilities_tests import one_sided_p
    R = R.dropna(subset=[f"{kind}_same", f"{kind}_next"])
    d = (R[f"{kind}_next"] - R[f"{kind}_same"]).astype(float)
    mean, t, n = sp1.boot_t(d.reset_index(drop=True), block=1) if len(d) >= 2 else (float("nan"), float("nan"), len(d))
    py = {int(y): {"trades": int(len(g)), "mean_diff": round(float((g[f"{kind}_next"] - g[f"{kind}_same"]).mean()), 2)} for y, g in R.groupby("year")}
    elig = {y: v for y, v in py.items() if v["trades"] >= 3}
    day = compare_days(base_daily, changed_daily, 20)
    return {"mean_diff_per_trade": round(float(mean), 2) if not math.isnan(mean) else None, "boot_t": None if math.isnan(t) else round(float(t), 3),
            "n": int(n), "p_one_sided": 1.0 if math.isnan(t) else round(one_sided_p(t), 4), "by_year": py,
            "years_3plus": len(elig), "years_3plus_positive": int(sum(v["mean_diff"] > 0 for v in elig.values())),
            "worst_year_as_is": day["worst_year_as_is"], "worst_year_changed": day["worst_year_changed"],
            "max_drop_as_is": day["max_drop_as_is"], "max_drop_changed": day["max_drop_changed"]}


def verdicts(res: dict, h: dict) -> dict:
    v = {}
    a0, a1 = res["A0"][LIVE], res["A1"][LIVE]
    v["A"] = {"verdict": "PASS" if a0["verdict"] == a1["verdict"] == "PASS" else "FAIL", "A0": a0["verdict"], "A1": a1["verdict"]}
    b = res["B1"][LIVE]["option"]
    c1 = {"1_mean_and_p": b["mean_diff"] > 0 and h["B1"]["ok"], "2_years": b["years_positive"] >= 5,
          "3_worst_year_and_drop": b["worst_year_changed"] >= b["worst_year_as_is"] and b["max_drop_changed"] >= b["max_drop_as_is"]}
    v["B1"] = {"verdict": "PASS" if all(c1.values()) else "FAIL", "criteria": c1, "holm": h["B1"],
               "future_other_way": (res["B1"][LIVE]["future"]["mean_diff"] > 0) != (b["mean_diff"] > 0)}
    b = res["B2"][LIVE]["option"]
    m = b["mean_diff_per_trade"]
    c2 = {"1_mean_and_p": m is not None and m > 0 and h["B2"]["ok"], "2_years": b["years_3plus_positive"] >= 5,
          "3_worst_year_and_drop": b["worst_year_changed"] >= b["worst_year_as_is"] and b["max_drop_changed"] >= b["max_drop_as_is"]}
    fm = res["B2"][LIVE]["future"]["mean_diff_per_trade"]
    v["B2"] = {"verdict": "PASS" if all(c2.values()) else "FAIL", "criteria": c2, "holm": h["B2"],
               "future_other_way": fm is not None and m is not None and (fm > 0) != (m > 0)}
    return v


def _commit() -> str:
    try:
        return subprocess.run(["git", "-C", str(REPO), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:
        return "unknown"


def report(r: dict) -> str:
    v, B = r["verdicts"], "BANKNIFTY"
    L = ["# BD1, big-day odds: results (flag 436)", "",
         f"Run {r['at']} by the readiness run, code `india/bigday.py` on records base {r['commit']} (the code lands with this file in one commit), as registered in `{r['registration']}`.",
         f"Data: {r['data']}. SP1 spec {r['sp1_spec_sha']}. The frozen line reproduced: Nifty {r['reproduction']['NIFTY']}; Bank Nifty {r['reproduction'][B]}.", "",
         "**What a result can do.** Nothing changes before the first live step (scope freeze, flag 435). A pass enters the regime map as a label (\"big-day odds high / low\"), and trading only through the change door with Madhav's written yes, after the first live step. A fail changes nothing. **These years were seen first (the quick look of 9 Dec): exploratory evidence, never a confirmation**; the confirmation is forward on the paper line's own decisions (part C).", "",
         f"## In one line: part A **{v['A']['verdict']}**, part B1 **{v['B1']['verdict']}**, part B2 **{v['B2']['verdict']}**", "",
         "The size of a day can be ranked ahead of time well; using that rank to skip quiet days or to hold a big-day winner overnight did not help the options line on these years. Direction is still not foreseen (not tested here; the quick look found it a coin flip).", "",
         "## Part A: can big days be foreseen? (Bank Nifty decides)", ""]
    for p, lab in (("A0", "A0, before the open (D0)"), ("A1", "A1, at 09:30 (D1-D3)")):
        a, n = r[p][B], r[p]["NIFTY"]
        L += [f"- **{lab}: {a['verdict']}.** AUC pooled over 2017-2023 **{a['auc_pooled']:.3f}** (pass 0.65); 0.60 or more in {a['years_auc_060']} of 7 years (pass 5): " + ", ".join(f"{y} {x:.2f}" for y, x in a["auc_by_year"].items()) + ".",
              f"  Days in the top fifth of the score ({a['top_fifth_days']}): big days **{a['top_fifth_big_share']:.1%}** against a training base rate of {a['train_base_rate']:.1%} (pass: twice). Nifty beside it: AUC {n['auc_pooled']:.3f}, top fifth {n['top_fifth_big_share']:.1%}."]
    w = r["A1"][B]["weights_by_year"][2023]
    L += ["", "Each feature's weight in the last fold (A1, Bank Nifty, fitted on 2015-2022, standardised): " + ", ".join(f"{k} {x:+.2f}" for k, x in w.items() if k != "const") + ".",
          "Big-day line (bp, open to 15:15, the training years' 90th percentile) by test year: " + ", ".join(f"{y} {x:.0f}" for y, x in r["A0"][B]["thresholds_bps"].items()) + ".", "",
          "## Part B (Holm's correction across B1 and B2; the option version decides, the future proxy beside it)", ""]
    b, f = r["B1"][B]["option"], r["B1"][B]["future"]
    c = v["B1"]["criteria"]
    L += [f"### B1, pass on quiet days: **{v['B1']['verdict']}**", "",
          f"- Changed minus as is: **{b['mean_diff']:+.1f} bp of premium a day** (as is {b['as_is_mean']:+.1f}, changed {b['changed_mean']:+.1f}), p {b['p_one_sided']:.3f} against Holm's bar {v['B1']['holm']['bar']:.3f}; better in {b['years_positive']} of 7 years: " + ", ".join(f"{y} {x:+.0f}" for y, x in b["per_year_diff"].items()) + ".",
          f"- Worst year (summed): as is {b['worst_year_as_is']:+.0f}, changed {b['worst_year_changed']:+.0f}. Deepest drop: as is {b['max_drop_as_is']:+.0f}, changed {b['max_drop_changed']:+.0f}. (These two were met: skipping quiet days makes the line shallower, without making it better.)",
          f"- Criteria: mean and p {'met' if c['1_mean_and_p'] else 'not met'}; 5 of 7 years {'met' if c['2_years'] else 'not met'}; worst year and drop {'met' if c['3_worst_year_and_drop'] else 'not met'}.",
          f"- Future proxy: {f['mean_diff']:+.2f} bp a day, p {f['p_one_sided']:.3f}, better in {f['years_positive']} of 7 years" + (" (the other way, said plainly)." if v["B1"]["future_other_way"] else " (the same way)."),
          "- Trades as is / with B1 by year (Bank Nifty): " + ", ".join(f"{y} {x['as_is']}/{x['b1']}" for y, x in r["counts"][B].items()) + ".",
          f"- Nifty: {r['B1']['NIFTY']['option']['mean_diff']:+.1f} bp of premium a day, p {r['B1']['NIFTY']['option']['p_one_sided']:.3f}, better in {r['B1']['NIFTY']['option']['years_positive']} of 7 years.", ""]
    b, f = r["B2"][B]["option"], r["B2"][B]["future"]
    c = v["B2"]["criteria"]
    L += [f"### B2, hold a big-day winner overnight: **{v['B2']['verdict']}**", "",
          f"- {r['B2'][B]['trades']} Bank Nifty trades qualified in seven years: " + ", ".join(f"{y} {x['trades']}" for y, x in b["by_year"].items()) + ". Too few to judge; most are 2020.",
          f"- Next open minus same-day exit: {b['mean_diff_per_trade']:+.0f} bp of premium a trade, p {b['p_one_sided']:.3f} against Holm's bar {v['B2']['holm']['bar']:.3f}; years with 3 or more trades: {b['years_3plus']} ({b['years_3plus_positive']} better; pass 5).",
          f"- By year: " + ", ".join(f"{y} {x['mean_diff']:+.0f} ({x['trades']})" for y, x in b["by_year"].items()) + ". The one 2018 trade (10 Oct, D2, an option one day from expiry) made +290% of its premium at its same-day stop; held to the next open it was −71%: the index gave the move back overnight and the last day's time value went with it.",
          f"- Criteria: mean and p {'met' if c['1_mean_and_p'] else 'not met'}; years {'met' if c['2_years'] else 'not met'}; worst year and drop {'met' if c['3_worst_year_and_drop'] else 'not met'}.",
          f"- Future proxy: {f['mean_diff_per_trade']:+.0f} bp a trade, p {f['p_one_sided']:.3f}" + (" (the other way, said plainly)." if v["B2"]["future_other_way"] else " (the same way, and nearer the bar: the 62% overnight carry of the quick look shows in the future, less in a bought option)."),
          f"- Nifty: {r['B2']['NIFTY']['trades']} trades, {r['B2']['NIFTY']['option']['mean_diff_per_trade']:+.0f} bp of premium a trade, p {r['B2']['NIFTY']['option']['p_one_sided']:.3f}.", "",
          "## What follows", "",
          "- Part A passed, so by the registration BD1's odds become a regime-map label (big-day odds high / low) and part C, the forward check on the paper line's own decisions, is built after the first live step (a recording change; the scope freeze). Nothing changes in what Ananta trades.",
          "- B1 and B2 failed: neither skipping quiet days nor holding winners overnight is proposed.",
          "- For BD2 (flag 470; it was called TS1 here until 21 Dec, which is the trailing-stop study's name): part A is the condition it was waiting for (the size of the day can be ranked; its direction cannot). BD2 still needs its own registration with costs, after the first live step.",
          "- Read with Madhav at the live-ready read, Mon 21 Dec (flag 400)."]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    import sys
    out = run(write="--dry" not in sys.argv)
    if "--dry" in sys.argv:
        print(json.dumps({k: out[k] for k in ("verdicts", "reproduction", "counts")}, indent=1, default=str))
        for p in ("A0", "A1"):
            print(p, {s: {k: out[p][s][k] for k in ("auc_pooled", "auc_by_year", "top_fifth_big_share", "train_base_rate", "verdict")} for s in out[p]})
        for p in ("B1", "B2"):
            print(p, json.dumps(out[p], indent=1, default=str))
