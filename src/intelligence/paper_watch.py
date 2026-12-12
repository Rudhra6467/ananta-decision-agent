"""Unattended hourly paper watch (operator grant 2026-09-29: "unattended paper: yes").

One tick, a couple of minutes after every 1h bar closes:

  1. POST Hands /api/cycle/run  (the same call as the dashboard "Run Cycle Now")
  2. save the envelope (watch_runs/ + /tmp/cycle_all.json)
  3. cycle_ingest.run_envelope  -> L2 + G5 + paper path + SD6 exit manager
  4. append one heartbeat line to watch_heartbeat.jsonl
  5. alert (macOS notification + watch_alerts.jsonl) on anything that matters

Gaps: a closed bar the watch never looked at is recorded as a gap in the
heartbeat. Hands evaluates the live market, so a missed look cannot be
re-run later; it is recorded, never invented. SD6 itself catches up every
closed bar for an open position on the next tick, so exits are not lost.

Laws: paper only. exec=False, live=False, counts_for_m2=False. Never writes
Mongo. Hands down = alert + retry, never a guessed decision.

Run:     python -m src.intelligence.paper_watch            (forever)
         python -m src.intelligence.paper_watch once       (one tick now)
         python -m src.intelligence.paper_watch status     (last looks + gaps)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from src.intelligence import candidate_paper, circuit_breaker, cycle_ingest, paper_exit

VERSION = "paper.watch.v1"
HOUR_S = 3600
OFFSET_S = 120  # look 2 minutes after the bar closes
RETRY_S = 300
RUNS = Path("watch_runs")
HEARTBEAT = Path("watch_heartbeat.jsonl")
ALERTS = Path("watch_alerts.jsonl")
ENVELOPE = Path("/tmp/cycle_all.json")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def notify(title: str, body: str, *, level: str = "INFO") -> None:
    """Local alert. macOS notification when available; always logged to watch_alerts.jsonl."""
    rec = {"ts": _now().isoformat(), "level": level, "title": title, "body": body}
    with ALERTS.open("a") as f:
        f.write(json.dumps(rec) + "\n")
    if sys.platform == "darwin" and os.getenv("ANANTA_WATCH_NOTIFY", "1") != "0":
        safe = lambda s: s.replace("\\", "\\\\").replace('"', "'")  # noqa: E731
        try:
            subprocess.run(["osascript", "-e", f'display notification "{safe(body)[:220]}" with title "{safe(title)[:60]}"'],
                           timeout=10, check=False, capture_output=True)
        except Exception:  # noqa: BLE001
            pass
    rec["phone"] = push_phone(title, body, level=level)
    if rec["phone"] not in ("off", "skipped"):
        with ALERTS.open("a") as f:
            f.write(json.dumps({"ts": rec["ts"], "level": "PHONE", "title": title, "body": rec["phone"]}) + "\n")


NTFY_SERVER = "https://ntfy.sh"
PHONE_LEVELS_DEFAULT = "EVENT,WARN,ERROR"
_PRIORITY = {"ERROR": "5", "WARN": "4", "EVENT": "3", "INFO": "2", "TEST": "3"}


def _ntfy_topic() -> str:
    topic = os.getenv("ANANTA_NTFY_TOPIC", "").strip()
    if not topic:
        try:  # the watch may alert before anything else has loaded .env
            from dotenv import load_dotenv

            load_dotenv()
            topic = os.getenv("ANANTA_NTFY_TOPIC", "").strip()
        except Exception:  # noqa: BLE001
            pass
    return topic


def push_phone(title: str, body: str, *, level: str = "INFO", post: Callable[..., Any] | None = None) -> str:
    """Phone push through ntfy. Off unless ANANTA_NTFY_TOPIC is set (in the laptop .env, never committed).

    Only EVENT/WARN/ERROR by default (ANANTA_NTFY_LEVELS overrides). Text is short and carries no
    tokens, balances or keys: coin, action and paper P&L at most. Never raises: a failed push is
    returned as text and logged, and the watch keeps going.
    """
    topic = _ntfy_topic()
    levels = {x.strip().upper() for x in os.getenv("ANANTA_NTFY_LEVELS", PHONE_LEVELS_DEFAULT).split(",") if x.strip()}
    wanted = level.upper() in levels or level.upper() == "TEST"
    if wanted and post is None:
        # 15 Nov 2026 (Madhav: "sort this out beautifully without missing on anything important"): routine notes wait for the
        # twice-daily digest (src/intelligence/digest.py); anything not on its routine list, and every WARN/ERROR/TEST, goes now.
        try:
            from src.intelligence import digest

            if digest.enabled() and digest.is_routine(title, level, body) and _reachable(topic):
                return digest.queue(title, body, level, flush=lambda t, b: _send_now(t, b, level, topic, None))
        except Exception:  # noqa: BLE001  the digest never costs a note: anything wrong with it and the note goes now
            pass
    return _send_now(title, body, level, topic, post, wanted)


def _reachable(topic: str) -> bool:
    """A phone path exists (ntfy topic, or Apple push on with a token); without one nothing is queued, exactly as nothing was sent."""
    if topic:
        return True
    if os.getenv("ANANTA_APPLE_PUSH", "1") == "0":
        return False
    try:
        return any(str(t).startswith("ExponentPushToken[") for t in json.loads(_expo_tokens_file().read_text()))
    except Exception:  # noqa: BLE001
        return False


# 5 Dec 2026 (flag 391; Madhav in chat, 3 Dec ~21:45 Toronto: "Yes go ahead and complete them"): phone notes, the service side.
#  * every note carries where it belongs: Apple push `data` = {"kind", "url", "item"?} (the app opens `url` when the note is tapped; the app
#    side lands with build 26), and ntfy's Click link (the app's own address, jarvis://...);
#  * notes stack by kind (India, crypto, system: Apple's threadId);
#  * urgent notes (a sign-in failure, anything touching live money, every WARN or ERROR) go as time-sensitive; routine notes (the digest's
#    own list) go quiet (passive, no sound), and any note that is not urgent is quiet between 22:00 and 07:00 Toronto;
#  * the badge is the count waiting for Madhav's yes (written by the service's /v3/waiting, read here when under 12 hours old);
#  * each kind can be switched off from the app's setting (/v3/notes/settings); an urgent note is never switched off.
KIND_INDIA = re.compile(r"\b(?:India|Indian|Nifty|Bank Nifty|NSE|Kite|Zerodha|SP1|options line|managed book|Morning view|Pre-open|Opening ·|"
                        r"Sensex|INR|Rs\b)", re.I)
KIND_SYSTEM = re.compile(r"\b(?:self-check|selfcheck|service|watchdog|went quiet|came back|is down|back up|restart\w*|disk|backup|health|"
                         r"heartbeat|credit|Jarvis:? (?:down|up))\b", re.I)
URGENT = re.compile(r"\bsign[- ]?in\b.*\b(?:fail\w*|did not|could not|no request_token)|\b(?:fail\w*|did not|could not)\b.*\bsign[- ]?in\b|"
                    r"\blive (?:money|order|orders|path|trade|trades|position)\b|\breal money\b|\bkill switch\b|\bAnanta: Kite\b", re.I)
KINDS_NOTE = ("india", "crypto", "system")
_RUNS = Path(os.path.expanduser(os.getenv("ANANTA_RUNS_DIR", "~/ananta_runs")))
NOTE_SETTINGS = _RUNS / "note_settings.json"
BADGE_FILE = _RUNS / "badge_count.json"
APP_SCHEME = "jarvis://"
NOTE_CATEGORY = "ananta_note"          # 10 Dec 2026 (flag 392): the app's Open / Later buttons (jarvis/app/src/push.ts NOTE_CATEGORY)
_ITEM = re.compile(r"\bflag (\d{1,4})\b", re.I)


def note_kind(title: str, body: str = "") -> str:
    """india, crypto or system, for stacking and for the per-kind switch."""
    t = f"{title or ''} {body or ''}"
    if KIND_SYSTEM.search(title or ""):
        return "system"
    if KIND_INDIA.search(t):
        return "india"
    if KIND_SYSTEM.search(t):
        return "system"
    return "crypto"


def is_urgent(title: str, body: str = "", level: str = "EVENT") -> bool:
    return level.upper() in ("WARN", "ERROR") or bool(URGENT.search(f"{title or ''} {body or ''}"))


def note_where(title: str, body: str = "", kind: str | None = None) -> dict:
    """Where a tapped note opens, as the app's own route: the item (a flag), the morning view, or the note's entry in Notices."""
    kind = kind or note_kind(title, body)
    m = _ITEM.search(f"{title or ''} {body or ''}")
    if m:
        return {"url": f"/page?id=flag%20{m.group(1)}", "item": f"flag {m.group(1)}"}
    if re.match(r"^(?:Morning view|Pre-open|Opening) ·", title or ""):
        return {"url": "/page?place=home&market=india"}        # the morning view is on India's Home
    return {"url": f"/page?place=notices&kind={kind}"}


def _toronto_hour(now: datetime | None = None) -> int:
    try:
        from zoneinfo import ZoneInfo

        return (now or _now()).astimezone(ZoneInfo("America/Toronto")).hour
    except Exception:  # noqa: BLE001
        return 12


def quiet_now(now: datetime | None = None) -> bool:
    h = _toronto_hour(now)
    return h >= 22 or h < 7


def kind_off(kind: str) -> bool:
    """The app's setting: a kind switched off. Read every time; a missing or broken file means every kind is on."""
    try:
        return kind in (json.loads(NOTE_SETTINGS.read_text()).get("off") or [])
    except Exception:  # noqa: BLE001
        return False


def set_kind(kind: str, on: bool) -> dict:
    if kind not in KINDS_NOTE:
        raise ValueError(f"kind is one of {KINDS_NOTE}")
    try:
        cur = json.loads(NOTE_SETTINGS.read_text())
    except Exception:  # noqa: BLE001
        cur = {}
    off = [k for k in (cur.get("off") or []) if k in KINDS_NOTE and k != kind] + ([] if on else [kind])
    cur = {"off": sorted(set(off)), "updated": _now().isoformat()}
    NOTE_SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    NOTE_SETTINGS.write_text(json.dumps(cur))
    return settings()


def settings() -> dict:
    return {"kinds": [{"kind": k, "on": not kind_off(k), "label": {"india": "India", "crypto": "Crypto", "system": "System"}[k]} for k in KINDS_NOTE],
            "rule": "An urgent note (a sign-in failure, anything touching live money, a warning) always comes, whatever is switched off. "
                    "Routine notes are quiet, and every note that is not urgent is quiet from 22:00 to 07:00 Toronto."}


def write_badge(count: int) -> None:
    try:
        BADGE_FILE.parent.mkdir(parents=True, exist_ok=True)
        BADGE_FILE.write_text(json.dumps({"count": int(count), "ts": _now().isoformat()}))
    except Exception:  # noqa: BLE001
        pass


def badge_count(max_age_h: float = 12.0) -> int | None:
    try:
        d = json.loads(BADGE_FILE.read_text())
        age = (_now() - datetime.fromisoformat(d["ts"])).total_seconds() / 3600
        return int(d["count"]) if 0 <= age <= max_age_h else None
    except Exception:  # noqa: BLE001
        return None


def note_shape(title: str, body: str, level: str, now: datetime | None = None) -> dict:
    """The note's kind, where it opens, and how loud it is: urgent (time-sensitive, with sound), quiet (passive, no sound) or active."""
    kind = note_kind(title, body)
    urgent = is_urgent(title, body, level)
    try:
        from src.intelligence import digest

        routine = digest.is_routine(title, level, body)
    except Exception:  # noqa: BLE001
        routine = False
    loud = "time-sensitive" if urgent else ("passive" if (routine or quiet_now(now)) else "active")
    return {"kind": kind, "urgent": urgent, "level": loud, **note_where(title, body, kind)}


def _send_now(title: str, body: str, level: str, topic: str, post: Callable[..., Any] | None, wanted: bool = True) -> str:
    try:                                                   # 5 Dec 2026 (flag 391): a kind switched off in the app; never an urgent note
        shape = note_shape(title, body, level)
        if wanted and not shape["urgent"] and level.upper() != "TEST" and kind_off(shape["kind"]):
            return f"off ({shape['kind']} notes switched off in the app)"
    except Exception:  # noqa: BLE001  the shape never costs a note
        pass
    apple = apple_push(title, body, level=level) if wanted and post is None else "off"
    if not topic:
        return apple
    if not wanted:
        return "skipped"
    # 16 Nov 2026 (audit repair 7, flag 97; decided for Madhav on 14 Nov): each note came twice, in the ntfy app and in the Ananta app. A
    # note the Ananta app received goes nowhere else; ntfy carries it only when the Apple push did not go (no token, off, or failed), and
    # the outside watchdog keeps ntfy as its own road for when Ananta itself is down (scripts/jarvis_watchdog.py).
    # Its outside check: "sent" means Expo took the note, not that the phone showed it. A warning, an error or a test keeps both roads.
    if apple == "sent" and level.upper() not in ("WARN", "ERROR", "TEST"):
        return "sent"
    r = _ntfy_send(topic, title, body, level, post)
    return "sent" if apple == "sent" and r != "sent" else r


def _ntfy_send(topic: str, title: str, body: str, level: str, post: Callable[..., Any] | None) -> str:
    server = os.getenv("ANANTA_NTFY_SERVER", NTFY_SERVER).rstrip("/")
    ascii_title = title.encode("ascii", "replace").decode()[:100]  # HTTP headers must be ASCII
    headers = {"Title": ascii_title, "Priority": _PRIORITY.get(level.upper(), "3"), "Tags": level.lower()}
    try:                                                   # 5 Dec 2026 (flag 391): a tapped ntfy note opens the app where it belongs
        sh = note_shape(title, body, level)
        headers["Click"] = APP_SCHEME + sh["url"].lstrip("/")
        headers["Tags"] = f"{level.lower()},{sh['kind']}"
        if sh["urgent"]:
            headers["Priority"] = "5"
    except Exception:  # noqa: BLE001
        pass
    try:
        if post is None:
            import urllib.request

            req = urllib.request.Request(f"{server}/{topic}", data=body[:500].encode(), headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310 (fixed https server)
                code = r.status
        else:
            code = post(f"{server}/{topic}", data=body[:500].encode(), headers=headers)
        return "sent" if 200 <= int(code) < 300 else f"failed: HTTP {code}"
    except Exception as e:  # noqa: BLE001
        return f"failed: {type(e).__name__}: {str(e)[:120]}"


def _expo_tokens_file() -> Path:
    return Path(os.getenv("ANANTA_EXPO_TOKENS") or (Path.home() / ".ananta" / "expo_push_tokens.json"))


APPLE_LOG = Path.home() / "ananta_runs" / "apple_push.jsonl"


def apple_push(title: str, body: str, *, level: str = "EVENT") -> str:
    """The same note through Apple's push to the Ananta app on the owner's iPhone (Expo's push service; the Apple key lives
    with Expo, made on 10 Nov). The phone tokens are written by the service when the owner's app signs in
    (~/.ananta/expo_push_tokens.json, never in git). Off when there is no token or ANANTA_APPLE_PUSH=0 (tests).
    Never raises; each send is one line in ~/ananta_runs/apple_push.jsonl."""
    if os.getenv("ANANTA_APPLE_PUSH", "1") == "0":
        return "off"
    try:
        toks = [t for t in json.loads(_expo_tokens_file().read_text()) if str(t).startswith("ExponentPushToken[")]
    except Exception:  # noqa: BLE001  no file yet: the app has not signed in
        return "off"
    if not toks:
        return "off"
    hot = level.upper() in ("ERROR", "WARN")
    extra: dict = {}
    try:                                                   # 5 Dec 2026 (flag 391): where it opens, its stack, how loud, the badge
        sh = note_shape(title, body, level)
        hot = hot or sh["urgent"]
        extra = {"data": {k: sh[k] for k in ("kind", "url", "item") if sh.get(k)}, "threadId": sh["kind"], "interruptionLevel": sh["level"],
                 # 10 Dec 2026 (app build 26, flag 392): the note's Open and Later buttons (the app registers category "ananta_note"); an older
                 # app without the category shows the note as before
                 "categoryId": NOTE_CATEGORY}
        b = badge_count()
        if b is not None:
            extra["badge"] = b
    except Exception:  # noqa: BLE001  the note still goes as before
        sh = {"level": "active"}
    quiet = sh.get("level") == "passive"
    msgs = [{"to": t, "title": title[:100], "body": body[:500], **({} if quiet else {"sound": "default"}),
             "priority": "high" if hot else "default", **extra} for t in toks]
    try:
        import urllib.request

        req = urllib.request.Request("https://exp.host/--/api/v2/push/send", data=json.dumps(msgs).encode(),
                                     headers={"Content-Type": "application/json", "Accept": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as r:  # noqa: S310 (fixed https server)
            res = json.loads(r.read().decode())
        tickets = res.get("data") or []
        ok = sum(1 for x in tickets if isinstance(x, dict) and x.get("status") == "ok")
        bad = next((x for x in tickets if isinstance(x, dict) and x.get("status") != "ok"), None)
        out = "sent" if ok else f"failed: {str((bad or {}).get('message') or res.get('errors') or 'no ticket')[:120]}"
        if bad and ok:
            out += f" ({ok} of {len(toks)}; {str(bad.get('message'))[:80]})"
    except Exception as e:  # noqa: BLE001
        out = f"failed: {type(e).__name__}: {str(e)[:120]}"
    try:
        APPLE_LOG.parent.mkdir(parents=True, exist_ok=True)
        with APPLE_LOG.open("a") as f:
            f.write(json.dumps({"ts": _now().isoformat(), "level": level, "title": title[:60], "phones": len(toks), "result": out}) + "\n")
    except Exception:  # noqa: BLE001
        pass
    return out


TOKEN_FILE = Path(os.getenv("ANANTA_TOKEN_FILE", "/tmp/ananta_login.json"))


def _token() -> tuple[str, str]:
    """Owner token: .env login first, then the saved login file used by the manual cycle client."""
    from src.tools import ananta_api

    tok = ananta_api.login()
    if tok.get("success") and tok.get("token"):
        return tok["token"], "env_login"
    try:
        saved = json.loads(TOKEN_FILE.read_text()).get("token")
    except (OSError, json.JSONDecodeError, AttributeError):
        saved = None
    if saved:
        return saved, "token_file"
    raise RuntimeError(f"LOGIN_FAILED:{str(tok.get('error') or tok.get('status_code'))[:120]} and no {TOKEN_FILE}")


def run_hands_cycle(timeout: int = 180) -> dict[str, Any]:
    import requests

    from src.tools import ananta_api

    token, how = _token()
    r = requests.post(f"{ananta_api.BASE_URL}/api/cycle/run", data=b"{}",
                      headers={**ananta_api.get_headers(token)}, timeout=timeout)
    if r.status_code in (401, 403):
        raise RuntimeError(f"AUTH_REJECTED_{r.status_code} via {how} (fix ANANTA_PASSWORD in .env, or refresh {TOKEN_FILE})")
    r.raise_for_status()
    env = r.json()
    if not isinstance(env, dict) or not env.get("results"):
        raise RuntimeError("EMPTY_ENVELOPE")
    env["_auth"] = how
    return env


def _last_heartbeat() -> dict[str, Any] | None:
    if not HEARTBEAT.exists():
        return None
    last = None
    for line in HEARTBEAT.read_text().splitlines():
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("ok"):
            last = rec
    return last


def _bar_ms(env: dict[str, Any]) -> float | None:
    try:
        return float(env.get("last_bar_open"))
    except (TypeError, ValueError):
        return None


def tick(*, cycle: Callable[[], dict] = run_hands_cycle, sd6_kw: dict | None = None,
         candidate: bool | None = None, cand_kw: dict | None = None) -> dict[str, Any]:
    started = _now()
    try:
        env = cycle()
    except Exception as exc:  # noqa: BLE001
        rec = {"version": VERSION, "ts": started.isoformat(), "ok": False, "error": str(exc)[:300]}
        with HEARTBEAT.open("a") as f:
            f.write(json.dumps(rec) + "\n")
        notify("Ananta watch: Hands unreachable", rec["error"], level="ERROR")
        return rec

    RUNS.mkdir(exist_ok=True)
    cid = str(env.get("cycle_id") or started.strftime("%Y%m%dT%H%M%S"))
    run_path = RUNS / f"{cid}.json"
    run_path.write_text(json.dumps(env))
    try:
        ENVELOPE.write_text(json.dumps(env))
    except OSError:
        pass

    prev = _last_heartbeat()
    bar = _bar_ms(env)
    missed = 0
    if prev and prev.get("last_bar_open") and bar:
        missed = max(0, int(round((bar - float(prev["last_bar_open"])) / (HOUR_S * 1000))) - 1)
    same_bar = bool(prev and bar and prev.get("last_bar_open") == bar)

    report = cycle_ingest.run_envelope(run_path, sd6_kw=sd6_kw)
    # Candidate paper (operator 2026-09-29: "paper-trade it"): frozen v2 trend-dip, NDAX costs, own book.
    if candidate is None:
        candidate = os.getenv("ANANTA_CANDIDATE_PAPER", "1") != "0"
    cand: dict[str, Any] = {"enabled": bool(candidate)}
    cand_v1: dict[str, Any] = {"enabled": bool(candidate)}
    if candidate:
        v0_new = os.getenv("ANANTA_CANDIDATE_V0_NEW", "0") == "1"  # V0 failed twice: no new setups, open ones finish
        try:
            v0_kw = {k: v for k, v in (cand_kw or {}).items() if k not in ("v1_book_path", "breaker_path")}
            cand = {"enabled": True, **candidate_paper.tick(**{**v0_kw, "rules": "V0_TRAIL", "new_entries": v0_new})}
        except Exception as exc:  # noqa: BLE001  never breaks the watch
            cand = {"enabled": True, "errors": [{"error": str(exc)[:300]}], "events": []}
        v1_book = (cand_kw or {}).get("v1_book_path", candidate_paper.BOOK_V1)
        breaker_path = Path((cand_kw or {}).get("breaker_path", circuit_breaker.STATE))
        v1_tripped = circuit_breaker.is_tripped(str(Path(v1_book).name), breaker_path)
        v1_kw = {**(cand_kw or {}), "book_path": v1_book, "rules": "V1_RIDE", "new_entries": not v1_tripped}
        v1_kw.pop("breaker_path", None)
        v1_kw.pop("v1_book_path", None)
        try:
            cand_v1 = {"enabled": True, **candidate_paper.tick(**v1_kw)}
            b = candidate_paper.Book(v1_book)
            try:
                closed = [t for t in b.trades() if t["status"] == "CLOSED"]
            finally:
                b.close()
            cand_v1["breaker"] = circuit_breaker.evaluate(str(Path(v1_book).name), closed, candidate_paper.STARTING, path=breaker_path)
        except Exception as exc:  # noqa: BLE001
            cand_v1 = {"enabled": True, "errors": [{"error": str(exc)[:300]}], "events": []}
    board = report.get("board") or []
    issued = {}
    for row in board:
        issued[row.get("issued") or "-"] = issued.get(row.get("issued") or "-", 0) + 1
    sd6 = report.get("sd6") or {}
    sd6_events = [e.get("kind") for m in sd6.get("managed") or [] for e in m.get("events") or []]
    rec = {
        "version": VERSION,
        "ts": started.isoformat(),
        "ok": True,
        "cycle_id": cid,
        "last_bar_open": bar,
        "bar_open_utc": datetime.fromtimestamp(bar / 1000, timezone.utc).isoformat() if bar else None,
        "same_bar_as_previous": same_bar,
        "auth": env.get("_auth"),
        "missed_bars_since_previous": missed,
        "look_class": report.get("look_class"),
        "regimes": {r.get("asset"): r.get("regime") for r in board},
        "issued": issued,
        "takes": [r.get("asset") for r in board if r.get("issued") == "TAKE"],
        "sd6_opened": [o.get("asset") for o in sd6.get("opened") or []],
        "sd6_refused": [o.get("reason") for o in sd6.get("refused") or []],
        "sd6_shadow_opened": sd6.get("shadow_opened") or [],
        "sd6_shadow_closed": [m.get("id") for m in sd6.get("shadows_managed") or [] for e in m.get("events") or [] if e.get("kind") == "SHADOW_CLOSED"],
        "shadow_book": sd6.get("shadow_book"),
        "sd6_events": sd6_events,
        "sd6_errors": sd6.get("errors") or sd6.get("error"),
        "book": {k: (sd6.get("ledger") or {}).get(k) for k in ("cash", "realized_pnl", "trade_count", "wins", "losses")},
        "candidate": {"events": cand.get("events"), "errors": cand.get("errors"),
                      "book": {k: (cand.get("ledger") or {}).get(k) for k in ("cash", "realized_usd", "closed", "wins", "losses")}}
        if cand.get("enabled") else {"enabled": False},
        "candidate_v1": {"events": cand_v1.get("events"), "errors": cand_v1.get("errors"),
                         "breaker": {k: (cand_v1.get("breaker") or {}).get(k) for k in ("status", "consecutive_losses", "drawdown_pct_of_start", "reason")},
                         "book": {k: (cand_v1.get("ledger") or {}).get(k) for k in ("cash", "realized_usd", "closed", "wins", "losses")}}
        if cand_v1.get("enabled") else {"enabled": False},
        "exec": False, "live": False, "counts_for_m2": False,
    }
    with HEARTBEAT.open("a") as f:
        f.write(json.dumps(rec, default=str) + "\n")

    if env.get("_auth") == "token_file" and not (prev or {}).get("auth") == "token_file":
        notify("Ananta watch: using saved token", "The .env login failed. When the saved token expires the watch stops; fix ANANTA_PASSWORD in .env.", level="WARN")
    if missed:
        notify("Ananta watch: gap", f"{missed} closed 1h bar(s) were never looked at before {rec['bar_open_utc']}", level="WARN")
    if rec["sd6_opened"]:                     # v3: a note when Hunter's book opens a trade (a repeat TAKE on an open coin is not news)
        notify("Ananta: paper TAKE", f"{', '.join(rec['takes'])} — Hunter's book opened {', '.join(rec['sd6_opened'])}"
               + (f"; kept as shadows (book full): {', '.join(rec['sd6_shadow_opened'])}" if rec["sd6_shadow_opened"] else ""), level="EVENT")
    for m in sd6.get("managed") or []:
        for e in m.get("events") or []:
            if e.get("kind") == "CLOSED":
                notify("Ananta: paper exit", f"{m.get('id')} {e.get('module')}/{e.get('exit_reason')} pnl {e.get('pnl')}", level="EVENT")
            elif e.get("kind") in ("TIGHTEN", "PARTIAL", "DATA_STALE"):
                notify(f"Ananta SD6: {e.get('kind')}", str(m.get("id")), level="INFO" if e.get("kind") != "DATA_STALE" else "WARN")
    for e in (cand.get("events") or []) + (cand_v1.get("events") or []):
        if e.get("kind") == "FILLED":
            notify(f"Ananta {e.get('rules', 'candidate')}: paper buy", f"{e['coin']} limit filled at {e['entry']:.6g} (NDAX costs)", level="EVENT")
        elif e.get("kind") == "CLOSED":
            notify(f"Ananta {e.get('rules', 'candidate')}: paper exit", f"{e['coin']} {e.get('reason')} net ${e.get('net_usd'):+.2f}", level="EVENT")
    br = cand_v1.get("breaker") or {}
    if br.get("newly_tripped"):
        notify("Ananta CIRCUIT BREAKER: V1 paused", f"{br.get('reason')}. New entries stopped; open positions still managed. "
               "Resume only by a human: python -m src.intelligence.circuit_breaker resume --book candidate_v1_book.sqlite --by <name>", level="ERROR")
    if cand_v1.get("errors"):
        notify("Ananta V1 candidate error", str(cand_v1["errors"])[:200], level="ERROR")
    if cand.get("errors"):
        notify("Ananta candidate error", str(cand["errors"])[:200], level="ERROR")
    if rec["sd6_errors"]:
        notify("Ananta SD6 error", str(rec["sd6_errors"])[:200], level="ERROR")
    return rec


def seconds_to_next_look(now: datetime | None = None) -> float:
    now = now or _now()
    s = now.minute * 60 + now.second + now.microsecond / 1e6
    wait = (OFFSET_S - s) % HOUR_S
    return wait if wait > 1 else wait + HOUR_S


LOCK_FILE = Path(os.getenv("ANANTA_WATCH_LOCK", "watch.lock"))
_LOCK_HANDLE = None


def acquire_single_instance(path: Path | None = None):
    """One watch at a time. Two watches double every Hands cycle and race on the paper books
    ('database is locked'). Returns the open lock handle, or None if another watch holds it.
    The OS releases the lock when the process ends, even after a crash or a closed window."""
    import fcntl

    fh = open(path or LOCK_FILE, "a+")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return None
    fh.seek(0)
    fh.truncate()
    fh.write(f"{os.getpid()}\n")
    fh.flush()
    return fh


def run_forever() -> None:
    global _LOCK_HANDLE
    _LOCK_HANDLE = acquire_single_instance()
    if _LOCK_HANDLE is None:
        held = (LOCK_FILE.read_text().strip() if LOCK_FILE.exists() else "?")
        raise SystemExit(f"Another Ananta watch is already running (pid {held}). Not starting a second one. "
                         f"Check with: pgrep -fl paper_watch")
    notify("Ananta watch started", f"{VERSION}: hourly look at HH:02 UTC, paper only", level="INFO")
    while True:
        rec = tick()
        ok = rec.get("ok")
        print(f"[{rec['ts']}] ok={ok} bar={rec.get('bar_open_utc')} look={rec.get('look_class')} issued={rec.get('issued')} "
              f"takes={rec.get('takes')} sd6={rec.get('sd6_events')} book={rec.get('book')} missed={rec.get('missed_bars_since_previous')}"
              + ("" if ok else f" error={rec.get('error')}"), flush=True)
        time.sleep(RETRY_S if not ok else seconds_to_next_look())


def print_status(n: int = 12) -> None:
    lines = HEARTBEAT.read_text().splitlines() if HEARTBEAT.exists() else []
    recs = [json.loads(x) for x in lines if x.strip()]
    ok = [r for r in recs if r.get("ok")]
    print(f"\nPAPER WATCH  {VERSION}")
    print("=" * 64)
    print(f"  looks={len(ok)} failed={len(recs) - len(ok)} missed_bars_total={sum(r.get('missed_bars_since_previous') or 0 for r in ok)}")
    for r in recs[-n:]:
        if not r.get("ok"):
            print(f"  {r['ts'][:16]}  FAILED {r.get('error')}")
            continue
        print(f"  {str(r.get('bar_open_utc'))[:16]}  {str(r.get('look_class')):<22} {r.get('issued')}  takes={r.get('takes')} sd6={r.get('sd6_events')} missed={r.get('missed_bars_since_previous')}")
    print("=" * 64)
    paper_exit.print_status()
    candidate_paper.print_status()
    candidate_paper.print_status(candidate_paper.BOOK_V1, "V1_RIDE")
    circuit_breaker.main(["status"])


if __name__ == "__main__":
    cmd = (sys.argv[1:] or ["run"])[0]
    if cmd == "once":
        print(json.dumps(tick(), indent=2, default=str))
    elif cmd == "status":
        print_status()
    elif cmd == "run":
        run_forever()
    elif cmd == "test-alert":
        res = push_phone("Ananta test alert", "If you can read this on your phone, Ananta alerts work.", level="TEST")  # ntfy and the app
        print(f"phone push: {res}")
        if res == "off":
            print("ANANTA_NTFY_TOPIC is not set in .env")
    else:
        raise SystemExit(f"unknown command {cmd!r}: use run | once | status | test-alert")
