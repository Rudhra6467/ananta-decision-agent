"""The fact map (Madhav, 2 Nov 2026: "everything has to be audited and everything has to be mapped perfectly to the voice agent as well").

The 29 Oct "one map" covers every IDEA (study, rule, verdict). This covers every FACT: every file Ananta's India jobs write, checked by code
every night, so a new feature cannot ship without a route into what Ananta says, and Ananta can never be silently behind its own disk.

  1. Routes. Each file written in the last 8 days is found on disk and matched to a route:
       live     read by the India service at question time (jarvis/india/*.py), so the Ask, the voice and the screens see it at once
       nightly  read only by the read-model build (records india/readmodel.py and the morning-view build): Ananta sees it after the next build
       internal not meant to be spoken (ingest logs, ops checks, research workfiles), with the reason
     A file with no route FAILS: that is a feature that writes facts Ananta cannot say (2 Nov: the options line's trades).
  2. Behind. A nightly-routed file newer on disk than the read model Ananta answers from is listed with how far behind it is; one that
     changes during the Indian session and is nightly-only is a TODAY GAP (FAIL), because "what happened today" would miss it.
  3. Same number everywhere. The screens and the Ask are compared on the numbers both show (the Nifty now, the managed plan, the options
     line's trades, what waits for his yes). A difference FAILS (2 Nov: the Today tile showed Friday's Nifty while the voice said Monday's).

  python -m jarvis.india.factmap          writes docs/repair_shop/factmap/latest.json and .md; exit 1 on any FAIL
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import json
import os
import re
import sys
import time
from pathlib import Path

DATA = Path(os.getenv("ANANTA_INDIA_DATA", os.path.expanduser("~/ananta_data/india")))
RECORDS = Path(os.getenv("ANANTA_RECORDS", os.path.expanduser("~/code/ananta-records")))
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.getenv("ANANTA_FACTMAP_DIR", str(ROOT / "docs" / "repair_shop" / "factmap")))   # 3 Dec 2026 (pre-live T3, flag 319): pointable at a copy
WINDOW_DAYS = 8
LIVE_READERS = sorted(p for p in (ROOT / "jarvis" / "india").glob("*.py") if p.name not in ("factmap.py", "neveragain.py")) + [ROOT / "scripts" / "india_morningview.py"]
BUILD_READERS = [RECORDS / "india" / n for n in ("readmodel.py", "morningview.py", "dayplan.py", "report.py", "trials.py")]

# Not meant to be spoken, each with its reason. Anything else must be read by the service or the build.
INTERNAL = [
    ("manifests/*.jsonl", "an ingest or run log; the data it records reaches Ananta through the built tables"),
    ("manifests/*_build.json", "a build receipt"),
    # 23 Dec 2026 (flag 566): the close's repair of 22 Dec (flag 550) left one of each, and the fact map failed from 00:30 that night
    ("manifests/*.before_*", "a copy kept so a change can be taken back; nothing reads it"),
    ("manifests/*.lock", "a file lock: one reader of Zerodha's closes at a time (records india/kite_index.py)"),
    ("manifests/quotebook_names.json", "the name list behind the quote book"),
    ("manifests/data_inventory.json", "ops: the data inventory (read by lineage and the morning review)"),
    ("manifests/datacheck.json", "ops: freshness check (morning review)"), ("manifests/firewall.json", "ops: sealed-data firewall"),
    ("manifests/integrity.json", "ops: integrity checks"), ("manifests/leakcheck.json", "ops: leak check"), ("manifests/lineage.json", "ops: lineage"),
    ("manifests/impact.json", "ops: lineage impact"), ("manifests/r2_verify.json", "ops: backup check"), ("manifests/nse_holidays.json", "the calendar (read through answerguide)"),
    ("manifests/lab*.json", "research results: reach the Ask through the registry and the one map (knowledgemap)"),
    ("manifests/gaplab_*.json", "research results: through the registry and the one map"), ("manifests/sensitivity_*.json", "research workfile"),
    ("manifests/holdout_candidates.json", "research workfile (sealed holdout list)"), ("manifests/settle_vs_tradable.json", "research workfile"),
    ("manifests/options_realism.json", "research workfile behind the options line's realistic fills"),
    ("manifests/big_falls.json", "data audit step 6 workfile; its counts reach the Ask through data_audit.json (the desk's data_we_have)"),
    ("manifests/w500.json", "research results: reach the Ask through the registry and the one map (and data_audit.json step 4)"),
    ("manifests/v02t.json", "research results: through the registry and the one map (and data_audit.json step 2)"),
    ("manifests/hfn1t.json", "research results: through the registry and the one map (and data_audit.json step 2)"),
    ("manifests/premarket_chain.json", "input to the morning view's build"), ("manifests/premarket_inputs.json", "input to the morning view's build"),
    ("manifests/hf_chronos_forward.json", "the forecast record, spoken through the morning view"), ("manifests/sp1_nightly_replay.json", "ops: the options line's replay check"),
    ("manifests/others_*.json", "the reference traders; reaches the Ask through the read model's learning section"),
    ("manifests/missed_*.json", "missed movers; reaches the Ask through the read model's learning section"),
    ("paper/*.parquet", "research book workfile"), ("paper/filter_slices.csv", "research book workfile"), ("paper/*/work/*", "workfile"),
    ("paper/teachers/live_signals.parquet", "teacher workfile"), ("paper/news_read/*", "the news model's daily read of movers: the record behind the news study"),
    ("paper/reconstruction/forwarded.jsonl", "the forwarding log (the repair board holds the items)"),
    ("paper/managed/ledger.jsonl", "the managed book's hash-chained ledger (its state and view are what is read)"),
    ("paper/managed/plans.jsonl", "the plan history (the latest plan is read through the managed view)"),
    ("paper/managed/audit_history.jsonl", "the evening audit's day-by-day status (the latest audit.json is read by the Ask)"),
    # 27 Nov 2026 (flags 290 and 291, Madhav 26 Nov 22:22): the managed book's twins and the grade in two parts are reporting files; their
    # words reach Ananta through the trials list's managed-book line (records india/trials.py), so the files themselves are internal.
    ("paper/managed/twins.json", "the managed book's two twins (held and index); their sentence reaches the Ask through the trials list"),
    ("paper/gradesplit.json", "the holding grade in two parts, shown only; its sentence reaches the Ask through the trials list"),
    ("reports/cutstudy_*.json", "research results: the cut-rule study on history (its .md is the report for Madhav)"),
    # 21 Nov 2026 (morning review): the three studies of 20 Nov (records india/sizingstudy.py, boosttest.py) wrote files with no route,
    # and the fact map failed from 21 Nov 00:30. Research on 2000-2023 only; each .md is the report for Madhav.
    ("reports/sizingstudy_*.json", "research results: the sizing and risk study on history (its .md is the report for Madhav; "
                                   "the managed book's version 3 rests on it through the lock door, 21 Nov)"),
    ("reports/boosttest_*.json", "research results: the one boosting test on history (its .md is the report for Madhav)"),
    # 25 Nov 2026 (morning review): the stress test of 24 Nov (records india/registrations/stress_v1.md, flag 250) wrote its run files
    # with no route, and the fact map exited 1 from 25 Nov 00:30. They are a benchmark for the go-live decision, read by stress run 2;
    # records stress_results_2026-11-24.md is the report for Madhav.
    ("reports/stress/*", "the stress test's run files: the go-live benchmark (records stress_results_<date>.md is the report for Madhav; "
                         "run 2 after the 30th clean session reads them, flag 250)"),
    ("paper/allocation_ledger.jsonl", "the allocator's ledger (its view is what is read)"),
    ("reports/*.md", "a written report for Madhav (the morning review page)"), ("reports/ask_guard.jsonl", "the answer guard's log (the morning review reads it)"),
    ("readmodel/*", "the read model itself"),
    # 3 Nov (Madhav: yes, the Map's change 4): the expiry-day book stopped and is no longer shown; its old file ages out of the window
    ("paper/options_trades.jsonl", "the expiry-day options book: stopped 3 Nov, kept on disk, not shown"),
    # 16 Nov 2026 (morning review): SF1, the sealed forward shadow of 15 Nov (records india/sf1.py, flag 166). Its rows are sealed forecasts,
    # its lock is a file lock, and its score has nothing scored before the 20th session after 16 Nov; saying its clock is a list item of its own
    ("paper/shadow/sf1/.lock", "SF1's file lock (one writer at a time)"),
    ("paper/shadow/sf1/rows.jsonl", "SF1's sealed forward rows: forecasts, not spoken before they are scored (flag 166)"),
    ("paper/shadow/sf1/score.json", "SF1's score: nothing is scored before the 20th session after 16 Nov and no verdict before 60 falling evenings; "
                                    "saying its clock in the Ask is an open item"),
    ("paper/shadow/sf1/scores.jsonl", "SF1's score rows, one per evening: no verdict before 60 falling evenings; saying its clock is flag 204"),
    # 20 Dec 2026: LS1, the LifeSci-AI theme watch (records india/ls1.py), a shadow; the Ask reads it through the read model (ask.lifesci_facts)
    ("paper/shadow/ls1/.lock", "LS1's file lock (one writer at a time)"),
    ("paper/shadow/ls1/rows.jsonl", "LS1's sealed rows: each member's standing on the evening, the basket and the control; read through the read model"),
    ("paper/shadow/ls1/scores.jsonl", "LS1's score rows: basket vs control vs Nifty over 20 sessions; no reading before 20 rows, no claim before 240"),
    ("paper/shadow/ls1/score.json", "LS1's summary (the read model's lifesci_watch section carries the same words)"),
    ("paper/shadow/ls1/events.json", "LS1-E: the watched companies' exchange announcements since 16 Oct sorted into kinds (records india/ls1events.py); "
                                      "the read model's lifesci_watch.events carries the totals and the newest"),
    ("paper/shadow/ls1/ai_evidence.jsonl", "LS1-E: each announcement in which a watched company names AI, appended once with the time Ananta first saw it"),
    # 20 Dec 2026 20:22 (Madhav: "tell Ananta what to do with results"): the documents, the results read and its suggestions (records india/ls1events.py
    # docs, india/ls1results.py); the Ask reads them through the read model's lifesci_watch section
    ("paper/shadow/ls1/docs.json", "LS1-E docs: the watched companies' investor presentations, press releases and call transcripts read since 16 Oct (AI, R&D and outlook lines)"),
    ("paper/shadow/ls1/results.json", "LS1-R: each watched company's latest quarter read by the results playbook, with its suggestion to Madhav (words, never orders)"),
    ("paper/shadow/ls1/suggestions.jsonl", "LS1-R: one suggestion per company per quarter, written once with the close and the Nifty Pharma at the time"),
    ("paper/shadow/ls1/suggestion_scores.jsonl", "LS1-R: each suggestion scored 20 sessions on against the Nifty Pharma"),
    ("paper/shadow/ls1/suggestion_score.json", "LS1-R: the suggestions' record; nothing read before 20 are scored"),
    # 18 Dec 2026 (flags 474, 482, 458): the open-high / open-low paper line's sessions are counted from its scored files by the Ask
    # (ask.ohl1_facts) and the loss review's JSON is read by ask.loss_review_facts; the rest are the proof behind them
    ("paper/ohl1/summary.json", "the open-high/open-low line's summary, written by hand at its 20- and 40-session reads; the Ask counts the scored files itself"),
    ("paper/ohl1/DATE_signals.json", "the line's signals and quotes as read at 10:15 IST, hashed; the scored file carries what is said"),
    ("paper/ohl1/*.sha256", "a fingerprint file"), ("paper/ohl1/hashes.jsonl", "the fingerprints of the line's files"),
    ("paper/ohl1/bars/*", "the day's five-minute bars the line was scored from"), ("paper/ohl1/dry/*", "the dry run of 14 Dec, before the first session"),
    ("paper/lossreview/lossreview_DATE.md", "the written loss review for Madhav; the Ask reads its JSON"),
    # 9 Dec 2026 (morning review): flag 306's fill check (records india/fillcheck.py, 8 Dec) wrote a file with no route, and the fact map
    # exited 1 from 8 Dec 13:35. It is a check only and never changes a score; records prelive/fillcheck_<date>.md is the report for Madhav.
    ("manifests/sp1_fillcheck.json", "a check only: the options line's paper fills beside the recorder's bid and ask (flag 306); "
                                     "never changes a score; records prelive/fillcheck_<date>.md is the report for Madhav"),
]
# Inputs to another file that IS read: (pattern, the file it feeds, the job that turns one into the other)
FEEDS = [
    ("paper/account/benchmark.jsonl", "paper/account/view.json", "india.account run"), ("paper/account/frozen.json", "paper/account/view.json", "india.account run"),
    ("paper/others_history.jsonl", "manifests/others_DATE.json", "india.others"), ("paper/sp1/outcomes.jsonl", "paper/sp1/book.json", "india.sp1paper score"),
    ("paper/decisions/DATE.universe.json", "paper/decisions/DATE.json", "india.paper"), ("manifests/kite_fill.json", "the stock 5-minute candles", "india.kite_fill"),
    ("manifests/fii_dii_coverage.json", "manifests/market_context.json", "india.fiidii build"),
    # 9 Dec 2026 (morning review): flag 351's close watch is read by the morning view's build through technicals.close_changes()
    ("manifests/index_close_watch.json", "paper/morningview/DATE.json", "india.morningview (technicals.close_changes, flag 351)"),
]
# Files read through a path built in code (a date, a loop), which a text search cannot see: (pattern, reader, a token the reader must contain)
READ_BY = [
    ("paper/dayplans/DATE.json", "jarvis/india/views.py", '"dayplans"'), ("paper/morningview/DATE.json", "jarvis/india/views.py", '"morningview"'),
    ("paper/reconstruction/DATE.json", "jarvis/india/ask.py", '"reconstruction"'), ("paper/reconstruction/netnotes/DATE.jsonl", "jarvis/india/ask.py", '"netnotes"'),
    ("paper/shadow/DATE.json", "jarvis/india/views.py", '"shadow"'), ("paper/teachers/forward_options.jsonl", "jarvis/india/views.py", "forward_options"),
    ("manifests/notable_results.json", "india/readmodel.py", "notable_results"),
    ("paper/sp1/book.json", "jarvis/india/views.py", "def sp1_live"), ("paper/sp1/decisions.jsonl", "jarvis/india/views.py", "def sp1_live"),
    # 5 Nov 2026: the 09:08 IST pre-open read, said by the today block (livesession.today -> preopen.today) until 10:30 IST
    ("paper/preopen/DATE.json", "jarvis/india/preopen.py", '"preopen"'),
    # 9 Nov 2026 (Madhav: "yes, lets complete"): the options line's own plan for the open is said (livesession.options_plan -> records sp1plan)
    ("paper/sp1/plans/DATE.json", "jarvis/india/livesession.py", "def options_plan"),
    # 18 Dec 2026 (flags 474, 458): read by date pattern
    ("paper/ohl1/DATE_scored.json", "jarvis/india/ask.py", "def ohl1_facts"),
    ("paper/lossreview/lossreview_DATE.json", "jarvis/india/ask.py", "def loss_review_facts"),
]
# Study results whose findings are written into the Ask's words by hand (not read): a re-run must update the words. Reported, not failed.
COPIED = [
    ("manifests/xstudies_*.json", "jarvis/india/marketcontext.py", "XO1|FX1|FII1|SR1"), ("manifests/diistudy_dii1.json", "jarvis/india/marketcontext.py", "DII1"),
    ("manifests/hf_chronos_results.json", "india/morningview.py", "chronos"), ("manifests/hf_news_results.json", "jarvis/india/ask.py", "news"),
    # 21 Nov 2026: the variable map's Nasdaq finding is written into the morning view's US_LEAN by hand (records 387b157)
    ("reports/variablemap_*.json", "india/morningview.py", "US_LEAN"),
]
# Written during the Indian session (09:00-15:30 IST): these must be read live, never only by the nightly build
DAYTIME = ["paper/sp1/decisions.jsonl", "paper/sp1/book.json", "paper/morningview/*", "paper/account/*", "paper/allocation_view.json"]


def _dated(rel: str) -> str:
    return re.sub(r"\d{4}-\d{2}-\d{2}", "DATE", rel)


def producers(now: float | None = None) -> dict[str, dict]:
    """Every file pattern written in the window, with its newest write."""
    now = now or time.time()
    out: dict[str, dict] = {}
    for top in ("paper", "manifests", "readmodel", "reports"):
        for p in (DATA / top).rglob("*"):
            if not p.is_file() or "/ask/" in str(p):
                continue
            m = p.stat().st_mtime
            if now - m > WINDOW_DAYS * 86400:
                continue
            k = _dated(str(p.relative_to(DATA)))
            if k not in out or m > out[k]["mtime"]:
                out[k] = {"pattern": k, "mtime": m, "example": str(p.relative_to(DATA))}
    return out


def _tokens(pattern: str) -> list[str]:
    """What a reader's code would contain to read this file: 'sp1/decisions.jsonl' -> ['decisions.jsonl', 'sp1'] etc."""
    parts = pattern.split("/")
    name = parts[-1]
    toks = [name.replace("DATE", "")] if "DATE" not in name else [name.replace("DATE", "").lstrip("_-") or parts[-2]]
    return [t for t in toks if t and t not in (".json", ".jsonl", ".md")] + ([parts[-2]] if len(parts) > 2 else [])


def _read_corpus(files: list[Path]) -> list[str]:
    return [f.read_text(errors="ignore") for f in files if f.exists()]


def routes(prod: dict[str, dict]) -> list[dict]:
    live, build = _read_corpus(LIVE_READERS), _read_corpus(BUILD_READERS)
    rows = []
    for k, v in sorted(prod.items()):
        internal = next((why for pat, why in INTERNAL if fnmatch.fnmatch(k, pat)), None)
        toks = _tokens(k)
        name = toks[0] if toks else k
        folder = toks[1] if len(toks) > 1 else ""

        stem = re.sub(r"\.(json|jsonl|parquet|csv|md)$", "", name).strip("._-")

        def seen(corpus: str) -> bool:
            if not stem:
                return False
            tail = rf"[\"'/]{re.escape(stem)}\.(?:json|jsonl|parquet|csv)\b"
            generic = not folder or folder in ("manifests", "paper", "reports", "readmodel")
            # one reader file must name both the folder and the file (2 Nov: 'score.json' alone matched another book's score file)
            return any(re.search(tail, src) and (generic or re.search(rf"[\"'/]{re.escape(folder)}[\"'/]", src)) for src in corpus)
        feed = next((f"input to {to} ({job})" for pat, to, job in FEEDS if fnmatch.fnmatch(k, pat)), None)
        declared = next(((rd, tok) for pat, rd, tok in READ_BY if fnmatch.fnmatch(k, pat)), None)
        copied = next(((rd, tok) for pat, rd, tok in COPIED if fnmatch.fnmatch(k, pat)), None)
        route = "live" if seen(live) else None
        why = None
        if not route and declared:
            src = (ROOT / declared[0]) if declared[0].startswith("jarvis") else (RECORDS / declared[0])
            if src.exists() and re.search(declared[1], src.read_text(errors="ignore")):
                route, why = ("live" if declared[0].startswith("jarvis") else "nightly"), f"read by {declared[0]} (path built in code)"
        if not route and seen(build):
            route = "nightly"
        if not route and copied:
            src = (ROOT / copied[0]) if copied[0].startswith("jarvis") else (RECORDS / copied[0])
            if src.exists() and re.search(copied[1], src.read_text(errors="ignore")):
                route, why = "copied", f"its findings are written into {copied[0]} by hand: a re-run must update those words"
        if not route:
            route = "feeds" if feed else "internal" if internal else "NONE"
            why = feed if route == "feeds" else internal if route == "internal" else None
        rows.append({**v, "route": route, "why": why,
                     "daytime": any(fnmatch.fnmatch(k, d) for d in DAYTIME)})
    return rows


def behind(rows: list[dict], built_at: str | None) -> list[dict]:
    try:
        b = dt.datetime.fromisoformat(str(built_at)).timestamp()
    except Exception:  # noqa: BLE001
        return [{"check": "read model", "state": "FAIL", "words": f"the read model has no build time ({built_at})"}]
    out = []
    for r in rows:
        if r["route"] == "nightly" and r["daytime"]:
            out.append({"check": f"today gap: {r['pattern']}", "state": "FAIL",
                        "words": f"{r['pattern']} is written during the Indian session but Ananta reads it only after the nightly build"})
        elif r["route"] == "nightly" and r["mtime"] - b > 300:
            h = (r["mtime"] - b) / 3600
            out.append({"check": f"behind: {r['pattern']}", "state": "NOTE",
                        "words": f"{r['pattern']} is {h:.1f} h newer on disk than the read model Ananta answers from; it is seen after the next build"})
    return out


# Independent audit, 2 Nov: a route alone is not enough. The market summary was built at 12:38 Toronto and its inputs (futures positions, P/E, flows)
# landed at 12:47-12:50, so Ananta denied data it had for six hours; the route check passed. A summary must be newer than what it summarises.
SUMMARIES = [   # (summary file, the inputs it is built from)
    ("manifests/market_context.json", ["manifests/valuation.jsonl", "manifests/flows_participant_oi.jsonl", "manifests/fii_dii_cash.jsonl"]),
    ("manifests/quotebook.json", ["manifests/cm_bhavcopy.jsonl"]),
]


def stale_summaries(data: Path | None = None) -> list[dict]:
    data = data or DATA
    out = []
    for summ, inputs in SUMMARIES:
        try:
            built = (data / summ).stat().st_mtime
        except OSError:
            out.append({"check": f"fresh: {summ}", "state": "FAIL", "words": f"{summ} is missing"})
            continue
        newer = []
        for i in inputs:
            try:
                m = (data / i).stat().st_mtime
            except OSError:
                continue
            if m - built > 120:
                newer.append(f"{i} ({(m - built) / 60:.0f} min newer)")
        out.append({"check": f"fresh: {summ}", "state": "FAIL" if newer else "PASS",
                    "words": (f"{summ} was built before its inputs changed: {', '.join(newer)}; Ananta would deny data that is on disk" if newer
                              else f"{summ} is newer than all its inputs")})
    return out


def nifty_second_source(t: dict, rm: dict) -> dict | None:
    """11 Nov 2026 (R-034, the 8 Nov audit): "Today screen Nifty = what Ananta says" passed on a wrong 24,986, because the screen and the
    voice read the same source; an agreement check cannot see a shared error. Once the nightly data holds the session, the Nifty Ananta says
    is checked against the official close there, a second source. None while the session trades or before the nightly data has it.
    25 Dec 2026 (565, S35): it asked latest_closes one step too high and never looked; and latest_closes now gives the screen's own figure until the official
    close is proven, which is no second source. It reads the proven close on file (surfaces.proven_close)."""
    clk, idx = t.get("clock") or {}, t.get("index_now") or {}
    live = (idx.get("rows") or {}).get("NIFTY 50") or {}
    if live.get("last") is None or clk.get("state") == "open":
        return None
    if idx.get("rows_are_closing_bars") and not idx.get("zerodhas_figure"):          # both from the same file: no second source, so nothing is claimed (S46)
        return None
    from jarvis.india import surfaces
    o, a = surfaces.proven_close("NIFTY 50", str(clk.get("latest_session") or "")), float(live["last"])
    if o is None:
        return None
    ok = abs(a - o) <= max(1.0, 0.0005 * o)
    return {"check": "Nifty Ananta says = the official close in the nightly data", "state": "PASS" if ok else "FAIL",
            "words": f"Ananta {a:,.2f} ({(t.get('index_now') or {}).get('kind')}); the nightly data {o:,.2f} for {clk.get('latest_session_words')} "
                     "(the official close on file)" + ("" if ok else ": the screen and the voice can agree and both be wrong")}


def same_number() -> list[dict]:
    """The screens against the Ask's today-block, on the numbers both show."""
    from jarvis.india import livesession, surfaces, views
    rm = views.readmodel()
    t = livesession.today(rm)
    out = []

    def row(name, ok, words):
        out.append({"check": name, "state": "PASS" if ok else "FAIL", "words": words})
    # E1 the Nifty on the Today screen
    td = surfaces.today()
    tile = next((n for n in (td.get("numbers") or []) if str(n.get("label", "")).startswith("Nifty")), {})
    live = ((t.get("index_now") or {}).get("rows") or {}).get("NIFTY 50") or {}
    if live.get("last") is not None:
        shown = float(re.sub(r"[^0-9.]", "", str(tile.get("value") or "0")) or 0)
        ok = abs(shown - live["last"]) < 1.0
        row("Today screen Nifty = what Ananta says", ok, f"screen {tile.get('label')} {tile.get('value')}; Ananta {live['last']:,.2f} ({t['index_now'].get('kind')})")
    second = nifty_second_source(t, rm)                  # E1c (11 Nov, R-034): the same number from a second source
    if second:
        out.append(second)
    # E1b (4 Nov: the first box swipes up to Bank Nifty) the Bank Nifty page against what Ananta says
    bank = next((p for x in td.get("tiles") or [] for p in x.get("pages") or [] if p.get("label") == "Bank Nifty"), {})
    live_b = ((t.get("index_now") or {}).get("rows") or {}).get("NIFTY BANK") or {}
    if live_b.get("last") is not None and bank:
        shown = float(re.sub(r"[^0-9.]", "", str(bank.get("value") or "0")) or 0)
        row("Today screen Bank Nifty = what Ananta says", abs(shown - live_b["last"]) < 1.0,
            f"screen {bank.get('value')} ({bank.get('sub2')}); Ananta {live_b['last']:,.2f} ({t['index_now'].get('kind')})")
    # E2 the managed plan on Money against the today-block
    plan = (surfaces.money(full=True).get("plan") or {})
    scr = {b.get("symbol") for b in plan.get("buys") or []}
    said = set(re.findall(r"-> (\w+)", str((t.get("managed_today") or {}).get("pairs") or "")))
    if scr or said:
        row("Money screen managed buys = what Ananta says", scr == said or not said, f"screen {sorted(scr)}; Ananta {sorted(said)}")
    # E3 the options line's open positions on the screens against its ledger
    o = views.options()
    scr_open = {(x.get("index"), x.get("point")) for x in (o.get("decisions_today") or []) if str(x.get("exit") or "").upper() == "NEXTOPEN"}
    led = {(x.get("index"), x.get("point")) for x in ((t.get("options_today") or {}).get("taken") or []) if str(x.get("exit") or "").upper() == "NEXTOPEN"}
    if led or scr_open:
        row("options screen trades = the options ledger", scr_open == led, f"screen {sorted(scr_open)}; ledger ({t['options_today'].get('day')}) {sorted(led)}")
    return out


def run() -> dict:
    from jarvis.india import views
    prod = producers()
    rows = routes(prod)
    rm = views.readmodel()
    checks = [{"check": f"route: {r['pattern']}", "state": "FAIL", "words": f"{r['pattern']} (e.g. {r['example']}) is written by a job but nothing Ananta "
               "reads uses it and it is not marked internal: a fact Ananta cannot say"} for r in rows if r["route"] == "NONE"]
    checks += behind(rows, rm.get("built_at"))
    checks += stale_summaries()
    try:
        checks += same_number()
    except Exception as e:  # noqa: BLE001
        checks.append({"check": "same number", "state": "FAIL", "words": f"the comparison crashed: {type(e).__name__}: {str(e)[:160]}"})
    fails = [c for c in checks if c["state"] == "FAIL"]
    by = {k: sum(1 for r in rows if r["route"] == k) for k in ("live", "nightly", "feeds", "copied", "internal", "NONE")}
    rep = {"at": dt.datetime.now().isoformat(timespec="minutes"), "read_model_built": rm.get("built_at"), "files": len(rows), "routes": by,
           "fails": len(fails), "checks": checks, "rows": [{k: r[k] for k in ("pattern", "route", "daytime", "why")} | {"written": dt.datetime.fromtimestamp(r["mtime"]).isoformat(timespec="minutes")} for r in rows]}
    rep["words"] = (f"Fact map {rep['at']}: {len(rows)} kinds of file written in {WINDOW_DAYS} days; {by['live']} read live, {by['nightly']} after the nightly build, "
                    f"{by['feeds']} feed another file, {by['copied']} copied into words by hand, {by['internal']} internal, {by['NONE']} with no route. " + (f"{len(fails)} FAIL: " + "; ".join(c['check'] for c in fails[:6]) if fails else "No FAIL."))
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "latest.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False))
    md = [f"# Fact map {rep['at']}", "", rep["words"], "", "| check | state | words |", "|---|---|---|"]
    md += [f"| {c['check']} | {c['state']} | {c['words']} |" for c in checks]
    md += ["", "| file | route | written | why |", "|---|---|---|---|"] + [f"| {r['pattern']} | {r['route']}{' (daytime)' if r['daytime'] else ''} | {r['written']} | {r['why'] or ''} |" for r in rep["rows"]]
    (OUT / "latest.md").write_text("\n".join(md) + "\n")
    return rep


PUSHED = Path(os.getenv("ANANTA_FACTMAP_PUSHED", os.path.expanduser("~/ananta_runs/factmap_pushed.json")))     # the failures already told


def new_failures(checks: list[dict], state: Path | None = None) -> list[dict]:
    """18 Dec 2026 (flag 468; Madhav's ntfy screenshot of 13 Dec): the failures not told yet. The same known failure went to his phone three
    times a day, with file paths, on the channel that will carry live alerts. A failure is told once, when it appears; one that clears and
    comes back is new again. The job still exits 1 and the morning review still names every failure."""
    p = state or PUSHED
    try:
        told = set(json.loads(p.read_text()).get("told") or [])
    except (OSError, ValueError, AttributeError):
        told = set()
    return [c for c in checks if c["state"] == "FAIL" and c["check"] not in told]


def remember_failures(checks: list[dict], state: Path | None = None) -> None:
    p = state or PUSHED
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"at": dt.datetime.now().isoformat(timespec="minutes"), "told": sorted({c["check"] for c in checks if c["state"] == "FAIL"})}, indent=1))


def phone_words(new: list[dict]) -> str:
    """The new failures in plain words: no file names, no codes."""
    n = lambda k: sum(1 for c in new if c["check"].startswith(k))     # noqa: E731
    s = lambda x, one, many: one if x == 1 else many                  # noqa: E731
    routes_, gaps, fresh, behind_ = n("route: "), n("today gap: "), n("fresh: "), n("read model")
    other = [c["check"] for c in new if not c["check"].startswith(("route: ", "today gap: ", "fresh: ", "read model"))]
    out = []
    if routes_:
        out.append(f"{routes_} new {s(routes_, 'kind', 'kinds')} of record that Ananta cannot talk about yet")
    if gaps:
        out.append(f"{gaps} {s(gaps, 'record', 'records')} written during the session that Ananta would see only the next day")
    if fresh:
        out.append(f"{fresh} {s(fresh, 'summary', 'summaries')} older than the data behind {s(fresh, 'it', 'them')}")
    if behind_:
        out.append("the nightly facts have no build time")
    if other:
        out.append("a number that does not match (" + "; ".join(other[:3]) + ")")
    return "New in Ananta's India fact check: " + "; ".join(out) + ". Nothing for you to do: the morning review takes it up. You will not hear of it again unless it clears and comes back."


def main() -> int:
    rep = run()
    print(rep["words"])
    for c in rep["checks"]:
        if c["state"] != "PASS":
            print(f"  {c['state']}: {c['words']}")
    if "--push" in sys.argv:
        try:
            new = new_failures(rep["checks"])
            if new:
                from jarvis.india import replay
                replay._ntfy("Ananta fact check", phone_words(new)[:480])
                print(f"told the phone: {len(new)} new")
            remember_failures(rep["checks"])                     # only after the note went, so a failed push is tried again next time
        except Exception as e:  # noqa: BLE001
            print(f"push skipped: {e}")
    return 1 if rep["fails"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
