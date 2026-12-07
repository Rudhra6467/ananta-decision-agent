"""The live path's phone notes, kept outside india/live so the order code there keeps no network library but the one gated Kite call (design parts 3 and 5; pre-live T14, flags 355 and 356; Madhav's yes in chat 1 Dec 2026).

T14 found that the morning note waits up to 42 minutes for the night digest (by design for routine notes, 15 Nov), and that the sign-in
alert left no proof that the phone was told. On a live day a note that carries a step for Madhav ("open Kite, Positions, exit ...") cannot
wait, and nobody may have to guess whether it went. So every live-path note:
  - goes at once, never into the digest (the digest is the app's, for routine notes; this module never calls it);
  - goes by ntfy (the phone road the watchdog and the sign-in already use) at the highest priority for a step, and is tried twice;
  - returns its result word ("sent", or "failed: <why>") and writes one line to the live folder's alerts.jsonl, so a missing note shows up.
Nothing here places, changes or cancels an order. The topic is read by name from the environment or the agent .env and never printed.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path



def _live_dir() -> Path:
    """The live folder, by the same rule as the live path's switches (never inside the India data folder); not imported from there, so
    this module stays outside the live path's own import guard."""
    p = Path(os.path.expanduser(os.getenv("INDIA_LIVE_DIR", "~/ananta_live/india"))).resolve()
    data = Path(os.path.expanduser(os.getenv("INDIA_DATA_DIR", "~/ananta_data/india"))).resolve()
    if p == data or data in p.parents:
        raise RuntimeError(f"refused: the live folder {p} is inside the India data folder")
    return p


ENV_FILE = Path(os.path.expanduser("~/code/ananta-decision-agent/.env"))
PRIORITY = {"STEP": "5", "WARN": "4", "INFO": "3"}
TRIES = 2


def _topic() -> str:
    t = os.environ.get("ANANTA_NTFY_TOPIC")
    if t is not None:                      # set and empty means off (the tests' switch, as kite.py)
        return t
    try:
        for line in ENV_FILE.read_text().splitlines():
            if line.startswith("ANANTA_NTFY_TOPIC="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def _post(url: str, data: bytes, headers: dict) -> int:
    import requests
    return requests.post(url, data=data, headers=headers, timeout=10).status_code


WATCH_HOST_DEFAULT = "ananta-worker"
WATCH_ADDR_DEFAULT = "192.168.2.39"


def _watch_run(body: str) -> str:
    """Writes ~/ananta_worker/live.json on the worker Mac over SSH (the same host and address the app's jarvis/service/worker.py uses):
    by the address first, then by the host name. Returns 'written' or 'failed: <why>'."""
    import subprocess
    host = os.environ.get("ANANTA_LIVE_WATCH_HOST", WATCH_HOST_DEFAULT)
    if not host:                           # set and empty means off (the tests' switch, as the phone topic)
        return "failed: no worker host"
    addr = os.environ.get("ANANTA_WORKER_ADDR", WATCH_ADDR_DEFAULT)
    cmd = "umask 077; cat > ~/ananta_worker/live.json.tmp && mv ~/ananta_worker/live.json.tmp ~/ananta_worker/live.json"
    why = "failed: no route"
    for route in ([["-o", f"HostName={addr}"]] if addr else []) + [[]]:
        try:
            r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", *route, host, cmd],
                               input=body, capture_output=True, text=True, timeout=20)
        except Exception as e:  # noqa: BLE001
            why = f"failed: {type(e).__name__}"
            continue
        if r.returncode == 0:
            return "written"
        why = f"failed: ssh rc {r.returncode}"
    return why


def watch(is_open: bool, step: str | None = None, run=None, now: float | None = None) -> str:
    """7 Dec 2026 (flag 337, the off-Mac alarm; Madhav's yes in chat 29 Nov): tell the worker Mac whether a LIVE position is open, so that
    if this Mac goes quiet the worker pages Madhav with the exact step (worker collector v1.2 reads live.json: an urgent note after 3
    minutes down while open). The file holds no figure, no key and no account detail: open or closed, when, and the step in words.
    Returns 'written' or 'failed: <why>', writes one WATCH line to alerts.jsonl, and never raises: the live path goes on."""
    t = int(now or time.time())
    body = json.dumps({"open": bool(is_open), "t": t, **({"step": str(step)[:300]} if step and is_open else {})})
    try:
        result = (run or _watch_run)(body)
    except Exception as e:  # noqa: BLE001
        result = f"failed: {type(e).__name__}"
    try:
        p = _live_dir() / "alerts.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a") as f:
            f.write(json.dumps({"t": t, "kind": "WATCH", "title": "live position open" if is_open else "live position closed",
                                "result": result}) + "\n")
    except (OSError, RuntimeError):
        pass
    return result


TRY_PAUSE_S = 3


def send(title: str, body: str, kind: str = "STEP", post=None, now: float | None = None, sleep=None) -> str:
    """One note to the phone, at once. kind STEP (Madhav must act), WARN or INFO. Returns 'sent' or 'failed: <why>'; never raises.
    7 Dec 2026 (live-path review LOW, flag 379): a pause of TRY_PAUSE_S between the two tries, so a brief network blink is not tried twice
    inside the same second."""
    topic = _topic()
    result = "failed: no phone topic"
    if topic:
        server = os.getenv("ANANTA_NTFY_SERVER", "https://ntfy.sh").rstrip("/")
        headers = {"Title": title.encode("ascii", "replace").decode()[:100], "Priority": PRIORITY.get(kind, "4"), "Tags": "india,live," + kind.lower()}
        for i in range(TRIES):
            if i:
                (sleep or time.sleep)(TRY_PAUSE_S)
            try:
                code = int((post or _post)(f"{server}/{topic}", body[:500].encode(), headers))
                result = "sent" if 200 <= code < 300 else f"failed: HTTP {code}"
            except Exception as e:  # noqa: BLE001  a phone that cannot be reached never stops the live path
                result = f"failed: {type(e).__name__}"
            if result == "sent":
                break
    try:
        p = _live_dir() / "alerts.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a") as f:
            f.write(json.dumps({"t": now or time.time(), "kind": kind, "title": title, "result": result}) + "\n")
    except (OSError, RuntimeError):
        pass
    return result
