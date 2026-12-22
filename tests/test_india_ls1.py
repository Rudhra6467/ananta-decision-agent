"""LS1, the LifeSci-AI theme watch (registration india/registrations/ls1_v1.json, frozen 20 Dec 2026): each member's line written as
registered (a member without a bar reads MISSING, never dropped), a row written once per entry session on a sha chain and never after the
open, a scored row never rewritten, no reading before 20 scored rows, and no decision module importing it or reading its section."""
import ast
import re
import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from india import ls1, managed

ASOF = "2026-12-18"           # a Friday: the entry session is Monday 21 Dec
SYMS = [m["symbol"] for m in ls1.members()]


def _bars(n_other=40, after=25, seed=5, drop=()):
    dates = pd.bdate_range(end=ASOF, periods=260).append(pd.bdate_range(start="2026-12-21", periods=after))
    rng = np.random.default_rng(seed)
    rows = []
    for s in [x for x in SYMS if x not in drop] + [f"O{i:02d}" for i in range(n_other)]:
        c = 500 * np.cumprod(1 + 0.0003 + 0.01 * rng.standard_normal(len(dates)))
        o = np.r_[c[0], c[:-1]] * 1.001
        for d, oo, cc in zip(dates, o, c):
            rows.append({"symbol": s, "date": d, "open": oo, "high": max(oo, cc), "low": min(oo, cc), "close": cc, "volume": 1e6, "turnover": 5e9})
    return pd.DataFrame(rows)


def _nifty():
    dates = pd.bdate_range(end="2027-02-26", periods=320)
    return pd.Series(np.linspace(100, 130, len(dates)), index=dates)


@pytest.fixture
def world(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(managed, "holidays", lambda: {dt.date(2026, 12, 25)})
    monkeypatch.setattr(managed, "refuse_late", lambda s: None)
    monkeypatch.setattr(managed, "cfg", lambda: {"min_price_inr": 50, "min_turnover_cr": 5})
    return tmp_path


def _record(bars, **kw):
    n500 = {s for s in bars["symbol"].unique()}
    return ls1.record(day=ASOF, bars=bars, nifty=_nifty(), n500=n500, held=kw.get("held", {"NAVINFLUOR"}), picked=kw.get("picked", set()))


def test_registration_is_frozen_and_buckets_are_known():
    sp = ls1.spec()
    assert sp["frozen_at"] and sp["study"] == "LS1" and len(sp["members"]) == len(set(SYMS)) >= 20
    assert {m["bucket"] for m in sp["members"]} <= set(sp["buckets"]) and "NEURO" in sp["buckets"]
    assert ls1.tag("SYNGENE") == "CRDMO" and ls1.tag("INFY") is None


def test_row_once_per_session_on_a_chain_and_missing_is_kept(world):
    bars = _bars(drop=("ANTHEM",))
    out = _record(bars)
    assert out["status"] == "written" and out["entry_session"] == "2026-12-21"
    rows = ls1._jsonl(world / "paper" / "shadow" / "ls1" / "rows.jsonl")
    assert len(rows) == 1 and ls1.chain_ok(rows)[0] and rows[0]["spec_sha"] == ls1.spec_sha()
    line = {x["symbol"]: x for x in rows[0]["members"]}
    assert len(line) == len(SYMS) and line["ANTHEM"]["status"] == "MISSING"          # never dropped
    assert line["NAVINFLUOR"]["held_by_paper_book"] is True
    assert "ANTHEM" not in rows[0]["basket"] and len(rows[0]["control"]) == len(rows[0]["basket"])
    assert not set(rows[0]["control"]) & set(SYMS)                                    # the control never draws a member
    assert _record(bars)["status"] == "kept"                                          # one row per entry session
    assert len(ls1._jsonl(world / "paper" / "shadow" / "ls1" / "rows.jsonl")) == 1


def test_refused_after_the_open(world, monkeypatch):
    def late(s):
        raise RuntimeError("after 09:15 IST")
    monkeypatch.setattr(managed, "refuse_late", late)
    with pytest.raises(RuntimeError):
        _record(_bars())
    assert not (world / "paper" / "shadow" / "ls1" / "rows.jsonl").exists()


def test_scored_once_and_no_reading_before_twenty(world):
    bars = _bars()
    _record(bars)
    out = ls1.score(bars=bars, nifty=_nifty())
    assert out["new_scores"] == 1 and "reading" not in out and "nothing is read" in out["words"]
    sc = ls1._jsonl(world / "paper" / "shadow" / "ls1" / "scores.jsonl")[0]
    assert sc["basket"]["n"] > 0 and sc["control"]["n"] == sc["basket"]["n"] and sc["excess_bps"] is not None
    assert ls1.score(bars=bars, nifty=_nifty())["new_scores"] == 0                    # never scored or rewritten again


def test_show_never_raises(world):
    o = ls1.show()
    assert o["study"] == "LS1" and "no decision uses it" in o["words"]


def test_no_decision_module_imports_ls1_or_reads_its_section():
    root = Path(ls1.__file__).parents[1]
    readers = {"ls1.py", "readmodel.py"}                                              # the study itself and the read model's section
    for f in root.rglob("*.py"):
        rel = f.relative_to(root).parts
        if f.name in readers or rel[0] in ("tests", ".venv", "venv", "node_modules") or "site-packages" in rel:
            continue
        src = f.read_text(errors="ignore")
        for n in ast.walk(ast.parse(src)):
            names = [a.name for a in n.names] if isinstance(n, (ast.Import, ast.ImportFrom)) else []
            mod = (n.module or "") if isinstance(n, ast.ImportFrom) else ""
            assert "ls1" not in mod and not any(x.endswith("ls1") for x in names), f"{f} imports ls1"
        assert not re.search(r"india\.ls1\b", src) and "lifesci_watch" not in src, f"{f} names ls1 or reads its section"
    imports = [l for l in Path(ls1.__file__).read_text().splitlines() if l.startswith(("import ", "from "))]
    for banned in ("kite", "allocator", "orders", "crypto", "jarvis", "sf1"):
        assert not any(banned in l for l in imports), banned
