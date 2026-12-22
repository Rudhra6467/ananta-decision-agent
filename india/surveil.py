"""Surveillance lists (ASM, GSM) and the past-IPO list from NSE (D19, D21).

  python -m india.surveil snapshot     today's ASM and GSM lists -> bronze/surveillance/<date>_{asm,gsm}.json (run nightly: the history starts now)
  python -m india.surveil ipo          the past-issues list -> bronze/ipo/past_issues_<date>.json and silver/ipo/past_issues.parquet
  python -m india.surveil build        silver/surveillance/lists.parquet from every snapshot

NSE serves only the current surveillance lists; no free history was found, so the point-in-time record is built forward from 18 Oct 2026 and labelled so.
"""
from __future__ import annotations

import datetime as dt
import json
import sys

import pandas as pd

from india import nse, paths, results

REF = {"Referer": "https://www.nseindia.com/reports/asm"}


RETRY_WAIT_S = 60


def _get(url: str, tries: int = 2, sleep=None):
    """7 Dec 2026 (flag 395): NSE answered 403 on 3 Dec 12:45 and 4 Dec 02:30 and 200 at 08:39, and the one try made both nights unclean.
    Now a refused or failed fetch is tried once more after RETRY_WAIT_S on a new session; a second failure raises as before (whether a
    stale list may still count as a clean night is Madhav's call, not made here)."""
    import time
    last = None
    for i in range(tries):
        try:
            s = results._session()
            nse._global_slot()
            r = s.get(url, headers=REF, timeout=40)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # noqa: BLE001  tried again once, then raised
            last = e
            if i < tries - 1:
                (sleep or time.sleep)(RETRY_WAIT_S)
    raise last


def _kept(k: str, today: dt.date, err: Exception, holidays: set | None = None) -> tuple[dt.date, dict]:
    """13 Dec 2026 (flag 427; Madhav in chat, 13 Dec ~10:25 Toronto: 'Yes to all recommendations', his yes of 7 Dec standing): after
    both tries are refused, the last list on file is kept if it is at most one session old (dated on or after the NSE session before
    today), marked stale, and the night still counts as clean. Older, or none on file: the refusal is raised as before. Nothing is
    written for today, so the point-in-time record never shows a snapshot that was not taken."""
    from india.movernews import previous_session
    floor = previous_session(today, holidays)
    files = sorted(p for p in paths.bronze("surveillance").glob(f"*_{k}.json") if p.stem.split("_")[0] < today.isoformat())
    if not files:
        raise err
    day = dt.date.fromisoformat(files[-1].stem.split("_")[0])
    if day < floor:
        raise err
    return day, json.loads(files[-1].read_text())


def snapshot(today: dt.date | None = None, holidays: set | None = None) -> dict:
    today = today or dt.date.today()
    d = today.isoformat()
    out, stale = {}, {}
    for k, u in (("asm", "https://www.nseindia.com/api/reportASM"), ("gsm", "https://www.nseindia.com/api/reportGSM")):
        try:
            j = _get(u)
        except Exception as e:  # noqa: BLE001  flag 427: a list at most one session old is kept and marked; older raises
            day, j = _kept(k, today, e, holidays)
            stale[k] = f"NSE refused twice ({type(e).__name__}); kept the {k.upper()} list of {day.isoformat()}, at most one session old"
        else:
            p = paths.bronze("surveillance") / f"{d}_{k}.json"
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(j))
        out[k] = sum(len(v.get("data", [])) for v in j.values()) if isinstance(j, dict) else len(j)
    m = paths.manifest_dir() / "surveillance_stale.json"
    m.parent.mkdir(parents=True, exist_ok=True)
    m.write_text(json.dumps({"date": d, "stale": stale}, indent=1))
    if stale:
        out["stale"] = "; ".join(stale.values())
    return out


def build() -> dict:
    rows = []
    for p in sorted(paths.bronze("surveillance").glob("*_*.json")):
        d, k = p.stem.split("_")
        j = json.loads(p.read_text())
        items = [(grp, x) for grp, v in j.items() for x in v.get("data", [])] if isinstance(j, dict) else [("gsm", x) for x in j]
        for grp, x in items:
            rows.append({"snapshot": d, "list": k, "group": grp, "symbol": x.get("symbol"), "isin": x.get("isin"), "stage": x.get("asmSurvIndicator") or x.get("gsmStage"),
                         "code": x.get("survCode"), "since": x.get("asmTime") or x.get("gsmTime")})
    df = pd.DataFrame(rows)
    t = paths.data_dir() / "sealed/silver/surveillance/lists.parquet"  # every snapshot is 2026: holdout years
    t.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(t, index=False)
    return {"rows": len(df), "snapshots": int(df["snapshot"].nunique()) if len(df) else 0}


def ipo() -> dict:
    j = _get("https://www.nseindia.com/api/public-past-issues")
    d = dt.date.today().isoformat()
    p = paths.bronze("ipo") / f"past_issues_{d}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(j))
    df = pd.DataFrame(j)
    for c in ("ipoStartDate", "ipoEndDate", "listingDate"):
        if c in df:
            df[c] = pd.to_datetime(df[c], format="%d-%b-%Y", errors="coerce")
    df["issue_price"] = pd.to_numeric(df.get("issuePrice"), errors="coerce")
    hold = pd.Timestamp(paths.HOLDOUT_START)
    for part, sub in (("silver", df[df["listingDate"] < hold]), ("sealed/silver", df[~(df["listingDate"] < hold)])):
        t = paths.data_dir() / part / "ipo" / "past_issues.parquet"
        t.parent.mkdir(parents=True, exist_ok=True)
        sub.to_parquet(t, index=False)
    return {"issues": len(df), "with_issue_price": int(df["issue_price"].notna().sum()), "first_listing": str(df["listingDate"].min()), "last_listing": str(df["listingDate"].max()),
            "types": df.get("securityType", pd.Series(dtype=str)).value_counts().head(5).to_dict()}


if __name__ == "__main__":
    paths.ensure()
    w = sys.argv[1]
    print(json.dumps({"snapshot": snapshot, "build": build, "ipo": ipo}[w](), indent=1, default=str))
