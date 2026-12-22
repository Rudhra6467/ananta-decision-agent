"""Flags 321 and 322 (15 Dec 2026): how much the known faults could move a study, and which study modules read the data at fault.

Read only, research years to 2023-12-31. Prints Bank Nifty day-return figures with and without the returns across the known gaps,
and the India modules that read the Kite index day candles and name NIFTY BANK (the ones whose 2003-2023 runs include those returns)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from india import datafaults, paths  # noqa: E402


def impact() -> dict:
    ix = pd.read_parquet(paths.data_dir() / "silver/kite_index/day/day.parquet", columns=["index_name", "date", "close"])
    ix = ix[(ix.index_name == "NIFTY BANK") & (pd.to_datetime(ix.date) <= pd.Timestamp(datafaults.CUT))].sort_values("date")
    r = ix.close.pct_change()
    ok = pd.Series(datafaults.index_returns_ok("NIFTY BANK", ix.date), index=ix.index)
    out = {}
    for name, s in (("all", r.dropna()), ("skipping the gaps", r[ok].dropna())):
        out[name] = {"days": int(s.size), "mean_bp": round(1e4 * s.mean(), 2), "sd_pct": round(100 * s.std(), 3),
                     "worst_pct": round(100 * s.min(), 2), "days_under_minus_5pct": int((s < -0.05).sum())}
    return out


def readers() -> list[str]:
    hits = []
    for p in sorted((ROOT / "india").rglob("*.py")):
        t = p.read_text(errors="ignore")
        if "kite_index" in t and re.search(r"NIFTY BANK|BANKNIFTY", t):
            hits.append(str(p.relative_to(ROOT)))
    return hits


if __name__ == "__main__":
    print(json.dumps({"impact": impact(), "readers": readers()}, indent=1))
