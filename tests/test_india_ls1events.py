"""LS1-E, the LifeSci-AI watch's events (registration india/registrations/ls1_events_v1.json, frozen 20 Dec 2026): the kinds as written
(short words match whole words only), the summary's counts, an AI line appended once and never twice, the sealed reader refusing an early
start, a wrong purpose or too many companies, and the leak check holding ls1events.py to its one purpose with a constant start."""
import ast
import datetime as dt
import json
from pathlib import Path

import pandas as pd
import pytest

from india import leakcheck, ls1events, sealed


def test_kinds_by_the_registered_words():
    k = ls1events.kinds_of
    assert k("Board Meeting Intimation", "to consider and approve the financial results for the quarter") == ["RESULTS"]
    assert "RESULTS" not in k("Board Meeting Intimation", "to consider a fund raise")
    assert "REGULATORY" in k("Updates", "USFDA inspection of the Bachupally site concluded with zero observations")
    assert "REGULATORY" not in k("Updates", "their schema and theme")                          # 'eir', 'ema' inside words do not count
    assert "AI" in k("Press Release", "Launch of an AI-powered drug discovery platform") and "AI" not in k("Updates", "paid to the trustee")
    assert "DEAL" in k("Acquisition", "Acquisition of 100% stake") and "POLICY" in k("Updates", "Impact of the BIOSECURE Act")


def _df():
    return pd.DataFrame([
        {"symbol": "SYNGENE", "category": "Press Release", "text": "Collaboration using machine learning for discovery", "exchdisstime": pd.Timestamp("2026-11-03 18:00"), "tradable_from": None},
        {"symbol": "DRREDDY", "category": "Board Meeting Intimation", "text": "approve the financial results for Q3", "exchdisstime": pd.Timestamp("2026-12-15 17:00"), "tradable_from": None},
        {"symbol": "DRREDDY", "category": "Updates", "text": "USFDA EIR received for API plant", "exchdisstime": pd.Timestamp("2026-12-01 09:00"), "tradable_from": None}])


def test_summary_counts_and_results_line():
    mems = ls1events.members()
    o = ls1events.summarise(_df(), mems, ls1events.spec()["kinds"], "2026-12-20")
    assert o["announcements"] == 3 and o["totals"]["AI"] == 1 and o["totals"]["REGULATORY"] == 1 and o["totals"]["RESULTS"] == 1
    dr = next(b for b in o["by_company"] if b["symbol"] == "DRREDDY")
    assert dr["last_results_line"]["when_ist"].startswith("2026-12-15") and len(o["by_company"]) == len(mems)
    assert "not verdicts" in o["words"]


def test_ai_evidence_appended_once(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))
    seen = []
    def fake(purpose, since, symbols):
        seen.append((purpose, since, len(symbols)))
        return _df()
    monkeypatch.setattr(sealed, "read_announcements", fake)
    assert ls1events.build()["ai_evidence_new"] == 1
    assert ls1events.build()["ai_evidence_new"] == 0                                           # never twice
    rows = (tmp_path / "paper" / "shadow" / "ls1" / "ai_evidence.jsonl").read_text().splitlines()
    assert len(rows) == 1 and json.loads(rows[0])["symbol"] == "SYNGENE"
    assert seen[0] == ("ls1_events", "2026-10-16", len(ls1events.members()))


def test_sealed_reader_refuses():
    with pytest.raises(PermissionError):
        sealed.read_announcements("paper_review", "2026-11-01", ["SYNGENE"])
    with pytest.raises(PermissionError):
        sealed.read_announcements("ls1_events", "2025-01-01", ["SYNGENE"])                     # history: refused, never clipped
    with pytest.raises(PermissionError):
        sealed.read_announcements("ls1_events", "2026-11-01", [f"S{i}" for i in range(61)])


def test_leak_check_holds_ls1events_to_its_purpose():
    ok, note = leakcheck.check_paper_review()
    assert ok, note
    assert leakcheck.REVIEW_MODULES["ls1events.py"] == ("ls1_events", "read_announcements")


def test_no_module_imports_ls1events():
    root = Path(ls1events.__file__).parents[1]
    for f in root.rglob("*.py"):
        rel = f.relative_to(root).parts
        if f.name == "ls1events.py" or rel[0] in ("tests", ".venv", "venv", "node_modules") or "site-packages" in rel:
            continue
        for n in ast.walk(ast.parse(f.read_text(errors="ignore"))):
            names = [a.name for a in n.names] if isinstance(n, (ast.Import, ast.ImportFrom)) else []
            mod = (n.module or "") if isinstance(n, ast.ImportFrom) else ""
            assert "ls1events" not in mod and not any(x.endswith("ls1events") for x in names), f"{f} imports ls1events"


def test_ai_words_are_not_active_ingredients():
    k = ls1events.kinds_of
    assert "AI" not in k("Con. Call", "Registration progress for new AI with an existing innovator")      # 'AI' = active ingredient
    assert "AI" in k("Press Release", "leveraging AI to strengthen our research capabilities")
    assert "AI" in k("Press Release", "an AI-driven discovery platform")


def test_document_snippets():
    rx = "|".join(ls1events.spec()["kinds"]["AI"]["any_regex"])
    t = ("We are leveraging AI to speed up route design. How do you see AI adoption changing the cycle for CRDMOs? "
         "Anything said which is a forward-looking statement is subject to risks. Our R&D spend was 6% of revenues. Call R&D on +91 98200 00000.")
    ai = ls1events.snippets(t, rx)
    assert [x["asked"] for x in ai] == [False, True]
    rnd = ls1events.snippets(t, ls1events.RND, need_number=True)
    assert len(rnd) == 1 and "6%" in rnd[0]["text"]                                            # the phone line is not an amount
    assert ls1events.snippets(t, ls1events.OUTLOOK) == []                                       # the disclaimer is left out
