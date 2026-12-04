"""Kite Connect sign-in for the owner, done by the Jarvis service on the Mac (plan of 16 Oct 2026, section 5).

Madhav opens http://127.0.0.1:8100/kite/login, Zerodha shows its own login page (password and two-factor code typed by him,
never seen here), and sends the browser back to /kite/callback with a request_token. This module swaps that token for the
day's access_token (checksum = sha256(api_key + request_token + api_secret)) and writes ~/ananta_private/kite_token.json,
which the India data jobs read. The token dies at 6 am IST (Kite docs: regulatory requirement), so this repeats daily.
The API key and secret live in ~/ananta_private/kite.env (KITE_API_KEY, KITE_API_SECRET); nothing here prints either.
The first login pins the Zerodha user id: a later login by a different user is refused, so a stray visitor can never
connect their account to Ananta.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import time
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

PRIVATE = Path(os.path.expanduser("~/ananta_private"))
ENV_FILE = PRIVATE / "kite.env"
TOKEN_FILE = PRIVATE / "kite_token.json"
IST = ZoneInfo("Asia/Kolkata")


def creds() -> tuple[str, str]:
    if not ENV_FILE.exists():
        raise RuntimeError("~/ananta_private/kite.env is missing (KITE_API_KEY and KITE_API_SECRET)")
    kv: dict[str, str] = {}
    for line in ENV_FILE.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip().strip('"').strip("'")
    key, secret = kv.get("KITE_API_KEY", ""), kv.get("KITE_API_SECRET", "")
    if not key or not secret:
        raise RuntimeError("kite.env needs KITE_API_KEY and KITE_API_SECRET")
    return key, secret


def login_url() -> str:
    key, _ = creds()
    return f"https://kite.zerodha.com/connect/login?v=3&api_key={key}"


def expires_at(login_time: dt.datetime) -> dt.datetime:
    """The next 6:00 am IST after the login."""
    local = login_time.astimezone(IST)
    six = local.replace(hour=6, minute=0, second=0, microsecond=0)
    if local >= six:
        six += dt.timedelta(days=1)
    return six.astimezone(dt.timezone.utc)


def pinned_user() -> str:
    if TOKEN_FILE.exists():
        try:
            return json.loads(TOKEN_FILE.read_text()).get("user_id", "")
        except ValueError:
            return ""
    return ""


def exchange(request_token: str) -> dict:
    """Swap the request_token for today's access_token and store it. Returns what is safe to show (no token)."""
    key, secret = creds()
    checksum = hashlib.sha256((key + request_token + secret).encode()).hexdigest()
    r = requests.post("https://api.kite.trade/session/token", data={"api_key": key, "request_token": request_token, "checksum": checksum},
                      headers={"X-Kite-Version": "3"}, timeout=30)
    if r.status_code != 200:
        try:
            msg = r.json().get("message", r.text[:200])
        except ValueError:
            msg = r.text[:200]
        raise RuntimeError(f"Kite refused the token exchange ({r.status_code}): {msg}")
    data = r.json()["data"]
    user_id = data.get("user_id", "")
    pinned = pinned_user()
    if pinned and user_id != pinned:
        raise RuntimeError("this Zerodha login is not the owner's account; nothing was stored")
    now = dt.datetime.now(dt.timezone.utc)
    rec = {"api_key": key, "access_token": data["access_token"], "user_id": user_id, "user_name": data.get("user_name", ""),
           "login_time": now.isoformat(timespec="seconds"), "expires_at": expires_at(now).isoformat(timespec="seconds")}
    PRIVATE.mkdir(exist_ok=True)
    TOKEN_FILE.write_text(json.dumps(rec))
    os.chmod(TOKEN_FILE, 0o600)
    return status()


def status() -> dict:
    """Connected or not, and until when (IST), for the app and for Ask Ananta. Never includes the token."""
    if not TOKEN_FILE.exists():
        return {"connected": False, "why": "not signed in yet"}
    t = json.loads(TOKEN_FILE.read_text())
    exp = dt.datetime.fromisoformat(t["expires_at"])
    now = dt.datetime.now(dt.timezone.utc)
    left = int((exp - now).total_seconds())
    return {"connected": left > 0, "user_id": t.get("user_id", ""), "user_name": t.get("user_name", ""),
            "login_time": t.get("login_time"), "expires_at_ist": exp.astimezone(IST).strftime("%Y-%m-%d %H:%M IST"),
            "seconds_left": max(left, 0), "why": "" if left > 0 else "the token expired at 6 am IST; sign in again"}


# ---------------------------------------------------------------------------------------------------------------------
# Automatic sign-in (Madhav, 22 Oct 2026: "is there any way to automate the login process, as it will be more reliable").
#
# Zerodha offers no official headless login. This uses the two calls the Kite web page itself makes (kite.zerodha.com
# /api/login and /api/twofa, the second with a TOTP code generated from the account's external-2FA secret), then follows the
# Kite Connect redirect to pick up the request_token and swaps it exactly as the manual path does (exchange()). It is the
# community method (kite.trade forum "Autoconnect now working", 2023; still used by kite-mcp 0.1 in March 2026). Zerodha may
# change the page at any time, so the manual route stays, and every failure sends the phone the same "open /kite/login" note.
#
# It reads ~/ananta_private/kite_login.env, written once by Madhav (chmod 600):
#     KITE_USER_ID=...       the Zerodha client id of the account Ananta watches (must equal the pinned owner)
#     KITE_PASSWORD=...
#     KITE_TOTP_SECRET=...   the base32 key shown under "Can't scan? Copy key" when External 2FA TOTP is enabled on Console
# Nothing here prints, logs or stores any of those values or the tokens. The log (~/ananta_runs/kite_autologin.log) holds
# only times, the user id and the reason a step was refused.
# ---------------------------------------------------------------------------------------------------------------------
LOGIN_ENV = PRIVATE / "kite_login.env"
LOCK_FILE = PRIVATE / "kite_autologin.lock"
LOG_FILE = Path(os.path.expanduser("~/ananta_runs/kite_autologin.log"))
# 12 Nov 2026 (the keen outside audit, G-54): a read that found the token dead (india/kite.py, behind any page or question) started this
# password sign-in every time, with no pause and no limit. The scheduled job (06:05 IST and its two retries) owns the sign-in. An on-demand
# one is held back unless ON_DEMAND_PAUSE_S have passed since the last attempt of any kind, and at most ON_DEMAND_LIMIT of them run in 24
# hours. The stamp holds times, kinds and whether it worked: nothing about the account.
ATTEMPTS_FILE = Path(os.path.expanduser("~/ananta_runs/kite_auto_attempts.json"))
ON_DEMAND_PAUSE_S = 1800
ON_DEMAND_LIMIT = 3
KITE_WEB = "https://kite.zerodha.com"
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"


def login_creds() -> dict:
    if not LOGIN_ENV.exists():
        raise RuntimeError("no ~/ananta_private/kite_login.env (KITE_USER_ID, KITE_PASSWORD, KITE_TOTP_SECRET): auto sign-in is off")
    kv: dict[str, str] = {}
    for line in LOGIN_ENV.read_text().splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            kv[k.strip()] = v.strip().strip('"').strip("'")
    missing = [k for k in ("KITE_USER_ID", "KITE_PASSWORD", "KITE_TOTP_SECRET") if not kv.get(k)]
    if missing:
        raise RuntimeError(f"kite_login.env is missing {', '.join(missing)}")
    kv["KITE_TOTP_SECRET"] = totp_secret(kv["KITE_TOTP_SECRET"])
    return kv


def totp_secret(raw: str) -> str:
    """Normalise the pasted TOTP key: accept an otpauth:// URL, spaces, dashes and lower case; refuse the 6-digit code
    people paste by mistake, with a reason that says what to paste instead (never echoes the value)."""
    import base64
    import re
    from urllib.parse import parse_qs, urlparse

    v = raw.strip()
    if v.lower().startswith("otpauth://"):
        q = parse_qs(urlparse(v).query)
        v = (q.get("secret") or [""])[0]
    v = re.sub(r"[\s\-_]", "", v).upper().rstrip("=")
    if re.fullmatch(r"\d{6,8}", v):
        raise RuntimeError("KITE_TOTP_SECRET is a 6-digit code, not the key: on Console > Password & Security > External 2FA TOTP, "
                           "set TOTP up again and copy the long key under the QR code ('Can't scan? Copy the key')")
    bad = sorted(set(v) - set("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"))
    if bad or len(v) < 16:
        raise RuntimeError("KITE_TOTP_SECRET is not a base32 key (it should be 16-64 letters A-Z and digits 2-7): "
                           "copy the key shown under the QR code when External 2FA TOTP is set up on Console")
    try:
        base64.b32decode(v + "=" * (-len(v) % 8))
    except (ValueError, TypeError) as e:
        raise RuntimeError(f"KITE_TOTP_SECRET does not decode as base32: {e}") from None
    return v


class HeldBack(RuntimeError):
    """An on-demand sign-in that did not run: too soon after the last attempt, or the day's few are used."""


def attempts(now: float | None = None, strict: bool = False) -> list[dict]:
    """The sign-in attempts of the last 48 hours, oldest first: [{'t': epoch seconds, 'kind': 'scheduled' | 'on_demand', 'ok': bool}].
    No stamp yet is no attempts. A stamp that is there but cannot be read raises with strict=True (12 Nov, the outside check's N10: it
    read as "no attempts", so the on-demand pause and limit stopped working without a word)."""
    import time
    now = now or time.time()
    try:
        rows = json.loads(ATTEMPTS_FILE.read_text())
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        if strict:
            raise
        return []
    if not isinstance(rows, list):
        if strict:
            raise ValueError("the attempts stamp is not a list")
        return []
    return [r for r in rows if isinstance(r, dict) and isinstance(r.get("t"), (int, float)) and now - r["t"] < 48 * 3600]


def on_demand_ok(now: float | None = None) -> tuple[bool, str]:
    """May an on-demand sign-in run now? (allowed, why not). A stamp that cannot be read says no: the scheduled job is never held back."""
    import time
    now = now or time.time()
    try:
        rows = attempts(now, strict=True)
    except (OSError, ValueError):
        return False, "the sign-in attempts stamp cannot be read, so an on-demand sign-in waits for the scheduled job or a sign-in by hand"
    if rows and now - rows[-1]["t"] < ON_DEMAND_PAUSE_S:
        return False, f"the last sign-in attempt was {int((now - rows[-1]['t']) / 60)} minutes ago; an on-demand one waits {ON_DEMAND_PAUSE_S // 60} minutes"
    used = sum(1 for r in rows if r.get("kind") == "on_demand" and now - r["t"] < 24 * 3600)
    if used >= ON_DEMAND_LIMIT:
        return False, f"{used} on-demand sign-ins already ran in the last 24 hours (the limit is {ON_DEMAND_LIMIT}); the scheduled job or a sign-in by hand is next"
    return True, ""


def _note_attempt(kind: str, ok: bool, now: float | None = None, last: bool = False) -> bool:
    """Write one attempt to the stamp (or, with last=True, mark the newest one as having worked). True when the stamp was written."""
    import time
    now = now or time.time()
    rows = attempts(now)
    if last and rows:
        rows[-1]["ok"] = ok
    else:
        rows.append({"t": int(now), "kind": kind, "ok": ok})
    try:
        ATTEMPTS_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = ATTEMPTS_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(rows[-50:]))
        tmp.replace(ATTEMPTS_FILE)
    except OSError:
        return False
    return True


def _log(line: str) -> None:
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a") as f:
            f.write(f"{dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')} {line}\n")
    except OSError:
        pass


FAIL_NOTE_STAMP = Path(os.path.expanduser("~/ananta_runs/kite_fail_note_stamp.json"))
FAIL_NOTE_EVERY = 30 * 60


def failed_note_due(now: float | None = None, stamp: Path | None = None) -> bool:
    """16 Nov 2026 (audit repair 7, flag 130; the second outside check of audit repair 1, N9): the 'sign-in failed' note had no limit, so the
    two retries 15 minutes apart sent it twice. Due once in 30 minutes; the log keeps every failure."""
    now = now or time.time()
    p = stamp or FAIL_NOTE_STAMP
    try:
        last = float(json.loads(p.read_text()).get("t", 0))
    except (OSError, ValueError):
        last = 0.0
    if now - last < FAIL_NOTE_EVERY:
        return False
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"t": int(now)}))
    except OSError:
        pass
    return True


NOTE_TRIES = 2


def _ntfy(text: str, send=None) -> str:
    """The sign-in's phone note. 4 Dec 2026 (pre-live T14, flag 356; Madhav's yes in chat 1 Dec): it returned nothing, swallowed every error,
    wrote no line and had one road (ntfy), so nobody could tell whether the phone was told. Now it goes at once (never the digest) by both
    roads, Apple push to the Ananta app and ntfy (paper_watch._send_now at ERROR keeps both), is tried twice, and returns and logs its
    result word ('sent', 'off', or 'failed: ...'). The topic is read by name, never printed."""
    if os.environ.get("ANANTA_NTFY_TOPIC") == "":      # 12 Nov (audit G-57): set and empty means off (the tests' switch); it used to fall
        _log("sign-in phone note: off (no topic set)")  # through to the .env file and reach the real phone
        return "off"
    topic = os.getenv("ANANTA_NTFY_TOPIC")
    if not topic:                                      # as before: the topic's name from the agent .env, read by name and never printed
        env = Path(os.path.expanduser("~/code/ananta-decision-agent/.env"))
        try:
            for line in env.read_text().splitlines():
                if line.startswith("ANANTA_NTFY_TOPIC="):
                    topic = line.split("=", 1)[1].strip().strip('"')
        except OSError:
            pass
    try:
        from src.intelligence import paper_watch as _pw
        topic = topic or _pw._ntfy_topic()
        send = send or (lambda: _pw._send_now("Ananta: Kite", text, "ERROR", topic, None))
    except Exception as e:  # noqa: BLE001  the note module could not load: said in the log, not hidden
        _log(f"sign-in phone note: failed: {type(e).__name__}")
        return f"failed: {type(e).__name__}"
    result = "failed: not tried"
    for _ in range(NOTE_TRIES):
        try:
            result = str(send())
        except Exception as e:  # noqa: BLE001
            result = f"failed: {type(e).__name__}"
        if result == "sent":
            break
    _log(f"sign-in phone note: {result}")
    return result


def _json(r: requests.Response) -> dict:
    try:
        return r.json()
    except ValueError:
        return {"status": "error", "message": f"HTTP {r.status_code}, not JSON"}


def _request_token_from_redirects(s: requests.Session, url: str, hops: int = 8) -> str:
    """Follow the Kite Connect redirect chain by hand until a URL carries request_token (the owner's callback is never
    actually opened, so the Jarvis service need not be running)."""
    from urllib.parse import parse_qs, urljoin, urlparse
    last = 0
    for _ in range(hops):
        r = s.get(url, allow_redirects=False, timeout=30)
        last = r.status_code
        loc = r.headers.get("Location", "")
        for candidate in (loc, r.url):
            q = parse_qs(urlparse(candidate).query)
            if q.get("request_token"):
                return q["request_token"][0]
        if r.status_code in (301, 302, 303, 307, 308) and loc:
            url = urljoin(url, loc)
            continue
        break
    raise RuntimeError(f"no request_token in the Kite redirect chain (last status {last}); the Kite Connect app's redirect URL or the session may have changed")


def auto(force: bool = False, min_left: int = 1800, on_demand: bool = False) -> dict:
    """Sign in with no browser. Skipped when the stored token still has more than min_left seconds, unless force.
    Returns status() plus an 'auto' line; raises RuntimeError with the reason when a step is refused. on_demand (a read that found the
    token dead, not the scheduled job) raises HeldBack instead of signing in when on_demand_ok() says no."""
    import fcntl
    import time

    import pyotp

    st = status()
    if st["connected"] and st["seconds_left"] > min_left and not force:
        return {**st, "auto": "skipped: token still valid"}
    c = login_creds()
    pinned = pinned_user()
    if pinned and c["KITE_USER_ID"] != pinned:
        raise RuntimeError("the user id in kite_login.env is not the pinned owner; refused")
    PRIVATE.mkdir(exist_ok=True)
    with LOCK_FILE.open("w") as lk:
        try:
            fcntl.flock(lk, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {**status(), "auto": "another sign-in is running"}
        st = status()
        if st["connected"] and st["seconds_left"] > min_left and not force:
            return {**st, "auto": "skipped: token already refreshed"}
        if on_demand:
            ok, why = on_demand_ok()
            if not ok:
                raise HeldBack(why)
        # counted before the password is sent, so a crash still counts. 12 Nov (outside check N10): an on-demand sign-in whose attempt
        # cannot be written does not run, since nothing would count it; the scheduled job runs either way
        if not _note_attempt("on_demand" if on_demand else "scheduled", False) and on_demand:
            raise HeldBack("the sign-in attempts stamp could not be written, so an on-demand sign-in waits for the scheduled job")
        key, _ = creds()
        connect_url = f"{KITE_WEB}/connect/login?v=3&api_key={key}"
        s = requests.Session()
        s.headers.update({"User-Agent": UA})
        s.get(connect_url, timeout=30)   # opens the Kite Connect session (sess_id) the way the browser would
        r = s.post(f"{KITE_WEB}/api/login", data={"user_id": c["KITE_USER_ID"], "password": c["KITE_PASSWORD"]}, timeout=30)
        j = _json(r)
        if j.get("status") != "success":
            raise RuntimeError(f"password step refused: {str(j.get('message', '?'))[:140]}")
        request_id = j["data"]["request_id"]
        refused = ""
        for attempt in range(2):
            code = pyotp.TOTP(c["KITE_TOTP_SECRET"]).now()
            r2 = s.post(f"{KITE_WEB}/api/twofa", data={"user_id": c["KITE_USER_ID"], "request_id": request_id, "twofa_value": code,
                                                      "twofa_type": "totp", "skip_session": "true"}, timeout=30)
            j2 = _json(r2)
            if j2.get("status") == "success":
                break
            refused = str(j2.get("message", "?"))[:140]
            if attempt == 0:
                time.sleep(31)   # a fresh 30-second code, in case the first fell on the boundary
        else:
            raise RuntimeError(f"two-factor step refused: {refused}")
        request_token = _request_token_from_redirects(s, connect_url + "&skip_session=true")
        out = exchange(request_token)
        _note_attempt("", True, last=True)
        # 9 Nov 2026: no account id in a log. 12 Nov (outside check N5): an on-demand sign-in says so, because the lost-runs check reads
        # "auto sign-in" lines as the scheduled job's runs, and a page's sign-in on a day the job did not run used to hide the miss
        _log(f"{'on-demand' if on_demand else 'auto'} sign-in ok until {out.get('expires_at_ist')}")
        return {**out, "auto": "signed in"}


def log_skip(out: dict, on_demand: bool) -> bool:
    """4 Dec 2026 (flag 366, the first answer of the 2 Dec morning review; a log line only): when the scheduled job found the token still fresh (an on-demand sign-in minutes
    before) it wrote no line, so the run check, which reads only 'auto sign-in' lines in the job's slot, named a job that ran as missed.
    The scheduled job now writes a dated 'auto sign-in ok (token already fresh ...)' line. An on-demand run writes none (12 Nov, N5)."""
    if on_demand or not str(out.get("auto") or "").startswith("skipped"):
        return False
    _log(f"auto sign-in ok (token already fresh until {out.get('expires_at_ist')}; {out.get('auto')})")
    return True


def _for_log(d: dict) -> dict:
    """What a scheduled run may print: the state of the sign-in, never whose account it is (9 Nov 2026: the sign-in log held the account
    holder's name and user id on every line)."""
    return {k: v for k, v in d.items() if k not in ("user_id", "user_name", "access_token", "api_key")}


if __name__ == "__main__":
    import sys

    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        print(json.dumps(_for_log(status())))
    elif cmd == "auto":
        if not LOGIN_ENV.exists():
            print(json.dumps({"ok": False, "why": "auto sign-in is off: no ~/ananta_private/kite_login.env"}))
            sys.exit(2)
        try:
            out = auto(force="--force" in sys.argv, on_demand="--on-demand" in sys.argv)
            log_skip(out, "--on-demand" in sys.argv)
            print(json.dumps(_for_log(out)))
        except HeldBack as e:    # not a failure and not a sign-in: one log line (worded so the lost-runs check does not read it as a run), no phone note
            _log(f"on-demand sign-in held back: {str(e)[:200]}")
            print(json.dumps({"ok": False, "held_back": str(e)[:200]}))
            sys.exit(3)
        except Exception as e:   # noqa: BLE001 - every reason goes to the log and the phone, never a secret
            why = str(e)[:300]
            _log(f"{'on-demand' if '--on-demand' in sys.argv else 'auto'} sign-in FAILED: {why}")     # 12 Nov (N5): see auto()
            if failed_note_due():                                                # 16 Nov (audit repair 7, flag 130): once in 30 minutes
                _ntfy(f"Kite auto sign-in failed: {why}. Sign in by hand before 23:40 Toronto (09:10 IST) or the next NSE session is lost: open http://127.0.0.1:8100/kite/login on the Mac.")
            print(json.dumps({"ok": False, "why": why}))
            sys.exit(1)
    else:
        print("usage: python -m src.india.kite_auth [status|auto [--force] [--on-demand]]")
        sys.exit(64)
