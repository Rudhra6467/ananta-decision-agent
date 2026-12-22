"""The regime map v1 (flag 390), run as written in india/registrations/regime_map_v1.md (committed 606731c0 before any result).
Reporting only: nothing here changes a book, rule, size, gate or call. Research years only: every read is cut at 2023-12-31.

  cd ~/code/ananta-records && PYTHONPATH=. ~/ananta_venvs/lake/bin/python ~/ananta_runs/regime_map/regime_map.py OUT_DIR
"""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from india import costs, ohl1, paths

END = pd.Timestamp("2023-12-31")
G = paths.gold() / "studies"
SEED, BOOT, BLOCK, MIN_DAYS = 7, 2000, 20, 40
VIX_CUTS, BR_CUTS = (15.5, 20.0), (0.49, 0.76)
SLOT = 12_000.0
TRENDS, VIXB, BREADTH = ("up", "mixed", "down"), ("low", "mid", "high", "no VIX on file"), ("strong", "middle", "weak")
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / "ananta_runs/regime_map")
LOG = []


def log(*a):
    s = " ".join(str(x) for x in a)
    LOG.append(s)
    print(s, flush=True)


def read_cut(f, columns, col="date", **kw):
    """Read with the date filter at the file, so no 2024+ row is loaded."""
    for hi in (END, END.date(), END.strftime("%Y-%m-%d")):
        try:
            d = pd.read_parquet(f, columns=columns, filters=[(col, "<=", hi)] + kw.get("extra", []))
            d[col] = pd.to_datetime(d[col])
            return d[d[col] <= END]
        except Exception as e:  # the filter's type must match the column's
            err = e
    raise err


# ------------------------------------------------------------------ the states
def states() -> pd.DataFrame:
    d = read_cut(paths.data_dir() / "silver/kite_index/day/day.parquet", ["index_name", "date", "close"])
    n = d[d["index_name"] == "NIFTY 50"].drop_duplicates("date").set_index("date")["close"].sort_index()
    v = d[d["index_name"] == "INDIA VIX"].drop_duplicates("date").set_index("date")["close"].sort_index()
    s50, s200 = n.rolling(50).mean(), n.rolling(200).mean()
    tr = pd.Series(np.where((n > s50) & (n > s200), "up", np.where((n < s50) & (n < s200), "down", "mixed")), index=n.index)
    tr[s200.isna()] = None
    vx = v.reindex(n.index)
    vb = pd.Series(np.where(vx < VIX_CUTS[0], "low", np.where(vx <= VIX_CUTS[1], "mid", "high")), index=n.index)
    vb[vx.isna()] = None
    vb[(n.index < v.index.min())] = "no VIX on file"
    f = read_cut(paths.gold() / "features" / "daily.parquet", ["date", "liq_rank", "dist_sma200"])
    f = f[(f["liq_rank"] <= 250) & f["dist_sma200"].notna()]
    g = f.groupby("date")["dist_sma200"]
    br = g.apply(lambda s: float((s > 0).mean()))[g.size() >= 100].reindex(n.index)
    bb = pd.Series(np.where(br < BR_CUTS[0], "weak", np.where(br <= BR_CUTS[1], "middle", "strong")), index=n.index)
    bb[br.isna()] = None
    st = pd.DataFrame({"trend": tr, "vix": vb, "breadth": bb, "vix_close": vx, "breadth_share": br})
    st["state"] = st["trend"] + " | " + st["vix"] + " | " + st["breadth"]
    st.loc[st[["trend", "vix", "breadth"]].isna().any(axis=1), "state"] = None
    st = st.reset_index().rename(columns={"index": "date"})
    log("states: Nifty sessions", len(st), "with a state", int(st["state"].notna().sum()), "first", st.loc[st["state"].notna(), "date"].min().date())
    return st


def attach(day: pd.DataFrame, st: pd.DataFrame, before: bool) -> pd.DataFrame:
    """The state at the last close before the line acts: strictly before the day (intraday lines) or the signal day's own close."""
    day = day.copy()
    day["date"] = pd.to_datetime(day["date"]).astype("datetime64[ns]")
    day = day.sort_values("date")
    s = st[["date", "state", "trend", "vix", "breadth"]].sort_values("date").rename(columns={"date": "state_date"})
    s["state_date"] = s["state_date"].astype("datetime64[ns]")
    m = pd.merge_asof(day, s, left_on="date", right_on="state_date", allow_exact_matches=not before)
    return m


# ------------------------------------------------------------------ the lines
def sp1_lines() -> dict:
    pt = read_cut(G / "SP1_policy_trades.parquet", ["date", "index", "net_bps"])
    oc = read_cut(G / "SP1_outcomes.parquet", ["date", "index", "net_bps"])
    out = {}
    for ix, name in (("NIFTY", "SP1 options line: Nifty"), ("BANKNIFTY", "SP1 options line: Bank Nifty")):
        a = pt[pt["index"] == ix].groupby("date")["net_bps"].agg(["mean", "size"])
        r = oc[oc["index"] == ix].groupby("date")["net_bps"].mean()
        d = pd.DataFrame({"line": a["mean"], "trades": a["size"], "random": r.reindex(a.index)}).dropna(subset=["line", "random"]).reset_index()
        log(name, "days traded", len(a), "with random", len(d), "days with 2+ trades", int((a["size"] > 1).sum()))
        out[name] = {"days": d, "unit": "bp of the index per trade, after futures costs", "years": "2017-2023", "before": True, "scale": 1.0}
    return out


def practice_lines() -> dict:
    c = pd.read_parquet(G / "SP3_candidates.parquet", columns=["cand_id", "sid", "family", "signal_date", "entry_date", "liq_rank", "status", "late"])
    c = c[(c["signal_date"] <= END) & c["family"].isin(["BRK", "PULL", "REV", "ANY"])]
    n0 = len(c)
    c = c[(c["status"] == "OK") & ~c["late"]]
    o = pd.read_parquet(G / "SP3_outcomes.parquet", columns=["cand_id", "action", "gross", "exit_date"], filters=[("action", "==", "hold_20d")])
    t = c.merge(o[["cand_id", "gross"]], on="cand_id", how="inner")
    log("SP3 rows BRK/PULL/REV/ANY", n0, "OK and not late", len(c), "with hold_20d outcome", len(t), "gross median abs", round(float(t["gross"].abs().median()), 4))
    fee = {}
    for d in t["entry_date"].dt.date.unique():
        fee[d] = (costs.cost("delivery", "buy", SLOT, year=d.year, when=d) + costs.cost("delivery", "sell", SLOT, year=d.year, when=d)) / SLOT
    t["cost"] = t["entry_date"].dt.date.map(fee) + 2 * t["liq_rank"].map(lambda r: costs.half_spread_bps(int(r))) / 1e4
    t["net"] = t["gross"] - t["cost"]
    log("SP3 mean cost a trade (fraction)", round(float(t["cost"].mean()), 5))
    rnd = t[t["family"] == "ANY"].groupby("signal_date")["net"].mean()
    out = {}
    for fam, name in (("BRK", "Practice book: breakouts"), ("PULL", "Practice book: pullbacks"), ("REV", "Practice book: reversals")):
        a = t[t["family"] == fam].groupby("signal_date")["net"].agg(["mean", "size"])
        d = pd.DataFrame({"line": a["mean"], "trades": a["size"], "random": rnd.reindex(a.index)}).dropna().reset_index().rename(columns={"signal_date": "date"})
        d[["line", "random"]] *= 100.0
        log(name, "signal days", len(a), "with random", len(d))
        out[name] = {"days": d, "unit": "% a trade over up to 20 sessions (2 ATR stop), after fees and spread", "years": "2005-2023", "before": False, "scale": 1.0}
    return out


def ohl1_line() -> dict:
    v = {"band": 0.0005, "check": "10:15", "target": ("R", 1.5)}
    ca = ohl1.ca_days()
    rng = np.random.default_rng(SEED)
    rows = []
    for y in ohl1.YEARS:
        A = ohl1.year_arrays(y, ca)
        s = ohl1.signals(A, v)
        s["yard"] = ohl1.yardstick(A, v, s, rng)
        rows.append(s[["date", "net", "yard"]])
        log("OHL1", y, "trades", len(s))
    t = pd.concat(rows, ignore_index=True)
    t["date"] = pd.to_datetime(t["date"])
    log("OHL1 check: mean net % all years", round(100 * t["net"].mean(), 4), "yard", round(100 * t["yard"].mean(), 4))
    a = t.groupby("date").agg(line=("net", "mean"), random=("yard", "mean"), trades=("net", "size")).reset_index()
    a[["line", "random"]] *= 100.0
    return {"OHL1 (open-high / open-low)": {"days": a, "unit": "% a trade, intraday, after costs", "years": "2015-2023", "before": True, "scale": 1.0}}


# ------------------------------------------------------------------ the read
def boot_ge0(x: np.ndarray) -> float:
    """Share of block-bootstrap means at or above 0 ((count + 1) / (draws + 1)); blocks of 20 consecutive values in date order."""
    n = len(x)
    if n == 0:
        return float("nan")
    rng = np.random.default_rng(SEED)
    b = min(BLOCK, n)
    nb = int(np.ceil(n / b))
    starts = rng.integers(0, n - b + 1, size=(BOOT, nb))
    idx = (starts[:, :, None] + np.arange(b)[None, None, :]).reshape(BOOT, -1)[:, :n]
    means = x[idx].mean(1)
    return float(((means >= 0).sum() + 1) / (BOOT + 1))


def cell(d: pd.DataFrame) -> dict:
    d = d.sort_values("date")
    x, r = d["line"].to_numpy(float), d["random"].to_numpy(float)
    diff = x - r
    n = len(d)
    out = {"days": n, "years": int(d["date"].dt.year.nunique()) if n else 0, "trades": int(d["trades"].sum()) if n else 0,
           "line": round(float(x.mean()), 4) if n else None, "random": round(float(r.mean()), 4) if n else None,
           "vs_random": round(float(diff.mean()), 4) if n else None}
    if n == 0:
        out.update({"p_worse": None, "p_losing": None, "band": "too few to say"})
        return out
    p_worse = boot_ge0(diff)       # chance the line is NOT worse than random
    p_losing = boot_ge0(x)         # chance the line is NOT losing
    out["p_worse"], out["p_losing"] = round(p_worse, 4), round(p_losing, 4)
    if n < MIN_DAYS:
        band = "too few to say"
    elif (diff.mean() < 0 and p_worse < 0.05) or (x.mean() < 0 and p_losing < 0.05):
        band = "pause"
    elif diff.mean() >= 0 and x.mean() > 0:
        band = "full size"
    else:
        band = "less"
    out["band"] = band
    out["crossed_worse"] = bool(n >= MIN_DAYS and diff.mean() < 0 and p_worse < 0.05)
    out["crossed_losing"] = bool(n >= MIN_DAYS and x.mean() < 0 and p_losing < 0.05)
    return out


def main():
    t0 = dt.datetime.now()
    st = states()
    lines = {}
    lines.update(sp1_lines())
    lines.update(practice_lines())
    lines.update(ohl1_line())
    allstates = [f"{a} | {b} | {c}" for a in TRENDS for b in VIXB for c in BREADTH]
    res = {"map": "regime_map_v1", "method": "india/registrations/regime_map_v1.md (606731c0)", "made_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
           "cuts": {"vix": VIX_CUTS, "breadth": BR_CUTS}, "state_days": st["state"].value_counts().to_dict(),
           "no_history": {"The managed book": "none in records: the allocator twin starts 22 Oct 2026; HS1 and FP1 study parts of it, not the book"}, "lines": {}}
    for name, L in lines.items():
        m = attach(L["days"], st, L["before"])
        no_state = int(m["state"].isna().sum())
        m = m[m["state"].notna()]
        cells = {"all days": cell(m)}
        for s in allstates:
            cells[s] = cell(m[m["state"] == s])
        for k, col in (("by trend", "trend"), ("by VIX band", "vix"), ("by breadth", "breadth")):
            for val, g in m.groupby(col):
                cells[f"{k}: {val}"] = cell(g)
        res["lines"][name] = {"unit": L["unit"], "years": L["years"], "days_without_state": no_state, "cells": cells}
        log(name, "done", "days", len(m), "no state", no_state, f"{(dt.datetime.now() - t0).seconds}s")
    res["log"] = LOG
    res["seconds"] = (dt.datetime.now() - t0).seconds
    (OUT / "regime_map_results_v1.json").write_text(json.dumps(res, indent=1, default=str))
    log("written", OUT / "regime_map_results_v1.json", res["seconds"], "s")


if __name__ == "__main__":
    main()
