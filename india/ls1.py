"""LS1: the LifeSci-AI theme watch (India). A forward SHADOW (registration india/registrations/ls1_v1.json, frozen 20 Dec 2026 on Madhav's
"Yes please. Let's teach Ananta these and make sure everything is connected well.").

  python -m india.ls1 record    evening, after SF1: one sealed row for the next session (each member's standing, the basket, the control)
  python -m india.ls1 score     evening: every row whose 20 sessions have closed is scored once (basket, control, Nifty 50)
  python -m india.ls1 show      the summary the read model carries (section lifesci_watch)
  python -m india.ls1 members   the registered list with buckets and the sourced AI evidence

A watch, not a rule. It changes no decision: no decision module imports it (tests/test_india_ls1.py checks), it reads only what SF1 and the
managed book already read (india/managed.bars, the Nifty 500 list, india/sealed.read_index purpose paper_context) plus the
read model's last stock-book page (which members the paper book holds or picked), and it writes only under paper/shadow/ls1/. A row is
written once per entry session, chained by sha to the row before it and to the frozen spec, and refused on or after 09:15 IST of its entry
session, so it is a record of the evening, never hindsight. A scored row is never rewritten.
"""
from __future__ import annotations

import contextlib
import datetime as dt
import fcntl
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from india import costs, managed, paths

SPEC = Path(__file__).parent / "registrations" / "ls1_v1.json"
START = "2026-12-21"            # the first entry session; earlier rows are refused
HORIZON = 20                    # sessions, counting the entry session
MIN_READ = 20                   # scored rows before any reading is spoken
CLAIM_ROWS = 240                # about 12 months: no claim before


def _dir() -> Path:
    d = paths.data_dir() / "paper" / "shadow" / "ls1"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def code_sha() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]


def spec() -> dict:
    return json.loads(SPEC.read_text())


def spec_sha() -> str:
    if not spec().get("frozen_at"):
        raise RuntimeError("LS1 is not frozen: nothing is recorded before the registration is")
    return hashlib.sha256(SPEC.read_bytes()).hexdigest()[:16]


def members() -> list[dict]:
    return spec()["members"]


def tag(symbol: str) -> str | None:
    """The member's bucket, or None: the one-line tag any reader may show beside a stock (a label, never a reason to trade)."""
    return next((m["bucket"] for m in members() if m["symbol"] == symbol), None)


@contextlib.contextmanager
def _locked():
    with (_dir() / ".lock").open("w") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


# ---- small helpers, written here on purpose: SF1's test forbids any module from importing SF1, and LS1 must not lean on another study

def _jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def _sha(row: dict) -> str:
    return hashlib.sha256(json.dumps({k: v for k, v in row.items() if k != "sha"}, sort_keys=True).encode()).hexdigest()


def chain_ok(rows: list[dict]) -> tuple[bool, str]:
    prev = ""
    for i, r in enumerate(rows):
        if r.get("prev_sha", "") != prev or _sha(r) != r.get("sha"):
            return False, f"row {i} ({r.get('entry_session')}) breaks the chain"
        prev = r["sha"]
    return True, "chain intact"


def _chained_append(p: Path, row: dict, rows: list[dict]) -> dict:
    row = dict(row, prev_sha=rows[-1]["sha"] if rows else "")
    row["sha"] = _sha(row)
    with p.open("a") as fh:
        fh.write(json.dumps(row, sort_keys=True, default=str) + "\n")
    rows.append(row)
    return row


def regime_of(closes: pd.Series, asof: str) -> dict:
    """The Nifty 50 regime as SF1 and SP3 define it: FALLING below both its 50- and 200-day averages, RISING above both, MIXED otherwise."""
    s = closes.dropna().sort_index()
    s = s[s.index <= pd.Timestamp(asof)]
    if s.empty or s.index[-1] != pd.Timestamp(asof):
        return {"regime": "MISSING", "why": f"no Nifty 50 row on {asof}"}
    if len(s) < 200:
        return {"regime": "MISSING", "why": f"only {len(s)} Nifty 50 closes, 200 needed"}
    c, a50, a200 = float(s.iloc[-1]), float(s.tail(50).mean()), float(s.tail(200).mean())
    reg = "FALLING" if c < a50 and c < a200 else "RISING" if c > a50 and c > a200 else "MIXED"
    return {"regime": reg, "nifty_close": round(c, 2)}


def universe(feats: pd.DataFrame, n500: set, asof: str, c: dict) -> list[str]:
    """Nifty 500 names with a bar on `asof` clearing the managed book's price and turnover floors (SF1's universe rule)."""
    if feats.empty or "symbol" not in feats:
        return []
    f = feats[feats["symbol"].isin(n500) & (feats["date"] == asof)]
    f = f[f["close"] >= c["min_price_inr"]]
    if "turnover_med60" in f and f["turnover_med60"].notna().any():
        f = f[f["turnover_med60"].fillna(0) >= c["min_turnover_cr"] * 1e7]
    return sorted(f["symbol"].tolist())


def _nifty(asof: str) -> pd.Series:
    from india import sealed
    since = (dt.date.fromisoformat(asof) - dt.timedelta(days=420)).isoformat()
    ix = sealed.read_index("paper_context", since, ["NIFTY 50"])
    ix["date"] = pd.to_datetime(ix["date"])
    return ix.set_index("date")["close"].astype(float).sort_index()


SECTORS = {"pharma_bps": "NIFTY PHARMA", "healthcare_bps": "NIFTY HEALTHCARE"}


def _sectors(asof: str) -> dict:
    """The theme's two sector yardsticks (ls1_events_v1.json), read like the Nifty 50 (purpose paper_context). Missing reads as absent."""
    try:
        from india import sealed
        since = (dt.date.fromisoformat(asof) - dt.timedelta(days=420)).isoformat()
        ix = sealed.read_index("paper_context", since, list(SECTORS.values()))
        ix["date"] = pd.to_datetime(ix["date"])
        return {k: ix[ix["index_name"] == n].set_index("date")["close"].astype(float).sort_index() for k, n in SECTORS.items() if (ix["index_name"] == n).any()}
    except Exception:   # noqa: BLE001
        return {}


def stock_ret(opens: pd.Series, closes: pd.Series, t0: pd.Timestamp, t1: pd.Timestamp) -> float | None:
    if t0 not in opens.index or not np.isfinite(opens.get(t0, np.nan)) or opens[t0] <= 0:
        return None
    cl = closes[(closes.index >= t0) & (closes.index <= t1)].dropna()
    return float(cl.iloc[-1] / opens[t0] - 1) if len(cl) else None


def nw_t(x: np.ndarray, lags: int = 19) -> float | None:
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 3:
        return None
    e = x - x.mean()
    v = float(e @ e) / n
    for L in range(1, min(lags, n - 1) + 1):
        v += 2 * (1 - L / (lags + 1)) * float(e[L:] @ e[:-L]) / n
    return float(x.mean() / np.sqrt(v / n)) if v > 0 else None


def round_trip_bps(slot: float = 10_000.0) -> float | None:
    try:
        return round(1e4 * (costs.cost("delivery", "buy", slot) + costs.cost("delivery", "sell", slot)) / slot, 1)
    except Exception:  # noqa: BLE001
        return None


# ------------------------------------------------------------------------------------------------------------------------ pure parts

def standing(feats: pd.DataFrame, asof: str, n500: set, c: dict, held: set, picked: set) -> list[dict]:
    """Each member's line on the evening. A member without a bar on `asof` reads MISSING, never dropped."""
    f = feats[feats["date"] == asof].set_index("symbol") if not feats.empty else pd.DataFrame()
    out = []
    for m in members():
        s = m["symbol"]
        line = {"symbol": s, "bucket": m["bucket"], "in_nifty500": s in n500, "held_by_paper_book": s in held, "picked_next_session": s in picked}
        if s not in f.index:
            out.append({**line, "status": "MISSING"})
            continue
        r = f.loc[s]
        turn = r.get("turnover_med60")
        floors = bool(r["close"] >= c["min_price_inr"] and (turn is None or not np.isfinite(turn) or turn >= c["min_turnover_cr"] * 1e7))
        out.append({**line, "status": "ok", "close": round(float(r["close"]), 2), "vs_50d_pct": round(float(100 * (r["close"] / r["sma50"] - 1)), 2),
                    "vs_200d_pct": round(float(100 * (r["close"] / r["sma200"] - 1)), 2), "ret_20_pct": round(100 * float(r["ret_20"]), 2),
                    "clears_floors": floors})
    return out


def control(universe_syms: list[str], exclude: set, asof: str, n: int) -> list[str]:
    pool = sorted(set(universe_syms) - exclude)
    key = lambda s: hashlib.sha256(f"{s}|{asof}|LS1".encode()).hexdigest()
    return sorted(sorted(pool, key=key)[:n])


def breadth(lines: list[dict]) -> dict:
    ok = [x for x in lines if x["status"] == "ok"]
    return {"members": len(lines), "with_bar": len(ok), "above_200d": int(sum(x["vs_200d_pct"] > 0 for x in ok)),
            "above_50d": int(sum(x["vs_50d_pct"] > 0 for x in ok)), "held_by_paper_book": int(sum(x["held_by_paper_book"] for x in lines)),
            "picked_next_session": int(sum(x["picked_next_session"] for x in lines))}


def score_row(row: dict, opens: pd.DataFrame, closes: pd.DataFrame, sessions: pd.DatetimeIndex, nifty: pd.Series,
              sectors: dict | None = None) -> dict | None:
    s = sessions[sessions >= pd.Timestamp(row["entry_session"])]
    if len(s) < HORIZON:
        return None
    out = {"entry_session": row["entry_session"], "asof": row["asof"], "regime": row["regime"], "row_sha": row["sha"], "scored_at": _now()}
    if s[0] != pd.Timestamp(row["entry_session"]):
        return {**out, "void": "the entry session did not trade", "basket": {"n": 0, "mean_bps": None}, "control": {"n": 0, "mean_bps": None}, "excess_bps": None}
    t0, t1 = s[0], s[HORIZON - 1]
    out["exit_session"] = str(t1.date())
    for b in ("basket", "control"):
        rets = [r for x in row.get(b) or [] if x in opens and x in closes and (r := stock_ret(opens[x], closes[x], t0, t1)) is not None]
        out[b] = {"n": len(rets), "left_out": len(row.get(b) or []) - len(rets), "mean_bps": round(1e4 * float(np.mean(rets)), 2) if rets else None}
    def _chg(x: pd.Series) -> float | None:          # close of t0 to close of t1 (the indices have no open here)
        x = x[(x.index >= t0) & (x.index <= t1)].dropna()
        return round(1e4 * float(x.iloc[-1] / x.iloc[0] - 1), 2) if len(x) > 1 else None
    out["nifty_bps"] = _chg(nifty)
    for k, x in (sectors or {}).items():               # 20 Dec 2026 (ls1_events_v1.json sector_yardsticks): the plain sector beside the group
        out[k] = _chg(x)
    b, k = out["basket"]["mean_bps"], out["control"]["mean_bps"]
    out["excess_bps"] = round(b - k, 2) if b is not None and k is not None else None
    return out


def summarise(rows: list[dict], scores: list[dict]) -> dict:
    live = [x for x in scores if not x.get("void") and x.get("excess_bps") is not None]
    last = rows[-1] if rows else None
    o = {"study": "LS1", "title": spec()["title"], "rows": len(rows), "scored": len(live), "min_read": MIN_READ, "claim_rows": CLAIM_ROWS,
         "round_trip_bps": round_trip_bps(), "changes_decisions": False,
         "members": [{"symbol": m["symbol"], "bucket": m["bucket"], "why": m["why"]} | ({"ai_evidence": m["ai_evidence"]} if m.get("ai_evidence", "").lower() != "not yet sourced" else {})
                     for m in members()],
         "buckets": spec()["buckets"], "not_advice": spec()["what_it_is_not"]}
    if last:
        o["last_row"] = {"entry_session": last["entry_session"], "regime": last["regime"], "breadth": last["breadth"],
                         "basket": len(last["basket"]), "held": sorted(x["symbol"] for x in last["members"] if x["held_by_paper_book"]),
                         "picked": sorted(x["symbol"] for x in last["members"] if x["picked_next_session"])}
    if len(live) >= MIN_READ:
        ex = np.array([x["excess_bps"] for x in live], float)
        vs_ph = [x["basket"]["mean_bps"] - x["pharma_bps"] for x in live if x.get("pharma_bps") is not None and x["basket"]["mean_bps"] is not None]
        o["reading"] = {"vs_pharma_bps_mean": round(float(np.mean(vs_ph)), 1) if vs_ph else None, "excess_bps_mean": round(float(ex.mean()), 1), "nw_t": (round(t, 2) if (t := nw_t(ex)) is not None else None),
                        "by_regime": {g: round(float(np.mean([x["excess_bps"] for x in live if x["regime"] == g])), 1)
                                      for g in sorted({x["regime"] for x in live})}}
    o["events"] = _events()
    o["documents"] = _docs()
    o["results"] = _results()
    o["words"] = words(o)
    return o


def _docs() -> dict:
    """The documents' lines (india/ls1events.py docs): how many were read and which companies name AI in their own words."""
    d = _readjson("docs.json")
    if not d:
        return {"status": "not built yet"}
    return {"status": "ok", "read": d.get("read"), "documents": d.get("documents"), "companies_naming_ai": d.get("companies_naming_ai"), "words": d.get("words")}


def _results() -> dict:
    """The results read (india/ls1results.py): the tones, the suggestions to Madhav and each company's one line."""
    r = _readjson("results.json")
    if not r:
        return {"status": "not built yet"}
    sc = _readjson("suggestion_score.json") or {}
    return {"status": "ok", "asof": r.get("asof"), "tones": r.get("tones"), "suggestions_now": r.get("suggestions_now"),
            "lines": {k: v.get("words") for k, v in (r.get("companies") or {}).items() if v.get("words")}, "score": sc.get("words"), "words": r.get("words")}


def _readjson(name: str):
    try:
        return json.loads((_dir() / name).read_text())
    except (OSError, ValueError):
        return None


def _events() -> dict:
    """The event lines (india/ls1events.py writes them each evening), read from their file: totals, the few newest notable ones, the words."""
    try:
        e = json.loads((_dir() / "events.json").read_text())
    except (OSError, ValueError):
        return {"status": "not built yet"}
    return {"status": "ok", "since": e.get("since"), "built_on": e.get("built_on"), "totals": e.get("totals"), "recent_notable": (e.get("recent_notable") or [])[:5],
            "results_lines": {b["symbol"]: b["last_results_line"] for b in e.get("by_company") or [] if b.get("last_results_line")}, "words": e.get("words")}


def words(o: dict) -> str:
    w = "LifeSci-AI watch (LS1, a shadow; no decision uses it): "
    lr = o.get("last_row")
    if not lr:
        return w + f"{len(members())} companies registered; the first evening's row is not written yet."
    b = lr["breadth"]
    w += (f"{b['members']} companies watched, {b['with_bar']} with a bar on the last evening; {b['above_200d']} above their 200-day average and "
          f"{b['above_50d']} above their 50-day. The paper book holds {b['held_by_paper_book']}" + (f" ({', '.join(lr['held'])})" if lr["held"] else "")
          + f" and picked {b['picked_next_session']} for the next session. ")
    ev = " ".join(x for x in ((o.get("results") or {}).get("words"), (o.get("events") or {}).get("words"), (o.get("documents") or {}).get("words")) if x)
    if "reading" not in o:
        return w + f"{o['scored']} of {o['min_read']} rows scored: nothing is read into the group's returns yet." + (f" {ev}" if ev else "")
    r = o["reading"]
    claim = "" if o["scored"] >= o["claim_rows"] else f" A reading, not a claim: no claim before {o['claim_rows']} rows (about 12 months)."
    return w + (f"Over {o['scored']} scored rows the group ran {r['excess_bps_mean']:+.0f} basis points against random liquid stocks over 20 sessions "
                f"before costs (t {r['nw_t']})" + (f", and {r['vs_pharma_bps_mean']:+.0f} against the Nifty Pharma" if r.get("vs_pharma_bps_mean") is not None else "")
                + f".{claim}" + (f" {ev}" if ev else ""))


# ------------------------------------------------------------------------------------------------------------------------ record, score, show

def _readmodel() -> tuple[set, set]:
    """Which members the stock paper book holds, and which it picked for the next session, from the read model's last page (its own words)."""
    try:
        rm = json.loads((paths.data_dir() / "readmodel" / "latest.json").read_text())
    except (OSError, ValueError):
        return set(), set()
    held = {p.get("symbol") for p in (rm.get("stock_book") or {}).get("positions") or []}
    picked = {c.get("symbol") for c in (rm.get("decisions_today") or {}).get("chosen") or []}
    return held, picked


def record(day: str | None = None, bars: pd.DataFrame | None = None, nifty: pd.Series | None = None, n500: set | None = None,
           held: set | None = None, picked: set | None = None) -> dict:
    sha = spec_sha()
    if not managed.holidays():
        raise RuntimeError("LS1: the exchange holiday calendar could not be read, so the next session is not known; nothing is written")
    with _locked():
        df = managed.bars() if bars is None else bars
        asof = day or str(df["date"].max().date())
        entry = managed.next_session(dt.date.fromisoformat(asof)).isoformat()
        if entry < START:
            return {"status": "refused", "words": f"LS1 records entry sessions from {START}; {entry} is earlier"}
        p = _dir() / "rows.jsonl"
        rows = _jsonl(p)
        ok, why = chain_ok(rows)
        if not ok:
            raise RuntimeError(f"LS1 rows: {why}; nothing is written on a broken chain")
        if rows and rows[0]["spec_sha"] != sha:
            raise RuntimeError(f"LS1's registration changed after its first row ({rows[0]['spec_sha']} -> {sha}); a new list is ls1_v2.json")
        if any(r["entry_session"] == entry for r in rows):
            return {"status": "kept", "entry_session": entry, "words": f"LS1's row for {entry} was already written; it is kept"}
        managed.refuse_late(entry)
        n500 = set(managed.nifty500()) if n500 is None else n500
        want = n500 | {m["symbol"] for m in members()}
        feats = managed.features(df[df["symbol"].isin(want)], asof)
        c = managed.cfg()
        if held is None or picked is None:
            h, k = _readmodel()
            held, picked = (h if held is None else held), (k if picked is None else picked)
        lines = standing(feats, asof, n500, c, held, picked)
        basket = sorted(x["symbol"] for x in lines if x["status"] == "ok" and x["clears_floors"])
        u = universe(feats, n500, asof, c)
        reg = regime_of(_nifty(asof) if nifty is None else nifty, asof)
        row = {"study": "LS1", "spec_sha": sha, "code_sha": code_sha(), "asof": asof, "entry_session": entry, "written_at": _now(), **reg,
               "members": lines, "breadth": breadth(lines), "basket": basket,
               "control": control(u, {m["symbol"] for m in members()}, asof, len(basket)), "n_universe": len(u)}
        managed.refuse_late(entry)
        row = _chained_append(p, row, rows)
    return {"status": "written", "entry_session": entry, "regime": row["regime"], "basket": len(basket), "words": words(summarise(rows, []))}


def score(bars: pd.DataFrame | None = None, nifty: pd.Series | None = None) -> dict:
    with _locked():
        rows = _jsonl(_dir() / "rows.jsonl")
        sp = _dir() / "scores.jsonl"
        scored = _jsonl(sp)
        for name, xs in (("rows", rows), ("scores", scored)):
            ok, why = chain_ok(xs)
            if not ok:
                raise RuntimeError(f"LS1 {name}: {why}; nothing is scored on a broken chain")
        done = {x["entry_session"] for x in scored}
        todo = [r for r in rows if r["entry_session"] not in done]
        new = 0
        if todo:
            df = (managed.bars() if bars is None else bars).drop_duplicates(["symbol", "date"], keep="last")
            since = pd.Timestamp(todo[0]["entry_session"])
            syms = sorted({x for r in todo for b in ("basket", "control") for x in r.get(b) or []})
            d = df[df["symbol"].isin(syms) & (df["date"] >= since)]
            opens, closes = d.pivot(index="date", columns="symbol", values="open"), d.pivot(index="date", columns="symbol", values="close")
            sessions = pd.DatetimeIndex(sorted(df.loc[df["date"] >= since, "date"].unique()))
            nf = _nifty(str(sessions[-1].date())) if nifty is None and len(sessions) else (nifty if nifty is not None else pd.Series(dtype=float))
            sec = _sectors(str(sessions[-1].date())) if nifty is None and len(sessions) else {}
            for r in todo:
                sc = score_row(r, opens, closes, sessions, nf, sec)
                if sc is None:
                    break                               # rows mature in order
                _chained_append(sp, sc, scored)
                new += 1
        out = summarise(rows, scored)
        out.update({"new_scores": new, "updated_at": _now(), "spec_sha": rows[0]["spec_sha"] if rows else None})
        (_dir() / "score.json").write_text(json.dumps(out, indent=1, default=str))
    return out


def show() -> dict:
    """Never raises: the read model's section reads 'ok' with plain words even before the first row."""
    try:
        return summarise(_jsonl(_dir() / "rows.jsonl"), _jsonl(_dir() / "scores.jsonl"))
    except Exception as e:   # noqa: BLE001
        return {"study": "LS1", "words": f"LS1 could not be read ({type(e).__name__}); no decision uses it", "error": str(e)[:160]}


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "show"
    if cmd == "members":
        print(json.dumps(members(), indent=1, ensure_ascii=False))
        return 0
    fn = {"record": record, "score": score, "show": show}.get(cmd)
    if fn is None:
        print(__doc__)
        return 2
    print(json.dumps(fn(), indent=1, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
