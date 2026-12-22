"""Security master keyed by ISIN: which NSE symbol an ISIN traded under on each date, and which Kite symbol/token it maps to today.

A company that renames itself keeps its ISIN in the bhavcopy; a symbol can also be reused by a different company later (547 symbols
carry more than one ISIN). So prices are matched on ISIN and date, never on symbol alone.
  silver/security_master/names.parquet   entity, isin, symbol, first_date, last_date, rows           (one row per ISIN-symbol spell)
  silver/security_master/kite.parquet    kite_symbol, kite_token, isin, nse_symbol_now, last_seen   (Kite symbol -> ISIN through the latest cash row)
  python -m india.secmaster            rebuilds the list safely (refresh)
Kite's instruments file carries no ISIN, so the Kite link goes through the symbol Kite uses today, matched to the cash bhavcopy's latest
EQ row for that symbol. Symbols with no EQ row in the last 30 days of the cash data stay unlinked and are counted, not guessed.
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from pathlib import Path

import duckdb
import pandas as pd

from india import paths

CM = "silver/cm_bhavcopy/year=*/part.parquet", "sealed/silver/cm_bhavcopy/year=*/part.parquet"
FILES = ("names.parquet", "kite.parquet")


def live_dir():
    return paths.data_dir() / "silver" / "security_master"


def build(out_dir=None) -> dict:
    """Builds the two files into out_dir (the live folder when none is given). The weekly job goes through refresh(), never straight here."""
    root = paths.data_dir()
    out_dir = out_dir or live_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    cm = ", ".join(f"'{root / p}'" for p in CM)
    con.execute(f"create view cm as select date, symbol, series, isin from read_parquet([{cm}]) where series = 'EQ' and isin is not null")
    con.execute("""create table names as select isin, symbol, min(date) as first_date, max(date) as last_date, count(*) as rows
                   from cm group by 1, 2""")
    # one company can change ISIN (face-value change, merger share class) while keeping its symbol: link spells of the same symbol
    # that follow each other within 10 days, and spells that share an ISIN, into one entity
    df = con.execute("select * from names order by symbol, first_date").df()
    parent = {i: i for i in df["isin"].unique()}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for _, g in df.groupby("symbol"):
        g = g.sort_values("first_date")
        prev = None
        for r in g.itertuples():
            if prev is not None and (r.first_date - prev.last_date).days <= 10 and r.isin != prev.isin:
                parent[find(r.isin)] = find(prev.isin)
            prev = r
    df["entity"] = df["isin"].map(find)
    con.register("names_df", df)
    con.execute("create or replace table names as select * from names_df")
    con.execute(f"copy (select * from names order by entity, first_date) to '{out_dir / 'names.parquet'}' (format parquet, compression zstd)")
    latest = con.execute("select max(date) from cm").fetchone()[0]
    # Kite instruments: the newest dump, NSE equities only
    dumps = sorted((paths.bronze("kite_instruments")).glob("NSE_*.csv"))
    con.execute(f"""create table kite as select tradingsymbol as kite_symbol, instrument_token as kite_token
                    from read_csv_auto('{dumps[-1]}') where segment = 'NSE' and instrument_type = 'EQ'""")
    con.execute(f"""create table kite_link as
        select k.kite_symbol, k.kite_token, n.isin, n.entity, n.symbol as nse_symbol_now, n.last_date as last_seen
        from kite k left join (select *, row_number() over (partition by symbol order by last_date desc) rn from names) n
          on n.symbol = k.kite_symbol and n.rn = 1 and n.last_date >= date '{latest}' - interval 30 day""")
    con.execute(f"copy (select * from kite_link order by kite_symbol) to '{out_dir / 'kite.parquet'}' (format parquet, compression zstd)")
    res = {
        "isins": con.execute("select count(distinct isin) from names").fetchone()[0],
        "isin_symbol_spells": con.execute("select count(*) from names").fetchone()[0],
        "entities": con.execute("select count(distinct entity) from names").fetchone()[0],
        "isins_merged_into_entities": con.execute("select count(*) from (select entity from names group by 1 having count(distinct isin) > 1)").fetchone()[0],
        "isins_with_renames": con.execute("select count(*) from (select isin from names group by 1 having count(*) > 1)").fetchone()[0],
        "symbols_reused_by_other_isin": con.execute("select count(*) from (select symbol from names group by 1 having count(distinct isin) > 1)").fetchone()[0],
        "kite_equities": con.execute("select count(*) from kite_link").fetchone()[0],
        "kite_linked_to_isin": con.execute("select count(*) from kite_link where isin is not null").fetchone()[0],
        "kite_dump": dumps[-1].name,
    }
    con.close()
    if out_dir == live_dir():
        from india import catalog

        catalog.heartbeat("secmaster.build", True, json.dumps(res))
    return res


def problems(old_dir, new_dir) -> list[str]:
    """Why the rebuilt list may not replace the live one. A listed company may gain a new code or name; none may vanish or become another
    company, because every price history is joined through this list."""
    key = lambda d: pd.read_parquet(d / "names.parquet", columns=["isin", "entity"]).drop_duplicates("isin").set_index("isin")["entity"]
    linked = lambda d: int(pd.read_parquet(d / "kite.parquet", columns=["isin"])["isin"].notna().sum())
    o, n = key(old_dir), key(new_dir)
    gone = sorted(set(o.index) - set(n.index))
    both = o.index.intersection(n.index)
    moved = sorted(both[(o[both] != n[both]).to_numpy()])
    out = []
    if gone:
        out.append(f"{len(gone)} listed code(s) would vanish ({', '.join(gone[:3])})")
    if moved:
        out.append(f"{len(moved)} listed code(s) would move to another company ({', '.join(moved[:3])})")
    if linked(new_dir) < 0.95 * linked(old_dir):
        out.append(f"the broker's names linked would fall from {linked(old_dir)} to {linked(new_dir)}")
    return out


def refresh() -> dict:
    """20 Dec 2026 (flag 500, Madhav's yes of 19 and 20 Dec): the list was built once, on 18 Oct, and 77 newer names were missing by December.
    Built beside the live list, compared, and swapped in only when no listed company changes; otherwise the old list stays and the reason is
    given. The files it replaces are kept in manifests/security_master_previous."""
    live = live_dir()
    live.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=paths.data_dir(), prefix=".secmaster_") as t:
        new = Path(t)
        res = build(new)
        had = all((live / f).exists() for f in FILES)
        why = problems(live, new) if had else []
        if why:
            return {"swapped": False, "why": "; ".join(why)}
        if had:
            before = set(pd.read_parquet(live / "names.parquet", columns=["isin"])["isin"])
            res["new_isins"] = len(set(pd.read_parquet(new / "names.parquet", columns=["isin"])["isin"]) - before)
            keep = paths.manifest_dir() / "security_master_previous"
            keep.mkdir(parents=True, exist_ok=True)
            for f in FILES:
                shutil.copy2(live / f, keep / f)
        for f in FILES:
            os.replace(new / f, live / f)
    from india import catalog

    catalog.heartbeat("secmaster.build", True, json.dumps(res))
    return {"swapped": True, **res}


if __name__ == "__main__":
    paths.ensure()
    print(json.dumps(refresh(), indent=1))
