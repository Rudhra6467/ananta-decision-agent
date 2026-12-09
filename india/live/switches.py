"""The live path's switches (design part 5).

LIVE_ORDERS  the master switch for every call that could place, change or cancel an order or a GTT. A constant in code, False, so no job
             and no setting can flip it; it changes only by a commit on the live day (design part 7, step 6), after Madhav's written yes.
ENFORCE      the survival rules act on live money (close everything at a 5% day, block entries at 22% under the high-water mark). False:
             record mode only. Turned on for live money only, a week after options (design part 4).
The kill switch is one small file in the live folder. Read before every order call. When it is on, no new order of any kind is sent.
  - A missing file, an unreadable file, or anything but a clean "off" written by Madhav counts as ON.
  - The module turns it on by itself: a reconciliation difference, an unreadable survival check, or two failed order calls in a row.
  - Only Madhav turns it off (turn_off(by="Madhav")).
The live folder is its own place (INDIA_LIVE_DIR, default ~/ananta_live/india), never inside the India data folder, so the paper records,
the read model and the sealed data never see it. Nothing here is created until something writes, and nothing running imports this file.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

LIVE_ORDERS = False
ENFORCE = False
FAILS_TO_KILL = 2
OFF_BY = "Madhav"


class OrdersOff(PermissionError):
    """An order call was refused at the gate: the master switch is off, or the kill switch is on."""


def live_dir() -> Path:
    p = Path(os.path.expanduser(os.getenv("INDIA_LIVE_DIR", "~/ananta_live/india"))).resolve()
    data = Path(os.path.expanduser(os.getenv("INDIA_DATA_DIR", "~/ananta_data/india"))).resolve()
    if p == data or data in p.parents:
        raise RuntimeError(f"refused: the live folder {p} is inside the India data folder")
    return p


def _kill_file() -> Path:
    return live_dir() / "kill_switch.json"


def kill_state() -> dict:
    """The kill switch as written, or {'state': 'on', 'why': ...} when it cannot be read."""
    try:
        d = json.loads(_kill_file().read_text())
    except FileNotFoundError:
        return {"state": "on", "why": "never turned off (no kill switch file): on by default"}
    except Exception as e:  # noqa: BLE001  unreadable counts as on
        return {"state": "on", "why": f"the kill switch could not be read ({type(e).__name__}): counted as on"}
    if not isinstance(d, dict) or d.get("state") not in ("on", "off"):
        return {"state": "on", "why": "the kill switch file holds no clean state: counted as on"}
    if d["state"] == "off" and d.get("by") != OFF_BY:
        return {"state": "on", "why": f"turned off by {d.get('by')!r}, not by {OFF_BY}: counted as on"}
    return d


def kill_on() -> bool:
    return kill_state().get("state") != "off"


def _write(d: dict) -> dict:
    f = _kill_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, sort_keys=True))
    tmp.replace(f)
    return d


def _tell_phone(why: str, by: str) -> str:
    """The phone note for a kill switch that has just turned on (india/live_alerts.py: at once, never the digest, tried twice, its result
    written to the live folder's alerts.jsonl). Never raises: a phone that cannot be reached never stops the kill switch."""
    try:
        from india import live_alerts
        return live_alerts.send("India live: the kill switch is ON",
                                f"No new order goes until you turn it off in the app. Why: {why[:300]} (by {by}). "
                                "Open Kite, Positions and Orders, and check what is held.", kind="STEP")
    except Exception as e:  # noqa: BLE001
        return f"failed: {type(e).__name__}"


def turn_on(why: str, by: str = "ananta") -> dict:
    """Anyone may turn it on: Madhav (app, voice), or the module itself.
    3 Dec 2026 (live-path review M7, flag 377): when it was off, the phone is told at once (the switch is written first, then the note;
    a note that fails never undoes the switch). Turning on a switch that is already on writes the new reason and sends no second note."""
    was_off = not kill_on()
    d = _write({"state": "on", "by": by, "why": why, "t": time.time(), "fails": 0})
    if was_off:
        return {**d, "phone": _tell_phone(why, by)}
    return d


OFF_PHRASE = "TURN OFF"


def _terminal_presence() -> tuple[bool, str]:
    """9 Dec 2026 (flag 426, live-path review LOW): 'by=Madhav' was a word any script could write. Turning the kill switch off now needs a
    terminal a person is typing in (stdin and stdout are a terminal: no launchd job, no app service and no agent shell here has one) and
    the words TURN OFF typed at the prompt. It is a guard against a job or an agent turning it off, not a proof of identity: anyone at the
    Mac's keyboard can type the words, so the record keeps the Mac's user, the terminal and the time."""
    import sys
    try:
        if not (sys.stdin and sys.stdin.isatty() and sys.stdout and sys.stdout.isatty()):
            return False, "no terminal a person is typing in"
        typed = input(f"Type {OFF_PHRASE} to turn the live kill switch off: ")
    except Exception as e:  # noqa: BLE001  no prompt, no turning off
        return False, f"the prompt could not be read ({type(e).__name__})"
    if typed.strip() != OFF_PHRASE:
        return False, "the words typed were not TURN OFF"
    try:
        tty = os.ttyname(0)
    except OSError:
        tty = "?"
    return True, tty


PRESENCE = _terminal_presence          # tests put a stand-in here; nothing running replaces it


def turn_off(by: str, why: str = "") -> dict:
    """Only Madhav turns the kill switch off, at a terminal he is typing in (flag 426)."""
    if by != OFF_BY:
        raise PermissionError(f"only {OFF_BY} turns the kill switch off (asked by {by!r})")
    ok, how = PRESENCE()
    if not ok:
        raise PermissionError(f"the kill switch stays on: turning it off needs a person at the Mac's terminal ({how})")
    import getpass
    _set_fails(0, "turned off by Madhav")
    return _write({"state": "off", "by": by, "why": why or "turned off by Madhav", "t": time.time(), "fails": 0,
                   "user": getpass.getuser(), "terminal": how})


# 2 Dec 2026 (live-path review M4, flag 374): the failure count lives in its own file. note_failure and note_success used to read the
# kill switch and write it back, so a turn_on written in between (by reconciliation or the app) could be overwritten with "off".
# Now only turn_on and turn_off ever write the kill switch file.
def _fails_file() -> Path:
    return _kill_file().with_name("order_fails.json")


def fails() -> int:
    try:
        return int(json.loads(_fails_file().read_text()).get("fails") or 0)
    except Exception:  # noqa: BLE001  missing or unreadable: no count
        return 0


def _set_fails(n: int, why: str = "") -> None:
    f = _fails_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps({"fails": int(n), "last_fail": why, "t": time.time()}))
    tmp.replace(f)


def note_failure(why: str) -> dict:
    """An order call failed. Two in a row turn the kill switch on."""
    n = fails() + 1
    if n >= FAILS_TO_KILL:
        _set_fails(0, why)
        return turn_on(f"{n} order calls failed in a row; last: {why}")
    _set_fails(n, why)
    return {**kill_state(), "fails": n}


def note_success() -> None:
    if fails():
        _set_fails(0)


def may_send() -> tuple[bool, str]:
    """The one question every order call asks first. LIVE_ORDERS is read at call time."""
    if not LIVE_ORDERS:
        return False, "LIVE_ORDERS is off (in code)"
    if kill_on():
        return False, f"the kill switch is on: {kill_state().get('why')}"
    return True, "ok"


def require_send(reduce_only: bool = False) -> None:
    """2 Dec 2026 (Madhav in chat, 'Yes to all', flag 381 (1); review M1, flag 371): a reduce-only send (a LIMIT sell of no more than the
    units Zerodha shows held, checked by orders.send) passes the kill switch, so a false alarm cannot leave a position open. LIVE_ORDERS
    off still refuses everything."""
    ok, why = may_send()
    if ok:
        return
    if reduce_only and LIVE_ORDERS:
        return
    raise OrdersOff(why)
