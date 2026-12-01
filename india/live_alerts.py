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


def send(title: str, body: str, kind: str = "STEP", post=None, now: float | None = None) -> str:
    """One note to the phone, at once. kind STEP (Madhav must act), WARN or INFO. Returns 'sent' or 'failed: <why>'; never raises."""
    topic = _topic()
    result = "failed: no phone topic"
    if topic:
        server = os.getenv("ANANTA_NTFY_SERVER", "https://ntfy.sh").rstrip("/")
        headers = {"Title": title.encode("ascii", "replace").decode()[:100], "Priority": PRIORITY.get(kind, "4"), "Tags": "india,live," + kind.lower()}
        for _ in range(TRIES):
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
