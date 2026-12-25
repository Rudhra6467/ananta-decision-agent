"""Ananta's live self-check: what is not right right now (Madhav, 5 Nov 2026: "it can oversee, it can understand, it can guide, it can
tell if something is not right").

refresh() runs with the crypto service's 15-minute jobs (jarvis/service/app.py) and writes ~/ananta_data/selfcheck.json. Both Asks read
that file through check(); an answer never waits for these checks. It only reads: it changes nothing, sends nothing and costs nothing.

What it looks at:
  runs        every scheduled part of both markets in the last 24 hours (the lost-runs check, jarvis/service/runcheck.py)
  services    the crypto service, the India service, the voice server and the voice-print model answer
  answers     the nightly replay of real answers and the fact map (docs/repair_shop/replay, docs/repair_shop/factmap)
  leftovers   a test card waiting in Madhav's approvals (5 Nov: one sat there for four days)
  watchdog    restarts in the last 24 hours
  credit      a one-word Claude call: an empty API balance is refused at once (5 Nov 14:53)
  mac         free memory, swap and load on the Mac: a starved service looks frozen (5 Nov 19:34)
  gates       the India firewall, leak check and integrity check, from their manifests (6 Nov: the firewall had failed unseen for a day)
  kite        a read Zerodha refused for a reason other than the sign-in, from the Kite client's own log (12 Nov: it left no trace)
"""
from __future__ import annotations

import json
import re
import os
import sqlite3
import time
import urllib.error
import urllib.request
from pathlib import Path

HOME = Path.home()
ROOT = Path(__file__).resolve().parents[1]
FILE = Path(os.getenv("ANANTA_SELFCHECK", str(HOME / "ananta_data" / "selfcheck.json")))
CRYPTO_DB = Path(os.getenv("JARVIS_DB", str(HOME / "code" / "ananta-decision-agent" / "jarvis.sqlite")))
STALE_S = 40 * 60
SERVICES = (("the crypto service", "http://127.0.0.1:8100/health", "crypto"),
            ("the India service", "http://127.0.0.1:8110/health", "india"),
            ("the voice server", "http://127.0.0.1:8200/health", "both"),
            ("the voice-print model", "http://127.0.0.1:8215/health", "both"))
KIND_WORDS = {"no run": "did not run", "errored": "ran with an error", "empty": "ran but did too little", "lost": "lost work",
              "down": "was down"}
SEV = {"high": 0, "medium": 1, "low": 2}


def _when(t: float) -> str:
    lt = time.localtime(t)
    return f"{lt.tm_mday} {time.strftime('%b %H:%M', lt)} Toronto"


def _get(url: str, opener=None) -> dict | None:
    try:
        with (opener or urllib.request.urlopen)(url, timeout=2) as r:
            body = r.read(4000)
            try:
                return json.loads(body)
            except ValueError:
                return {"ok": True}
    except Exception:  # noqa: BLE001  not answering is the finding
        return None


def _plain_detail(detail) -> str:
    """The lost-runs detail in words Madhav reads (6 Nov replay and exam: '1x india_evening.err written during the run' and a job name
    with '(launchd sees only the last step's exit)' reached his answers). File names, paths and code names are dropped; the full detail
    stays in the lost-runs page."""
    det = str(detail or "").split(" (")[0][:120]
    if re.search(r"[_/\\]|\.(err|log|json|jsonl|py|plist|txt)\b|launchd|\bpid\b", det, re.I):
        return ""
    return det


LOST_SESSION_PARTS = {"india_sp1_session": "no options decision was recorded between 09:15 and 10:15 IST"}    # flag 286
PART_WORDS = {"hands_login": "Hands sign-in", "universe_feed": "the universe feed", "jobs": "the 15-minute jobs",
              "explorer": "the Explorer", "worker": "the worker Mac", "tunnel": "the public address", "hands": "Hands"}


def _runs(now: float) -> list[dict]:
    from jarvis.service import runcheck

    out = []
    r = runcheck.run(now=now)
    for m in (r.get("windows") or {}).get("24h", {}).get("misses") or []:
        raw = str(m.get("detail") or "")
        if m.get("kind") == "down":
            # 7 Nov review: 'hands_login: 64 min' and 'universe_feed: 63 min' lost the whole detail (the part's code name has an
            # underscore), so the line said only 'a part was down'. Name the part in words before the code-word filter.
            key, sep, rest = raw.partition(":")
            if sep and re.fullmatch(r"[a-z0-9_]+", key.strip()):
                raw = PART_WORDS.get(key.strip(), key.strip().replace("_", " ")) + sep + rest
        det = _plain_detail(raw)
        name = str(m.get("name") or "a scheduled job").split(" (")[0]
        if m.get("kind") == "down":
            what = f"a part was down at {_when(m.get('t') or now)}" + (f" ({det})" if det else "")
        elif m.get("part") in LOST_SESSION_PARTS:
            # flag 286 (8 Dec 2026): on 26 Nov the self-check said the Mac slept and some parts paused, not that India's options session was lost
            ist = time.strftime("%a %d %b", time.gmtime((m.get("t") or now) + 19800)).replace(" 0", " ")
            what = (f"India's options session of {ist} was lost: {LOST_SESSION_PARTS[m['part']]} "
                    f"(first missed at {_when(m.get('t') or now)})")
        else:
            what = f"{name} {KIND_WORDS.get(m.get('kind'), m.get('kind'))} at {_when(m.get('t') or now)}" + (f" ({det})" if det else "")
        out.append({"market": m.get("area") or "both", "severity": m.get("severity") or "medium", "source": "lost-runs check", "what": what})
    return out


def _services(opener=None) -> list[dict]:
    out = []
    for name, url, market in SERVICES:
        h = _get(url, opener)
        if h is None:
            out.append({"market": market, "severity": "high", "source": "services", "what": f"{name} is not answering"})
        elif market == "crypto" and isinstance(h.get("jobs_s_ago"), (int, float)) and h["jobs_s_ago"] > 45 * 60:
            out.append({"market": "crypto", "severity": "high", "source": "services",
                        "what": f"the crypto 15-minute jobs last ran {int(h['jobs_s_ago'] // 60)} minutes ago"})
    return out


def _replay_age_days(night, today=None) -> int | None:
    """Whole days between the replay's night and today (Toronto calendar, the replay's own)."""
    import datetime as _dt
    try:
        n = _dt.date.fromisoformat(str(night)[:10])
    except ValueError:
        return None
    return ((today or _dt.date.today()) - n).days


def _answers(root: Path | None = None, today=None) -> list[dict]:
    out = []
    base = root or ROOT
    try:
        r = json.loads((base / "docs" / "repair_shop" / "replay" / "latest.json").read_text())
        s = r.get("summary") or {}
        night = s.get("night")
        age = _replay_age_days(night, today)
        try:                                       # 23 Nov 2026 (Madhav's cost review): the replay may run weekly; then 8 days is not late
            weekly = json.loads((base / "docs" / "knowledge" / "india_cadence.json").read_text()).get("replay") == "weekly"
        except (OSError, ValueError):
            weekly = False
        old = age is not None and age > (8 if weekly else 2)   # the 24-hour replay of night N lands on N+1 or N+2
        if old:                                    # 18 Nov: a replay stuck since 15 Nov was still called "last night's"
            out.append({"market": "india", "severity": "medium", "source": "nightly replay",
                        "what": (f"the nightly replay has not finished since the night of {night} ({age} days ago); "
                                 "its never-again checks are that old")})
        bad = [f for f in r.get("failures") or [] if f.get("source") in ("today", "never_again")]
        if bad:
            ex = bad[0]
            why = ((ex.get("problems") or [{}])[0].get("why") or "")[:160]
            label = f"the replay of {night}" if old else f"last night's replay ({night})"
            out.append({"market": "india", "severity": "low", "source": "nightly replay",            # told when asked, not as a nudge
                        "what": (f"{label} found {len(bad)} of my India answers wrong; for example "
                                 f"\"{str(ex.get('text'))[:60]}\": {why}")})
    except (OSError, ValueError):
        pass
    try:
        f = json.loads((Path(os.getenv("ANANTA_FACTMAP_DIR", str(ROOT / "docs" / "repair_shop" / "factmap"))) / "latest.json").read_text())
        if f.get("fails"):
            out.append({"market": "india", "severity": "medium", "source": "fact map",
                        "what": f"the fact map found {f['fails']} place(s) where a screen and my answers disagree ({f.get('at')})"})
    except (OSError, ValueError):
        pass
    return out


def _leftovers(db: Path = CRYPTO_DB) -> list[dict]:
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        rows = con.execute("SELECT id, summary FROM pending_actions WHERE status='PENDING' AND thread IN "
                           "(SELECT thread FROM ask_messages WHERE role='user' AND COALESCE(mode,'') LIKE 'eval:%')").fetchall()
        con.close()
    except sqlite3.Error:
        return []
    return [{"market": "crypto", "severity": "high", "source": "approvals",
             "what": f"a test card is waiting in your approvals though you never asked for it: {s[:100]}"} for _, s in rows]


BOOK500_START = 500.0          # the $500 book's starting cash in CAD (src/research/book500.START_CAD)
# 15 Nov 2026 (audit repair 6, G-43): a money check that cannot look is a finding at the top severity, so it reaches the phone and the voices
MONEY_CHECKS = ("book500", "india_book")


def CANNOT_LOOK(market: str, source: str, what: str) -> dict:   # noqa: N802
    return {"market": market, "severity": "high", "source": source, "what": what, "cannot_look": True}


def _utc(stamp: str) -> int:
    """'2026-11-11 00:05' read as UTC, in seconds."""
    import calendar
    return calendar.timegm(time.strptime(stamp, "%Y-%m-%d %H:%M"))


def _book500(db: Path = CRYPTO_DB) -> list[dict]:
    """10 Nov 2026 (Madhav: "Yes to all"): the $500 book's trades and its holdings agree. Every coin's buys less its sells must be what the
    book holds; on 28 Oct 0.008315 ETH left the holdings without a sale and nothing noticed for 13 days. Read-only."""
    if not Path(db).exists():                                 # no database here: no book to check (15 Nov)
        return []
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        fills = con.execute("SELECT coin, side, qty FROM book500_fills").fetchall()
        row = con.execute("SELECT v FROM book500 WHERE k='state'").fetchone()
        con.close()
    except sqlite3.Error as exc:
        # 15 Nov 2026 (audit repair 6, G-43): this said "nothing to report" when it could not look, and that night was counted clean.
        # A database with no book in it yet is nothing to check; any other error is said, and alarms.
        if "no such table" in str(exc):
            return []
        return [CANNOT_LOOK("crypto", "book check", f"the $500 book check could not read the book ({str(exc)[:60]}), so its cash and holdings are not checked")]
    try:
        state = json.loads(row[0]) if row else {}
        held = {c: float(p.get("qty") or 0) for c, p in (state.get("pos") or {}).items()}
    except (ValueError, TypeError, AttributeError):
        return [CANNOT_LOOK("crypto", "book check", "the $500 book check could not read the book's state, so its cash and holdings are not checked")]
    net: dict[str, float] = {}
    for coin, side, qty in fills:
        net[coin] = net.get(coin, 0.0) + (qty if side == "BUY" else -qty)
    out = []
    # 15 Nov 2026 (audit repair 6, G-42): a night whose step never ran was silent. After 02:00 UTC the book should stand on last night's candle.
    now = time.time()
    if state.get("last_bar") and now % 86400 >= 7200 and int(state["last_bar"]) < int(now // 86400 * 86400) - 86400:
        out.append({"market": "crypto", "severity": "high", "source": "book check",
                    "what": f"the $500 book has not stepped on last night's candle: it stands on the {time.strftime('%Y-%m-%d', time.gmtime(int(state['last_bar'])))} close"})
    if state.get("usdcad_note"):
        out.append({"market": "crypto", "severity": "medium", "source": "book check", "what": f"the $500 book's last step: {state['usdcad_note']}"})
    for c, w in (state.get("sell_next") or {}).items():
        out.append({"market": "crypto", "severity": "medium", "source": "book check",
                    "what": f"the $500 book's sale of {c} ({w.get('why')}) waits for an NDAX quote since the {w.get('day')} close"})
    # the cash is the C$500 it began with, less every buy, plus every sale, fees counted; the value is that cash plus what is held
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        money = con.execute("SELECT side, qty, px, fee FROM book500_fills").fetchall()
        note = con.execute("SELECT day, facts FROM officer_notes ORDER BY day DESC LIMIT 1").fetchone()
        con.close()
    except sqlite3.Error as exc:                              # 15 Nov (repair 6's check, find 4): said, not taken for "nothing"
        money, note = [], None
        if "no such table: officer_notes" not in str(exc):
            out.append(CANNOT_LOOK("crypto", "book check", f"the $500 book check could not read the fills or the nightly note ({str(exc)[:60]}), so the cash and the note are not checked"))
    if money and isinstance(state.get("cash"), (int, float)):
        cash = BOOK500_START + sum((-(q * p) - (f or 0)) if side == "BUY" else (q * p - (f or 0)) for side, q, p, f in money)
        if abs(cash - float(state["cash"])) > 0.01:
            out.append({"market": "crypto", "severity": "high", "source": "book check",
                        "what": f"the $500 book's cash is C${float(state['cash']):,.2f} but its trades add up to C${cash:,.2f}: the two disagree"})
        worth = float(state["cash"]) + sum(float(p.get("qty") or 0) * float(p.get("last") or 0) for p in (state.get("pos") or {}).values())
        if isinstance(state.get("value"), (int, float)) and abs(worth - float(state["value"])) > max(0.05, 0.001 * worth):
            out.append({"market": "crypto", "severity": "high", "source": "book check",
                        "what": f"the $500 book's value is C${float(state['value']):,.2f} but its cash and holdings add up to C${worth:,.2f}: the two disagree"})
    # the nightly note read the dial from the candle the book stepped on (it read the one before, every night to 10 Nov)
    try:
        d = (json.loads(note[1] or "{}").get("dial") or {}) if note else {}
        if d.get("candle") and d.get("book_stepped_on") and d["candle"] != d["book_stepped_on"]:
            out.append({"market": "crypto", "severity": "medium", "source": "book check",
                        "what": f"the nightly note of {note[0]} read the dial from the {d['candle']} candle, but the book stepped on {d['book_stepped_on']}"})
    except (ValueError, TypeError, AttributeError):
        out.append(CANNOT_LOOK("crypto", "book check", f"the $500 book check could not read the nightly note of {note[0] if note else '?'}, so its dial and value are not checked"))
    # 11 Nov 2026 (R-147, the 10 Nov outside grading): no check asked whether the night's value is its cash plus what the fills say the book
    # holds, at the note's own prices; on 28 Oct it would have fired that night (the note valued 0.009683 ETH where the fills held 0.017998).
    try:
        acc = (json.loads(note[1] or "{}").get("account") or {}) if note else {}
        step = str(acc.get("last_step") or "")
        if acc.get("value_cad") is not None and acc.get("cash_cad") is not None and re.fullmatch(r"20\d\d-\d\d-\d\d \d\d:\d\d", step):
            t_step = _utc(step)
            con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
            rows = con.execute("SELECT coin, side, qty FROM book500_fills WHERE t <= ?", (t_step + 180,)).fetchall()
            try:
                fix = con.execute("SELECT add_cad FROM book500_night_fixes WHERE day=?", (note[0],)).fetchone()
            except sqlite3.Error:
                fix = None
            con.close()
            q: dict[str, float] = {}
            for coin, side, qty in rows:
                q[coin] = q.get(coin, 0.0) + (qty if side == "BUY" else -qty)
            pos = acc.get("positions") or {}
            missing = [c for c, n in q.items() if n > 1e-9 and c not in pos]
            px = {c: float((pos.get(c) or {}).get("last_price_cad") or 0) for c in q}
            want = float(acc["cash_cad"]) + sum(n * px[c] for c, n in q.items() if n > 1e-9)
            got = float(acc["value_cad"]) + (float(fix[0]) if fix else 0.0)
            if missing:
                out.append({"market": "crypto", "severity": "high", "source": "book check",
                            "what": f"the nightly note of {note[0]} leaves out {', '.join(missing)}, which the book's fills say it holds"})
            elif abs(want - got) > 0.5:
                out.append({"market": "crypto", "severity": "high", "source": "book check",
                            "what": (f"the nightly note of {note[0]} values the book at C${got:,.2f}, but its cash and what the fills say it holds, at "
                                     f"the note's prices, come to C${want:,.2f}: the night's change is not explained by its holdings")})
    except (ValueError, TypeError, AttributeError, sqlite3.Error) as exc:
        if not any(x.get("cannot_look") for x in out):          # one "could not look" line for the note is enough
            out.append(CANNOT_LOOK("crypto", "book check", f"the $500 book check could not check the nightly note's value against the fills ({type(exc).__name__})"))
    for coin in sorted(set(net) | set(held)):
        diff = net.get(coin, 0.0) - held.get(coin, 0.0)
        if abs(diff) > 1e-9:
            out.append({"market": "crypto", "severity": "high", "source": "book check",
                        "what": (f"the $500 book's trades and holdings disagree on {coin}: {abs(diff):.6g} {coin} "
                                 + ("was bought and never sold, yet is not held" if diff > 0 else "is held or sold with no buy on record")
                                 + ", so the book's value is wrong until it is put right")})
    return out


def _india_book() -> list[dict]:
    """11 Nov 2026 (R-062, flag 79): India's managed book against its own records, read by the India-app module (the firewall's allowlist)."""
    from jarvis.india import selfparts
    return selfparts.managed_book_check()


def _india_scoring() -> list[dict]:
    """15 Nov 2026 (audit repair 6, G-14 and G-22): read by the India-app module (the firewall's allowlist)."""
    from jarvis.india import selfparts
    return selfparts.scoring_and_feed_checks()


def _fills_against_candles(db: Path = CRYPTO_DB, days: int = 3, band: float = 0.03) -> list[dict]:
    """15 Nov 2026 (audit repair 6, G-44): scorecard line 4 ('every buy and sell inside the NDAX bid and ask of its minute') could not fail as
    recorded: a fill's price is the bid or ask saved beside it by the same call. Marked here against another record, the 5-minute candle the
    feed keeps for the coin (in US dollars, at the book's last Bank of Canada rate): a fill more than 3% outside its candle's range is said.
    The worker Mac's minute record is the better yardstick; it has been out of reach since 8 Nov."""
    bars = db.parent / "universe_bars.sqlite"
    if not db.exists():
        return []
    if not bars.exists():                                     # its outside check, find 10: a check that cannot look says so
        return [CANNOT_LOOK("crypto", "fills check", "the fills check could not find the feed's candles, so the book's fills are not checked")]
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        fills = con.execute("SELECT t, coin, side, px FROM book500_fills WHERE t >= ?", (int(time.time()) - days * 86400,)).fetchall()
        r = con.execute("SELECT v FROM book500 WHERE k='fx_last'").fetchone()
        con.close()
        rate = float(json.loads(r[0])["rate"]) if r else None
        if not fills:
            return []
        if not rate:
            return [{"market": "crypto", "severity": "medium", "source": "fills check", "cannot_look": True,
                     "what": "the fills check has no Bank of Canada rate kept yet, so the book's fills are not checked against their candles"}]
        con = sqlite3.connect(f"file:{bars}?mode=ro", uri=True, timeout=2)
        out = []
        for t, coin, side, px in fills:
            k = con.execute("SELECT l, h FROM m5 WHERE coin=? AND t <= ? AND t > ? ORDER BY t DESC LIMIT 1", (coin, t, t - 300)).fetchone()
            if k and not (k[0] * rate * (1 - band) <= px <= k[1] * rate * (1 + band)):
                out.append(f"{side.lower()} {coin} at C${px:,.4g} against C${k[0] * rate:,.4g} to C${k[1] * rate:,.4g}")
        con.close()
    except (sqlite3.Error, ValueError, KeyError, TypeError) as exc:
        return [CANNOT_LOOK("crypto", "fills check", f"the fills check could not read the fills or the candles ({str(exc)[:60]})")]
    if not out:
        return []
    return [{"market": "crypto", "severity": "medium", "source": "fills check",
             "what": f"{len(out)} of the $500 book's fills in the last {days} days sit outside their 5-minute candle by more than 3%: " + "; ".join(out[:3])}]


_COSTS: dict = {}


def _costs_all_coins() -> list[dict]:
    """15 Nov 2026 (audit repair 6, G-49): the measuring books charge 43 of the 69 NDAX coins less per side than the worker measures, and the
    cost check looked only at the ten lab coins. Every NDAX coin the books may trade is read here, from the worker's pulled days."""
    from jarvis.service import ndax_spreads, registry

    if time.time() - _COSTS.get("t", 0) < 6 * 3600:          # its outside check, find 10: 14 days of files read every 15 minutes (2.5 s)
        return _COSTS["out"]
    s = ndax_spreads.summary(14, cost_fn=registry.cost)
    _COSTS.update(t=time.time(), out=[])
    if not s.get("days_measured"):
        _COSTS["out"] = [{"market": "crypto", "severity": "medium", "source": "cost check", "cannot_look": True,
                          "what": "the cost check has no day of the worker's NDAX quotes in the last 14 days, so the books' costs are not checked"}]
        return _COSTS["out"]
    dear = list(s.get("dearer_than_assumed") or [])
    if not dear:
        return []
    det = s.get("dear_detail") or {}
    worst = sorted(dear, key=lambda c: -((float((det.get(c) or [0, 0])[0] or 0)) - float((det.get(c) or [0, 0])[1] or 0)))[:3]
    _COSTS["out"] = [{"market": "crypto", "severity": "medium", "source": "cost check",
             "what": f"{len(dear)} NDAX coin{'s' if len(dear) != 1 else ''} cost more a side than the paper books charge (measured by the worker, "
                     f"{s.get('days_measured')} days): " + ", ".join(f"{c} {(det.get(c) or ['?', '?'])[0]}% against {(det.get(c) or ['?', '?'])[1]}%" for c in worst)
                     + "; the books against their random twins pay the same, so comparisons hold, but small coins' own results are flattered"}]
    return _COSTS["out"]


def _restarts(now: float) -> list[dict]:
    out = []
    for f in sorted((HOME / "ananta_runs" / "stalls").glob("*_*.txt")) if (HOME / "ananta_runs" / "stalls").exists() else []:
        try:
            if f.stat().st_mtime < now - 86400:
                continue
        except OSError:
            continue
        which = "India" if f.name.startswith("india_") else "crypto (Jarvis)"
        out.append({"market": "india" if which == "India" else "crypto", "severity": "medium", "source": "watchdog",
                    "what": f"the {which} service froze and was restarted automatically at {_when(f.stat().st_mtime)}"})
    return out


def mac_stats() -> dict:
    """Free memory (%), swap in use (GB), load (5-minute) and cores, read from the Mac (read-only, about 0.1 s)."""
    import subprocess

    out: dict = {"cores": os.cpu_count() or 1}
    try:
        out["load1"], out["load5"], _ = (round(x, 1) for x in os.getloadavg())
    except OSError:
        pass
    try:
        txt = subprocess.run(["memory_pressure"], capture_output=True, text=True, timeout=5).stdout
        m = re.search(r"free percentage:\s*(\d+)%", txt)
        if m:
            out["free_pct"] = int(m.group(1))
    except Exception:  # noqa: BLE001
        pass
    try:
        txt = subprocess.run(["sysctl", "-n", "vm.swapusage"], capture_output=True, text=True, timeout=5).stdout
        m = re.search(r"used\s*=\s*([\d.]+)([MG])", txt)
        if m:
            out["swap_gb"] = round(float(m.group(1)) / (1024 if m.group(2) == "M" else 1), 1)
    except Exception:  # noqa: BLE001
        pass
    return out


def _mac(stats: dict | None = None) -> list[dict]:
    """5 Nov 2026 evening (Madhav's yes to the audit's recommendations): the 19:34 false restart came from a starved Mac (swapping under the
    voice models and the jobs) and nothing watched that. Medium when memory is nearly gone or the load is twice the cores; low when it is
    getting tight. Words carry the numbers, so the voice can say them."""
    st = stats if stats is not None else mac_stats()
    free, swap, load5, cores = st.get("free_pct"), st.get("swap_gb"), st.get("load5"), st.get("cores") or 1
    medium = (free is not None and free < 10) or (load5 is not None and load5 >= 2 * cores)
    low = (free is not None and free < 20) or (swap is not None and swap >= 8) or (load5 is not None and load5 >= cores)
    if not (medium or low):
        return []
    bits = [f"{free}% of memory free" if free is not None else None, f"{swap} GB of swap in use" if swap is not None else None,
            f"load {load5} on {cores} cores" if load5 is not None else None]
    # 10 Dec 2026 (India morning review): "getting tight (81% of memory free, 8.5 GB of swap...)" read as a contradiction; the low line
    # now names what tripped it (much swap in use, little free memory, or a high load).
    if medium:
        state = "short of memory or overloaded"
    else:
        why = [w for w, hit in (("little memory free", free is not None and free < 20),
                                ("a lot of swap in use", swap is not None and swap >= 8),
                                ("a high load", load5 is not None and load5 >= cores)) if hit]
        state = "getting tight: " + " and ".join(why)
    return [{"market": "both", "severity": "medium" if medium else "low", "source": "Mac load",
             "what": (f"the Mac is {state} ({', '.join(b for b in bits if b)}): the voice "
                      "and the answers can be slow, and a service can be starved for a while, as the India service was at 19:34 on 5 Nov")}]


MAC_HISTORY = Path(os.getenv("ANANTA_MAC_HISTORY", str(HOME / "ananta_data" / "mac_history.jsonl")))
DISK_FLOOR_GB, DISK_LOW_GB = 30.0, 60.0
MAC_KEEP_DAYS = 35


def _disk_and_record(stats: dict | None = None, now: float | None = None, path: Path = MAC_HISTORY, disk: tuple | None = None) -> list[dict]:
    """15 Nov 2026 (audit repair 6, G-70): nobody watched the Mac it all runs on. The disk was 93% full against a 30 GB floor read once a day
    by an India job, and the 15-minute self-check read memory, swap and load and kept none of it. Now each check keeps one line (7 days; 35 from 29 Nov, flag 335)
    and the free disk is a finding: high under 30 GB, medium under 60 GB."""
    import shutil

    now = now or time.time()
    st = stats if stats is not None else mac_stats()
    total, used, free = disk if disk is not None else shutil.disk_usage(str(HOME))
    free_gb = round(free / 1e9, 1)
    row = {"t": int(now), "free_gb": free_gb, "free_pct_mem": st.get("free_pct"), "swap_gb": st.get("swap_gb"), "load5": st.get("load5")}
    try:
        lines = path.read_text().splitlines() if path.exists() else []
        # 29 Nov 2026 (pre-live T12, flag 335; Madhav's yes in chat): 35 days kept, not 7, so 30 nights of memory, swap and sleep (the
        # gaps between lines) can be read; one line every 15 minutes is about 3,400 lines
        lines = [x for x in lines if x.strip() and json.loads(x).get("t", 0) >= now - MAC_KEEP_DAYS * 86400] + [json.dumps(row)]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(lines) + "\n")
    except (OSError, ValueError):
        pass
    if free_gb >= DISK_LOW_GB:
        return []
    return [{"market": "both", "severity": "high" if free_gb < DISK_FLOOR_GB else "medium", "source": "Mac disk",
             "what": f"the Mac's disk has {free_gb:.0f} GB free ({100 * free / total:.0f}% of it): under {DISK_FLOOR_GB:.0f} GB the nightly jobs and "
                     "the backups can fail; test scratch is the usual cause (clean_test_scratch.py)"}]


CHANGES = Path(__file__).resolve().parents[1] / "docs" / "knowledge" / "changes.jsonl"


def _changes_name_commits(path: Path = CHANGES, since: str = "2026-11-12") -> list[dict]:
    """15 Nov 2026 (audit repair 6, G-73): the change book stopped naming its commits on 6 Nov (102 of 113 lines), so a 'fixed' claim could
    not be traced to what changed. A line set live from 12 Nov on must name its commit."""
    try:
        rows = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        return [CANNOT_LOOK("both", "change book", "the change book could not be read, so its lines are not checked")]
    bare = [r for r in rows if r.get("status") == "live" and str(r.get("date") or "") >= since and not r.get("commits")]
    if not bare:
        return []
    return [{"market": "both", "severity": "medium", "source": "change book",
             "what": f"{len(bare)} change-book line{'s' if len(bare) != 1 else ''} set live since {since} name{'s' if len(bare) == 1 else ''} no commit, so "
                     f"what changed cannot be traced (the first: {str(bare[0].get('words') or '')[:70]})"}]


GATES = (("firewall", "the sealed-data firewall"), ("leakcheck", "the leak check"), ("integrity", "the data integrity check"))
INDIA_DATA = Path(os.getenv("ANANTA_INDIA_DATA", str(HOME / "ananta_data" / "india")))   # 3 Dec 2026 (flag 319): the India app's own setting
INDIA_MANIFESTS = INDIA_DATA / "manifests"
# 29 Nov 2026 (India morning review): the gate line named the failing part by its field name ("fails on git_branches", "fails on
# fills"), and that line reaches the end of India answers: the nightly replay marked it JARGON and the exam's plain-words judge counted it
# (38 of 39 on 28 Nov). Each part is said in words; the field names stay in "parts" for the morning page and the tests.
GATE_PART_WORDS = {
    "selftest": "its own self-test", "token_surface": "its check of the Kite sign-in file", "static_scan": "its scan of the app's code",
    "kite_auth_scope": "its check of what the sign-in code may call", "git_branches": "its check of which branches hold India files",
    "runtime_open_files": "its check of the files the app has open", "runtime_env": "its check of the app's settings",
    "canary": "its planted-marker check", "r2_credentials": "its check of the backup keys",
    "fills": "the paper fills", "coverage": "the data coverage", "dup_keys": "duplicate rows", "survivorship": "the delisted stocks",
    "stale_prices": "stale prices", "mappings": "the symbol names", "corporate_actions": "the corporate actions", "calendar": "the trading calendar",
}


def gate_part_words(part: str) -> str:
    return GATE_PART_WORDS.get(part) or str(part).replace("_", " ")


def _gates(manifests: Path = INDIA_MANIFESTS) -> list[dict]:
    """6 Nov 2026 (the reconstruction audit): the firewall's static scan had failed since the evening of 5 Nov (a new module read the India
    folder without its allowlist line) and nothing in front of the voice said so. The three India gates, from their own manifests."""
    out = []
    for name, words in GATES:
        d = _read_json(manifests / f"{name}.json") if (manifests / f"{name}.json").exists() else None
        if not isinstance(d, dict):
            continue
        failed = [k for k, v in d.items() if isinstance(v, dict) and v.get("ok") is False]
        if failed:
            said = " and ".join(gate_part_words(k) for k in failed)
            out.append({"market": "india", "severity": "high" if name == "firewall" else "medium", "source": name, "parts": failed,
                        "what": f"{words} fails on {said} (as of {str(d.get('_at') or '')[:16]}); nothing trades, but the record is not clean until it passes"})
    return out


KITE_REFUSALS = HOME / "ananta_runs" / "kite_refusals.log"


def _kite_refusals(now: float, log: Path | None = None) -> list[dict]:
    """12 Nov 2026 (the keen outside audit, G-54): a read Zerodha refused for a reason other than the sign-in (no permission, a bad request,
    their own server) became a cached error with no phone note, no log line and nothing here. The Kite client now writes one line per
    refused read (time, status, Kite's error type, the path; never a token or a parameter). This says how many in the last 24 hours."""
    import datetime as dt
    try:
        lines = (log or KITE_REFUSALS).read_text().splitlines()[-500:]
    except OSError:
        return []
    rows = []
    for ln in lines:
        p = ln.split(" ", 3)
        if len(p) < 4:
            continue
        try:
            t = dt.datetime.fromisoformat(p[0]).timestamp()
        except ValueError:
            continue
        if 0 <= now - t < 86400:
            rows.append((t, p[1], p[2], p[3]))
    if not rows:
        return []
    t, status, kind, path = rows[-1]
    n = len(rows)
    return [{"market": "india", "severity": "medium" if n >= 3 else "low", "source": "Zerodha reads",
             "what": f"Zerodha refused {n} read{'s' if n != 1 else ''} in the last 24 hours for a reason other than the sign-in (the latest: {status}"
                     f"{' ' + kind if kind != '-' else ''} on {path}, {_when(t)}); what that read feeds may be old"}]


KITE_SIGNIN_LOG = HOME / "ananta_runs" / "kite_autologin.log"
# the sign-in log's own reason, in words Madhav reads (flags 165 and 210); the log holds status words only, never a code or a key
SIGNIN_REASONS = (("password step refused", "Zerodha refused the saved password, so the automatic sign-in will fail the same way "
                   "until the saved sign-in details are fixed"),
                  ("two-factor step refused", "Zerodha refused the saved two-factor step, so the automatic sign-in will fail the same way "
                   "until its saved two-factor key is set up again"),
                  ("no request_token", "Zerodha's sign-in went through but sent no sign-in code back to Ananta (the last page answered 400: "
                   "the Kite app's redirect address or Zerodha's sign-in page may have changed)"))


def _signin(now: float, log: Path | None = None) -> list[dict]:
    """29 Nov 2026 (flags 165 and 210): the morning summary named a refused Kite sign-in on 15 Nov and 18 Nov, the self-check did not. The
    latest sign-in line of the last 24 hours (auto or on demand) decides: a FAILED line with no later ok line is a HIGH India line, because
    the next session has no token until a sign-in works. Only the log's status words are read; nothing secret is in it or printed."""
    import datetime as dt
    try:
        lines = (log or KITE_SIGNIN_LOG).read_text(errors="replace").splitlines()[-200:]
    except OSError:
        return []
    last = None
    for ln in lines:
        stamp, _, rest = ln.partition(" ")
        try:
            t = dt.datetime.fromisoformat(stamp).timestamp()
        except ValueError:
            continue
        if 0 <= now - t < 86400 and " sign-in " in f" {rest} ":
            last = (t, rest)
    if not last or "FAILED" not in last[1]:
        return []
    t, rest = last
    why = rest.split("FAILED", 1)[1].lstrip(": ")
    words = next((w for key, w in SIGNIN_REASONS if key in why), "Zerodha refused the sign-in")
    return [{"market": "india", "severity": "high", "source": "Kite sign-in",
             "what": f"the latest Kite sign-in failed at {_when(t)} and none has worked since: {words}; the next India session needs a "
                     "working sign-in before it opens (by hand if need be: the Kite sign-in page on the Mac)"}]


def _batt_text() -> str:
    import subprocess
    return subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=5).stdout


def _session_window(now: float) -> bool:
    """From 19:30 Toronto on a night before an India session (Sun-Thu) until 05:00 Toronto on the session's own day (Mon-Fri): the sign-in,
    the options line's decisions and the session all need the Mac awake. NSE holidays are not taken out (a false alarm, never a missed one)."""
    lt = time.localtime(now)
    mins = lt.tm_hour * 60 + lt.tm_min
    if mins >= 19 * 60 + 30:
        return lt.tm_wday in (6, 0, 1, 2, 3)                 # Sun-Thu evening in Toronto: the next IST day is Mon-Fri
    if mins < 5 * 60:
        return lt.tm_wday in (0, 1, 2, 3, 4)                 # Mon-Fri small hours: the IST session is under way
    return False


def _power(now: float, text: str | None = None) -> list[dict]:
    """29 Nov 2026 (pre-live T12, flag 332; Madhav's yes in chat): on 25 Nov the Mac ran on battery, slept at 1% from 22:09 to 00:11 Toronto,
    and every options decision of 26 Nov came 29-87 minutes late. On battery inside the session window is a HIGH India line (the phone rings
    while there is time to plug in); on battery outside it, a low line."""
    text = _batt_text() if text is None else text
    if "Battery Power" not in text:
        return []
    m = re.search(r"(\d+)%", text)
    pct = f" at {m.group(1)}%" if m else ""
    if _session_window(now):
        return [{"market": "india", "severity": "high", "source": "Mac power",
                 "what": f"the Mac is running on battery{pct} in the India session window; if it sleeps, the sign-in and the options line's "
                         "decisions are missed (26 Nov): plug the charger in"}]
    return [{"market": "both", "severity": "low", "source": "Mac power", "what": f"the Mac is running on battery{pct}"}]


INDIA_PAPER = INDIA_DATA / "paper"


def _rx_order(paper: Path = INDIA_PAPER, db: Path = CRYPTO_DB) -> list[dict]:
    """6 Nov 2026 (Madhav's yes to the reconstruction audit, E4): both bugs the audit found were ordering bugs (the India trials scored a night
    after the card; the crypto card made before the day's missed moves were reviewed), so the order is checked every 15 minutes:
    India: the newest card's session has a scored row in both trial files; crypto: the newest card is about the closed day and was made
    at or after 00:30 UTC. A reorder of a launchd chain or the job loop can no longer undo the fix silently."""
    out = []
    try:
        card = _read_json(paper / "reconstruction" / "latest.json") or {}
        day = str(card.get("day") or "")
        if day:
            late = []
            for name, label in (("rx1_trial.json", "RX1"), ("rs_trial.json", "RS")):
                tr = _read_json(paper / name) or {}
                scored_on = max((str(s.get("scored_on") or s.get("day") or "") for s in tr.get("sessions") or []), default="")
                if tr and not tr.get("complete") and tr.get("start", "0") < day and scored_on < day:     # a session's picks are scored on the next session, so the newest scored_on is the card's day
                    late.append(label)
            if late:
                out.append({"market": "india", "severity": "low", "source": "reconstruction order",
                            "what": f"the India card of {day} was built before the {' and '.join(late)} trial{'s' if len(late) > 1 else ''} scored that session "
                                    "(the trials run inside the 08:00 IST paper job, before the card); the trial is a night behind until the next run"})
    except Exception:  # noqa: BLE001
        pass
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=2)
        try:
            r = con.execute("SELECT day, t, card FROM rx_cards ORDER BY day DESC LIMIT 1").fetchone()
        finally:
            con.close()
        if r:
            day, t_, card = r[0], int(r[1] or 0), json.loads(r[2] or "{}")
            about = card.get("about_day")
            if about and t_ and (about >= day or t_ % 86400 < 1800):
                out.append({"market": "crypto", "severity": "low", "source": "reconstruction order",
                            "what": f"the crypto card of {day} was made at {time.strftime('%H:%M', time.gmtime(t_))} UTC about {about}; "
                                    "it should describe the closed day and come after the 00:30 UTC missed-move review"})
    except (sqlite3.Error, ValueError, TypeError):
        pass
    return out


def _read_json(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def _credit(post=None) -> list[dict]:
    """5 Nov 2026, 14:53 Toronto: the Anthropic credit ran out and nothing said so; India's answers fell back to its rules and crypto's to
    Gemini. A one-token call with the services' own key says whether Claude still answers (an empty balance is refused at once, free)."""
    return credit_probe(os.getenv("ANTHROPIC_API_KEY", ""), post) + model_fallbacks()


def model_fallbacks(now: float | None = None, hours: float = 6.0) -> list[dict]:
    """8 Nov 2026: a request Claude refused (a cache setting it would not take) made every India answer fall back to the read model for a
    morning, while the credit was fine and nothing said so. Any real India answer in the last hours that fell back is a finding."""
    import glob
    now = now or time.time()
    from jarvis.india.selfparts import ask_dir   # the India data path lives in the India app (the firewall allowlist), 9 Nov
    d = ask_dir()
    hits, why = 0, ""
    for f in glob.glob(str(d / "*.jsonl")):
        if f.endswith("threads.jsonl") or os.path.getmtime(f) < now - hours * 3600:
            continue
        try:
            for line in open(f):
                if 'read model only' not in line:
                    continue
                r = json.loads(line)
                note = str(r.get("note") or "")             # the note, not the answer: the self-check's own words quoted in an answer are not a fallback
                if r.get("role") == "assistant" and "read model only" in note and float(r.get("t") or 0) >= now - hours * 3600:
                    hits += 1
                    why = str(r.get("note") or "").split("read model only:", 1)[-1].strip(" :")[:80]
        except (OSError, ValueError):
            continue
    if not hits:
        return []
    return [{"market": "india", "severity": "high", "source": "Claude credit",
             "what": f"{hits} India answer{'s' if hits != 1 else ''} in the last {int(hours)} hours came from the read model only, not from Claude",
             "detail": why}]


PROBE_MODEL = "claude-haiku-5-5"          # the small model India's own answers use (mind.SPLIT_MODEL), so the probe and the answers stand or fall together


def credit_probe(key: str, post=None) -> list[dict]:
    """21 Dec 2026 (flag 535): it asked Claude Haiku 4.5, which Anthropic may retire with 60 days' notice, and it read every refusal but an empty
    credit as nothing to say. A retired model would have switched this alarm off without a word (the empty credit of 17 Dec cost five minutes of
    answers and an exam). It asks the current small model now, and a refusal of the question itself is said.
    25 Dec 2026 (565's second Claude): a refused key, a billing fault and the monthly limit shut Claude off just as an empty credit does; they are said as that."""
    if not key:
        return []
    body = {"model": PROBE_MODEL, "max_tokens": 1, "messages": [{"role": "user", "content": "ok"}]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(), method="POST",
                                 headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with (post or urllib.request.urlopen)(req, timeout=15) as r:
            r.read(200)
        return []
    except urllib.error.HTTPError as e:
        code, why = e.code, e.read(600).decode(errors="replace").lower()
    except Exception:  # noqa: BLE001  no network or a timeout: not a finding about the credit
        return []
    from jarvis.india.selfparts import claude_shut, limit_until      # the one reading of a refusal, shared with the India app's answer
    shut = claude_shut(why, code)
    if shut:
        so = "so India answers from its rules only and crypto says it cannot answer"
        return [{"market": "both", "severity": "high", "source": "Claude credit", "what": {
            "credit": f"Claude's API credit has run out, {so}; it is topped up in the Anthropic Console under Plans & Billing",
            "limit": f"the monthly limit set for Claude is used up{limit_until(why)}, {so}; it can be raised in the Anthropic Console under Limits",
            "billing": f"Claude refuses every question because of the billing ({code}), {so}; it is put right in the Anthropic Console under Plans & Billing",
            "key": f"Claude refuses Ananta's key ({code}), {so}; the key is checked or made new in the Anthropic Console under API keys"}[shut]}]
    if 400 <= code < 500 and code not in (408, 409, 429):              # refused, and not for being busy: the alarm itself cannot see
        kind = f"the model {PROBE_MODEL}" if code == 404 else "the question"
        return [{"market": "both", "severity": "medium", "source": "Claude credit",
                 "what": f"the check of Claude's API credit was refused ({code}, {kind}), so an empty credit would not be seen until this is put right"}]
    return []


def _agree(now: float) -> list[dict]:
    """6 Nov 2026 (Madhav: Ananta scans itself the way it scans the market): do the parts agree with each other (jarvis/selfscan.py)."""
    from jarvis import selfscan

    return selfscan.scan(now=now)


TOLD = Path(os.getenv("ANANTA_SELFCHECK_TOLD", str(HOME / "ananta_data" / "selfcheck_told.json")))


def reach_phone(j, web=None, phone=None):
    """1 Dec 2026 (pre-live T14, flag 354): a HIGH line went only by web push and email, and no device is subscribed to web push and email
    is not set up, so it reached no phone while being marked told. It now also goes the phone's own road (paper_watch.push_phone at WARN:
    Apple push and ntfy, both kept for a warning). Returns True when some road took it, False when none did."""
    def push(title: str, body: str) -> bool:
        took = False
        try:
            if web is None:
                from jarvis.service import notify
                r = notify.notify(j, title, body, url="/ask")
            else:
                r = web(title, body)
            took = bool((r or {}).get("web") or (r or {}).get("email"))
        except Exception:  # noqa: BLE001  one road failing never stops the other
            pass
        try:
            if phone is None:
                from src.intelligence.paper_watch import push_phone
                w = push_phone(title, body, level="WARN")
            else:
                w = phone(title, body)
            took = took or str(w).startswith("sent")
        except Exception:  # noqa: BLE001
            pass
        return took
    return push


def tell(items: list[dict], push, now: float, state: Path = TOLD, every: float = 86400) -> list[str]:
    """6 Nov 2026 (Madhav: "it should also be able to tell us ... there is something issue going on, you have to look at it"): a HIGH item
    reaches his phone once a day (web push through the crypto service); the rest wait for the morning review or his next question."""
    try:
        told = json.loads(state.read_text())
    except (OSError, ValueError):
        told = {}
    sent = []
    for x in items:
        if x.get("severity") != "high":
            continue
        key = re.sub(r"\d", "", str(x.get("what") or ""))[:120]
        if now - float(told.get(key) or 0) < every:
            continue
        try:
            took = push("Ananta: something is not right", f"{x['what']} (from the {x.get('source')}). Ask me what's wrong for the rest.")
            if took is False:      # 1 Dec 2026 (pre-live T14, flag 354): no road took it, so it is not 'told' and is tried again next time
                continue
            told[key] = now
            sent.append(key)
        except Exception:  # noqa: BLE001  a phone that cannot be reached never stops the check
            pass
    if sent:
        try:
            state.parent.mkdir(parents=True, exist_ok=True)
            state.write_text(json.dumps({k: v for k, v in told.items() if now - float(v) < 7 * every}))
        except OSError:
            pass
    return sent


def refresh(now: float | None = None, opener=None, write: bool = True, post=None, push=None) -> dict:
    now = now or time.time()
    items: list[dict] = []
    for name, fn in (("runs", lambda: _runs(now)), ("services", lambda: _services(opener)), ("answers", _answers),
                     ("leftovers", _leftovers), ("watchdog", lambda: _restarts(now)), ("credit", lambda: _credit(post)), ("mac", _mac), ("gates", _gates), ("rx_order", _rx_order),
                     ("disk", lambda: _disk_and_record(now=now)), ("change_book", _changes_name_commits), ("india_scoring", _india_scoring),
                     ("fills", _fills_against_candles), ("costs", _costs_all_coins),
                     ("agree", lambda: _agree(now)), ("book500", _book500), ("india_book", _india_book),
                     ("kite", lambda: _kite_refusals(now)), ("signin", lambda: _signin(now)),
                     ("power", lambda: _power(now))):
        try:
            items += fn()
        except Exception as exc:  # noqa: BLE001  one check failing is itself a finding, never a crash
            items.append({"market": "both", "severity": "high" if name in MONEY_CHECKS else "medium", "source": name, "cannot_look": True,
                          "what": f"the {name} check could not run ({type(exc).__name__}), so what it watches is not checked"})
    try:                                                   # 7 Nov: a sleeping Mac is one line, planned or not, never nine faults
        items = fold_sleep(items, asleep_windows(now), downtime_notes(now), now)
    except Exception:  # noqa: BLE001
        pass
    try:                                                   # 4 Dec 2026 (Madhav): crypto frozen, its items are not raised at all
        from jarvis.service import crypto_hold
        if crypto_hold.frozen():
            items = [x for x in items if x.get("market") != "crypto"]
    except Exception:  # noqa: BLE001  no hold module: as before
        pass
    items.sort(key=lambda x: SEV.get(x.get("severity"), 3))
    out = {"at": int(now), "at_words": _when(now), "items": items}
    if write:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(out, indent=1))
        tmp.replace(FILE)
    if push is not None:
        out["told"] = tell(items, push, now)
    return out


def check(market: str | None = None, now: float | None = None) -> dict:
    """The last self-check, for one market's Ask (its own items and the shared ones); says so when the check itself is stale."""
    now = now or time.time()
    try:
        c = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {"at": None, "items": [{"market": "both", "severity": "medium", "source": "self-check",
                                       "what": "the self-check has not run yet (it runs with the crypto service's 15-minute jobs)"}]}
    # 5 Nov evening audit (the blind grade): each side reported only its own market's items, so the crypto voice said "one item" and the India
    # voice "two things" about the same check. Ananta is one system: every item is told on both sides, this market's first, each named by side.
    own = [x for x in c.get("items") or [] if market is None or x.get("market") in (market, "both")]
    other = [x for x in c.get("items") or [] if x not in own]
    items = own + other
    if now - (c.get("at") or 0) > STALE_S:
        items.insert(0, {"market": "both", "severity": "medium", "source": "self-check",
                         "what": f"the self-check last ran at {c.get('at_words')}, so this may be out of date"})
    return {"at": c.get("at"), "at_words": c.get("at_words"), "items": items}


SIDE = {"india": "India side: ", "crypto": "crypto side: ", "both": ""}


def words(c: dict) -> list[str]:
    items = c.get("items") or []
    if not items:
        return [f"Nothing is wrong right now (checked {c.get('at_words')}): every scheduled part ran in the last 24 hours, the services "
                "answer, last night's replay passed and no test card is waiting."]
    return [f"{SIDE.get(x.get('market'), '')}{x['what']} ({x['severity']}, from the {x['source']})" for x in items]


CHECKS = (("runs", "every scheduled part of both markets ran in the last 24 hours"), ("services", "the four services answer (crypto, India, voice, voice print)"),
          ("answers", "last night's replay of real answers and the fact map"), ("leftovers", "no test card is waiting in approvals"),
          ("watchdog", "no watchdog restart"), ("credit", "Claude answers (the API credit is there)"),
          ("mac", "the Mac has memory and CPU to spare"), ("gates", "the India firewall, leak check and integrity check pass"),
          ("rx_order", "the reconstruction cards come after the trials (India) and the missed-move review (crypto)"),
          ("agree", "the parts agree with each other: the right day, matching counts, no number stuck at zero, nothing waiting over a week"),
          ("book500", "the $500 book's trades, holdings, cash and value agree, and the nightly note read the dial from the book's own candle"),
          ("india_book", "the India managed book's value, costs, ledger and holdings agree with its own trades"),
          ("kite", "Zerodha refused no read for a reason other than the sign-in"),
          ("signin", "the latest Kite sign-in worked"),
          ("power", "the Mac is on its charger"))


SOURCE_CHECK = {"lost-runs check": "runs", "services": "services", "nightly replay": "answers", "fact map": "answers", "approvals": "leftovers",
                "watchdog": "watchdog", "Claude credit": "credit", "Mac load": "mac", "firewall": "gates", "leakcheck": "gates", "integrity": "gates",
                "reconstruction order": "rx_order", "self-scan": "agree", "Mac asleep": "runs", "book check": "book500",
                "India book check": "india_book", "Zerodha reads": "kite", "Kite sign-in": "signin", "Mac power": "power"}


def fine(c: dict) -> list[str]:
    """What the last self-check looked at and found in order (5 Nov evening audit: an answer said 'please check the credit was topped up'
    hours after it was, because only the problems were in front of the model)."""
    bad = {SOURCE_CHECK.get(str(x.get("source")), str(x.get("source"))) for x in c.get("items") or []}
    ok = [w for k, w in CHECKS if k not in bad]
    when = c.get("at_words") or "not run yet"
    n = len([x for x in c.get("items") or [] if x.get("source") != "self-check"])
    head = f"the same check ({when}) found {n} item{'s' if n != 1 else ''} not right (listed in not_right) and the rest in order: " if n else f"checked {when}, all in order: "
    return [head + "; ".join(ok)] if ok else [f"checked {when}"]


def headline(c: dict) -> str | None:
    """One sentence for the start of a conversation: only high or medium items, at most two."""
    top = [x for x in c.get("items") or [] if x.get("severity") in ("high", "medium") and x.get("source") != "self-check"][:2]
    if not top:
        return None
    return "Before we start: " + "; and ".join(x["what"] for x in top) + "."


def already_said(items: list[dict], answer: str) -> bool:
    """True when the answer itself already tells these items (5 Nov evening: with the book in short on every India turn, an answer that
    listed the self-check got the same item again as a nudge)."""
    words = set(re.findall(r"[a-z0-9]+", (answer or "").lower()))
    words |= {w[:-1] for w in words if w.endswith("s")}
    for x in items:
        # 10 Nov 2026 (the nightly replay's "Is everything running?"): an answer that told the worker Mac's outage got it again as a nudge,
        # because the item's filler words ("part", "Toronto") were not in the answer. Filler and clock words do not count.
        mine = [w for w in re.findall(r"[a-z]+", str(x.get("what") or "").lower()) if len(w) > 3 and w not in _FILLER]
        if mine and sum(1 for w in mine if w in words) >= 0.6 * len(mine):
            return True
    return False


_FILLER = {"part", "parts", "toronto", "from", "with", "that", "this", "were", "have", "than", "when", "what", "there", "their", "since"}


def nudge(market: str, state: Path, thread: str, now: float | None = None, answer: str = "") -> str:
    """Once per conversation, and not again within 3 hours for the same findings, one line at the end of an answer to Madhav naming what
    is not right (high and medium only; the details come when he asks "is anything wrong"). Never when the answer already says it."""
    now = now or time.time()
    items = check(market, now).get("items") or []
    if market == "india":
        # 24 Nov 2026 (Madhav's yes in the app, flag 237): while crypto is on hold, India answers name only India items; the crypto
        # items stay in the crypto review.
        try:
            from jarvis.service import crypto_hold
            if crypto_hold.on():
                items = [x for x in items if x.get("market") != "crypto"]
        except Exception:  # noqa: BLE001  no hold module: as before
            pass
    top = [x for x in items if x.get("severity") in ("high", "medium") and x.get("source") != "self-check"][:2]
    if not top or already_said(top, answer):
        return ""
    key = "|".join(x["what"] for x in top)
    try:
        d = json.loads(state.read_text())
    except (OSError, ValueError):
        d = {}
    th = {k: v for k, v in (d.get("threads") or {}).items() if now - float(v) < 86400}
    last = d.get("last") or {}
    if thread in th or (last.get("key") == key and now - float(last.get("t", 0)) < 3 * 3600):
        return ""
    th[thread] = now
    try:
        state.parent.mkdir(parents=True, exist_ok=True)
        state.write_text(json.dumps({"threads": th, "last": {"key": key, "t": now}}))
    except OSError:
        return ""
    # 11 Nov 2026 (a dry run of India questions): every India answer ended "One thing that isn't right, sir: explorer: a scan of all 10
    # coins ...", a crypto part told with no side. Ananta is one system, so the other market's items are still told, with their side named.
    other = {"india": "on the India side, ", "crypto": "on the crypto side, "}
    what = spoken("; and ".join((other.get(x.get("market"), "") if x.get("market") not in (market, "both", None) else "") + x["what"]
                                for x in top))
    return f"One thing that isn't right, sir: {what[:1].lower()}{what[1:]}. Ask me what's wrong for the details."


def spoken(s: str) -> str:
    """9 Nov 2026 (the outsider round): the self-check's items are written about Madhav; said to Madhav they are said to "you", and the
    parts are named in words ("Brain:" was read out as a label)."""
    s = re.sub(r"\bMadhav's\b", "your", s)
    s = re.sub(r"\b(?:for|to|from|by) Madhav\b", lambda m: m.group(0).split()[0] + " you", s)
    s = re.sub(r"\bMadhav (said|asked|planned|has|is)\b", lambda m: "you " + {"has": "have", "is": "are"}.get(m.group(1), m.group(1)), s)
    s = re.sub(r"\bMadhav\b", "you", s)
    s = re.sub(r"\bBrain:\s*", "the crypto brain: ", s)
    return s


# ------------------------------------------------------------------------------------------------- the Mac asleep, and planned downtime
# 7 Nov 2026 (Madhav's yes): the laptop slept from 12:10 to 15:10 and the self-check listed nine parts "down" or "did not run"; Ananta
# told him they needed a look. The Mac's own sleep log says when it slept; those items fold into one line, and a note Madhav gives
# ("I'm turning the laptop off for an hour") marks the window as planned.

DOWNTIME = Path(os.getenv("ANANTA_DOWNTIME", str(HOME / "ananta_data" / "downtime.json")))
_PM_LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) [-+]\d{4} (Sleep|Wake|DarkWake)\s{2,}")   # not "Wake Requests" / "WakeDetails"
_AT = re.compile(r"\bat (\d{1,2} [A-Z][a-z]{2} \d\d:\d\d) Toronto")


def pm_log() -> str:
    """The Mac's power log (read-only); empty when not on a Mac or when it cannot be read."""
    import subprocess

    try:
        return subprocess.run(["pmset", "-g", "log"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def asleep_windows(now: float, log_text: str | None = None, days: float = 1.5) -> list[tuple[float, float]]:
    """[(slept_at, woke_at)] from the Mac's sleep log, last 36 hours; a DarkWake (maintenance) does not end a sleep; gaps under 5 minutes merge."""
    text = pm_log() if log_text is None else log_text
    since = now - days * 86400
    wins: list[list[float]] = []
    open_at = None
    for line in text.splitlines():
        m = _PM_LINE.match(line.strip())
        if not m:
            continue
        try:
            t = time.mktime(time.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"))
        except ValueError:
            continue
        if t < since:
            continue
        if m.group(2) == "Sleep" and open_at is None:
            open_at = t
        elif m.group(2) == "Wake" and open_at is not None:
            if wins and open_at - wins[-1][1] < 300:
                wins[-1][1] = t
            else:
                wins.append([open_at, t])
            open_at = None
    if open_at is not None:                       # asleep right now (the check runs only awake, so this is a log tail without its Wake)
        wins.append([open_at, now])
    return [(a, b) for a, b in wins if b - a >= 120]


def downtime_notes(now: float) -> list[dict]:
    try:
        rows = json.loads(DOWNTIME.read_text())
    except (OSError, ValueError):
        return []
    return [r for r in rows if isinstance(r, dict) and float(r.get("to") or 0) > now - 1.5 * 86400]


def note_downtime(hours: float, why: str, by: str, now: float | None = None) -> dict:
    """Madhav's word that the Mac will be off or asleep: the window is written so the self-check calls it planned, not a fault."""
    now = now or time.time()
    row = {"from": int(now - 300), "to": int(now + hours * 3600), "why": why[:160], "by": by, "noted_at": int(now)}
    rows = [r for r in downtime_notes(now) if float(r.get("to") or 0) > now - 1.5 * 86400]
    rows.append(row)
    DOWNTIME.parent.mkdir(parents=True, exist_ok=True)
    DOWNTIME.write_text(json.dumps(rows, indent=1))
    return row


def _item_time(x: dict, now: float) -> float | None:
    m = _AT.search(str(x.get("what") or ""))
    if not m:
        return None
    try:
        lt = time.localtime(now)
        t = time.mktime(time.strptime(f"{lt.tm_year} {m.group(1)}", "%Y %d %b %H:%M"))
        return t - 365 * 86400 if t > now + 86400 else t          # a December item read in January
    except ValueError:
        return None


def fold_sleep(items: list[dict], windows: list[tuple[float, float]], notes: list[dict], now: float) -> list[dict]:
    """Items from the lost-runs check and the watchdog whose time falls inside a sleep window (15 minutes either side) become one line per window."""
    if not windows:
        return items
    out, folded = [], {i: [] for i in range(len(windows))}
    for x in items:
        t = _item_time(x, now)
        hit = None
        if x.get("market") == "india" and x.get("severity") == "high":
            # flag 286 (8 Dec 2026): a lost India session is never folded into the sleep line; it stays a HIGH India line of its own
            # (the sleep line still names the Mac's window, and this one says what it cost)
            out.append(x)
            continue
        if t is not None and x.get("source") in ("lost-runs check", "watchdog", "self-scan"):
            for i, (a, b) in enumerate(windows):
                if a - 900 <= t <= b + 900:
                    hit = i
                    break
        if hit is None:
            out.append(x)
        else:
            folded[hit].append(x)
    for i, (a, b) in enumerate(windows):
        xs = folded[i]
        if not xs:
            continue
        fits = [n for n in notes if float(n.get("from") or 0) - 900 <= a <= float(n.get("to") or 0) + 1800]
        planned = max(fits, key=lambda n: float(n.get("to") or 0)) if fits else None
        ran_long = bool(planned) and b > float(planned.get("to") or 0) + 1800
        names = set()
        for x in xs:
            w = str(x.get("what") or "")
            m = re.search(r"\(([^():]+):", w) if w.startswith("a part was down") else None
            names.add(m.group(1).strip() if m else re.sub(r"\s+(did not run|ran but did too little|ran with an error|was down).*$", "", w).split(":")[0].strip())
        names = sorted(n for n in names if n)
        what = (f"the Mac was asleep or off from {_when(a)} to {time.strftime('%H:%M', time.localtime(b))}, so {len(xs)} part{'s' if len(xs) != 1 else ''} missed runs or were down"
                + (f" ({', '.join(names[:5])}{', ...' if len(names) > 5 else ''})" if names else "")
                + ((f"; planned for about {max(1, round((float(planned['to']) - float(planned['from']) - 300) / 3600))} h ({planned.get('by', 'Madhav')}'s word)"
                    + (f", it lasted {int((b - a) // 3600)} h {int((b - a) % 3600 // 60)} min" if ran_long else "")) if planned else "; nobody said this was planned"))
        out.append({"market": "both", "severity": "low" if planned and not ran_long else "medium", "source": "Mac asleep", "what": what, "planned": bool(planned)})
    out.sort(key=lambda x: SEV.get(x.get("severity"), 3))
    return out


DOWNTIME_OBJ = re.compile(r"\b(laptop|mac(?:book)?(?: air| pro)?|computer|machine|lid|pc)\b", re.I)
DOWNTIME_VERB = re.compile(r"\b(?:turn(?:ing)?|switch(?:ing)?|shut(?:ting)?|power(?:ing)?)\b[^.?!]{0,20}\b(?:off|down)\b|\b(?:clos(?:e|ing)|sleep(?:ing)?|asleep|restart(?:ing)?|reboot(?:ing)?)\b"
                           r"|\bput(?:ting)?\b[^.?!]{0,20}\bto sleep\b", re.I)
_DUR = re.compile(r"\bfor\s+(?:about\s+|around\s+|roughly\s+)?(an?|one|two|three|four|five|six|half an?|a couple of|\d+(?:\.\d+)?)\s*(hours?|hrs?|h|minutes?|mins?)\b", re.I)
_NUM = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "half a": 0.5, "half an": 0.5, "a couple of": 2}


def downtime_words(text: str) -> float | None:
    """7 Nov 2026 (Madhav's yes): "I'm turning the laptop off for an hour" -> the hours (1 when no length is given); None when it is not that."""
    t = text or ""
    if not (DOWNTIME_OBJ.search(t) and DOWNTIME_VERB.search(t)) or re.search(r"\b(what if|what happens|do i need|why)\b", t, re.I):
        return None
    m = _DUR.search(t)
    if not m:
        return 1.0
    n = _NUM.get(m.group(1).lower(), None)
    if n is None:
        try:
            n = float(m.group(1))
        except ValueError:
            n = 1.0
    return round(n / 60, 2) if m.group(2).lower().startswith(("min", "m")) and not m.group(2).lower().startswith("h") else float(n)


def downtime_answer(hours: float, market: str, asked: bool = False) -> str:
    h = f"{int(hours)} hour{'s' if hours != 1 else ''}" if float(hours).is_integer() else f"{int(round(hours * 60))} minutes"
    return ((f"Yes, sir, go ahead. The next {h} counts as planned downtime, not a fault, and the self-check will say so. " if asked else
             f"Noted, sir: the next {h} counts as planned downtime, not a fault, and the self-check will say so. ")
            + ("While the Mac sleeps, the crypto paper books stop watching prices and the 15-minute checks pause; a stop hit in that time is handled late. "
               if market == "crypto" else
               "While the Mac sleeps, the India jobs due in that window are skipped and run again at their next time; the paper books lose nothing, since nothing trades off-session. ")
            + "Everything restarts by itself when you log back in.")
