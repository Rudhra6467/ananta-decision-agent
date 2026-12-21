"""LS1-E: the LifeSci-AI watch's events (registration india/registrations/ls1_events_v1.json, frozen 20 Dec 2026 on Madhav's "Yes, let's
add what all needed to have a complete understanding for ananta").

  python -m india.ls1events build    what the watched companies disclosed on live paper days, sorted into kinds -> paper/shadow/ls1/events.json;
                                     each new AI-kind announcement appended once to paper/shadow/ls1/ai_evidence.jsonl
  python -m india.ls1events show

Display and record only: no decision module imports it, and it reads the announcements only through the sealed loader's ls1_events purpose
with a constant start on or after the paper's first day (india/leakcheck.py checks both). Company disclosures, not verdicts.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from india import paths, sealed

SPEC = Path(__file__).parent / "registrations" / "ls1_events_v1.json"
WATCH = Path(__file__).parent / "registrations" / "ls1_v1.json"
EVENTS_START = "2026-10-16"      # the paper's first day: live paper days only
NOTABLE = ("REGULATORY", "DEAL", "AI", "POLICY", "RESULTS")


def _dir() -> Path:
    d = paths.data_dir() / "paper" / "shadow" / "ls1"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def spec() -> dict:
    s = json.loads(SPEC.read_text())
    if not s.get("frozen_at"):
        raise RuntimeError("LS1-E is not frozen")
    return s


def members() -> list[dict]:
    return json.loads(WATCH.read_text())["members"]


def kinds_of(category: str, text: str, rules: dict | None = None) -> list[str]:
    """The kinds an announcement carries, by the registered words (lower case, over category and subject together)."""
    rules = rules or spec()["kinds"]
    t = f" {category or ''} {text or ''} ".lower()
    out = []
    for k, r in rules.items():
        hit = any(w in t for w in r.get("any", [])) or any(re.search(p, t) for p in r.get("any_regex", []))
        if hit and r.get("and_text_has") and not any(w in t for w in r["and_text_has"]):
            hit = False
        if hit:
            out.append(k)
    return out


def summarise(df: pd.DataFrame, mems: list[dict], rules: dict, built_on: str) -> dict:
    by = {m["symbol"]: {"symbol": m["symbol"], "bucket": m["bucket"], "counts": {}, "latest": [], "last_results_line": None} for m in mems}
    items = []
    for r in df.itertuples(index=False):
        ks = kinds_of(r.category, r.text, rules)
        when = str(pd.Timestamp(r.exchdisstime))[:16]
        items.append({"symbol": r.symbol, "when_ist": when, "kinds": ks, "category": r.category, "text": str(r.text or "")[:200]})
        b = by.get(r.symbol)
        if b is None:
            continue
        for k in ks:
            b["counts"][k] = b["counts"].get(k, 0) + 1
        if "RESULTS" in ks:
            b["last_results_line"] = {"when_ist": when, "text": str(r.text or "")[:160]}
    for s, b in by.items():
        mine = [x for x in items if x["symbol"] == s and set(x["kinds"]) & set(NOTABLE)]
        b["latest"] = sorted(mine, key=lambda x: x["when_ist"], reverse=True)[:3]
    totals = {k: sum(b["counts"].get(k, 0) for b in by.values()) for k in rules}
    recent = sorted((x for x in items if set(x["kinds"]) & {"REGULATORY", "DEAL", "AI", "POLICY"}), key=lambda x: x["when_ist"], reverse=True)[:8]
    w = (f"Since {EVENTS_START}, the {len(by)} watched companies made {len(items)} exchange announcements: "
         + ", ".join(f"{n} {k.lower()}" for k, n in totals.items()) + ". Company disclosures, not verdicts; no decision reads them.")
    return {"study": "LS1-E", "built_on": built_on, "built_at": _now(), "since": EVENTS_START, "announcements": len(items), "totals": totals,
            "recent_notable": recent, "by_company": list(by.values()), "words": w}


def build() -> dict:
    sp, mems = spec(), members()
    df = sealed.read_announcements("ls1_events", EVENTS_START, [m["symbol"] for m in mems])
    out = summarise(df, mems, sp["kinds"], dt.datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat())   # the Indian date, as the lost-runs check reads it
    (_dir() / "events.json").write_text(json.dumps(out, indent=1, default=str, ensure_ascii=False))
    p = _dir() / "ai_evidence.jsonl"
    seen = {(x["symbol"], x["when_ist"], x["text"]) for x in map(json.loads, p.read_text().splitlines())} if p.exists() else set()
    new = 0
    with p.open("a") as fh:
        for r in df.itertuples(index=False):
            if "AI" in kinds_of(r.category, r.text, sp["kinds"]):
                key = (r.symbol, str(pd.Timestamp(r.exchdisstime))[:16], str(r.text or "")[:200])
                if key not in seen:
                    fh.write(json.dumps({"symbol": key[0], "when_ist": key[1], "text": key[2], "category": r.category, "first_seen": _now()}, ensure_ascii=False) + "\n")
                    seen.add(key)
                    new += 1
    out["ai_evidence_new"] = new
    return out


def show() -> dict:
    p = _dir() / "events.json"
    if p.exists():
        return json.loads(p.read_text())
    return {"study": "LS1-E", "words": "The LifeSci-AI watch's event lines are not built yet (the evening run builds them)."}


def main(argv: list[str]) -> int:
    fn = {"build": build, "show": show}.get(argv[1] if len(argv) > 1 else "show")
    if fn is None:
        print(__doc__)
        return 2
    o = fn()
    print(json.dumps({k: v for k, v in o.items() if k not in ("by_company",)}, indent=1, default=str, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
