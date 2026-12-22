"""ON1: the overnight bet, which way to express a view, and how many lots as the money grows (design frozen 28 Nov 2026 as
registrations/on1_v1.md, sha256 201ba0a4...; Madhav's yes in chat 27 Nov 22:52, 22:56 and 22:59; open-list flag 309).

Research only: prices to 2023-12-29, the recorder's live prices only to compare the model with real fills. No rule, cap, book, pin, gate or
live-path change. Kite is read only through india/kite.py's margin calculator (a calculation, never an order).

Part A. Each session: the overnight leg (previous close to this open) and the day leg (open to close), for Nifty 50, Nifty Bank, Nifty Fin
Service, Nifty Mid Select (the Midcap Nifty) and the 100 most-traded stocks (u_liq_in top100, point in time: the lake has no F&O membership
history, so the most-traded 100 stand in for the F&O list; corporate-action days left out). Rows per instrument: on_net (the overnight leg
minus a round trip's cost: 6 bp for an index, 30 bp for stocks) and on_vs_day (the overnight leg minus the day leg). Quarter means; look
2005-2014, check 2015-2023.

Part B. SP1's own decisions (gold/studies/SP1_policy_trades.parquet, the frozen line's walk-forward trades) expressed five ways, 1 lot, the
lot of the day: buy (the at-the-money call or put), debit (buy at-the-money, sell one further out), credit (sell the at-the-money option
on the other side, buy one further out), naked (sell the at-the-money option on the other side; reported, never passes) and future (SP1's
own futures result). Entry legs priced on the previous session's smile (the traded IV of each strike, from silver/fo_greeks); exit legs on
the trade day's own smile (so the volatility after a fall is the market's, not held constant). Widths: sz2's narrow widths (Nifty 100,
Bank Nifty 300 points). Half-spread max(Rs 0.5 / 1.0, 0.4% of premium) per leg per side, doubled on a stop exit; dated option fees.
SP1's trades start in 2017, so Part B's look is 2017-2019 and its check 2020-2023 (the design's 2005-2014 / 2015-2023 split cannot apply:
said in the results).

Part C. The same trades, bought option and Part B's best way (chosen on the look years only), sized six ways from Rs 75,000, every rupee
kept in the money; the 5% day limit stops the day, the 22% fall from the peak stops the run; 1,000 reshuffled orders for path risk.

  python -m india.on1 run      the registered rows into the ledger, registrations/on1_results_v1.md and .json
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from india import costs, greeks, paths

SPEC = Path(__file__).parent / "registrations" / "on1_v1.md"
SPEC_SHA = "201ba0a46cba9cb3a1f010c3f0658ddc991bc86e916fd99d57e28f8bf5d0502a"
RESULTS_MD = Path(__file__).parent / "registrations" / "on1_results_v1.md"
RESULTS_JSON = Path(__file__).parent / "registrations" / "on1_results_v1.json"
FIRST, SPLIT, LAST = pd.Timestamp("2005-01-01"), 2015, pd.Timestamp("2023-12-29")
B_SPLIT = 2020
INDICES = {"nifty": "NIFTY 50", "banknifty": "NIFTY BANK", "finnifty": "NIFTY FIN SERVICE", "midcpnifty": "NIFTY MID SELECT"}
INSTR = tuple(INDICES) + ("stocks100",)
COST_IDX, COST_STK = 0.0006, 0.0030
WAYS = ("debit", "credit", "naked", "future")
WIDTH = {"NIFTY": 100, "BANKNIFTY": 300}
HS_FLOOR = {"NIFTY": 0.5, "BANKNIFTY": 1.0}
HS_PCT = 0.004
MONEY, DAY_LIMIT, PAUSE = 75_000.0, 0.05, 0.22
SEED, PATHS = 309, 1000
MIN_PER_YEAR = 365 * 24 * 60
TMP = Path.home() / "ananta_runs" / "prelive" / "duckdb_tmp"


def variants() -> list[str]:
    return [f"A|{i}|{m}" for i in INSTR for m in ("on_net", "on_vs_day")] + [f"B|{w}" for w in WAYS]


def _con():
    import duckdb

    TMP.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"SET temp_directory='{TMP}'")
    con.execute("SET max_temp_directory_size='8GB'")
    con.execute("SET memory_limit='3GB'")
    con.execute("SET threads=2")
    return con


def stat(v: pd.Series) -> tuple[float, float, int]:
    v = v.dropna()
    if len(v) < 3:
        return float("nan"), float("nan"), int(len(v))
    se = v.std(ddof=1) / math.sqrt(len(v))
    return float(v.mean()), (float(v.mean() / se) if se else float("nan")), int(len(v))


def quarter_split(s: pd.DataFrame, col: str, split: int) -> tuple[tuple, tuple]:
    """Quarter means of a daily or per-trade column, then the mean and t over quarters in each period."""
    q = s.groupby(s["date"].dt.to_period("Q"))[col].mean()
    yr = np.array([p.year for p in q.index])
    return stat(q[yr < split]), stat(q[yr >= split])


def by_state(s: pd.DataFrame, col: str) -> dict:
    return {t: {"mean": float(g[col].mean()), "n": int(len(g))} for t, g in s.groupby("trend")} if len(s) else {}


# ------------------------------------------------------------------------------------------------------------------------------- part A

def trend_table() -> pd.DataFrame:
    d = paths.data_dir()
    ix = _con().execute(f"""select date, index_name, open, close from read_parquet('{d}/silver/kite_index/day/day.parquet')
                             where date <= '{LAST.date()}' order by date""").df()
    ix["date"] = pd.to_datetime(ix["date"])
    n50 = ix[ix["index_name"] == "NIFTY 50"].set_index("date")["close"]
    t = pd.DataFrame({"n50": n50, "s50": n50.rolling(50).mean(), "s200": n50.rolling(200).mean()})
    t["trend"] = np.where((t.n50 > t.s50) & (t.n50 > t.s200), "above_both", np.where((t.n50 < t.s50) & (t.n50 < t.s200), "below_both", "mixed"))
    return ix, t[["trend"]]


def legs_index(ix: pd.DataFrame, name: str) -> pd.DataFrame:
    a = ix[ix["index_name"] == name].sort_values("date").copy()
    a["on"] = a["open"] / a["close"].shift(1) - 1
    a["day"] = a["close"] / a["open"] - 1
    a["o2o"] = a["open"].shift(-1) / a["open"] - 1
    a = a[(a["date"] >= FIRST) & (a["open"] > 0)]
    a.loc[a["on"].abs() > 0.2, "on"] = np.nan                      # a broken open (the old files' open = previous close glitches stay in)
    return a[["date", "on", "day", "o2o"]]


def legs_stocks() -> pd.DataFrame:
    d = paths.data_dir()
    c = _con()
    df = c.execute(f"""
        with b as (select sid, date, o, c, lag(c) over (partition by sid order by date) as c_prev from read_parquet('{d}/gold/bars/adj_daily.parquet')
                   where date <= '{LAST.date()}')
        select u.date, u.sid, b.o, b.c, b.c_prev from read_parquet('{d}/gold/universe/u_liq_in.parquet') u join b using (sid, date)
        where u.top100 and u.date >= '{FIRST.date()}' and u.date <= '{LAST.date()}'""").df()
    ca = c.execute(f"select distinct sid, cast(date as date) as date from read_parquet('{d}/gold/ca_flags/ca_flags.parquet')").df()
    df["date"], ca["date"] = pd.to_datetime(df["date"]), pd.to_datetime(ca["date"])
    df = df.merge(ca.assign(ca=True), on=["sid", "date"], how="left")
    df = df[df["ca"].isna() & (df["o"] > 0) & (df["c_prev"] > 0)]
    df["on"], df["day"] = df["o"] / df["c_prev"] - 1, df["c"] / df["o"] - 1
    df.loc[df["on"].abs() > 0.2, "on"] = np.nan
    return df.groupby("date")[["on", "day"]].mean().reset_index()


def part_a(ix: pd.DataFrame, tr: pd.DataFrame) -> dict[str, pd.DataFrame]:
    out = {}
    for k, name in INDICES.items():
        out[k] = legs_index(ix, name).merge(tr, left_on="date", right_index=True, how="left").assign(cost=COST_IDX)
    out["stocks100"] = legs_stocks().merge(tr, left_on="date", right_index=True, how="left").assign(cost=COST_STK)
    for k, a in out.items():
        a["on_net"] = a["on"] - a["cost"]
        a["on_vs_day"] = a["on"] - a["day"]
    return out


# ------------------------------------------------------------------------------------------------------------------------------- part B

def _smile(chain: pd.DataFrame, typ: str):
    x = chain[(chain["opt_type"] == typ) & (chain["volume"] > 0) & chain["iv"].notna() & (chain["iv"] > 0)]
    return x["strike"].to_numpy(float), x["iv"].to_numpy(float)


def _iv(sm, F: float, K: float) -> float:
    ks, ivs = sm
    if len(ks) == 0:
        return float("nan")
    o = np.argsort(ks)
    return float(np.interp(math.log(K / F), np.log(ks[o] / F), ivs[o]))


def _px(F, K, T, iv, call) -> float:
    return max(float(greeks.black76(np.array([F]), np.array([K]), np.array([T]), np.array([max(iv, 0.01)]), np.array([call]))[0][0]), 0.05)


def _t(day, minute: int, expiry) -> float:
    now = dt.datetime.combine(day, dt.time(9, 15)) + dt.timedelta(minutes=int(minute))
    return max((dt.datetime.combine(expiry, dt.time(15, 30)) - now).total_seconds() / 60.0, 1.0) / MIN_PER_YEAR


def structure(way: str, d: int, atm: float, w: float) -> list[tuple[float, int, str]]:
    """[(strike, side, type)]: side +1 bought, -1 sold."""
    same, other = ("CE", "PE") if d > 0 else ("PE", "CE")
    if way == "buy":
        return [(atm, 1, same)]
    if way == "debit":
        return [(atm, 1, same), (atm + d * w, -1, same)]
    if way == "credit":
        return [(atm, -1, other), (atm - d * w, 1, other)]
    if way == "naked":
        return [(atm, -1, other)]
    raise ValueError(way)


def price_trade(r, ch_in: pd.DataFrame, ch_out: pd.DataFrame | None, d_out, m_out: int) -> dict | None:
    """One SP1 trade in every way, rupees per lot after costs; None when a leg has no traded IV."""
    sym, lot, d = r.index, int(r.lot), int(r.dir)
    expiry = pd.Timestamp(r.opt_expiry).date()
    car = float(r.opt_carry)
    atm, w = float(r.opt_K), WIDTH[sym]
    F_in, F_out = float(r.entry) * car, float(r.exit_px) * car
    from india import sp1
    T_in, T_out = _t(r.date, int(sp1.POINT_ENTRY[r.point]), expiry), _t(d_out, m_out, expiry)
    c_in = ch_in[ch_in["expiry"] == expiry]
    c_out = ch_out[ch_out["expiry"] == expiry] if ch_out is not None else None
    sm_in = {t: _smile(c_in, t) for t in ("CE", "PE")}
    sm_out = {t: (_smile(c_out, t) if c_out is not None and len(c_out) else sm_in[t]) for t in ("CE", "PE")}
    out = {}
    for way in ("buy", "debit", "credit", "naked"):
        legs = structure(way, d, atm, w)
        v_in = v_out = hs = fees = 0.0
        ok = True
        for K, side, typ in legs:
            iv_i = _iv(sm_in[typ], F_in, K)
            iv_o = _iv(sm_out[typ], F_out, K)
            if iv_i != iv_i:
                ok = False
                break
            iv_o = iv_o if iv_o == iv_o else iv_i
            p_i, p_o = _px(F_in, K, T_in, iv_i, typ == "CE"), _px(F_out, K, T_out, iv_o, typ == "CE")
            v_in += side * p_i
            v_out += side * p_o
            hs += (max(HS_FLOOR[sym], HS_PCT * p_i) + max(HS_FLOOR[sym], HS_PCT * p_o) * (2.0 if r.stopped else 1.0)) * lot
            fees += costs.cost("options", "buy" if side > 0 else "sell", p_i * lot, r.date.year, when=r.date)
            fees += costs.cost("options", "sell" if side > 0 else "buy", p_o * lot, d_out.year, when=d_out)
        if not ok:
            return None
        net = (v_out - v_in) * lot - hs - fees
        max_loss = (v_in * lot if way in ("buy", "debit") else (w * lot + v_in * lot if way == "credit" else float("nan")))
        out[way] = {"net": net, "premium": abs(v_in) * lot, "max_loss": max_loss}
    out["future"] = {"net": float(r.net_bps) / 1e4 * float(r.entry) * lot, "premium": float("nan"), "max_loss": float("nan")}
    return out


def part_b(log=print) -> pd.DataFrame:
    from india import sp1

    d = paths.data_dir()
    pt = pd.read_parquet(d / "gold/studies/SP1_policy_trades.parquet").dropna(subset=["opt_K", "opt_expiry", "opt_carry"])
    pt["date"] = pd.to_datetime(pt["date"]).dt.date
    pt = pt[pt["date"] <= LAST.date()]
    ch = sp1._chains()
    ch["date"], ch["expiry"] = pd.to_datetime(ch["date"]).dt.date, pd.to_datetime(ch["expiry"]).dt.date
    by = {k: g for k, g in ch.groupby(["symbol", "date"])}
    days = sorted(ch["date"].unique())
    prev = {days[i]: days[i - 1] for i in range(1, len(days))}
    nxt = {days[i]: days[i + 1] for i in range(len(days) - 1)}
    rows, miss = [], 0
    for r in pt.itertuples(index=False):
        p = prev.get(r.date)
        ch_in = by.get((r.index, p))
        if ch_in is None:
            miss += 1
            continue
        if r.next_day:
            d_out, m_out = nxt.get(r.date), 1
        else:
            d_out, m_out = r.date, int(r.exit_min)
        if d_out is None:
            miss += 1
            continue
        res = price_trade(r, ch_in, by.get((r.index, r.date)), d_out, m_out)
        if res is None:
            miss += 1
            continue
        row = {"date": pd.Timestamp(r.date), "index": r.index, "dir": int(r.dir), "exit": r.exit, "next_day": bool(r.next_day), "lot": int(r.lot),
               "entry": float(r.entry), "exit_px": float(r.exit_px), "opt_net_rs_sp1": float(r.opt_net_rs)}
        for way, v in res.items():
            row[f"{way}_net"], row[f"{way}_prem"], row[f"{way}_maxloss"] = v["net"], v["premium"], v["max_loss"]
        rows.append(row)
    log(f"ON1 part B: {len(rows):,} trades priced, {miss:,} without a chain, a traded IV or a next session")
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------------------------------------- part C

def gap99(a: pd.DataFrame) -> float:
    """The 99th-percentile adverse overnight move of an index, from Part A's look years (absolute)."""
    x = a[(a["date"].dt.year < SPLIT)]["on"].abs().dropna()
    return float(x.quantile(0.99))


def gap_loss(row, way: str, g99: float) -> float:
    """A trade's loss per lot on a bad gap night: for a bought option or a debit spread the whole premium or debit; for a credit spread its
    width less the credit; bounded below by Rs 1."""
    if way in ("buy", "debit"):
        return max(float(row[f"{way}_prem"]), 1.0)
    if way == "credit":
        return max(float(row["credit_maxloss"]), 1.0)
    return max(float(row["entry"]) * g99 * float(row["lot"]), 1.0)


RULES = ("one_lot", "share_10", "share_15", "share_20", "risk_2", "risk_5", "risk_vix", "risk_brake", "kelly_q", "kelly_h")


def _lots(rule: str, eq, peak, loss, prem, hot, kelly):
    """Whole lots for every path at once (all arguments arrays of the paths). share_x sizes on the premium or debit (the money put in), the risk
    rules and Kelly on the gap loss; never more lots than the money could lose in full."""
    if rule == "one_lot":
        n = np.ones_like(eq)
    elif rule.startswith("share_"):
        n = np.floor(int(rule.split("_")[1]) / 100 * eq / np.maximum(prem, 1.0))
    elif rule in ("risk_2", "risk_5"):
        n = np.floor(int(rule.split("_")[1]) / 100 * eq / loss)
    elif rule == "risk_vix":
        n = np.floor(0.02 * eq * np.where(hot, 0.5, 1.0) / loss)
    elif rule == "risk_brake":
        n = np.floor(0.02 * eq * np.where(1 - eq / peak >= 0.10, 0.5, 1.0) / loss)
    elif rule in ("kelly_q", "kelly_h"):
        n = np.floor(np.maximum(kelly, 0.0) * (0.25 if rule == "kelly_q" else 0.5) * eq / loss)
    else:
        raise ValueError(rule)
    return np.clip(np.minimum(n, np.floor(eq / loss)), 0, None)


def arrays(tr: pd.DataFrame, way: str, g99: float, vix_hot: dict, kelly: dict) -> dict:
    tr = tr.sort_values(["date", "index"]).reset_index(drop=True)
    return {"net": tr[f"{way}_net"].to_numpy(float), "loss": np.array([gap_loss(r, way, g99) for _, r in tr.iterrows()]),
            "prem": tr[f"{way}_prem"].fillna(0).to_numpy(float), "hot": np.array([bool(vix_hot.get(d, False)) for d in tr["date"]]),
            "kelly": np.array([kelly.get(int(d.year), 0.0) for d in tr["date"]]), "day": tr["date"].to_numpy()}


def simulate(A: dict, rule: str, order: np.ndarray | None = None, start: float = MONEY) -> dict:
    """order None: the real order (trades of one day share the day's start equity and its 5% limit). Else (paths x trades) reshuffled indices,
    each trade its own day. The 22% fall from the peak stops a path."""
    n_tr = len(A["net"])
    P = 1 if order is None else order.shape[0]
    eq, peak, alive, worst, taken = np.full(P, start), np.full(P, start), np.ones(P, bool), np.zeros(P), np.zeros(P)
    paused = np.full(P, "", dtype=object)
    day_start, day_pnl, cur = eq.copy(), np.zeros(P), None
    for s_ in range(n_tr):
        if order is None:
            idx = np.array([s_])
            if A["day"][s_] != cur:
                cur, day_start, day_pnl = A["day"][s_], eq.copy(), np.zeros(P)
        else:
            idx = order[:, s_]
            day_start, day_pnl = eq.copy(), np.zeros(P)
        n = _lots(rule, eq, peak, A["loss"][idx], A["prem"][idx], A["hot"][idx], A["kelly"][idx])
        n = np.where(alive & (day_pnl > -DAY_LIMIT * day_start), n, 0)
        pnl = n * A["net"][idx]
        eq, day_pnl = eq + pnl, day_pnl + pnl
        taken += n > 0
        peak = np.maximum(peak, eq)
        dd = 1 - eq / peak
        worst = np.maximum(worst, dd)
        hit = alive & (dd >= PAUSE)
        if hit.any():
            paused[hit] = str(pd.Timestamp(A["day"][idx[0] if order is None else 0]).date()) if order is None else "yes"
        alive &= ~hit
    return {"end": eq, "growth": eq / start - 1, "max_dd": worst, "paused": paused, "taken": taken}


def kelly_by_year(tr: pd.DataFrame, way: str, g99: float) -> dict:
    """Each year's Kelly fraction from earlier years only: mean / variance of the per-trade return on the gap loss, the mean shrunk toward zero
    by one standard error; 0 until 30 earlier trades exist."""
    out = {}
    r = tr[f"{way}_net"] / tr.apply(lambda x: gap_loss(x, way, g99), axis=1)
    yrs = tr["date"].dt.year
    for y in sorted(yrs.unique()):
        past = r[yrs < y].dropna()
        if len(past) < 30:
            out[int(y)] = 0.0
            continue
        m, s = float(past.mean()), float(past.std(ddof=1))
        m_sh = max(m - s / math.sqrt(len(past)), 0.0)
        out[int(y)] = m_sh / (s * s) if s > 0 else 0.0
    return out


def reshuffle(A: dict, rule: str, n: int = PATHS) -> dict:
    rng = np.random.default_rng(SEED)
    order = np.stack([rng.permutation(len(A["net"])) for _ in range(n)])
    res = simulate(A, rule, order)
    return {"median_end": float(np.median(res["end"])), "p05_end": float(np.quantile(res["end"], 0.05)),
            "paused_share": float(np.mean(res["paused"] != ""))}


def main(argv: list[str]) -> None:
    if len(argv) > 1 and argv[1] == "run":
        from india import on1_run
        on1_run.run()
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv)
