"""LS1-R: how Ananta reads the LifeSci-AI watch companies' quarterly results, and what it suggests (registration
india/registrations/ls1_results_playbook_v1.json, frozen 20 Dec 2026 on Madhav's "tell Ananta what to do with results, how to see them,
what to understand from them. What would be its possible actions and suggestions").

  python -m india.ls1results read     each member's newest quarter read by the playbook -> paper/shadow/ls1/results.json; one suggestion per
                                      company per quarter appended once to paper/shadow/ls1/suggestions.jsonl
  python -m india.ls1results score    each suggestion 20 sessions on, against the Nifty Pharma (does Ananta's read of results carry information?)
  python -m india.ls1results show

Suggestions are words to Madhav, never orders: no decision module imports this (tests/test_india_ls1results.py), the stock book's rules are
unchanged, and Rule B of docs/INDIA_LOCK.md holds. The figures come from the company's own filing (india/filingnumbers.py, sealed purpose
ls1_results); the events and the documents from the watch's own files (india/ls1events.py writes them); the standing from LS1's last row.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from india import filingnumbers, managed, paths

SPEC = Path(__file__).parent / "registrations" / "ls1_results_playbook_v1.json"
WATCH = Path(__file__).parent / "registrations" / "ls1_v1.json"
SINCE = "2026-10-16"
HORIZON = 20
MIN_READ = 20
CRORE = 1e7
FIT = {"REVIEW_HOLDING": -1, "NOTE_RISK": -1, "KEEP_WATCHING": 1, "WATCH_FOR_SETUP": 1}


def _dir() -> Path:
    d = paths.data_dir() / "paper" / "shadow" / "ls1"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def spec() -> dict:
    s = json.loads(SPEC.read_text())
    if not s.get("frozen_at"):
        raise RuntimeError("LS1-R is not frozen")
    return s


def _json(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


# ------------------------------------------------------------------------------------------------------------------------ pure parts

def extra(xml: str | None) -> dict:
    """The lines the playbook reads beside the headline, from the filing's own quarter (context OneD), in rupees."""
    if not xml:
        return {}
    f = lambda t: filingnumbers._num(filingnumbers._fact(xml, t))
    return {"expenses": f("Expenses"), "finance": f("FinanceCosts"), "dep": f("DepreciationDepletionAndAmortisationExpense"),
            "other_income": f("OtherIncome"), "exceptional": f("ExceptionalItemsBeforeTax"), "pbt": f("ProfitBeforeTax")}


def ebitda(rev: float | None, x: dict) -> float | None:
    if rev is None or x.get("expenses") is None:
        return None
    return rev - (x["expenses"] - (x.get("finance") or 0) - (x.get("dep") or 0))


def pct(now, was):
    return None if now is None or was is None or was <= 0 else round(100 * (now / was - 1), 1)


def tone_of(rev_yoy, prof_yoy, prof_now, prof_was, margin_pp) -> str:
    if rev_yoy is None:
        return "NOT_COMPARABLE"
    up_profit = (prof_yoy is not None and prof_yoy >= 10) or (prof_now is not None and prof_now > 0 and prof_was is not None and prof_was <= 0)
    if rev_yoy >= 10 and (margin_pp is None or margin_pp > -1) and up_profit:
        return "STRONGER"
    if rev_yoy < 0 or (prof_yoy is not None and prof_yoy <= -15) or (prof_now is not None and prof_now < 0) or (margin_pp is not None and margin_pp <= -3):
        return "WEAKER"
    return "MIXED"


def flags_of(rev_yoy, prof_yoy, x: dict) -> list[str]:
    out = []
    if (x.get("exceptional") or 0) != 0 or (prof_yoy is not None and abs(prof_yoy) > 50 and rev_yoy is not None and abs(rev_yoy) < 15):
        out.append("ONE_OFF")
    if x.get("other_income") and x.get("pbt") and x["pbt"] > 0 and x["other_income"] / x["pbt"] > 0.25:
        out.append("OTHER_INCOME_HEAVY")
    if rev_yoy is not None and abs(rev_yoy) > 40:
        out.append("LARGE_CHANGE")
    return out


def plant_colour(items: list[dict], words: dict) -> dict:
    """RED before GREEN before AMBER over the window's regulatory announcements; the newest decides among equals."""
    best = None
    for it in sorted(items, key=lambda x: x["when_ist"], reverse=True):
        t = it["text"].lower()
        c = next((k for k in ("RED", "GREEN", "AMBER") if any(re.search(w, t) for w in words[k])), None)
        if c and (best is None or ("RED", "GREEN", "AMBER").index(c) < ("RED", "GREEN", "AMBER").index(best["colour"])):
            best = {"colour": c, **it}
    return best or {"colour": "NONE"}


def suggest(tone: str, colour: str, held: bool, picked: bool, above_200d: bool | None, market: str | None) -> tuple[str, str]:
    if picked and (tone == "WEAKER" or colour == "RED"):
        return "LAST_LOOK_FLAG", "the paper book picked it for the next session while " + ("its latest quarter read weaker" if tone == "WEAKER" else "a plant reads red") + ": look twice (said, never a block)"
    if held and (tone == "WEAKER" or colour == "RED"):
        return "REVIEW_HOLDING", "held, and " + ("the quarter read weaker" if tone == "WEAKER" else "a plant reads red") + ": look at its stop and lot plan (newer lot first, core kept)"
    if market == "DISAGREES" and tone in ("STRONGER", "WEAKER"):
        return "STUDY_CASE", f"the quarter read {tone.lower()} but the stock moved the other way against the Nifty Pharma over 5 sessions: a case for the study list"
    if held and tone == "STRONGER":
        return "KEEP_WATCHING", "held, and the quarter read stronger: no change"
    if not held and tone == "STRONGER" and above_200d:
        return "WATCH_FOR_SETUP", "stronger quarter and above its 200-day average: watch for the book's own setup; results are context, the setup is the trigger"
    if not held and (tone == "WEAKER" or colour == "RED"):
        return "NOTE_RISK", "nothing to do; a reason to look twice if a setup appears"
    return "NO_ACTION", "nothing in the quarter asks for a change"


def reaction(closes: pd.Series, pharma: pd.Series, broadcast: pd.Timestamp) -> dict:
    """The stock against the Nifty Pharma after the filing: from the last close the filing could not have moved (the broadcast day's close
    when it came after 15:30 IST, else the session before) to 1, 5 and 20 sessions on."""
    c, ph = closes.dropna().sort_index(), pharma.dropna().sort_index()
    day = pd.Timestamp(broadcast.date())
    base_day = day if broadcast.hour * 60 + broadcast.minute >= 15 * 60 + 30 else day - pd.Timedelta(days=1)
    before = c[c.index <= base_day]
    if before.empty:
        return {}
    t0 = before.index[-1]
    after = c[c.index > t0]
    out = {"from": str(t0.date())}
    for n in (1, 5, 20):
        if len(after) >= n and t0 in ph.index:
            t = after.index[n - 1]
            p_after = ph[ph.index <= t]
            if len(p_after):
                out[f"d{n}_vs_pharma_pct"] = round(100 * ((after.iloc[n - 1] / c[t0]) - (p_after.iloc[-1] / ph[t0])), 2)
    return out


def market_reading(tone: str, r: dict) -> str | None:
    x = r.get("d5_vs_pharma_pct")
    if x is None or tone not in ("STRONGER", "WEAKER"):
        return None
    return "AGREES" if (x > 0) == (tone == "STRONGER") else "DISAGREES"


def _cr(v):
    return None if v is None else round(v / CRORE, 1)


def words_of(sym: str, r: dict) -> str:
    bits = [f"{sym} ({r['quarter_end']}): {r['tone'].lower().replace('_', ' ')}"]
    if r.get("revenue_yoy_pct") is not None:
        bits.append(f"revenue {r['revenue_yoy_pct']:+.0f}% on the year-ago quarter")
    if r.get("margin_pp") is not None:
        bits.append(f"EBITDA margin {r['margin_now_pct']:.0f}% ({r['margin_pp']:+.1f} points)")
    if r.get("profit_yoy_pct") is not None:
        bits.append(f"profit {r['profit_yoy_pct']:+.0f}%")
    if r["flags"]:
        bits.append("flags " + ", ".join(r["flags"]).lower().replace("_", " "))
    if r["plant"]["colour"] != "NONE":
        bits.append(f"plant {r['plant']['colour'].lower()}")
    if r.get("market"):
        bits.append(f"the market {r['market'].lower()}")
    return "; ".join(bits) + f". Suggestion: {r['suggestion'].replace('_', ' ').lower()} ({r['suggestion_why']})."


# ------------------------------------------------------------------------------------------------------------------------ read, score, show

def _pharma(asof: str) -> pd.Series:
    from india import sealed
    since = (dt.date.fromisoformat(asof) - dt.timedelta(days=420)).isoformat()
    ix = sealed.read_index("paper_context", since, ["NIFTY PHARMA"])
    ix["date"] = pd.to_datetime(ix["date"])
    return ix.set_index("date")["close"].astype(float).sort_index()


def read(heads: dict | None = None, bars: pd.DataFrame | None = None, pharma: pd.Series | None = None) -> dict:
    sp = spec()
    mems = json.loads(WATCH.read_text())["members"]
    syms = [m["symbol"] for m in mems]
    heads = filingnumbers.headline(syms, SINCE, purpose="ls1_results") if heads is None else heads
    ev = {b["symbol"]: b for b in (_json(_dir() / "events.json", {}) or {}).get("by_company") or []}
    dc = {b["symbol"]: b for b in (_json(_dir() / "docs.json", {}) or {}).get("by_company") or []}
    rows = _jsonl(_dir() / "rows.jsonl")
    last = {x["symbol"]: x for x in (rows[-1]["members"] if rows else [])}
    df = managed.bars() if bars is None else bars
    asof = str(df["date"].max().date())
    ph = _pharma(asof) if pharma is None else pharma
    out, sugg = {}, []
    sp_path = _dir() / "suggestions.jsonl"
    done = {(s["symbol"], s["quarter_end"]) for s in _jsonl(sp_path)}
    for m in mems:
        s, h = m["symbol"], heads.get(m["symbol"])
        if not h:
            out[s] = {"symbol": s, "bucket": m["bucket"], "status": "no results filing read since " + SINCE}
            continue
        x_now = extra(filingnumbers._file(h["source"], False))
        was = filingnumbers.parse(filingnumbers._file(h["year_ago_source"], False) or "") if h.get("year_ago_source") else None
        comparable = bool(was) and filingnumbers._quarter(h) and filingnumbers._quarter(was) and was.get("top_label") == h.get("top_label")
        x_was = extra(filingnumbers._file(h["year_ago_source"], False)) if comparable else {}
        rev_yoy = pct(h.get("top"), was.get("top")) if comparable else None
        prof_yoy = pct(h.get("profit"), was.get("profit")) if comparable and (h.get("profit") or 0) > 0 else None
        e_now, e_was = ebitda(h.get("top"), x_now), (ebitda(was.get("top"), x_was) if comparable else None)
        m_now = round(100 * e_now / h["top"], 1) if e_now is not None and h.get("top") else None
        m_was = round(100 * e_was / was["top"], 1) if e_was is not None and comparable and was.get("top") else None
        m_pp = round(m_now - m_was, 1) if m_now is not None and m_was is not None else None
        tone = tone_of(rev_yoy, prof_yoy, h.get("profit"), was.get("profit") if comparable else None, m_pp)
        st = last.get(s, {})
        bc = pd.Timestamp(h["broadcast"])
        closes = df[df["symbol"] == s].set_index("date")["close"]
        r = reaction(closes, ph, bc)
        mk = market_reading(tone, r)
        plant = plant_colour((ev.get(s) or {}).get("regulatory") or [], sp["regulatory_words"])
        sug, why = suggest(tone, plant["colour"], bool(st.get("held_by_paper_book")), bool(st.get("picked_next_session")),
                           (st.get("vs_200d_pct") or 0) > 0 if st.get("status") == "ok" else None, mk)
        fl = flags_of(rev_yoy, prof_yoy, x_now)
        if sug in ("REVIEW_HOLDING", "NOTE_RISK", "LAST_LOOK_FLAG") and ({"ONE_OFF", "LARGE_CHANGE"} & set(fl)):
            why += "; the flags say a one-off or a high year-ago base may explain part of it, so read the business without it"
        d = dc.get(s) or {}
        rec = {"symbol": s, "bucket": m["bucket"], "status": "ok", "quarter_end": h["quarter_end"], "broadcast": h["broadcast"], "nature": h.get("consolidated"),
               "revenue_cr": _cr(h.get("top")), "revenue_yoy_pct": rev_yoy, "profit_cr": _cr(h.get("profit")), "profit_yoy_pct": prof_yoy,
               "ebitda_cr": _cr(e_now), "margin_now_pct": m_now, "margin_was_pct": m_was, "margin_pp": m_pp,
               "comparable": comparable, "tone": tone, "flags": fl, "plant": plant, "reaction": r, "market": mk,
               "held": bool(st.get("held_by_paper_book")), "picked": bool(st.get("picked_next_session")), "vs_200d_pct": st.get("vs_200d_pct"),
               "management_said": {"outlook": [t["text"] for t in d.get("outlook") or [] if not t.get("asked")][:2],
                                   "rnd": [t["text"] for t in d.get("rnd") or [] if not t.get("asked")][:2],
                                   "ai": [t["text"] for t in d.get("ai") or [] if not t.get("asked")][:2]},
               "suggestion": sug, "suggestion_why": why, "source": h["source"]}
        rec["words"] = words_of(s, rec)
        out[s] = rec
        if (s, h["quarter_end"]) not in done and sug != "NO_ACTION":
            c0 = closes.dropna()
            sugg.append({"symbol": s, "quarter_end": h["quarter_end"], "suggestion": sug, "why": why, "tone": tone, "plant": plant["colour"],
                         "asof": asof, "close": float(c0.iloc[-1]) if len(c0) else None, "pharma": float(ph.iloc[-1]) if len(ph) else None,
                         "late": str(bc.date()) < (dt.date.fromisoformat(asof) - dt.timedelta(days=5)).isoformat(), "written_at": _now()})
    with sp_path.open("a") as fh:
        for x in sugg:
            fh.write(json.dumps(x, ensure_ascii=False) + "\n")
    tally = {}
    for r in out.values():
        if r.get("status") == "ok":
            tally[r["tone"]] = tally.get(r["tone"], 0) + 1
    by_sugg = {}
    for r in out.values():
        if r.get("status") == "ok" and r["suggestion"] != "NO_ACTION":
            by_sugg.setdefault(r["suggestion"], []).append(r["symbol"])
    res = {"study": "LS1-R", "built_at": _now(), "asof": asof, "since": SINCE, "tones": tally, "suggestions_now": by_sugg, "new_suggestions": len(sugg),
           "companies": out, "changes_decisions": False,
           "words": (f"Latest quarters of the {len(mems)} watched companies, read by the results playbook: "
                     + ", ".join(f"{n} {k.lower().replace('_', ' ')}" for k, n in sorted(tally.items())) + ". "
                     + ("Suggestions to Madhav: " + "; ".join(f"{k.lower().replace('_', ' ')}: {', '.join(v)}" for k, v in sorted(by_sugg.items())) + ". " if by_sugg else "")
                     + "Words to Madhav, never orders; no decision reads them.")}
    (_dir() / "results.json").write_text(json.dumps(res, indent=1, default=str, ensure_ascii=False))
    return res


def score(bars: pd.DataFrame | None = None, pharma: pd.Series | None = None) -> dict:
    ss = _jsonl(_dir() / "suggestions.jsonl")
    sc_path = _dir() / "suggestion_scores.jsonl"
    scored = _jsonl(sc_path)
    done = {(x["symbol"], x["quarter_end"]) for x in scored}
    todo = [x for x in ss if (x["symbol"], x["quarter_end"]) not in done and x["suggestion"] in FIT]
    new = 0
    if todo:
        df = managed.bars() if bars is None else bars
        ph = _pharma(str(df["date"].max().date())) if pharma is None else pharma
        with sc_path.open("a") as fh:
            for x in todo:
                c = df[df["symbol"] == x["symbol"]].set_index("date")["close"].dropna().sort_index()
                after = c[c.index > pd.Timestamp(x["asof"])]
                if len(after) < HORIZON or x.get("close") is None or not x.get("pharma"):
                    continue
                t = after.index[HORIZON - 1]
                p_t = ph[ph.index <= t]
                if p_t.empty:
                    continue
                rel = 100 * (after.iloc[HORIZON - 1] / x["close"] - p_t.iloc[-1] / x["pharma"])
                row = {"symbol": x["symbol"], "quarter_end": x["quarter_end"], "suggestion": x["suggestion"], "vs_pharma_pct": round(float(rel), 2),
                       "fits": bool(np.sign(rel) == FIT[x["suggestion"]]), "exit": str(t.date()), "scored_at": _now()}
                fh.write(json.dumps(row) + "\n")
                scored.append(row)
                new += 1
    fits = [x["fits"] for x in scored]
    o = {"study": "LS1-R score", "scored": len(scored), "new": new, "min_read": MIN_READ,
         "words": (f"{len(scored)} of the results suggestions scored 20 sessions on" + (f": {sum(fits)} of {len(fits)} fitted" if len(fits) >= MIN_READ else
                   f"; nothing is read into them before {MIN_READ}") + ".")}
    (_dir() / "suggestion_score.json").write_text(json.dumps(o, indent=1))
    return o


def show() -> dict:
    return _json(_dir() / "results.json") or {"study": "LS1-R", "words": "The results read is not built yet (the evening run builds it)."}


def main(argv: list[str]) -> int:
    fn = {"read": read, "score": score, "show": show}.get(argv[1] if len(argv) > 1 else "show")
    if fn is None:
        print(__doc__)
        return 2
    o = fn()
    print(json.dumps({k: v for k, v in o.items() if k != "companies"}, indent=1, default=str, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
