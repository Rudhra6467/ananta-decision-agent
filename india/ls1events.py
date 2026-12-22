"""LS1-E: the LifeSci-AI watch's events (registration india/registrations/ls1_events_v1.json, frozen 20 Dec 2026 on Madhav's "Yes, let's
add what all needed to have a complete understanding for ananta").

  python -m india.ls1events build    what the watched companies disclosed on live paper days, sorted into kinds -> paper/shadow/ls1/events.json;
                                     each new AI-kind announcement appended once to paper/shadow/ls1/ai_evidence.jsonl
  python -m india.ls1events docs     the members' investor presentations, press releases and call transcripts on live paper days: each PDF
                                     fetched once (bronze/ls1_docs, kept on this Mac), its text searched for AI, R&D and outlook lines
                                     -> paper/shadow/ls1/docs.json; AI lines appended once to ai_evidence.jsonl (source: document)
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
        if "REGULATORY" in ks:
            b.setdefault("regulatory", []).append({"when_ist": when, "text": str(r.text or "")[:200]})
    for s, b in by.items():
        b["regulatory"] = sorted(b.get("regulatory", []), key=lambda x: x["when_ist"], reverse=True)[:6]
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


DOC_KINDS = ("Investor Presentation", "Press Release")
MAX_NEW_DOCS = 30                 # PDFs fetched per run (one polite request each); the rest wait for the next evening
MAX_PAGES = 80
SNIPS = 3
RND = r"(r\s?&\s?d|research and development)"
OUTLOOK = r"(guidance|outlook|we expect|we remain confident|going forward|next year|fy2[0-9] ?(?:target|guidance))"


def _wanted(category: str, text: str) -> bool:
    c, t = str(category or ""), str(text or "").lower()
    return c in DOC_KINDS or ("con. call" in c.lower() and "transcript" in t)


def _pdf_text(body: bytes) -> str:
    import io

    from pypdf import PdfReader
    r = PdfReader(io.BytesIO(body))
    return "\n".join((pg.extract_text() or "") for pg in r.pages[:MAX_PAGES])


NUMBER = r"\d[\d,.]*\s?(?:%|percent|per cent|crore|cr\b|million|mn\b|billion|bn\b)"
NOT_SAID = r"forward[- ]looking|safe harbou?r|disclaimer|e-mail|phone:|\+91"


def snippets(text: str, pattern: str, need_number: bool = False, n: int = SNIPS) -> list[dict]:
    """Up to n sentences of a document that match `pattern` (lower case), each at most 240 characters. A sentence with a question mark is
    kept as asked (an analyst's question on the call, not the company's own words); disclaimers and contact lines are left out; with
    need_number, only sentences with an amount or a share in them (R&D spend is said as a figure)."""
    flat = re.sub(r"\s+", " ", text)
    out, seen = [], set()
    for sent in re.split(r"(?<=[.!?;])\s+|\s\u2022\s", flat):
        low = sent.lower()
        if not re.search(pattern, low) or re.search(NOT_SAID, low) or (need_number and not re.search(NUMBER, low)):
            continue
        s2 = sent.strip()[:240]
        if s2 and s2 not in seen:
            seen.add(s2)
            out.append({"text": s2, "asked": "?" in sent})
        if len(out) >= n:
            break
    return out


def docs(fetcher=None, max_new: int = MAX_NEW_DOCS) -> dict:
    sp, mems = spec(), members()
    ai_rx = "|".join(sp["kinds"]["AI"]["any_regex"])
    df = sealed.read_announcements("ls1_events", EVENTS_START, [m["symbol"] for m in mems])
    keep = pd.Series([_wanted(c, t) for c, t in zip(df["category"], df["text"])], index=df.index, dtype=bool)
    df = df[keep & df["attchmntFile"].fillna("").astype(str).str.startswith("http")]
    store = paths.data_dir() / "bronze" / "ls1_docs"
    p = _dir() / "docs.json"
    old = json.loads(p.read_text()) if p.exists() else {}
    read = old.get("read_log") or {}                 # the per-document log (the count beside it is "read")
    fetched = 0
    for r in df.sort_values("exchdisstime", ascending=False).itertuples(index=False):
        url = str(r.attchmntFile)
        name = url.rsplit("/", 1)[-1]
        if url in read:
            continue
        f = store / r.symbol / name
        body = f.read_bytes() if f.exists() else None
        if body is None:
            if fetched >= max_new:
                continue
            try:
                if fetcher is None:
                    from india import nse
                    fetcher = nse.Fetcher(rate_s=1.5)
                st, body, _ = fetcher.get(url)
            except Exception:  # noqa: BLE001
                st, body = 0, None
            fetched += 1
            if st != 200 or not body or not body[:5] == b"%PDF-":
                read[url] = {"symbol": r.symbol, "status": f"not read (status {st})", "when_ist": str(pd.Timestamp(r.exchdisstime))[:16]}
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_bytes(body)
        try:
            text = _pdf_text(body)
        except Exception as e:  # noqa: BLE001
            read[url] = {"symbol": r.symbol, "status": f"not read ({type(e).__name__})", "when_ist": str(pd.Timestamp(r.exchdisstime))[:16]}
            continue
        read[url] = {"symbol": r.symbol, "status": "read", "category": r.category, "when_ist": str(pd.Timestamp(r.exchdisstime))[:16],
                     "subject": str(r.text or "")[:160], "chars": len(text), "ai": snippets(text, ai_rx), "rnd": snippets(text, RND, need_number=True),
                     "outlook": snippets(text, OUTLOOK)}
    by: dict = {m["symbol"]: {"symbol": m["symbol"], "docs_read": 0, "ai": [], "rnd": [], "outlook": []} for m in mems}
    for url, x in sorted(read.items(), key=lambda kv: kv[1].get("when_ist", ""), reverse=True):
        b = by.get(x["symbol"])
        if b is None or x.get("status") != "read":
            continue
        b["docs_read"] += 1
        for k in ("ai", "rnd", "outlook"):
            for t in x.get(k) or []:
                if len(b[k]) < SNIPS and not (k != "ai" and t.get("asked")):
                    b[k].append({"when_ist": x["when_ist"], "doc": x["category"], **t})
    ev = _dir() / "ai_evidence.jsonl"
    seen = {(y["symbol"], y["when_ist"], y["text"]) for y in map(json.loads, ev.read_text().splitlines())} if ev.exists() else set()
    new_ai = 0
    with ev.open("a") as fh:
        for url, x in read.items():
            for t in x.get("ai") or []:
                if t.get("asked"):
                    continue                      # an analyst's question is not the company's own evidence
                key = (x["symbol"], x["when_ist"], t["text"])
                if key not in seen:
                    fh.write(json.dumps({"symbol": key[0], "when_ist": key[1], "text": t["text"], "category": x.get("category"), "source": "document", "url": url,
                                         "first_seen": _now()}, ensure_ascii=False) + "\n")
                    seen.add(key)
                    new_ai += 1
    waiting = int(sum(1 for r in df.itertuples(index=False) if str(r.attchmntFile) not in read))
    n_read = sum(1 for x in read.values() if x.get("status") == "read")
    with_ai = sorted(s for s, b in by.items() if any(not t.get("asked") for t in b["ai"]))
    out = {"study": "LS1-E docs", "built_at": _now(), "since": EVENTS_START, "documents": len(df), "read": n_read, "waiting": waiting, "fetched_now": fetched,
           "ai_evidence_new": new_ai, "companies_naming_ai": with_ai, "by_company": list(by.values()), "read_log": read,
           "words": (f"{n_read} of {len(df)} investor presentations, press releases and call transcripts read since {EVENTS_START}"
                     + (f" ({waiting} wait for the next evenings)" if waiting else "") + f"; {len(with_ai)} companies name AI in their own words"
                     + (f" ({', '.join(with_ai)})" if with_ai else "") + ". The companies' own words, not proof.")}
    p.write_text(json.dumps(out, indent=1, default=str, ensure_ascii=False))
    return out


def show() -> dict:
    p = _dir() / "events.json"
    if p.exists():
        return json.loads(p.read_text())
    return {"study": "LS1-E", "words": "The LifeSci-AI watch's event lines are not built yet (the evening run builds them)."}


def main(argv: list[str]) -> int:
    fn = {"build": build, "docs": docs, "show": show}.get(argv[1] if len(argv) > 1 else "show")
    if fn is None:
        print(__doc__)
        return 2
    o = fn()
    print(json.dumps({k: v for k, v in o.items() if k not in ("by_company", "read_log")}, indent=1, default=str, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
