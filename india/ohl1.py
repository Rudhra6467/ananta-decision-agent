"""OHL1, Madhav's open-high / open-low setup (flag 388 registered 7 Dec 2026 before any outcome; run and read flag 389, 10 Dec 2026).

The registration is india/registrations/ohl1_v1.md; this module does exactly what it says and nothing it does not:
  - F&O stocks only, point in time (that day's stock futures in silver/fo_bhavcopy); corporate-action days (gold/ca_flags) dropped;
  - 5-minute bars silver/kite_5m, 2015-2023 only (the 2024+ holdout is sealed and never opened here); a stock-day needs its 09:15 and 15:15 bars;
  - open-high (short): every bar before the check time has its high within band of the day's open; open-low (buy): the mirror;
  - entry at the open of the check-time bar (10:05 or 10:15 IST); stop open x (1 +/- (band + 0.05%)); a bar that opens beyond the stop fills
    at its open; target 0.5%, 0.75%, 1%, 1R or 1.5R from entry; else out at the 15:15 bar's open; a bar touching both counts as stopped;
  - costs: india/costs.py v1.2 intraday, the year's rates, the half-spread by turnover rank plus half again (slippage on entries and stops),
    Rs 1 lakh notional per signal;
  - the yardstick: 20 random F&O stocks of the same day per signal (seed 7), same minute, direction, stop distance and target rule;
  - build 2015-2019 chooses the one variant (highest mean net per trade with at least 300 trades); check 2020-2023 scores only it.
A stock-day that is both open-high and open-low at once (a range inside the band both ways) is ambiguous and not traded; it is counted.

    python -m india.ohl1 run        writes india/registrations/ohl1_results_v1.json and .md

Research only. A pass earns a 20-40 session paper line, never a live rule; a fail changes nothing."""
from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from india import costs, paths

YEARS = range(2015, 2024)
BUILD, CHECK = range(2015, 2020), range(2020, 2024)
BANDS = (0.0005, 0.001, 0.002)
CHECKS = {"10:05": 10, "10:15": 12}           # bar index from 09:15 in 5-minute steps
EXIT_BAR = 72                                 # 15:15
NBARS = 75
TARGETS = (("pct", 0.005), ("pct", 0.0075), ("pct", 0.01), ("R", 1.0), ("R", 1.5))
STOP_PAD = 0.0005
NOTIONAL = 100_000.0
DRAWS, SEED, BOOT = 20, 7, 2000
REG = Path(__file__).resolve().parent / "registrations"


def variants() -> list[dict]:
    return [{"band": b, "check": c, "target": t} for b in BANDS for c in CHECKS for t in TARGETS]


def vname(v: dict) -> str:
    k, x = v["target"]
    return f"band {v['band'] * 100:.2f}% | {v['check']} | target " + (f"{x * 100:.2f}%" if k == "pct" else f"{x:g}R")


# ------------------------------------------------------------------------------------------------------------------- the data, one year

def fo_names(year: int) -> pd.DataFrame:
    f = pd.read_parquet(paths.data_dir() / f"silver/fo_bhavcopy/year={year}/part.parquet", columns=["date", "instrument", "symbol"])
    f = f[f["instrument"] == "FUTSTK"][["date", "symbol"]].drop_duplicates()
    f["date"] = pd.to_datetime(f["date"])
    return f


def ca_days() -> set:
    c = pd.read_parquet(paths.data_dir() / "gold/ca_flags/ca_flags.parquet", columns=["sid", "date"])
    return set(zip(c["sid"].astype(str), pd.to_datetime(c["date"])))


def year_arrays(year: int, ca: set) -> dict:
    """The year's F&O stock-days as arrays [n, 75] of 5-minute open, high, low (09:15 to 15:25), with date, symbol and turnover rank."""
    d = pd.read_parquet(paths.data_dir() / f"silver/kite_5m/year={year}/part.parquet",
                        columns=["symbol", "ts", "date", "kite_open", "kite_high", "kite_low", "kite_close", "kite_volume"])
    d["date"] = pd.to_datetime(d["date"])
    hm = d["ts"].dt.hour * 60 + d["ts"].dt.minute
    d["j"] = ((hm - 555) // 5).astype(int)
    d = d[(d["j"] >= 0) & (d["j"] < NBARS)]
    # turnover rank: 60-session median daily turnover up to the session before, ranked within the day (lower = more traded)
    tv = (d["kite_close"] * d["kite_volume"]).groupby([d["symbol"], d["date"]]).sum().rename("tv").reset_index().sort_values(["symbol", "date"])
    tv["med"] = tv.groupby("symbol")["tv"].transform(lambda s: s.shift(1).rolling(60, min_periods=20).median())
    tv["rank"] = tv.groupby("date")["med"].rank(ascending=False, method="first")
    fo = fo_names(year)
    keys = tv.merge(fo, on=["date", "symbol"], how="inner")
    keys = keys[[(s, t) not in ca for s, t in zip(keys["symbol"], keys["date"])]].reset_index(drop=True)
    keys["row"] = np.arange(len(keys))
    d = d.merge(keys[["symbol", "date", "row"]], on=["symbol", "date"], how="inner")
    n = len(keys)
    O, H, L = (np.full((n, NBARS), np.nan) for _ in range(3))
    r, j = d["row"].to_numpy(), d["j"].to_numpy()
    O[r, j], H[r, j], L[r, j] = d["kite_open"].to_numpy(), d["kite_high"].to_numpy(), d["kite_low"].to_numpy()
    ok = ~np.isnan(O[:, 0]) & ~np.isnan(O[:, EXIT_BAR])
    keys = keys[ok].reset_index(drop=True)
    return {"keys": keys, "O": O[ok], "H": H[ok], "L": L[ok], "year": year}


# ------------------------------------------------------------------------------------------------------------------- one trade, vectorised

def simulate(O, H, L, c: int, side: np.ndarray, S: np.ndarray, T: np.ndarray) -> dict:
    """Trades entered at O[:, c]; side +1 buy, -1 short; stop S and target T levels. Returns exit price, how, and the stop's fill."""
    n = len(O)
    E = O[:, c]
    X = O[:, EXIT_BAR].copy()
    how = np.full(n, "time", dtype=object)
    bars = np.arange(c, EXIT_BAR)
    o, h, lo = O[:, c:EXIT_BAR], H[:, c:EXIT_BAR], L[:, c:EXIT_BAR]
    s, t, sd = S[:, None], T[:, None], side[:, None]
    with np.errstate(invalid="ignore"):
        gap_stop = np.where(sd > 0, o <= s, o >= s)          # the bar opens beyond the stop (the entry bar's open is the entry itself)
        touch_stop = np.where(sd > 0, lo <= s, h >= s) | gap_stop
        touch_tgt = np.where(sd > 0, h >= t, lo <= t)
    big = len(bars) + 1
    fs = np.where(touch_stop.any(1), touch_stop.argmax(1), big)
    ft = np.where(touch_tgt.any(1), touch_tgt.argmax(1), big)
    stopped = (fs < big) & (fs <= ft)                       # the same bar touching both counts as stopped
    hit = (ft < big) & ~stopped
    idx = np.arange(n)
    o_at = o[idx, np.minimum(fs, len(bars) - 1)]
    gs = gap_stop[idx, np.minimum(fs, len(bars) - 1)]
    stop_fill = np.where(gs, o_at, S)
    X = np.where(stopped, stop_fill, np.where(hit, T, X))
    how = np.where(stopped, "stop", np.where(hit, "target", how))
    gross = side * (X / E - 1)
    slip = np.where(stopped, side * (stop_fill / S - 1), np.nan)   # negative: filled worse than the stop
    return {"E": E, "X": X, "how": how, "gross": gross, "stop_slip": slip}


def cost_frac(year: int, rank: np.ndarray, gross: np.ndarray) -> np.ndarray:
    """Round-trip cost as a fraction of Rs 1 lakh: india/costs.py v1.2 intraday (the year's rates), half-spread by rank plus half again."""
    # each leg's fees are affine in its value above Rs 66,667 (brokerage capped at Rs 20): read level and slope from the model itself
    fee = {}
    for side in ("buy", "sell"):
        c1, c2 = costs.cost("intraday", side, NOTIONAL, year), costs.cost("intraday", side, 2 * NOTIONAL, year)
        fee[side] = (c1 - (c2 - c1), (c2 - c1) / NOTIONAL)          # (level, slope)
    sell_v = NOTIONAL * (1 + np.asarray(gross, dtype=float))
    fees = fee["buy"][0] + fee["buy"][1] * NOTIONAL + fee["sell"][0] + fee["sell"][1] * sell_v
    caps = [cap for cap, _ in costs.HALF_SPREAD_BPS]
    bps = np.array([b for _, b in costs.HALF_SPREAD_BPS])
    rk = np.nan_to_num(np.asarray(rank, dtype=float), nan=1e12)
    hs = bps[np.searchsorted(np.array(caps, dtype=float), rk, side="left").clip(0, len(bps) - 1)] * 1.5 / 1e4   # plus half again
    return (fees + hs * (NOTIONAL + sell_v)) / NOTIONAL


def signals(A: dict, v: dict) -> pd.DataFrame:
    O, H, L = A["O"], A["H"], A["L"]
    c, b = CHECKS[v["check"]], v["band"]
    with np.errstate(invalid="ignore"):
        hi_ok = np.nanmax(H[:, :c], 1) <= O[:, 0] * (1 + b)
        lo_ok = np.nanmin(L[:, :c], 1) >= O[:, 0] * (1 - b)
    has_entry = ~np.isnan(O[:, c])
    both = hi_ok & lo_ok & has_entry
    short = hi_ok & ~lo_ok & has_entry
    buy = lo_ok & ~hi_ok & has_entry
    rows = np.where(short | buy)[0]
    side = np.where(buy[rows], 1.0, -1.0)
    S = O[rows, 0] * (1 - side * (b + STOP_PAD))
    E = O[rows, c]
    k, x = v["target"]
    T = E * (1 + side * x) if k == "pct" else E + side * x * np.abs(E - S) * np.sign((E - S) * side).clip(0, 1)
    sim = simulate(O[rows], H[rows], L[rows], c, side, S, T)
    keys = A["keys"].iloc[rows]
    out = pd.DataFrame({"date": keys["date"].to_numpy(), "symbol": keys["symbol"].to_numpy(), "rank": keys["rank"].to_numpy(), "side": side,
                        "row": rows, "E": E, "S": S, "X": sim["X"], "how": sim["how"], "gross": sim["gross"], "stop_slip": sim["stop_slip"]})
    out["cost"] = cost_frac(A["year"], out["rank"].to_numpy(), out["gross"].to_numpy())
    out["net"] = out["gross"] - out["cost"]
    out.attrs["ambiguous"] = int(both.sum())
    return out


def yardstick(A: dict, v: dict, sig: pd.DataFrame, rng: np.random.Generator) -> np.ndarray:
    """Per signal, the mean net of 20 random F&O stocks of the same day, same minute, direction, stop distance and target rule."""
    if sig.empty:
        return np.array([])
    O, H, L, keys = A["O"], A["H"], A["L"], A["keys"]
    c = CHECKS[v["check"]]
    by_day = {d: np.where((keys["date"] == d).to_numpy() & ~np.isnan(O[:, c]))[0] for d in sig["date"].unique()}
    pick = np.concatenate([rng.choice(by_day[d], DRAWS, replace=True) for d in sig["date"]])
    side = np.repeat(sig["side"].to_numpy(), DRAWS)
    dist = np.repeat(((sig["S"] - sig["E"]) / sig["E"]).to_numpy(), DRAWS)      # signed stop distance from entry
    E = O[pick, c]
    S = E * (1 + dist)
    k, x = v["target"]
    T = E * (1 + side * x) if k == "pct" else E + side * x * np.abs(E - S) * np.sign((E - S) * side).clip(0, 1)
    sim = simulate(O[pick], H[pick], L[pick], c, side, S, T)
    rank = keys["rank"].to_numpy()[pick]
    net = sim["gross"] - cost_frac(A["year"], rank, sim["gross"])
    return net.reshape(-1, DRAWS).mean(1)


# ------------------------------------------------------------------------------------------------------------------- the read

def boot_p(values: np.ndarray, days: np.ndarray, rng: np.random.Generator, draws: int = BOOT) -> float:
    """One-sided block-bootstrap p-value that the mean is above 0: whole days resampled with replacement; the share of resampled means
    at or under 0 ((count + 1) / (draws + 1))."""
    if len(values) == 0:
        return float("nan")
    df = pd.DataFrame({"d": days, "v": values}).groupby("d")["v"].agg(["sum", "count"])
    s, c = df["sum"].to_numpy(), df["count"].to_numpy()
    idx = rng.integers(0, len(s), size=(draws, len(s)))
    means = s[idx].sum(1) / c[idx].sum(1)
    return float(((means <= 0).sum() + 1) / (draws + 1))


def describe(t: pd.DataFrame) -> dict:
    if t.empty:
        return {"trades": 0}
    t = t.sort_values(["date", "symbol"])
    lose = (t["net"] <= 0).to_numpy()
    streak = best = 0
    for x in lose:
        streak = streak + 1 if x else 0
        best = max(best, streak)
    day = t.groupby("date")["net"].sum()
    month = t.groupby(t["date"].dt.to_period("M"))["net"].sum()
    wins, losses = t[t["net"] > 0]["net"], t[t["net"] <= 0]["net"]
    worst_day = day.idxmin()
    wd = t[t["date"] == worst_day]
    return {"trades": int(len(t)), "mean_net_pct": round(100 * t["net"].mean(), 4), "win_rate": round(float((t["net"] > 0).mean()), 3),
            "avg_win_pct": round(100 * wins.mean(), 3) if len(wins) else None, "avg_loss_pct": round(100 * losses.mean(), 3) if len(losses) else None,
            "longest_losing_streak": int(best), "worst_day": str(worst_day.date()), "worst_day_rs_per_lakh_each": round(float(day.min()) * NOTIONAL, 0),
            "worst_day_trades": int(len(wd)), "worst_month": str(month.idxmin()), "worst_month_rs_per_lakh_each": round(float(month.min()) * NOTIONAL, 0),
            "stopped_share": round(float((t["how"] == "stop").mean()), 3), "target_share": round(float((t["how"] == "target").mean()), 3),
            "stop_slippage_mean_pct": round(100 * float(t["stop_slip"].mean()), 4) if t["stop_slip"].notna().any() else None,
            "stop_slippage_worst_pct": round(100 * float(t["stop_slip"].min()), 3) if t["stop_slip"].notna().any() else None,
            # for Madhav's sizing question (a description, never a rule): taking every signal of the worst day with equal positions, the
            # largest position (share of the book) that keeps that day's loss inside the 5% day line
            "size_inside_5pct_on_worst_day": round(0.05 / abs(float(wd["net"].sum())), 4) if wd["net"].sum() < 0 else None,
            "short_trades": int((t["side"] < 0).sum()), "buy_trades": int((t["side"] > 0).sum())}


def context() -> pd.DataFrame:
    """Per date: the Nifty's trend state as SP1 reads it (the previous close against its 50- and 200-day averages) and India VIX's
    previous close."""
    d = pd.read_parquet(paths.data_dir() / "silver/kite_index/day/day.parquet", columns=["index_name", "date", "close"])
    d["date"] = pd.to_datetime(d["date"])
    n = d[d["index_name"] == "NIFTY 50"].sort_values("date").set_index("date")["close"]
    v = d[d["index_name"] == "INDIA VIX"].sort_values("date").set_index("date")["close"]
    s50, s200 = n.rolling(50).mean(), n.rolling(200).mean()
    tr = pd.Series(np.where((n > s50) & (n > s200), "up", np.where((n < s50) & (n < s200), "down", "mixed")), index=n.index)
    tr[s200.isna()] = "missing"
    out = pd.DataFrame({"trend": tr.shift(1), "vix_prev": v.reindex(n.index).ffill().shift(1)})
    return out


def run() -> dict:
    t0 = dt.datetime.now()
    ca = ca_days()
    ctx = context()
    rng_y = np.random.default_rng(SEED)
    per_variant: dict[str, list] = {vname(v): [] for v in variants()}
    coverage, ambiguous = {}, {}
    for y in YEARS:
        A = year_arrays(y, ca)
        coverage[y] = {"stocks": int(A["keys"]["symbol"].nunique()), "stock_days": int(len(A["keys"])), "sessions": int(A["keys"]["date"].nunique())}
        for v in variants():
            s = signals(A, v)
            s["yard"] = yardstick(A, v, s, rng_y)
            s["year"] = y
            ambiguous[f"{y} {vname(v)}"] = s.attrs.get("ambiguous", 0)
            per_variant[vname(v)].append(s.drop(columns=["row"]))
        print(f"{y}: {coverage[y]} ({(dt.datetime.now() - t0).seconds}s)", flush=True)
    allv = {k: pd.concat(x, ignore_index=True) for k, x in per_variant.items()}
    for k in allv:
        allv[k] = allv[k].merge(ctx, left_on="date", right_index=True, how="left")
    build = {k: v[v["year"].isin(BUILD)] for k, v in allv.items()}
    table = {k: {"trades": int(len(b)), "mean_net_pct": round(100 * b["net"].mean(), 4) if len(b) else None,
                 "yard_mean_pct": round(100 * b["yard"].mean(), 4) if len(b) else None} for k, b in build.items()}
    eligible = {k: r for k, r in table.items() if r["trades"] >= 300}
    chosen = max(eligible, key=lambda k: eligible[k]["mean_net_pct"]) if eligible else None
    res = {"study": "OHL1", "registration": "india/registrations/ohl1_v1.md", "cost_model": costs.COST_MODEL, "years": [min(YEARS), max(YEARS)],
           "coverage_by_year": coverage, "build_years": [min(BUILD), max(BUILD)], "check_years": [min(CHECK), max(CHECK)],
           "build_table": table, "chosen": chosen, "ambiguous_both_ways_total": int(sum(ambiguous.values())),
           "fo_ban_days": "not counted: no F&O ban list is on file for 2015-2023", "made_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
    if chosen:
        rng = np.random.default_rng(SEED)
        c = allv[chosen][allv[chosen]["year"].isin(CHECK)].copy()
        vix_cut = allv[chosen][allv[chosen]["year"].isin(BUILD)]["vix_prev"].quantile([1 / 3, 2 / 3]).to_list()
        c["vix_band"] = np.where(c["vix_prev"] <= vix_cut[0], "low", np.where(c["vix_prev"] <= vix_cut[1], "mid", "high"))
        diff = (c["net"] - c["yard"]).to_numpy()
        days = c["date"].to_numpy()
        by_year = {int(y): round(100 * g["net"].mean(), 4) for y, g in c.groupby("year")}
        p1, p2 = boot_p(c["net"].to_numpy(), days, rng), boot_p(diff, days, rng)
        marks = {"1_mean_above_0_p_under_0.05": bool(c["net"].mean() > 0 and p1 < 0.05),
                 "2_beats_random_p_under_0.05": bool(diff.mean() > 0 and p2 < 0.05),
                 "3_positive_in_3_of_4_years": bool(sum(1 for x in by_year.values() if x > 0) >= 3),
                 "4_at_least_200_trades": bool(len(c) >= 200)}
        res["check"] = {**describe(c), "p_mean": round(p1, 4), "yard_mean_pct": round(100 * float(c["yard"].mean()), 4),
                        "diff_vs_random_pct": round(100 * float(diff.mean()), 4), "p_vs_random": round(p2, 4), "by_year_mean_net_pct": by_year,
                        "by_trend": {k: describe(g) for k, g in c.groupby("trend")}, "vix_cutoffs_build": [round(x, 2) for x in vix_cut],
                        "by_vix_band": {k: describe(g) for k, g in c.groupby("vix_band")}}
        res["pass_marks"] = marks
        res["verdict"] = "PASS" if all(marks.values()) else "FAIL"
    else:
        res["verdict"] = "FAIL"
        res["why"] = "no variant reached 300 trades in the build years"
    res["seconds"] = (dt.datetime.now() - t0).seconds
    return res


def markdown(r: dict) -> str:
    L = [f"# OHL1 results: Madhav's open-high / open-low setup (flag 389), {r['made_at'][:10]}", "",
         "Run exactly as registered on 7 Dec (`india/registrations/ohl1_v1.md`) before any outcome was computed; research years 2015-2023 only, "
         f"cost model {r['cost_model']}. **What a result can do:** a pass earns a 20-40 session paper line, never a live rule; a fail changes nothing.", "",
         f"## Verdict: **{r['verdict']}**", ""]
    ch = r.get("check") or {}
    if r.get("chosen"):
        L += [f"The one variant chosen on the build years 2015-2019 (highest mean net per trade with at least 300 trades): **{r['chosen']}**.", "",
              "| Pass mark (check years 2020-2023) | Result |", "|---|---|"]
        pm = r["pass_marks"]
        L += [f"| 1. Mean net per trade above 0, p under 0.05 | {ch['mean_net_pct']:+.3f}% a trade, p {ch['p_mean']}: {'yes' if pm['1_mean_above_0_p_under_0.05'] else 'no'} |",
              f"| 2. Beats 20 random F&O stocks, p under 0.05 | {ch['diff_vs_random_pct']:+.3f}% a trade over random ({ch['yard_mean_pct']:+.3f}%), p {ch['p_vs_random']}: {'yes' if pm['2_beats_random_p_under_0.05'] else 'no'} |",
              f"| 3. Positive in 3 of 4 years | {', '.join(f'{y} {v:+.3f}%' for y, v in ch['by_year_mean_net_pct'].items())}: {'yes' if pm['3_positive_in_3_of_4_years'] else 'no'} |",
              f"| 4. At least 200 trades | {ch['trades']}: {'yes' if pm['4_at_least_200_trades'] else 'no'} |", "",
              "## Beside it (never part of the pass)", "",
              f"- Win rate {ch['win_rate']:.0%}; average win {ch['avg_win_pct']}%, average loss {ch['avg_loss_pct']}% (after costs); stopped {ch['stopped_share']:.0%}, target {ch['target_share']:.0%}, the rest out at 15:15.",
              f"- Longest losing streak {ch['longest_losing_streak']} trades; worst day {ch['worst_day']} (Rs {ch['worst_day_rs_per_lakh_each']:,.0f} on {ch['worst_day_trades']} positions of Rs 1 lakh); worst month {ch['worst_month']} (Rs {ch['worst_month_rs_per_lakh_each']:,.0f}).",
              f"- Stop slippage: {ch['stop_slippage_mean_pct']}% on average, worst {ch['stop_slippage_worst_pct']}%.",
              f"- Shorts {ch['short_trades']}, buys {ch['buy_trades']}.",
              f"- Sizing (a description, not a rule): taking every signal of the worst day with equal positions, each could be at most {100 * (ch['size_inside_5pct_on_worst_day'] or 0):.1f}% of the book to stay inside the 5% day line.", "",
              "By the Nifty's trend state (SP1's reading):", "", "| Trend | Trades | Mean net | Win rate |", "|---|---|---|---|"]
        L += [f"| {k} | {g['trades']} | {g.get('mean_net_pct', 0):+.3f}% | {g.get('win_rate', 0):.0%} |" for k, g in ch["by_trend"].items()]
        L += ["", f"By India VIX band (build-year terciles {ch['vix_cutoffs_build']}):", "", "| VIX | Trades | Mean net | Win rate |", "|---|---|---|---|"]
        L += [f"| {k} | {g['trades']} | {g.get('mean_net_pct', 0):+.3f}% | {g.get('win_rate', 0):.0%} |" for k, g in ch["by_vix_band"].items()]
    L += ["", "## All 30 variants on the build years (so the choice is visible)", "", "| Variant | Trades | Mean net | Random |", "|---|---|---|---|"]
    L += [f"| {k} | {v['trades']} | {v['mean_net_pct'] if v['mean_net_pct'] is not None else '-'}% | {v['yard_mean_pct'] if v['yard_mean_pct'] is not None else '-'}% |"
          for k, v in r["build_table"].items()]
    L += ["", "## Data and limits", "", "Coverage (F&O stocks with 5-minute bars, after corporate-action days are dropped): " +
          "; ".join(f"{y} {c['stocks']} stocks, {c['stock_days']} stock-days" for y, c in r["coverage_by_year"].items()) + ".",
          f"Stock-days open-high and open-low at once (not traded): {r['ambiguous_both_ways_total']} across all variants. F&O ban days: {r['fo_ban_days']}.",
          "5-minute bars cannot tell where in a bar a level first broke: a bar touching stop and target counts as stopped (the cautious reading). "
          "Shorting cash intraday (MIS) is assumed possible. Costs are india/costs.py estimates (spread and slippage are not observed).", ""]
    return "\n".join(L)


if __name__ == "__main__":
    if (sys.argv[1:] or [""])[0] == "run":
        out = run()
        (REG / "ohl1_results_v1.json").write_text(json.dumps(out, indent=1, default=str))
        (REG / "ohl1_results_v1.md").write_text(markdown(out))
        print(out["verdict"], out.get("chosen"), out.get("seconds"), "s")
