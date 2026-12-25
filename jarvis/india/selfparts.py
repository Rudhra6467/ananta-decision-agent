"""The India-side parts of Ananta's book about itself (6 Nov 2026): where India's data lives and the pre-open read, read from the India
data folder by this India-app module only (the firewall's allowlist names India's own files; jarvis/selfknow.py imports this when the
market is India). Read-only: nothing here writes."""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path

INDIA = Path(os.getenv("ANANTA_INDIA_DATA", os.path.expanduser("~/ananta_data/india")))


def ask_dir() -> Path:
    """The India Ask's own folder (its answer logs), read at call time so a test can point it elsewhere. 9 Nov 2026: jarvis/selfcheck.py
    read this folder itself (the fallback finding of 8 Nov) and the firewall's static scan failed on it; the path now lives here, read-only."""
    return Path(os.getenv("ANANTA_INDIA_DATA", os.path.expanduser("~/ananta_data/india"))) / "ask"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def claude_shut(why: str, code: int | None = None) -> str | None:
    """'credit' | 'limit' | 'billing' | 'key': the refusals after which Claude answers nothing until somebody acts; None for anything else. 25 Dec 2026
    (flag 535, found by 565's second Claude): only the empty credit was named. For the other three the phone said "an empty credit would not be seen" and
    the voice said "ask me again in a minute". One place, so the alarm and the answer mean the same."""
    w = (why or "").lower()
    m = re.search(r"\bhttp (\d{3})\b", w)               # on the answer's road the number travels in the words ("HTTP 402")
    code = code or (int(m[1]) if m else None)
    if "credit balance" in w:
        return "credit"
    if "usage limit" in w:
        return "limit"
    if code == 402 or "billing" in w:
        return "billing"
    if code in (401, 403) or "x-api-key" in w or "api key" in w or "authentication" in w or re.search(r"organi[sz]ation (?:has|is|was) (?:been )?disabled|disabled api access", w):
        return "key"
    return None


def limit_until(why: str) -> str:
    """' until 1 Jan' when the refusal names the day the monthly limit starts again, else ''."""
    m = re.search(r"regain access on (\d{4}-\d{2}-\d{2})", why or "", re.I)
    return f" until {_day(m.group(1))}" if m else ""


def _day(d) -> str:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", str(d or ""))
    return f"{int(m.group(3))} {MONTHS[int(m.group(2)) - 1]}" if m else str(d or "")


def _json(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def preopen() -> dict:
    files = sorted((INDIA / "paper" / "preopen").glob("*.json")) if (INDIA / "paper" / "preopen").exists() else []
    base = ("Every weekday at 09:09 IST (10:39 pm Toronto the evening before), since Friday 6 Nov, Ananta reads NSE's pre-open indicative "
            "prices for the Nifty, Bank Nifty and the ten heaviest stocks, and the morning answers use them as the first sight of the gap.")
    if not files:
        return {"words": base + " It has not run yet; the first read is Friday 6 Nov."}
    d = _json(files[-1]) or {}
    ok = not d.get("error") and any((v or {}).get("last") for v in (d.get("indexes") or {}).values())
    return {"words": base + f" Last read: {_day(files[-1].stem)}, {'with prices' if ok else 'empty (no prices came back)'}.", "last": files[-1].stem,
            "ok": ok}



def india_database() -> dict:
    """Where India's data lives: folders on the Mac, with file counts and the newest file (read-only)."""
    places = {
        "bronze/": "the raw lake: every file as downloaded from NSE and Zerodha (daily prices since 1994, futures and options since 2000, indices, intraday bars, filings, flows)",
        "silver/": "the cleaned tables built from bronze (one per kind)", "gold/": "the study-ready tables (returns, features, the 20-session windows)",
        "india.duckdb": "the query database over silver and gold that the studies and the fact map read",
        "readmodel/": "the read model: the one JSON the app and the Ask answer from (rebuilt after each run)",
        "paper/": "the paper books: your holdings' ratings, the managed book, the practice picks, the options line, the pre-open reads",
        "manifests/": "each job's run record (what it read, what it wrote, errors), the voice check and the trials",
        "ask/": "every conversation (one JSONL file per thread), your flags' pending picks, the oversight nudges, the Ask's own notes",
        "reports/": "the daily reports", "sealed/": "2024 onwards, kept sealed from research", "mf_cache/": "mutual-fund data cache",
    }
    out = {}
    for name, w in places.items():
        p = INDIA / name.rstrip("/")
        try:
            if p.is_dir():
                files = [x for x in p.rglob("*") if x.is_file()]
                newest = max((x.stat().st_mtime for x in files), default=0)
                out[name] = f"{w} ({len(files):,} files, newest {time.strftime('%d %b %H:%M', time.localtime(newest))})" if files else f"{w} (empty)"
            elif p.exists():
                out[name] = f"{w} (updated {time.strftime('%d %b %H:%M', time.localtime(p.stat().st_mtime))})"
        except OSError:
            out[name] = w
    return {"words": ("India's data is files on the Mac under ananta_data/india, written only by the India jobs (the lake, the studies, the paper books) "
                      "and the India service (conversations, flags). Your Zerodha account is read only; nothing here places an order."),
            "places": out, "chat_history": "ask/ (one file per conversation)"}





# ------------------------------------------------------------------------------------------------------------ the self-scan, India half
# 6 Nov 2026 (Madhav, 17:13: "how Ananta is scanning the market, it also scans itself ... and tells us if it finds any issue"): the bugs of
# the last two weeks were of four kinds: wrong order or day; two places disagreeing; a number stuck at zero; Ananta not seeing its own
# facts. Each check below is one of those, written from a bug that already happened. Read-only; every finding is a self-check item.

STUCK_NIGHTS = 4


def _cards(n: int = 6) -> list[dict]:
    d = INDIA / "paper" / "reconstruction"
    out = []
    for p in sorted(d.glob("????-??-??.json"))[-n:]:
        c = _json(p)
        if isinstance(c, dict):
            out.append(c)
    return out


def _answered_since(built_at) -> int:
    """How many research drafts Madhav answered after the card was built (0 when the card does not say when it was built)."""
    import datetime as dt

    try:
        from jarvis.india import views

        t0 = dt.datetime.fromisoformat(str(built_at))
        ats = [r.get("decided_at") for r in views._queue_rows() if r.get("lane") == "DECISION" and r.get("state") in ("APPROVED", "SKIPPED")]
        return sum(1 for a in ats if a and dt.datetime.fromisoformat(str(a)) > t0)
    except Exception:  # noqa: BLE001
        return 0


def scan(now: float | None = None) -> list[dict]:
    items: list[dict] = []
    now = now or time.time()
    try:
        sess = sorted(p.stem for p in (INDIA / "paper" / "decisions").glob("????-??-??.json"))
        newest = sess[-1] if sess else ""
        cards = _cards()
        card = cards[-1] if cards else {}
        day = str(card.get("day") or "")
        # 1. order and day: the card is behind the paper book (the India card of 4 Nov had described the wrong day)
        if newest and day and day < newest and now - time.mktime(time.strptime(newest, "%Y-%m-%d")) > 36 * 3600:
            items.append({"market": "india", "severity": "medium", "source": "self-scan",
                          "what": f"the newest reconstruction card is about {_day(day)} while the paper book has {_day(newest)}: the card is a session behind"})
        # 2. two places disagreeing: the card's last line against the queue of drafts (5 Nov: "nothing waits for you" while 3 drafts waited)
        try:
            from jarvis.india import views

            waiting = len(views.drafts().get("drafts") or [])
        except Exception:  # noqa: BLE001
            waiting = None
        head = str(card.get("headline") or "")
        m = re.search(r"(\d+) drafts? waits? for your yes", head)
        said = int(m.group(1)) if m else (0 if "nothing waits for you" in head else None)
        # 20 Dec 2026: the card keeps the words of the night it was built. A draft Madhav answered after that (Sunday 07:31, the card of
        # Saturday night) was still waiting when the card was written, so it counts as waiting then: his yes is not a disagreement
        then = None if waiting is None else waiting + _answered_since(card.get("built_at"))
        if waiting is not None and said is not None and said != then:
            items.append({"market": "india", "severity": "medium", "source": "self-scan",
                          "what": f"the reconstruction card of {_day(day)} says {said} draft{' waits' if said == 1 else 's wait'} for Madhav's yes, but {waiting if waiting else 'none'} {'is' if waiting in (0, 1) else 'are'} waiting"})
        # 3. a section that could not build (the card still writes, with status 'error' in that part)
        bad = [k for k in ("market", "people", "ananta", "not_done", "reviews") if (card.get(k) or {}).get("status") == "error"]
        if bad:
            items.append({"market": "india", "severity": "medium", "source": "self-scan",
                          "what": f"the card of {_day(day)} could not build its {', '.join(bad)} part{'s' if len(bad) > 1 else ''} ({(card.get(bad[0]) or {}).get('error', '')[:80]})"})
        # 4. a number stuck at zero: the day's movers or the chosen picks, several nights running (a card that looks alive but reads nothing)
        if len(cards) >= STUCK_NIGHTS:
            last = cards[-STUCK_NIGHTS:]
            movers = [((c.get("not_done") or {}).get("summary") or {}).get("up", {}).get("movers", 0) or 0 for c in last]
            chosen = [len((c.get("ananta") or {}).get("chosen") or []) for c in last]
            for name, vals in (("the day's biggest movers", movers), ("Ananta's picks", chosen)):
                if all(v == 0 for v in vals):
                    items.append({"market": "india", "severity": "medium", "source": "self-scan",
                                  "what": f"{name} read 0 on the last {STUCK_NIGHTS} cards ({_day(last[0].get('day'))} to {_day(day)}): a number stuck at zero"})
        # 5. the read model behind the book (every answer reads it; 2 Nov: 'Monday's session is happening' after the close)
        rm = _json(INDIA / "readmodel" / "latest.json") or {}
        through = str(rm.get("data_through") or "")
        if newest and through and through < newest and now - time.mktime(time.strptime(newest, "%Y-%m-%d")) > 36 * 3600:
            items.append({"market": "india", "severity": "high", "source": "self-scan",
                          "what": f"the read model every answer uses stops at {_day(through)} while the paper book has {_day(newest)}: the answers are a session behind"})
        # 6. waiting too long: a draft older than 7 days (the three of 2 Nov waited 4 days before anyone counted them)
        try:
            from jarvis.india import views

            old = [d for d in views.drafts().get("drafts") or [] if d.get("day") and now - time.mktime(time.strptime(d["day"], "%Y-%m-%d")) > 7 * 86400]
        except Exception:  # noqa: BLE001
            old = []
        if old:
            items.append({"market": "india", "severity": "low", "source": "self-scan",
                          "what": f"{len(old)} research draft{'s' if len(old) != 1 else ''} ha{'ve' if len(old) != 1 else 's'} waited for Madhav's yes or skip for more than a week (oldest {_day(old[0]['day'])})"})
    except Exception as exc:  # noqa: BLE001  the scan never breaks the check
        items.append({"market": "india", "severity": "low", "source": "self-scan", "what": f"the India self-scan could not run ({type(exc).__name__})"})
    return items


def morning_review(full: bool = False) -> dict:
    """7 Nov 2026 (Madhav's yes): the India morning review's findings (the records repo's reviews folder), for the voice."""
    from jarvis import selfknow
    from jarvis.india import views

    return selfknow.review_page(views.REG / "reviews") if full else selfknow.review_page(views.REG / "reviews", per_section=4, cap=1300)


def managed_book_check(paper: Path | None = None) -> list[dict]:
    """11 Nov 2026 (R-062, flag 79: crypto got its book checks on 10 Nov, India had none). The paper managed book's own records must agree:
    its value is its cash, the options money and every holding at its last price; its costs are the sum of its trades' costs; every filled
    line of its ledger is one of its trades; a stock it bought holds what it bought less what it sold. Read-only; each disagreement is a line."""
    base = (paper or INDIA / "paper") / "managed"
    st, view = _json(base / "state.json"), _json(base / "view.json")
    if not isinstance(st, dict):
        # 15 Nov 2026 (audit repair 6, G-43): a book that exists but cannot be read is said, and alarms; no book yet is nothing to check
        if base.exists() and (base / "state.json").exists():
            return [{"market": "india", "severity": "high", "source": "India book check", "cannot_look": True,
                     "what": "the India book check could not read the managed book's state, so its value and holdings are not checked"}]
        return []
    out = []
    item = lambda w, sev="high": {"market": "india", "severity": sev, "source": "India book check", "what": w}   # noqa: E731
    pos = st.get("positions") or {}
    held = sum(float(p.get("qty") or 0) * float(p.get("last") or 0) for p in pos.values())
    if (base / "view.json").exists() and not isinstance(view, dict):   # 15 Nov (repair 6's check, find 4): a view that cannot be read is said
        out.append(item("the India book check could not read the managed book's view, so the value the screens show is not checked"))
    # 12 Nov 2026 (the outside check of repair 4, N3): from G-11 the view's value counts the options line at its own value (the money set
    # aside plus the line's result, options_result_inr); added here too, or this check would raise a false high alarm every day
    res = float(view.get("options_result_inr") or 0) if isinstance(view, dict) else 0.0
    worth = float(st.get("cash_inr") or 0) + float(st.get("options_inr") or 0) + res + held
    if isinstance(view, dict) and isinstance(view.get("value_inr"), (int, float)) and abs(worth - float(view["value_inr"])) > 2:
        out.append(item(f"the managed book's value reads Rs {float(view['value_inr']):,.0f} but its cash, options money and holdings add up to "
                        f"Rs {worth:,.0f}: the two disagree"))
    trades = st.get("trades") or []
    cost = sum(float(t.get("cost_inr") or 0) for t in trades)
    if isinstance(st.get("costs_inr"), (int, float)) and abs(cost - float(st["costs_inr"])) > 1:
        out.append(item(f"the managed book's costs read Rs {float(st['costs_inr']):,.2f} but its trades' costs add up to Rs {cost:,.2f}", "medium"))
    keys = {(t.get("plan"), t.get("symbol"), t.get("side"), int(t.get("qty") or 0)) for t in trades}
    try:
        led = [json.loads(x) for x in (base / "ledger.jsonl").read_text().splitlines() if x.strip()]
    except FileNotFoundError:
        led = []
    except (OSError, ValueError):                             # 15 Nov (repair 6's check, find 4): a ledger that cannot be read is said
        led = []
        out.append(item("the India book check could not read the managed book's ledger, so its filled lines are not checked"))
    miss = [f"{x.get('side')} {x.get('qty')} {x.get('symbol')} ({x.get('plan')})" for x in led if x.get("filled")
            and (x.get("plan"), x.get("symbol"), x.get("side"), int(x.get("qty") or 0)) not in keys]
    if miss:
        out.append(item(f"{len(miss)} filled line{'s' if len(miss) != 1 else ''} of the managed book's ledger {'are' if len(miss) != 1 else 'is'} not among its "
                        f"trades: {', '.join(miss[:3])}"))
    net: dict = {}
    for t in trades:
        net[t.get("symbol")] = net.get(t.get("symbol"), 0) + (int(t.get("qty") or 0) if t.get("side") == "BUY" else -int(t.get("qty") or 0))
    for sym, p in pos.items():
        if p.get("source") != "twin" and int(p.get("qty") or 0) != net.get(sym, 0):
            out.append(item(f"the managed book holds {p.get('qty')} {sym} but its trades add up to {net.get(sym, 0)}"))
    for sym, n in net.items():
        if n > 0 and sym not in pos and not any(t.get("symbol") == sym and t.get("side") == "SELL" for t in trades):
            out.append(item(f"the managed book bought {n} {sym} and never sold them, yet does not hold them"))
    return out


KITE_INDEX = {"BANKNIFTY": "NIFTY BANK", "NIFTY": "NIFTY 50"}
ENTRY_TOL = 0.0002                                           # 0.02%: about 13 points of Bank Nifty, room for a bar Zerodha revised a little


def minute_opens(index: str, days: set[str], bars: Path | None = None) -> dict[tuple[str, int], float]:
    """{(day, minutes after 09:15): the bar's open} from the index's own minute bars on file (bronze/kite_index/minute, written after each
    close by the Zerodha job). The newest fetch of a day counts."""
    import gzip

    f = (bars or INDIA / "bronze" / "kite_index" / "minute") / f"{KITE_INDEX.get(index, index)}.jsonl.gz"
    out: dict[tuple[str, int], float] = {}
    try:
        with gzip.open(f, "rt") as fh:
            for ln in fh:
                head = re.search(r'"start": "(\d{4}-\d\d-\d\d)", "end": "(\d{4}-\d\d-\d\d)"', ln[:300])
                if head and not any(head.group(1) <= d <= head.group(2) for d in days):
                    continue
                for c in json.loads(ln).get("candles") or []:
                    t = str(c[0])
                    if t[:10] in days:
                        out[(t[:10], int(t[11:13]) * 60 + int(t[14:16]) - 555)] = float(c[1])
    except (OSError, ValueError, EOFError):
        pass
    return out


def entry_faults(rows: list[tuple[dict, dict]], bars: Path | None = None) -> tuple[list[tuple], list[tuple]]:
    """18 Dec 2026 (flag 492): (outcome, decision) pairs -> (the trades scored away from their entry bar's own open, the trades with no bar to
    check against). SP1 fills a trade at the open of its entry bar (D0 the 09:16 bar, a minute after the decision), so the decision's own
    estimate was never what the score should match: on 17 Dec all 32 trades since 1 Nov were scored right while 12 stood over 0.1% from
    the estimate (records prelive/check483_2026-12-17.md)."""
    wrong, unseen = [], []
    for ix in {o.get("index") for o, _ in rows}:
        mine = [(o, d) for o, d in rows if o.get("index") == ix]
        opens = minute_opens(str(ix), {str(o.get("date")) for o, _ in mine}, bars)
        for o, d in mine:
            e, at = (o.get("index_proxy") or {}).get("entry"), opens.get((str(o.get("date")), d.get("entry_bar")))
            if at:
                if abs(e / at - 1) > ENTRY_TOL:
                    wrong.append((abs(e - at), o.get("date"), ix, at, e))
            else:
                unseen.append((o.get("date"), ix))
    return wrong, unseen


def scoring_and_feed_checks(now: float | None = None, paper: Path | None = None, manifests: Path | None = None, bars: Path | None = None) -> list[dict]:
    """15 Nov 2026 (audit repair 6): two kinds the keen audit named get their automatic check. G-14: an options trade scored at the wrong
    entry; since 18 Dec (flag 492) against its entry bar's own open, not the decision's estimate (a weekly false alarm). G-22: the day charts held one price from 15:15 and jumped to the close. Read-only; findings of the last 7 days."""
    now = now or time.time()
    out = []
    sp1 = (paper or INDIA / "paper") / "sp1"
    try:
        dec = {}
        for x in (sp1 / "decisions.jsonl").read_text().splitlines():
            if x.strip():
                d = json.loads(x)
                dec[d.get("hash")] = d
        recent = []
        for x in (sp1 / "outcomes.jsonl").read_text().splitlines():
            if not x.strip():
                continue
            o = json.loads(x)
            d, e = dec.get(o.get("decision_hash")) or {}, (o.get("index_proxy") or {}).get("entry")
            try:
                at = time.mktime(time.strptime(str(o.get("scored_at"))[:19], "%Y-%m-%dT%H:%M:%S"))
            except ValueError:
                at = 0
            if isinstance(e, (int, float)) and at >= now - 7 * 86400:
                recent.append((o, d, at))
        wrong, unseen = entry_faults([(o, d) for o, d, _ in recent], bars)
        if wrong:
            gap, day, ix, bar, e = max(wrong)
            out.append({"market": "india", "severity": "high", "source": "options scoring",
                        "what": f"{len(wrong)} options trade{'s' if len(wrong) != 1 else ''} scored this week at a wrong entry: not its entry bar's own open "
                                f"(the widest: {ix} on {day}, the bar opened at {bar:,.2f}, scored at {e:,.2f}, {gap:,.0f} points apart)"})
        late = {(o.get("date"), o.get("index")) for o, _, at in recent if at < now - 36 * 3600}     # the bars land the same day
        if [x for x in unseen if x in late]:
            out.append({"market": "india", "severity": "low", "source": "options scoring", "cannot_look": True,
                        "what": f"{len([x for x in unseen if x in late])} options trade(s) scored this week could not be checked against their entry bar: "
                                "the index's minute bars for the day are not on file"})
    except (OSError, ValueError):
        pass
    try:
        for x in ((manifests or INDIA / "manifests") / "thin_close.jsonl").read_text().splitlines():
            r = json.loads(x) if x.strip() else {}
            if r and float(r.get("seen_at") or 0) >= now - 7 * 86400:
                name = {"NIFTY 50": "Nifty", "NIFTY BANK": "Bank Nifty"}.get(r.get("index"), r.get("index"))
                out.append({"market": "india", "severity": "low", "source": "index feed",
                            "what": f"the {name} day chart of {r.get('day')} held one price from {r.get('flat_from')} IST and jumped to the close in the last "
                                    "bar: the feed's prints were thin at the close, so its last quarter-hour is not a true path"})
    except (OSError, ValueError):
        pass
    return out
