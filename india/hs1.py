"""HS1: what actually tells us a holding will lag or lead, and what should replace a cut? (design frozen 27 Nov 2026 as
registrations/hs1_v1.md, sha256 a92000f5...; Madhav's yes in the app 26 Nov 22:31, open-list flag 292).

Research only: reads the unsealed years (prices to 2023-12-29) and changes no rule, book, pin or gate.

Part A. Each sample date, the 250 most-traded stocks (u_liq_in top250, point in time, delisted names as the lake holds them) are ranked
on each measure. The row's figure is the strongest fifth's return minus the weakest fifth's over the next 20 / 60 sessions, each beyond
the Nifty 500 index. Samples: every month-end for 20 sessions, every quarter-end for 60 (so the 60-session windows never overlap). Look
2005-2014 (dev), check 2015-2023 (val); 2003-2004 only builds the averages.

  outlook   the grade's outlook part: allocator.rate_holding's trend + regime + volatility + liquidity parts (the real code). On history the
            full grade ranks exactly as its outlook part, because the result on what was paid and the size in an account do not exist for
            the whole market; the full-grade control is therefore the outlook row itself (said in the results).
  rs60 / rs120          the return over 60 / 120 sessions minus the Nifty 500's
  ind60 / ind120        the return over 60 / 120 sessions minus the equal-weight mean of the liquid 250 in the same industry (today's labels)
  offhigh               the close against its 250-session high (closer to the high = stronger)
  d50 / d200            the close against its 50- / 200-session average
  calm                  minus the 60-session volatility (calmer = "stronger")
  results               the day move beyond the Nifty on the latest results day in the last 130 sessions (NC1's dictionary; 2010 on)
  random                a random number per stock and date (seed 292): the control

Part B. Each quarter-end, each ranker buys its top pick at the next session's open and holds 60 sessions, out at the first close at or
under 7% below entry (the book's stop), 0.5% round-trip cost; against the Nifty 50 index over the same window with 0.1% cost (the index
fund). Rankers: current (managed-v3's filters, the calm cut and calm + strength ranks), strength (the same hard filters, rs120 only),
calm (the same hard filters, the calmest), and bestA (the best passing Part A measure, only if one passes).

  python -m india.hs1 run      the registered rows into the ledger, registrations/hs1_results_v1.md and .json
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from india import paths

SPEC = Path(__file__).parent / "registrations" / "hs1_v1.md"
SPEC_SHA = "a92000f567ae59ffe5e24acac010e6fa6f351f07a415dfe94c5d5e80ec52a055"
RESULTS_MD = Path(__file__).parent / "registrations" / "hs1_results_v1.md"
RESULTS_JSON = Path(__file__).parent / "registrations" / "hs1_results_v1.json"
FIRST, SPLIT, LAST = pd.Timestamp("2005-01-01"), 2015, pd.Timestamp("2023-12-29")
MEASURES = ("outlook", "rs60", "rs120", "ind60", "ind120", "offhigh", "d50", "d200", "calm", "results", "random")
HORIZONS = (20, 60)
RANKERS = ("current", "strength", "calm", "bestA")
COST_RT, FUND_COST, STOP = 0.005, 0.001, 0.07
SEED = 292
TMP = Path.home() / "ananta_runs" / "prelive" / "duckdb_tmp"


def _con():
    import duckdb

    TMP.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET temp_directory='{TMP}'")
    con.execute("SET max_temp_directory_size='8GB'")
    con.execute("SET memory_limit='3GB'")
    con.execute("SET threads=2")
    return con


def variants() -> list[str]:
    return [f"A|{m}|{h}" for m in MEASURES for h in HORIZONS] + [f"B|{r}" for r in RANKERS]


# ---------------------------------------------------------------------------------------------------------------------------- data

def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Daily rows for every stock that was ever in the liquid 250 from 2004, with the measures' inputs; and the index table."""
    d = paths.data_dir()
    c = _con()
    px = c.execute(f"""
        with liq as (select distinct sid from read_parquet('{d}/gold/universe/u_liq_in.parquet') where top250 and date >= '2004-06-01' and date <= '{LAST.date()}')
        select b.date, b.sid, b.o, b.c from read_parquet('{d}/gold/bars/adj_daily.parquet') b join liq using (sid)
        where b.date >= '2003-01-01' and b.date <= '{LAST.date()}' order by b.sid, b.date""").df()
    uni = c.execute(f"""select date, sid, symbol, med60, rank, top250 from read_parquet('{d}/gold/universe/u_liq_in.parquet')
                        where date >= '2004-06-01' and date <= '{LAST.date()}'""").df()
    fe = c.execute(f"""select date, sid, atr_pct from read_parquet('{d}/gold/features/daily.parquet')
                       where date >= '2004-06-01' and date <= '{LAST.date()}'""").df()
    ix = c.execute(f"""select date, index_name, close from read_parquet('{d}/silver/kite_index/day/day.parquet')
                       where index_name in ('NIFTY 50', 'NIFTY 500') and date <= '{LAST.date()}' order by date""").df()
    for t in (px, uni, fe, ix):
        t["date"] = pd.to_datetime(t["date"])
    px = px.sort_values(["sid", "date"]).reset_index(drop=True)
    g = px.groupby("sid")["c"]
    px["ret1"] = g.pct_change()
    px["sma20"] = g.transform(lambda s: s.rolling(20).mean())
    px["sma50"] = g.transform(lambda s: s.rolling(50).mean())
    px["sma200"] = g.transform(lambda s: s.rolling(200).mean())
    px["hi250"] = g.transform(lambda s: s.rolling(250, min_periods=200).max())
    px["vol60"] = px.groupby("sid")["ret1"].transform(lambda s: s.rolling(60).std() * math.sqrt(250))
    for n in (20, 60, 120):
        px[f"ret_{n}"] = g.transform(lambda s, n=n: s / s.shift(n) - 1)
    for h in HORIZONS:
        px[f"fwd_{h}"] = g.transform(lambda s, h=h: s.shift(-h) / s - 1)
    delta = g.diff()
    up, dn = delta.clip(lower=0), -delta.clip(upper=0)
    au = up.groupby(px["sid"]).transform(lambda s: s.ewm(alpha=1 / 14, adjust=False).mean())
    ad = dn.groupby(px["sid"]).transform(lambda s: s.ewm(alpha=1 / 14, adjust=False).mean())
    px["rsi14"] = np.where(ad > 0, 100 - 100 / (1 + au / ad.replace(0, np.nan)), 100.0)
    px = px.merge(uni, on=["date", "sid"], how="left").merge(fe, on=["date", "sid"], how="left")
    return px, ix


def index_table(ix: pd.DataFrame) -> pd.DataFrame:
    n50 = ix[ix["index_name"] == "NIFTY 50"].set_index("date")["close"].sort_index()
    n500 = ix[ix["index_name"] == "NIFTY 500"].set_index("date")["close"].sort_index()
    r = pd.DataFrame({"n50": n50, "n500": n500})
    r["sma50"], r["sma200"] = r["n50"].rolling(50).mean(), r["n50"].rolling(200).mean()
    r["trend"] = np.where((r["n50"] > r["sma50"]) & (r["n50"] > r["sma200"]), "above_both",
                          np.where((r["n50"] < r["sma50"]) & (r["n50"] < r["sma200"]), "below_both", "mixed"))
    for n in (60, 120):
        r[f"n500_ret_{n}"] = r["n500"] / r["n500"].shift(n) - 1
    for h in HORIZONS:
        r[f"n500_fwd_{h}"] = r["n500"].shift(-h) / r["n500"] - 1
    return r


def sample_dates(sessions: pd.DatetimeIndex, every: str) -> list[pd.Timestamp]:
    """The last session of each month ('M') or quarter ('Q') from FIRST, while a forward window can still close by LAST."""
    s = pd.Series(sessions[(sessions >= FIRST) & (sessions <= LAST)])
    key = s.dt.to_period(every)
    return list(s.groupby(key).max())


def results_reaction(days: list, sessions: np.ndarray) -> pd.DataFrame:
    """(date, sid) -> the day move beyond the Nifty on the latest results day in the 130 sessions to `date` (NC1's data, 2010 on)."""
    from india import nc1

    a = nc1.announcements()
    d = nc1.part_a(a)
    r = d[d["day_kinds"].apply(lambda k: "results" in k)][["date", "sid", "day_ret"]].dropna()
    r["date"] = pd.to_datetime(r["date"])
    out = []
    pos = {pd.Timestamp(x): i for i, x in enumerate(np.sort(sessions))}
    r["i"] = r["date"].map(pos)
    r = r.dropna(subset=["i"])
    for day in days:
        i = pos[pd.Timestamp(day)]
        w = r[(r["i"] <= i) & (r["i"] > i - 130)]
        last = w.sort_values("i").groupby("sid").tail(1)[["sid", "day_ret"]]
        last["date"] = day
        out.append(last)
    return pd.concat(out, ignore_index=True).rename(columns={"day_ret": "results"}) if out else pd.DataFrame(columns=["date", "sid", "results"])


def measures(px: pd.DataFrame, it: pd.DataFrame, dates: list[pd.Timestamp], sectors: dict, with_results: bool = True) -> pd.DataFrame:
    """One row per liquid-250 stock and sample date with every measure, the forward returns beyond the Nifty 500 and the market state."""
    from india import allocator

    x = px[px["date"].isin(dates) & (px["top250"] == True)].copy()  # noqa: E712
    x = x.merge(it[["trend", "n500_ret_60", "n500_ret_120", "n500_fwd_20", "n500_fwd_60"]], left_on="date", right_index=True, how="left")
    for h in HORIZONS:
        x[f"ex_{h}"] = x[f"fwd_{h}"] - x[f"n500_fwd_{h}"]
    rule = allocator.rule()
    keys = ("trend", "regime", "volatility", "liquidity")
    outlook = []
    for r in x.itertuples(index=False):
        h = {"tradingsymbol": r.symbol, "last_price": r.c, "average_price": r.c, "quantity": 1, "pnl": 0}
        row = {"dist_sma20": r.c / r.sma20 - 1 if r.sma20 else None, "dist_sma200": r.c / r.sma200 - 1 if r.sma200 else None,
               "rsi14": r.rsi14, "atr_pct": r.atr_pct, "liq_rank": r.rank}
        p = allocator.rate_holding(h, 0.05, row, r.trend, rule)["parts"]
        outlook.append(sum(float(p.get(k) or 0) for k in keys))
    x["outlook"] = outlook
    x["rs60"], x["rs120"] = x["ret_60"] - x["n500_ret_60"], x["ret_120"] - x["n500_ret_120"]
    x["industry"] = x["symbol"].map(sectors)
    for n in (60, 120):
        m = x.groupby(["date", "industry"])[f"ret_{n}"].transform("mean")
        x[f"ind{n}"] = np.where(x["industry"].notna(), x[f"ret_{n}"] - m, np.nan)
    x["offhigh"] = x["c"] / x["hi250"] - 1
    x["d50"], x["d200"] = x["c"] / x["sma50"] - 1, x["c"] / x["sma200"] - 1
    x["calm"] = -x["vol60"]
    x["random"] = np.random.default_rng(SEED).random(len(x))
    if with_results:
        x = x.merge(results_reaction(sorted(x["date"].unique()), px["date"].unique()), on=["date", "sid"], how="left")
    else:
        x["results"] = np.nan
    return x


# ---------------------------------------------------------------------------------------------------------------------------- part A

def spreads(x: pd.DataFrame, measure: str, h: int, min_names: int = 50) -> pd.DataFrame:
    """Per sample date: the strongest fifth's mean excess return minus the weakest fifth's, and the market state."""
    out = []
    for day, g in x.dropna(subset=[measure, f"ex_{h}"]).groupby("date"):
        if len(g) < min_names:
            continue
        r = g[measure].rank(pct=True, method="first")
        strong, weak = g.loc[r > 0.8, f"ex_{h}"], g.loc[r <= 0.2, f"ex_{h}"]
        out.append({"date": day, "spread": float(strong.mean() - weak.mean()), "strong": float(strong.mean()), "weak": float(weak.mean()),
                    "n": int(len(g)), "trend": g["trend"].iloc[0]})
    return pd.DataFrame(out)


def stat(v: pd.Series) -> tuple[float, float, int]:
    v = v.dropna()
    if len(v) < 3:
        return float("nan"), float("nan"), int(len(v))
    se = v.std(ddof=1) / math.sqrt(len(v))
    return float(v.mean()), (float(v.mean() / se) if se else float("nan")), int(len(v))


def split_stats(s: pd.DataFrame, col: str = "spread") -> tuple[tuple, tuple]:
    if not len(s):
        return (float("nan"), float("nan"), 0), (float("nan"), float("nan"), 0)
    yr = s["date"].dt.year
    return stat(s.loc[yr < SPLIT, col]), stat(s.loc[yr >= SPLIT, col])


def by_state(s: pd.DataFrame, col: str = "spread") -> dict:
    return {t: {"mean": float(g[col].mean()), "n": int(len(g))} for t, g in s.groupby("trend")} if len(s) else {}


# ---------------------------------------------------------------------------------------------------------------------------- part B

def hard_filters(g: pd.DataFrame, c: dict) -> pd.DataFrame:
    """managed-v3's hard filters (india/managed.candidates), computed on history."""
    ok = (g["c"] > g["sma50"]) & (g["c"] > g["sma200"]) & (g["rsi14"] < c["max_rsi14"]) & (g["c"] / g["sma50"] - 1 <= c["max_dist_sma50_pct"] / 100)
    ok &= (g["ret_20"] <= c["max_ret_20_pct"] / 100) & (g["offhigh"] > -0.40) & (g["c"] >= c["min_price_inr"]) & (g["med60"].fillna(0) >= c["min_turnover_cr"] * 1e7)
    return g[ok]


def pick(g: pd.DataFrame, ranker: str, c: dict, best: str | None = None) -> str | None:
    f = hard_filters(g.dropna(subset=["vol60", "rs120"]), c)
    if not len(f):
        return None
    if ranker == "current":
        if len(f) >= 4:
            f = f[f["vol60"] <= f["vol60"].median()]
        score = f["vol60"].rank() + (-f["rs120"]).rank()
        return f.loc[score.idxmin(), "sid"]
    if ranker == "strength":
        return f.loc[f["rs120"].idxmax(), "sid"]
    if ranker == "calm":
        return f.loc[f["vol60"].idxmin(), "sid"]
    if ranker == "bestA" and best:
        f = f.dropna(subset=[best])
        return f.loc[f[best].idxmax(), "sid"] if len(f) else None
    return None


def hold(path: pd.DataFrame, n50: pd.Series, stop: float = STOP, days: int = 60) -> dict | None:
    """path: the stock's rows from the session after the sample date (o, c, date). Entry at the first open; out at the first close at or
    under (1 - stop) x entry, else the close of session `days`. Returns the trade and the Nifty 50 over the same window."""
    path = path.head(days)
    if len(path) < days or not path["o"].iloc[0] or path["o"].iloc[0] != path["o"].iloc[0]:
        return None
    entry = float(path["o"].iloc[0])
    hit = path.index[path["c"] <= entry * (1 - stop)]
    exit_row = path.loc[hit[0]] if len(hit) else path.iloc[-1]
    ret = float(exit_row["c"]) / entry - 1 - COST_RT
    d0, d1 = path["date"].iloc[0], exit_row["date"]
    prev = n50[n50.index < d0]
    if not len(prev) or d1 not in n50.index:
        return None
    idx = float(n50.loc[d1]) / float(prev.iloc[-1]) - 1 - FUND_COST
    return {"entry_day": d0, "exit_day": d1, "ret": ret, "index": idx, "excess": ret - idx, "stopped": bool(len(hit))}


def part_b(px: pd.DataFrame, x: pd.DataFrame, it: pd.DataFrame, c: dict, best: str | None) -> dict[str, pd.DataFrame]:
    byid = {sid: g.reset_index(drop=True) for sid, g in px[["sid", "date", "o", "c"]].groupby("sid")}
    out = {}
    for ranker in RANKERS:
        if ranker == "bestA" and not best:
            continue
        rows = []
        for day, g in x.groupby("date"):
            sid = pick(g, ranker, c, best)
            if sid is None:
                continue
            p = byid[sid]
            t = hold(p[p["date"] > day], it["n50"].dropna())
            if t:
                rows.append({"date": day, "sid": sid, "symbol": g.loc[g["sid"] == sid, "symbol"].iloc[0], "trend": g["trend"].iloc[0], **t})
        out[ranker] = pd.DataFrame(rows)
    return out


def main(argv: list[str]) -> None:
    if len(argv) > 1 and argv[1] == "run":
        from india import hs1_run
        hs1_run.run()
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
