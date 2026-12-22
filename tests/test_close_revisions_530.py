"""Flags 530 and 531 (21 Dec 2026; Madhav in chat: "Yes to all your recommendations. Let's finish this setup in completeness").

Zerodha revises an index close days after the first read: Friday 18 Dec's Nifty close was 25,808.10 at 15:50 IST and 25,728.55 by Monday.
The forecast ledger and the daily call were scored once, on the first read, so 18 Dec's three forecasts stood as right (+0.58%, up) when
the day was flat (+0.27%), and five daily-call scores had the wrong sign. Each case here is that day's own numbers."""
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from india import dailycall, forecast, readmodel  # noqa: E402
import pattern_check as P  # noqa: E402

FIRST = {"2026-12-17": 25660.25, "2026-12-18": 25808.10, "2026-12-21": 25553.70}
FINAL = {"2026-12-17": 25660.25, "2026-12-18": 25728.55, "2026-12-21": 25553.70}


def _ix(closes: dict, name: str = "NIFTY 50") -> pd.DataFrame:
    return pd.DataFrame([{"index_name": name, "date": d, "close": c} for d, c in closes.items()])


def _forecast(fid: str, p_bull: float) -> dict:
    return {"kind": "forecast", "forecast_id": fid, "subject": "NIFTY 50", "session": "2026-12-18", "horizon_sessions": 1,
            "neutral_band": 0.003, "scenarios": {"bull": p_bull, "bear": (1 - p_bull) / 2, "neutral": (1 - p_bull) / 2}}


def _first_score(f: dict) -> dict:
    ret, outcome = forecast._result(f, _ix(FIRST))
    return {"kind": "score", "ref": f["forecast_id"], **forecast._marks(f, ret, outcome)}


def test_530_the_18_dec_forecasts_are_revised_from_right_to_wrong():
    fs = [_forecast("FC-rule", 0.40), _forecast("FC-reviewer", 0.46), _forecast("FC-shadow", 0.43)]
    rows = fs + [_first_score(f) for f in fs]
    assert all(s["hit"] and s["outcome"] == "bull" for s in rows[3:]), "on the first read the day was up, and all three said up"
    rev = forecast.revisions(rows, _ix(FINAL))
    assert len(rev) == 3 and {r["outcome"] for r in rev} == {"neutral"} and not any(r["hit"] for r in rev)
    assert all(r["was"]["outcome"] == "bull" and r["was"]["hit"] for r in rev), "the first score is named, never edited"
    stand = forecast.latest_scores(rows + rev)
    assert {s["kind"] for s in stand.values()} == {"score_revision"} and not any(s["hit"] for s in stand.values())
    assert forecast.revisions(rows + rev, _ix(FINAL)) == [], "a standing revision is not written twice"


def test_530_a_small_move_is_left_and_a_big_one_is_written():
    f = _forecast("FC-x", 0.40)
    rows = [f, _first_score(f)]
    near = dict(FIRST, **{"2026-12-18": 25808.10 * (1 + 0.0004)})       # 4 bp: under REVISE, same outcome
    assert forecast.revisions(rows, _ix(near)) == []
    assert len(forecast.revisions(rows, _ix(FINAL))) == 1


def test_530_the_ledger_stays_a_chain_with_revisions(tmp_path, monkeypatch):
    monkeypatch.setattr(forecast, "LEDGER", tmp_path / "forecasts.jsonl")
    f = _forecast("FC-chain", 0.40)
    forecast._append(dict(f, made_at="2026-12-18T01:42:00+00:00", deadline="2026-12-18T09:15:00+05:30"))
    forecast._append({**_first_score(f), "scored_at": "2026-12-19T01:42:00+00:00"})
    for r in forecast.revisions([json.loads(x) for x in forecast.LEDGER.read_text().splitlines()], _ix(FINAL)):
        forecast._append(r)
    v = forecast.verify()
    assert v["ok"] and v["rows"] == 3, v


def test_530_the_daily_call_scores_are_revised_and_the_record_reads_them():
    n = pd.Series({pd.Timestamp(d): c for d, c in FINAL.items()})
    rows = [{"kind": "call", "data_through": "2026-12-17", "call": "BEARISH", "null_call": "BULLISH"},
            {"kind": "score", "data_through": "2026-12-17", "horizon": 1, "move": 25808.10 / 25660.25 - 1, "score": -1, "null_score": 1}]
    rev = dailycall.revisions(rows, n)
    assert len(rev) == 1 and abs(rev[0]["move"] - (25728.55 / 25660.25 - 1)) < 1e-12 and rev[0]["score"] == -1, "still up, so still wrong"
    rows.append({**rev[0], "revised_at": "2026-12-21"})
    assert dailycall.latest_scores(rows)[("2026-12-17", 1)]["kind"] == "score_revision"
    # a sign that flips (14 Dec's case: -0.139% first, +0.037% now) turns a BEARISH call from right to wrong
    flip = [{"kind": "call", "data_through": "2026-12-14", "call": "BEARISH", "null_call": "BEARISH"},
            {"kind": "score", "data_through": "2026-12-14", "horizon": 1, "move": -0.00139, "score": 1, "null_score": 1}]
    n2 = pd.Series({pd.Timestamp("2026-12-14"): 26000.0, pd.Timestamp("2026-12-15"): 26000.0 * 1.00037})
    r2 = dailycall.revisions(flip, n2)
    assert r2[0]["score"] == -1 and r2[0]["was"]["score"] == 1


def test_530_a_repeated_first_score_keeps_the_first_as_the_read_model_did():
    rows = [{"kind": "score", "data_through": "d", "horizon": 1, "score": 1, "move": 0.01},
            {"kind": "score", "data_through": "d", "horizon": 1, "score": -1, "move": -0.01}]
    assert dailycall.latest_scores(rows)[("d", 1)]["score"] == 1


def test_531_the_read_model_keeps_the_decided_close_and_says_the_final_one(monkeypatch):
    from india import sealed
    monkeypatch.setattr(sealed, "read_index", lambda purpose, since, names: _ix(FINAL))
    got = readmodel.final_close("2026-12-18", 25808.10)
    assert got["close"] == 25728.55 and got["revised"]["decided"] == 25808.10 and "25,728.55" in got["revised"]["words"]
    assert readmodel.final_close("2026-12-17", 25660.25)["revised"] is None, "an unrevised close is not called revised"
    monkeypatch.setattr(sealed, "read_index", lambda *a: (_ for _ in ()).throw(OSError("no index")))
    assert readmodel.final_close("2026-12-18", 25808.10) == {"close": 25808.10, "revised": None, "final": False}, "no index file: the decided close stands, and nothing proves it final"


def test_531_the_brief_says_the_final_close_and_names_the_first_read():
    m = {"status": "ok", "data_through": "2026-12-18", "nifty_close": 25808.10, "close_final": 25728.55, "words": "an uptrend",
         "close_revised": {"decided": 25808.10, "final": 25728.55}}
    rm = {"market": m, "call": {}, "stock_book": {}, "decisions_today": {}, "sp1": {}, "learning": {}, "missing": []}
    line = readmodel.brief(rm)[0]
    assert "Nifty 25,729" in line and "first read 25,808" in line, line
    m.pop("close_final")
    m.pop("close_revised")
    assert "Nifty 25,808." in readmodel.brief(rm)[0], "a read model built before flag 531 still reads"


def test_530_the_morning_hunt_finds_a_revision_the_scorers_did_not_write():
    found = {"forecasts": [["2026-12-18", "bull", "neutral"]], "calls": [["2026-12-14", 1, 1, -1]]}
    now = P.scores(found, "2026-12-21")
    assert len(now) == 1 and "daily-call" in now[0], "18 Dec, three days old, is left to tonight's run; 14 Dec is not"
    out = P.scores(found, "2026-12-28")
    assert len(out) == 2 and "2026-12-18" in out[0] and "2026-12-14" in out[1]
    assert P.scores({"forecasts": [], "calls": []}, "2026-12-28") == []
    assert "could not be checked" in P.scores(None, "2026-12-28", "ModuleNotFoundError")[0], "a check that could not read is never a pass"



def test_530_the_morning_note_scorecard_and_yesterday_read_the_standing_scores(tmp_path, monkeypatch):
    from india import morningview
    monkeypatch.setattr(morningview, "_paper", lambda: tmp_path)
    fs = [_forecast("FC-rule", 0.40), _forecast("FC-reviewer", 0.46)]
    fs[1]["basis"] = "reviewer: test"
    rows = fs + [_first_score(f) for f in fs]
    rows += forecast.revisions(rows, _ix(FINAL))
    (tmp_path / "forecasts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    sc = morningview.scorecard({"call": {}, "sp1": {}})
    assert sc["forecasts"]["rule"] == {"n": 1, "hits": 0, "brier_mean": sc["forecasts"]["rule"]["brier_mean"]}
    assert sc["forecasts"]["reviewer"]["hits"] == 0 and sc["scores_revised"] == 2 and "corrected" in sc["scores_revised_words"]
    y = morningview.yesterday({"data_through": "2026-12-18", "market": {}, "call": {}})
    assert [p["outcome"] for p in y["predictions"]] == ["neutral", "neutral"] and not any(p["hit"] for p in y["predictions"])
