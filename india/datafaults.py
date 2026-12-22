"""Known data faults in the research years (flags 321 and 322, pre-live T9 of 28 Nov; built 15 Dec 2026).

One records file, `india/registrations/known_data_faults_v1.json`, lists what the T9 cross-check found and could not explain:
  - index gaps: an index day row whose previous row is more than one NSE trading session back (the calendar's trading days between
    them are missing), so a return taken into that row spans several sessions (NIFTY BANK, 27 Feb 2009: -14.75%, two weeks read
    as one day; 14 Dec 2009). NSE holidays are not gaps.
  - stock-days: Kite's day return differs from NSE's by more than 2 points with no corporate action on file (T9 part B).
Research years only (to 2023-12-31). This module changes no data and no trading rule. A study reads the index days through
`index_returns_ok()` (or masks with `index_fault_dates()`) so a return across a gap is skipped, and skips `stock_fault_days()`.
"""
from __future__ import annotations

import datetime as dt
import functools
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILE = ROOT / "india" / "registrations" / "known_data_faults_v1.json"
CUT = "2023-12-31"
INDEXES = ("NIFTY 50", "NIFTY BANK")
OVER_PT = 0.02
# 15 Dec 2026, flag 322: the largest stock-days checked by hand against the research bars (gold/bars/adj_daily, built from NSE's
# bhavcopy). On 21 of the 22 largest the research bar agrees with NSE (a Kite glitch that never reaches a study). These are the ones
# where the research bar itself carries a move that is not the market's: a corporate action missing from the factor file.
CHECKED = [
    {"symbol": "NMDC", "sid": "INE584A01023", "date": "2022-10-27", "research_ret": -0.2023,
     "why": "NMDC Steel demerger; no NMDC action after 2008 on file, so the research bar shows a 20.2% one-day fall"},
    {"symbol": "NEULANDLAB", "sid": "NEULANDLAB", "date": "2008-10-13", "research_ret": 1.3766,
     "why": "research bar +137.7% against NSE -1.9%: a factor applied on the wrong day; not yet traced"},
    {"symbol": "GABRIEL", "sid": "GABRIEL", "date": "2005-12-30", "research_ret": -0.8977,
     "why": "NSE and the research bar both -89.8%: a corporate action (likely a split or reduction) missing from the factor file"},
]


def _data() -> Path:
    from india import paths
    return paths.data_dir()


def build(data: Path | None = None) -> dict:
    """Recompute the faults from the research data (read only, to 2023-12-31)."""
    import duckdb

    D = data or _data()
    c = duckdb.connect()
    c.execute(f"""create table cal as select cast(date as date) as date from read_parquet('{D}/silver/calendar/calendar.parquet')
                  where is_trading_day and cast(date as date) <= '{CUT}'""")
    names = ", ".join(f"'{x}'" for x in INDEXES)
    c.execute(f"""create table ix as select index_name, cast(date as date) as date, close,
                  lag(cast(date as date)) over (partition by index_name order by date) as prev,
                  lag(close) over (partition by index_name order by date) as prev_close
                  from read_parquet('{D}/silver/kite_index/day/day.parquet') where index_name in ({names}) and date <= '{CUT}'""")
    gaps = c.execute("""select ix.index_name, ix.prev, ix.date, count(cal.date) as missing, ix.close / ix.prev_close - 1
                        from ix join cal on cal.date > ix.prev and cal.date < ix.date
                        where ix.prev is not null and ix.date >= (select min(date) from cal)
                        group by 1, 2, 3, 5 order by 1, 3""").fetchall()
    cm = f"read_parquet('{D}/silver/cm_bhavcopy/**/*.parquet', hive_partitioning=true, union_by_name=true)"
    ca = D / "silver" / "corporate_actions" / "factors.parquet"
    c.execute(f"""create table k as select date, symbol, close / lag(close) over (partition by symbol order by date) - 1 as kret,
                  datediff('day', lag(date) over (partition by symbol order by date), date) as gap
                  from read_parquet('{D}/silver/kite_day/kite_day.parquet') where date <= '{CUT}'""")
    c.execute(f"""create table n as select cast(date as date) as date, symbol, close / nullif(prev_close, 0) - 1 as nret from {cm}
                  where cast(date as date) between '2003-01-01' and '{CUT}' and series = 'EQ'""")
    c.execute(f"create table f as select distinct cast(ex_date as date) as date, symbol from read_parquet('{ca}')")
    stock = c.execute(f"""select cast(k.date as date), k.symbol, round(kret, 4), round(nret, 4) from k join n using (date, symbol)
                          left join f on f.date = cast(k.date as date) and f.symbol = k.symbol
                          where f.date is null and kret is not null and nret is not null and isfinite(kret) and isfinite(nret)
                          and gap <= 5 and abs(kret - nret) > {OVER_PT} order by 2, 1""").fetchall()
    return {
        "version": 1, "made": dt.date.today().isoformat(), "research_to": CUT,
        "why": "Pre-live T9 (28 Nov 2026), flags 321 and 322: faults studies must skip. Research data only; no trading rule reads this.",
        "index_gaps": [{"index": a, "last_row_before": str(b), "row_after": str(d), "missing_sessions": int(m), "return_across_gap": round(float(r), 4)}
                       for a, b, d, m, r in gaps],
        "stock_days": {"rule": "Kite day return and NSE day return more than 2 points apart, no corporate action on file, Kite gap <= 5 days",
                       "columns": ["date", "symbol", "kite_ret", "nse_ret"],
                       "rows": [[str(a), s, float(kr), float(nr)] for a, s, kr, nr in stock]},
        "research_bars_checked": CHECKED,
    }


def write(data: Path | None = None, path: Path = FILE) -> dict:
    out = build(data)
    path.write_text(json.dumps(out, indent=0) + "\n")
    load.cache_clear()
    return out


@functools.lru_cache(maxsize=2)
def load(path: Path = FILE) -> dict:
    return json.loads(path.read_text())


def index_fault_dates(index_name: str, path: Path = FILE) -> set[str]:
    """The dates whose return from the row before spans missing sessions: skip that one return."""
    return {g["row_after"] for g in load(path)["index_gaps"] if g["index"] == index_name}


def index_returns_ok(index_name: str, dates, path: Path = FILE) -> list[bool]:
    """For each date (a date, datetime, Timestamp or 'YYYY-MM-DD'), False where the day's return crosses a known gap."""
    bad = index_fault_dates(index_name, path)
    return [str(d)[:10] not in bad for d in dates]


def stock_fault_days(path: Path = FILE) -> set[tuple[str, str]]:
    """(symbol, 'YYYY-MM-DD') pairs to skip."""
    return {(s, d) for d, s, _k, _n in load(path)["stock_days"]["rows"]}


def bar_fault_days(path: Path = FILE) -> set[tuple[str, str]]:
    """(sid, 'YYYY-MM-DD') pairs where the research bar's own return is a data fault (checked by hand): skip that day's return."""
    return {(x["sid"], x["date"]) for x in load(path).get("research_bars_checked", [])}
