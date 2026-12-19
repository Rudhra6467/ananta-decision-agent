"""The pre-open day plan (Market Brain daily cycle, step 1; v1 of 19 Oct 2026).

  python -m india.dayplan        writes paper/dayplans/<next session>.json and one pre-open forecast in the forecast ledger

v1 contents, honestly limited:
- the next NSE session (NSE holiday master, refreshed daily; manifests/nse_holidays.json)
- the overnight world: last values and one-day changes of the S&P 500, Nasdaq, US VIX, Brent, USD/INR and the US 10-year (FRED, each with its
  own date so staleness shows), India's last close context (Nifty 50, Bank Nifty, India VIX against their 50/200-day averages, through the
  logged paper_context purpose) and the last published FII/DII cash figures (NSE, saved daily to bronze/fiidii, which also starts that history)
- the forecast: CLIMATOLOGY only, the share of up / flat / down Nifty sessions 2005-2023 with a +/-0.3% neutral band. It has no skill by
  design: it is the baseline every later forecast (analogues, event types, playbooks) must beat in the ledger's scores.
- GIFT Nifty (india/giftnifty.py) and the calendar ahead (india/calendar_ahead.py) are read by the morning view since 9 Nov 2026, not by this forecast.
"""
from __future__ import annotations

import datetime as dt
import json
import sys

import pandas as pd

from india import forecast, nse, paths, sealed

D = paths.data_dir()
FRED = {"SP500": "SP500", "NASDAQ": "NASDAQCOM", "USVIX": "VIXCLS", "BRENT_SPOT_EUROPE": "DCOILBRENTEU", "USDINR": "DEXINUS", "US10Y": "DGS10"}


def holidays(refresh: bool = True) -> set[dt.date]:
    p = paths.manifest_dir() / "nse_holidays.json"
    if refresh:
        try:
            st, body, _ = nse.Fetcher(rate_s=1.0).get("https://www.nseindia.com/api/holiday-master?type=trading")
            if st == 200 and body.strip().startswith(b"{"):
                p.write_bytes(body)
        except Exception:
            pass
    src = p if p.exists() else paths.manifest_dir() / "nse_holidays_2026.json"
    if not src.exists():
        return set()
    d = json.loads(src.read_text())
    hol = {dt.datetime.strptime(x["tradingDate"], "%d-%b-%Y").date() for x in d.get("CM", [])}
    listed_years = {x.year for x in hol}
    # 19 Dec 2026 (pre-live T2 run again, flag 501): NSE's list holds one year at a time. The day it turns to 2027, the rest of 2026 (25 Dec) and
    # every count back across it must still be known, so the 2026 list on file stands for its own year.
    old = paths.manifest_dir() / "nse_holidays_2026.json"
    if old.exists():
        past = {dt.datetime.strptime(x["tradingDate"], "%d-%b-%Y").date() for x in json.loads(old.read_text()).get("CM", [])}
        hol |= {x for x in past if x.year not in listed_years}
        listed_years |= {x.year for x in past}
    return hol | {x for x in KNOWN_AHEAD if x.year not in listed_years}


# 2 Dec 2026 (pre-live T2, flag 288; Madhav's yes to the T2 answers): NSE has not published its 2027 list, so 26 Jan 2027 was treated as a
# session. A holiday fixed by law is added here only for a year NSE's own list does not cover yet; once NSE lists that year, its list wins.
KNOWN_AHEAD = {dt.date(2027, 1, 26): "Republic Day"}
RUNWAY_DAYS = 30


def holiday_runway(today: dt.date | None = None, hol: set[dt.date] | None = None) -> int:
    """Days from today to the end of the last year NSE's own holiday list covers (KNOWN_AHEAD does not count). Under RUNWAY_DAYS the
    calendar cannot be trusted past the year's end: integrity names it."""
    today = today or ist_today()
    if hol is None:
        hol = holidays(refresh=False) - set(KNOWN_AHEAD)
    if not hol:
        return 0
    return (dt.date(max(x.year for x in hol), 12, 31) - today).days


def next_session(after: dt.date | None = None) -> dt.date:
    hol = holidays()
    ist_now = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30)))
    d = after or (ist_now.date() if ist_now.time() < dt.time(9, 15) else ist_now.date() + dt.timedelta(days=1))
    while d.weekday() >= 5 or d in hol:
        d += dt.timedelta(days=1)
    return d


def ist_today() -> dt.date:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()


def own_morning() -> dt.date | None:
    """The session whose own morning it is in India right now, else None (a weekend, a holiday, or after the 09:15 open).
    9 Nov 2026 (the outsider readiness review; Madhav: "yes, lets complete"): the plan, the morning view and the shadow trader's plan for
    Monday 9 Nov were written and sealed on Saturday morning, and the view was pushed three times; anything that happened in between was
    not in them. They are now written once, on the session's own morning, the way the options line already does (sp1paper.run)."""
    s = next_session()
    return s if s == ist_today() else None


def overnight() -> dict:
    mac = pd.read_parquet(next(p for p in (D / "silver/macro").iterdir() if p.suffix == ".parquet"))
    out = {}
    for k, s in FRED.items():
        x = mac[mac["series"] == s].dropna().sort_values("date")
        if len(x) >= 2:
            a, b = x.iloc[-2], x.iloc[-1]
            chg = (b["value"] - a["value"]) if k == "US10Y" else (b["value"] / a["value"] - 1)
            out[k] = {"date": str(pd.Timestamp(b["date"]).date()), "value": float(b["value"]), "change": float(chg), "unit": "pp" if k == "US10Y" else "return"}
    since = (dt.date.today() - dt.timedelta(days=420)).isoformat()
    ix = sealed.read_index("paper_context", since, ["NIFTY 50", "NIFTY BANK", "INDIA VIX"])
    for name, g in ix.groupby("index_name"):
        g = g.sort_values("date")
        c = g["close"]
        out[name] = {"date": str(g["date"].iloc[-1])[:10], "close": float(c.iloc[-1]), "d1": float(c.iloc[-1] / c.iloc[-2] - 1),
                     "vs_sma50": float(c.iloc[-1] / c.tail(50).mean() - 1), "vs_sma200": float(c.iloc[-1] / c.tail(200).mean() - 1) if len(c) >= 200 else None}
    try:
        st, body, _ = nse.Fetcher(rate_s=1.0).get("https://www.nseindia.com/api/fiidiiTradeReact")
        if st == 200:
            rows = json.loads(body)
            day = rows[0]["date"] if rows else dt.date.today().isoformat()
            p = paths.bronze("fiidii") / f"{dt.datetime.strptime(day, '%d-%b-%Y'):%Y%m%d}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(body)
            out["FII_DII"] = {r["category"]: {"date": r["date"], "net_crore": float(r["netValue"])} for r in rows}
    except Exception as e:
        out["FII_DII"] = {"error": f"{type(e).__name__}"}
    return out


def climatology(band: float = 0.003) -> dict:
    d = pd.read_parquet(D / "silver/kite_index/day/day.parquet")
    n = d[(d["index_name"] == "NIFTY 50")].drop_duplicates("date").sort_values("date")
    n = n[(pd.to_datetime(n["date"]) >= "2005-01-01") & (pd.to_datetime(n["date"]) < "2024-01-01")]
    r = n["close"].pct_change().dropna()
    return {"bull": float((r > band).mean()), "bear": float((r < -band).mean()), "neutral": float(((r >= -band) & (r <= band)).mean()), "sessions": int(len(r))}


def run() -> dict:
    s = next_session()
    out = D / "paper" / "dayplans" / f"{s}.json"
    if s != ist_today() and not out.exists():      # written on the session's own morning only (see own_morning); an older early file stands
        return {"session": str(s), "written": False,
                "note": f"not written yet: the plan for {s} is written on its own morning in India (today there is {ist_today()}), so it holds everything known by then"}
    if out.exists():
        return {"session": str(s), "note": "already written", "path": str(out)}
    snap = overnight()
    clim = climatology()
    p = {k: clim[k] for k in ("bull", "bear", "neutral")}
    tot = sum(p.values())
    p = {k: v / tot for k, v in p.items()}
    fc = forecast.write("NIFTY 50", s.isoformat(), p, horizon_sessions=1, invalidation="none (climatology baseline)",
                        basis=f"climatology: Nifty 50 sessions 2005-2023 (n={clim['sessions']}), neutral band +/-0.3%; no skill by design",
                        kind="pre_open", notes="day plan v1")
    plan = {"session": str(s), "written_at": fc["made_at"], "overnight": snap, "forecast_id": fc["forecast_id"], "forecast": p,
            "scenarios_text": {"bull": "Nifty closes more than 0.3% up", "bear": "Nifty closes more than 0.3% down", "neutral": "within +/-0.3%"},
            "limits": ["climatology forecast only", "GIFT Nifty and the event calendar are read by the morning view, not by this forecast"]}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=1, default=str))
    return {"session": str(s), "forecast_id": fc["forecast_id"], "forecast": {k: round(v, 3) for k, v in p.items()}, "path": str(out)}


if __name__ == "__main__":
    print(json.dumps(run(), indent=1, default=str))
