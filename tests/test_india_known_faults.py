"""Flags 321 and 322 (15 Dec 2026): the known data faults are on file, a reader skips them, and a new study reader must use it."""
import re
from pathlib import Path

from india import datafaults

ROOT = Path(__file__).resolve().parents[1]

# The modules that read the Kite index day candles and name Bank Nifty on 15 Dec 2026. Their registered results were made before the
# marks; the main options studies (SP1, BD1, the abilities tests) use 2017-2023, after the 2006 and 2009 gaps. A module added after
# today must read the index days through india.datafaults (flag 321's never-again).
READERS_15DEC = {
    "india/checks/oc1_crosscheck_filtered.py", "india/checks/sp1_crosscheck.py", "india/checks/sp1_crosscheck_by_exit.py", "india/conditions.py",
    "india/dayplan.py", "india/eventresp.py", "india/fstudies.py", "india/gaplab.py", "india/hf_chronos.py", "india/istudies.py",
    "india/kite_index.py", "india/lab4.py", "india/lab7.py", "india/ocstudy.py", "india/on1.py", "india/paths.py",
    "india/registrations/regime_map_v1.py", "india/scenario.py", "india/sealed.py", "india/sp1_holdout.py", "india/sp3.py",
    "india/sp3extra.py", "india/sp3learn.py", "india/stress.py", "india/teachers_stock.py", "india/technicals.py",
}


def test_the_bank_nifty_gaps_are_on_file():
    gaps = {(g["index"], g["row_after"]): g for g in datafaults.load()["index_gaps"]}
    assert ("NIFTY BANK", "2009-02-27") in gaps and gaps[("NIFTY BANK", "2009-02-27")]["last_row_before"] == "2009-02-13"
    assert ("NIFTY BANK", "2009-12-14") in gaps and gaps[("NIFTY BANK", "2009-12-14")]["last_row_before"] == "2009-12-04"
    assert all(g["missing_sessions"] >= 1 for g in gaps.values())
    assert not any(g["index"] == "NIFTY 50" for g in gaps.values())          # the 2014 gap was NSE holidays, not a fault


def test_a_reader_skips_a_return_across_a_gap():
    ok = datafaults.index_returns_ok("NIFTY BANK", ["2009-02-26", "2009-02-27", "2009-03-02", "2009-12-14"])
    assert ok == [True, False, True, False]
    assert datafaults.index_returns_ok("NIFTY 50", ["2009-02-27"]) == [True]


def test_the_stock_days_are_listed_and_nmdc_is_checked():
    d = datafaults.load()
    assert len(d["stock_days"]["rows"]) == 4422
    assert ("NMDC", "2022-10-27") in datafaults.stock_fault_days()
    assert ("INE584A01023", "2022-10-27") in datafaults.bar_fault_days()        # the research bar's own -20.2% (demerger, no factor)
    assert d["research_to"] == "2023-12-31" and all(r[0] <= "2023-12-31" for r in d["stock_days"]["rows"])


def test_a_new_bank_nifty_index_reader_uses_the_marks():
    new = []
    for p in sorted((ROOT / "india").rglob("*.py")):
        rel = str(p.relative_to(ROOT))
        if rel == "india/datafaults.py" or rel in READERS_15DEC:
            continue
        t = p.read_text(errors="ignore")
        if "kite_index" in t and re.search(r"NIFTY BANK|BANKNIFTY", t) and "datafaults" not in t:
            new.append(rel)
    assert not new, f"read the index days through india.datafaults (flag 321): {new}"
