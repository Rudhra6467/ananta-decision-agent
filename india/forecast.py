"""The forecast ledger (Market Brain, decision plane): every expectation Ananta writes, before the fact, scored after it, never rewritten.

  python -m india.forecast verify        checks the hash chain and the timing rule over the whole ledger
  python -m india.forecast score [date]  scores the forecasts whose horizon has ended (appends score rows; forecasts are never edited)

Rules
- Append-only file paper/forecasts.jsonl (backed up to the private bucket since 29 Nov 2026). Each row carries prev_hash and hash = sha256(prev_hash + canonical JSON of the
  row without its hash): editing or deleting any earlier row breaks every hash after it, and verify() reports where.
- kind "pre_open" must be written before 09:15 IST of its session (made_at is checked against the IST open); "intraday" before its
  decision time; "event" before the event's public time.
- A forecast states scenarios with probabilities that sum to 1 (bull / bear / neutral), the neutral band, the horizon in sessions, the
  invalidation condition, and its basis (analogues, event type, playbook, or "none"). Confidence words are not accepted without numbers.
- Scores: direction hit, Brier score of the scenario probabilities, and the outcome return; written as separate rows referencing the
  forecast. The coin-flip and climatology baselines are scored beside every forecast, so skill is measured, not assumed.
- Revised closes (21 Dec 2026, flag 530; Madhav: "Yes to all your recommendations"): a score is written from the index close as Zerodha
  first gives it, and Zerodha can revise that close days later (18 Dec: 25,808.10 to 25,728.55, which turned an up day into a flat one).
  Every scoring run therefore also reads the closes again and appends a "score_revision" row for any score whose outcome, or whose
  return by more than REVISE (5 bp), no longer matches them. Nothing is edited: the first score and each revision stay in the chain, and
  latest_scores() gives the one that stands. Every reader of the scores reads them through latest_scores().
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
import uuid

from india import paths

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
LEDGER = paths.data_dir() / "paper" / "forecasts.jsonl"
REVISE = 0.0005                 # flag 530: a return that moved by more than 5 bp on the revised closes is written again
SCORE_KINDS = ("score", "score_revision")


def latest_scores(rows: list[dict]) -> dict[str, dict]:
    """forecast_id -> the score that stands: the first score, or the newest revision of it (rows in file order). Flag 530."""
    out: dict[str, dict] = {}
    for r in rows:
        if r.get("kind") in SCORE_KINDS and r.get("ref"):
            out[r["ref"]] = r
    return out


def _result(f: dict, ix) -> tuple[float, str] | None:
    """(return, outcome) of one forecast on the closes given, or None when its horizon has not ended on them."""
    s = ix[ix["index_name"] == f["subject"]].sort_values("date")
    dates = list(s["date"].astype(str).str[:10])
    if f["session"] not in dates:
        return None
    i = dates.index(f["session"])
    j = i + f["horizon_sessions"] - 1
    if j >= len(dates) or i == 0:
        return None
    ret = float(s["close"].iloc[j] / s["close"].iloc[i - 1] - 1)
    return ret, ("bull" if ret > f["neutral_band"] else ("bear" if ret < -f["neutral_band"] else "neutral"))


def _marks(f: dict, ret: float, outcome: str) -> dict:
    best = max(f["scenarios"], key=f["scenarios"].get)
    return {"outcome": outcome, "outcome_return": ret, "hit": best == outcome, "brier": _brier(f["scenarios"], outcome),
            "brier_coin_flip": _brier({"bull": 1 / 3, "bear": 1 / 3, "neutral": 1 / 3}, outcome)}


def revisions(rows: list[dict], ix) -> list[dict]:
    """The score_revision rows the closes in `ix` call for (none written here). Flag 530."""
    fcs = {r["forecast_id"]: r for r in rows if r.get("kind") == "forecast"}
    out = []
    for ref, s in latest_scores(rows).items():
        f = fcs.get(ref)
        if not f or s.get("outcome_return") is None:
            continue
        got = _result(f, ix)
        if got is None:
            continue
        ret, outcome = got
        if outcome == s.get("outcome") and abs(ret - float(s["outcome_return"])) <= REVISE:
            continue
        out.append({"kind": "score_revision", "ref": ref, **_marks(f, ret, outcome),
                    "was": {k: s.get(k) for k in ("outcome", "outcome_return", "hit")},
                    "why": "the index close behind the score was revised after it was written (flag 530)"})
    return out


def rescore(window_days: int = 60) -> dict:
    """Appends a score_revision for every standing score (session in the last `window_days`) that today's closes no longer give. Flag 530."""
    from india import sealed
    if not LEDGER.exists():
        return {"revised": 0}
    rows = [json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip()]
    fcs = {r["forecast_id"]: r for r in rows if r.get("kind") == "forecast"}
    first = (dt.date.today() - dt.timedelta(days=window_days)).isoformat()
    refs = [ref for ref in latest_scores(rows) if ref in fcs and fcs[ref]["session"] >= first]
    if not refs:
        return {"revised": 0}
    since = min(fcs[ref]["session"] for ref in refs)
    names = sorted({fcs[ref]["subject"] for ref in refs})
    ix = sealed.read_index("forecast_score", (dt.date.fromisoformat(since) - dt.timedelta(days=10)).isoformat(), names)
    keep = set(refs)
    new = [r for r in revisions(rows, ix) if r["ref"] in keep]
    for r in new:
        _append({**r, "revised_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")})
    return {"revised": len(new)}


def _canon(row: dict) -> str:
    return json.dumps({k: v for k, v in row.items() if k != "hash"}, sort_keys=True, separators=(",", ":"), default=str)


def _last_hash() -> str:
    if not LEDGER.exists():
        return "genesis"
    last = None
    with LEDGER.open() as fh:
        for line in fh:
            if line.strip():
                last = line
    return json.loads(last)["hash"] if last else "genesis"


def _append(row: dict) -> dict:
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    row["prev_hash"] = _last_hash()
    row["hash"] = hashlib.sha256((row["prev_hash"] + _canon(row)).encode()).hexdigest()
    with LEDGER.open("a") as fh:
        fh.write(json.dumps(row, default=str) + "\n")
    return row


def write(subject: str, session: str, scenarios: dict, horizon_sessions: int, invalidation: str, basis: str, kind: str = "pre_open",
          neutral_band: float = 0.003, decide_at_ist: str = "09:15", notes: str = "") -> dict:
    """Refuses a forecast written too late or with probabilities that do not sum to 1."""
    now = dt.datetime.now(dt.timezone.utc)
    p = {k: float(scenarios.get(k, 0)) for k in ("bull", "bear", "neutral")}
    if abs(sum(p.values()) - 1) > 1e-6 or any(v < 0 for v in p.values()):
        raise ValueError(f"scenario probabilities must be non-negative and sum to 1, got {p}")
    hh, mm = map(int, decide_at_ist.split(":"))
    deadline = dt.datetime.fromisoformat(session).replace(hour=hh, minute=mm, tzinfo=IST)
    if now >= deadline:
        raise ValueError(f"too late: a {kind} forecast for {session} must be written before {deadline.isoformat()}")
    row = {"kind": "forecast", "forecast_kind": kind, "forecast_id": "FC-" + uuid.uuid4().hex[:12], "made_at": now.isoformat(timespec="seconds"),
           "deadline": deadline.isoformat(), "subject": subject, "session": session, "scenarios": p, "neutral_band": neutral_band,
           "horizon_sessions": int(horizon_sessions), "invalidation": invalidation, "basis": basis, "notes": notes}
    return _append(row)


def verify() -> dict:
    """Recomputes every hash; reports the first broken row and any forecast written after its deadline."""
    if not LEDGER.exists():
        return {"ok": True, "rows": 0, "note": "no forecasts yet"}
    prev, n, late = "genesis", 0, []
    with LEDGER.open() as fh:
        for i, line in enumerate(fh, 1):
            if not line.strip():
                continue
            r = json.loads(line)
            if r.get("prev_hash") != prev or hashlib.sha256((prev + _canon(r)).encode()).hexdigest() != r.get("hash"):
                return {"ok": False, "rows": n, "broken_at_line": i, "note": "hash chain broken: an earlier row was edited, deleted or reordered"}
            if r["kind"] == "forecast" and dt.datetime.fromisoformat(r["made_at"]) >= dt.datetime.fromisoformat(r["deadline"]):
                late.append(r["forecast_id"])
            prev, n = r["hash"], n + 1
    return {"ok": not late, "rows": n, "late": late, "note": "chain intact" + (f"; {len(late)} late forecasts" if late else "")}


def _brier(p: dict, outcome: str) -> float:
    return sum((p[k] - (1.0 if k == outcome else 0.0)) ** 2 for k in ("bull", "bear", "neutral"))


def score(as_of: str | None = None) -> dict:
    """Scores forecasts whose horizon has ended, from index closes (current sessions are read through the logged forecast_score purpose)."""
    from india import sealed
    if not LEDGER.exists():
        return {"scored": 0}
    rows = [json.loads(x) for x in LEDGER.read_text().splitlines() if x.strip()]
    done = {r["ref"] for r in rows if r["kind"] == "score"}
    todo = [r for r in rows if r["kind"] == "forecast" and r["forecast_id"] not in done]
    n = 0
    if todo:
        since = min(r["session"] for r in todo)
        names = sorted({r["subject"] for r in todo})
        ix = sealed.read_index("forecast_score", (dt.date.fromisoformat(since) - dt.timedelta(days=10)).isoformat(), names)
        for r in todo:
            got = _result(r, ix)
            if got is None:
                continue
            _append({"kind": "score", "ref": r["forecast_id"], "scored_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                     **_marks(r, *got)})
            n += 1
    # flag 530 (21 Dec 2026): the closes are read again on every run; a score they no longer give gets a revision row
    return {"scored": n, **rescore()}


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    if cmd == "score":                       # flag 550: the scores are the first to use a day's close, so they make sure it is the official one
        from india import technicals
        print("closes:", technicals.official_first(), flush=True)
    print(json.dumps(verify() if cmd == "verify" else score(sys.argv[2] if len(sys.argv) > 2 else None), indent=1))
