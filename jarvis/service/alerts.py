"""Alerts you create by talking ("tell me if BTC drops below 80k", "tell me when AVAX's breakout completes") and daily briefings.

Alerts are plain rules checked every 15 minutes with no AI cost. Ananta only PREPARES an alert (pending action); it becomes
active when the owner confirms. When one fires, the phone gets a short notification (ntfy) and the Home feed shows it.
Briefings (morning 08:00 and evening 21:30 Toronto) are written once each by Claude (the paid model, deep mode; it was called "the free
model" here until 16 Nov, G-66) and pushed in one line; on a quiet day, one line written by code.
"""
from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime
from typing import Any, Callable

KINDS = {
    "price_above": "price rises above",
    "price_below": "price falls below",
    "setup": "a setup completes",
    "move_pct": "moves more than",
}


def _tz():
    from zoneinfo import ZoneInfo

    return ZoneInfo("America/Toronto")


class Alerts:
    def __init__(self, db, now: Callable[[], float] = time.time):
        self.db, self.now = db, now
        db.executescript("""
            CREATE TABLE IF NOT EXISTS alerts (id TEXT PRIMARY KEY, t INTEGER, kind TEXT, coin TEXT, value REAL, setup TEXT, note TEXT,
                status TEXT, fired_t INTEGER, message TEXT, by TEXT);
            CREATE TABLE IF NOT EXISTS briefings (id TEXT PRIMARY KEY, t INTEGER, kind TEXT, day TEXT, text TEXT, reply TEXT);
        """)
        db.commit()

    # ---- alerts ----
    @staticmethod
    def describe(kind: str, coin: str, value: float | None, setup: str | None) -> str:
        if kind == "price_above":
            return f"{coin} price rises above ${value:,.6g}"
        if kind == "price_below":
            return f"{coin} price falls below ${value:,.6g}"
        if kind == "setup":
            return f"{coin}: {'any Explorer setup' if setup in (None, '', 'ANY') else setup} completes"
        if kind == "move_pct":
            return f"{coin} moves more than {value:g}% in a day"
        return kind

    @staticmethod
    def validate(p: dict) -> dict:
        kind = p.get("kind")
        if kind not in KINDS:
            raise ValueError(f"kind must be one of {', '.join(KINDS)}")
        coin = str(p.get("coin") or "").upper().replace("/USD", "")
        if not coin.isalnum() or len(coin) > 6:
            raise ValueError("coin is required, e.g. BTC")
        value = p.get("value")
        if kind in ("price_above", "price_below", "move_pct"):
            try:
                value = float(value)
            except (TypeError, ValueError) as exc:
                raise ValueError("a number is required for this alert") from exc
            if value <= 0:
                raise ValueError("the number must be positive")
        setup = (p.get("setup") or "ANY").upper() if kind == "setup" else None
        if setup and setup != "ANY" and setup not in ("E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8"):
            raise ValueError("setup must be E1-E8 or ANY")
        return {"kind": kind, "coin": coin, "value": value, "setup": setup, "note": str(p.get("note") or "")[:200]}

    def create(self, who: str, p: dict) -> dict:
        v = self.validate(p)
        aid = "L" + uuid.uuid4().hex[:9]
        self.db.execute("INSERT INTO alerts (id, t, kind, coin, value, setup, note, status, by) VALUES (?,?,?,?,?,?,?,?,?)",
                        (aid, int(self.now()), v["kind"], v["coin"], v["value"], v["setup"], v["note"], "ACTIVE", who))
        self.db.commit()
        return {"id": aid, "status": "ACTIVE", "what": self.describe(v["kind"], v["coin"], v["value"], v["setup"])}

    def list(self, include_done: bool = True) -> list[dict]:
        q = "SELECT id, t, kind, coin, value, setup, note, status, fired_t, message FROM alerts"
        q += "" if include_done else " WHERE status='ACTIVE'"
        out = []
        for i, t, k, c, v, s, n, st, ft, msg in self.db.execute(q + " ORDER BY t DESC LIMIT 100"):
            out.append({"id": i, "t": t, "kind": k, "coin": c, "value": v, "setup": s, "note": n, "status": st, "fired_t": ft,
                        "message": msg, "what": self.describe(k, c, v, s)})
        return out

    def turn_off(self, who: str, aid: str) -> None:
        self.db.execute("UPDATE alerts SET status='OFF' WHERE id=? AND status='ACTIVE'", (aid,))
        self.db.commit()

    def check(self, ex, push: Callable[[str, str], Any] | None = None) -> list[dict]:
        """Evaluate active alerts against the Explorer's latest prices and setup checklists. One-shot: fired alerts stop."""
        from src.intelligence import setup_checklist as sc

        if not ex:
            return []
        fired = []
        px = ex.prices()
        for a in self.list(include_done=False):
            eng = ex.st["engines"].get(a["coin"])
            if not eng or a["coin"] not in px:
                continue
            p = px[a["coin"]]
            msg = None
            if a["kind"] == "price_above" and p > a["value"]:
                msg = f"{a['coin']} is at ${p:,.6g}, above your ${a['value']:,.6g} line."
            elif a["kind"] == "price_below" and p < a["value"]:
                msg = f"{a['coin']} is at ${p:,.6g}, below your ${a['value']:,.6g} line."
            elif a["kind"] == "move_pct":
                d1 = list(eng.tf["1d"].bars)
                if d1:
                    ch = 100 * (p / d1[-1][4] - 1)
                    if abs(ch) >= a["value"]:
                        msg = f"{a['coin']} has moved {ch:+.1f}% today (your line: {a['value']:g}%)."
            elif a["kind"] == "setup" and eng.last_scan is not None and eng.ready():
                rows = sc.checklist(eng, eng.state(eng.last_scan))
                done = [r for r in rows if r["complete"] and (a["setup"] in ("ANY", None) and r["traded"] or r["setup"] == a["setup"])]
                if done:
                    msg = f"{a['coin']}: {done[0]['name']} ({done[0]['setup']}) has all its conditions met."
            if msg:
                self.db.execute("UPDATE alerts SET status='FIRED', fired_t=?, message=? WHERE id=?", (int(self.now()), msg, a["id"]))
                self.db.commit()
                fired.append({**a, "message": msg})
                if push:
                    try:
                        push(f"Ananta alert: {a['coin']}", msg + (f" Note: {a['note']}" if a["note"] else ""))
                    except Exception:  # noqa: BLE001  never break the loop
                        pass
        return fired

    def check_prices(self, px: dict[str, float], prev_close: dict[str, float], push: Callable[[str, str], Any] | None = None) -> list[dict]:
        """The price alerts only (above / below / moves X% since the last daily close), on live prices: called by the eye every
        few seconds, so a line is caught when it is crossed, not at the next 15-minute check. Setup alerts stay on check()."""
        fired = []
        for a in self.list(include_done=False):
            p = px.get(a["coin"])
            if p is None or a["kind"] not in ("price_above", "price_below", "move_pct"):
                continue
            msg = None
            if a["kind"] == "price_above" and p > a["value"]:
                msg = f"{a['coin']} is at ${p:,.6g}, above your ${a['value']:,.6g} line."
            elif a["kind"] == "price_below" and p < a["value"]:
                msg = f"{a['coin']} is at ${p:,.6g}, below your ${a['value']:,.6g} line."
            elif a["kind"] == "move_pct" and prev_close.get(a["coin"]):
                ch = 100 * (p / prev_close[a["coin"]] - 1)
                if abs(ch) >= a["value"]:
                    msg = f"{a['coin']} has moved {ch:+.1f}% today (your line: {a['value']:g}%)."
            if not msg:
                continue
            if not self.db.execute("SELECT 1 FROM alerts WHERE id=? AND status='ACTIVE'", (a["id"],)).fetchone():
                continue                                   # the 15-minute check fired it a moment ago
            self.db.execute("UPDATE alerts SET status='FIRED', fired_t=?, message=? WHERE id=? AND status='ACTIVE'", (int(self.now()), msg, a["id"]))
            self.db.commit()
            fired.append({**a, "message": msg})
            if push:
                try:
                    push(f"Ananta alert: {a['coin']}", msg + (f" Note: {a['note']}" if a["note"] else ""))
                except Exception:  # noqa: BLE001
                    pass
        return fired

    # ---- briefings ----
    def latest_brief(self) -> dict | None:
        r = self.db.execute("SELECT id, t, kind, day, text, reply FROM briefings ORDER BY t DESC LIMIT 1").fetchone()
        return None if not r else {"id": r[0], "t": r[1], "kind": r[2], "day": r[3], "text": r[4], "reply": json.loads(r[5] or "{}")}

    def due_brief(self) -> str | None:
        """'morning' after 08:00 and 'evening' after 21:30 Toronto time, once per day each."""
        now = datetime.fromtimestamp(self.now(), _tz())
        day = now.strftime("%Y-%m-%d")
        kind = "evening" if (now.hour, now.minute) >= (21, 30) else "morning" if now.hour >= 8 else None
        if not kind:
            return None
        try:                                    # 23 Nov 2026 (Madhav): crypto on hold, one brief a week (Sunday morning)
            from jarvis.service import crypto_hold
            if crypto_hold.frozen():            # 4 Dec 2026 (Madhav): crypto frozen, no crypto brief at all
                return None
            if crypto_hold.on() and (now.weekday() != crypto_hold.WEEKLY_DAY or kind != "morning"):
                return None
        except ImportError:
            pass
        if self.db.execute("SELECT 1 FROM briefings WHERE day=? AND kind=?", (day, kind)).fetchone():
            return None
        return kind

    def quiet_day(self) -> str | None:
        """The brief's one line when nothing happened since the last brief: the $500 book all in cash, no fill and no alert fired since (16 Nov
        2026, G-66). None when anything happened, or when the book cannot be read (then the model writes the brief, as before)."""
        try:
            last = self.db.execute("SELECT MAX(t) FROM briefings").fetchone()[0] or 0
            row = self.db.execute("SELECT v FROM book500 WHERE k='state'").fetchone()
            st = json.loads(row[0]) if row else None
            fills = self.db.execute("SELECT COUNT(*) FROM book500_fills WHERE t > ?", (last,)).fetchone()[0]
            fired = self.db.execute("SELECT COUNT(*) FROM alerts WHERE fired_t > ?", (last,)).fetchone()[0]
            prev = self.db.execute("SELECT reply FROM briefings ORDER BY t DESC LIMIT 1").fetchone()
            was = (json.loads(prev[0] or "{}") or {}).get("dial_at_brief") if prev else None
            # its outside check: "Nothing needs you" was said with an item waiting for his yes, and a dial or brake change was called quiet
            waits = self.db.execute("SELECT num, text FROM owner_requests WHERE COALESCE(waits, '')='YOU' AND status IN ('OPEN', 'PLANNED') "
                                    "ORDER BY num").fetchall()
        except Exception:  # noqa: BLE001
            return None
        br = (st or {}).get("brakes") or {}
        braked = br.get("paused") or float(br.get("block_until") or 0) > self.now()
        if (not last or not st or st.get("pos") or fills or fired or braked or was is None or was != st.get("dial")
                or not isinstance(st.get("value"), (int, float))):
            return None
        # 21 Nov 2026: one item waiting for his yes (flag 200, the exam re-run) sent every quiet brief to the paid model for a week. An item
        # waiting is now named by code, from the open list itself, instead of "Nothing needs you".
        if waits:
            from jarvis.service.openlist import plain

            first = plain(re.sub(r"^\[[^\]]*\]\s*", "", str(waits[0][1] or "")), 110)
            needs = (f"One thing waits for your yes: flag {waits[0][0] - 81}, {first}" if len(waits) == 1 else
                     f"{len(waits)} things wait for your yes; the first is flag {waits[0][0] - 81}, {first}")
            needs = needs.rstrip(".") + "."
        else:
            needs = "Nothing needs you."
        return (f"Your $500 account is {_cad(st['value'])}, all in cash; nothing was bought or sold and no alert fired since the last brief. "
                f"{needs} (A quiet day: written by Ananta's own code, no model asked.)")

    def write_brief(self, kind: str, ask_fn: Callable[[str], dict], push: Callable[[str, str], Any] | None = None) -> dict | None:
        day = datetime.fromtimestamp(self.now(), _tz()).strftime("%Y-%m-%d")
        # 5 Nov (synopsis): the briefs ran to five or six sentences and left out the $500 account, though its core had bought Bitcoin and
        # Ethereum overnight. Now: the account first, then the market, then what needs him; three sentences, the rest in the points.
        q = ("Give me my morning briefing in exactly 3 short sentences: first my $500 account (its value in C$ and anything it bought or sold "
             "since last night), then what changed overnight in the market and the dial, then the one thing that needs me today, or that "
             "nothing does. Open trades, close setups, alerts and the other books go in the points, not the sentences.") if kind == "morning" else \
            ("Give me my evening wrap-up in exactly 3 short sentences: first my $500 account today (its value in C$ and any buy or sell), "
             "then what happened in the market and the other books, then what is close to triggering or waits for me, or that nothing does. "
             "Evidence collected and the details go in the points, not the sentences.")
        quiet = self.quiet_day()
        # 16 Nov 2026 (audit repair 7, G-66): on a day nothing happened the paid model read up to 182,000 tokens to say "all cash, nothing
        # happened". Now a quiet day's brief is one line written by code (no model, no cost); any trade, any alert or any coin held is a day
        # for the model.
        r = {"kind": "answer", "answer": quiet, "quiet_day": True} if quiet else ask_fn(q)
        if r.get("error") or r.get("backup_withheld_why"):    # 12 Nov (F2): a withheld brief is not the day's brief; it waits for Claude
            # 13 Nov (Madhav: no backup model): due_brief asks again every 15 minutes. From 09:00 for the morning brief and 22:30 for the
            # evening one (an hour after each is first due) the day gets one plain line instead: the wait is said and the asking stops
            local = datetime.fromtimestamp(self.now(), _tz())
            late = local.hour >= 9 if kind == "morning" else (local.hour, local.minute) >= (22, 30)
            # its outside check: only the scheduled job (it alone pushes) saves the line, never the "brief now" door, and never over
            # a brief the day already has; and the line gives the true reason (the budget, when that is what stood in the way)
            has = self.db.execute("SELECT 1 FROM briefings WHERE day=? AND kind=?", (day, kind)).fetchone()
            if not (late and r.get("backup_withheld_why") and push is not None and not has):
                return None
            why = ("today's Claude budget was used up" if "budget" in r["backup_withheld_why"] else "the main model was not available")
            r = {"kind": "answer", "no_brief_why": r["backup_withheld_why"],
                 "answer": f"No {kind} brief today: {why} when it was due, and Ananta has no backup model. Ask me for a brief when you want one."}
        r = three_sentences(r)
        try:                                                  # the dial this brief was written at, for the next brief's quiet check
            row = self.db.execute("SELECT v FROM book500 WHERE k='state'").fetchone()
            r["dial_at_brief"] = (json.loads(row[0]) or {}).get("dial") if row else None
        except Exception:  # noqa: BLE001
            pass
        bid = "B" + uuid.uuid4().hex[:9]
        self.db.execute("INSERT INTO briefings VALUES (?,?,?,?,?,?)", (bid, int(self.now()), kind, day, r.get("answer", ""), json.dumps(r, default=str)))
        self.db.commit()
        if push:
            try:
                push(f"Ananta {kind} brief", r.get("answer", "")[:400])
            except Exception:  # noqa: BLE001
                pass
        return {"id": bid, "kind": kind, "text": r.get("answer")}


def _cad(v) -> str:
    return f"C${float(v):,.2f}"


GREETING = re.compile(r"^(?:good )?(?:morning|evening|afternoon|hi|hello|hey)\b[^.!?]{0,15}[.!?]$", re.I)
ORDER_TAIL = re.compile(r"\s*No order card was made[^.]*\.\s*", re.I)


def three_sentences(r: dict) -> dict:
    """A briefing keeps three sentences; anything longer moves to the front of its points (5 Nov). The stock tail about order cards goes:
    a briefing never offers an order."""
    ans = ORDER_TAIL.sub(" ", str(r.get("answer") or "")).strip()
    parts = [x for x in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", ans) if x.strip()]
    keep = 4 if parts and GREETING.match(parts[0]) else 3          # "Morning, sir." is not one of the three
    if len(parts) > keep:
        r = {**r, "breakdown": parts[keep:] + [b for b in (r.get("breakdown") or []) if b not in parts[keep:]]}
        ans = " ".join(parts[:keep])
    return {**r, "answer": ans}
