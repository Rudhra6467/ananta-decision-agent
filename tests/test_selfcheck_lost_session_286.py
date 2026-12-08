"""Flag 286 (8 Dec 2026): on 26 Nov the Mac slept 22:09-00:11 Toronto and the self-check said only that some parts paused (a medium line
about the Explorer and Jarvis), not that it cost India's options session. A session with no options decision is a HIGH India line of its
own, named by its Indian date, and never folded into the sleep line."""
from __future__ import annotations

import time

from jarvis import selfcheck
from jarvis.service import runcheck


def _t(s: str) -> float:
    return time.mktime(time.strptime(s, "%Y-%m-%d %H:%M"))      # Toronto local time (the Mac's clock)


def test_a_lost_options_session_is_named_by_its_indian_date(monkeypatch):
    t = _t("2026-11-25 22:45")     # 09:15 IST on Thu 26 Nov
    miss = {"part": "india_sp1_session", "name": "India SP1 index line: the session's decisions recorded (09:15-10:15 IST)",
            "severity": "high", "area": "india", "kind": "no run", "t": int(t), "detail": ""}
    monkeypatch.setattr(runcheck, "run", lambda now=None: {"windows": {"24h": {"misses": [miss]}}})
    out = selfcheck._runs(t + 3 * 3600)
    assert len(out) == 1
    x = out[0]
    assert x["market"] == "india" and x["severity"] == "high"
    assert x["what"].startswith("India's options session of Thu 26 Nov was lost: no options decision was recorded between 09:15 and 10:15 IST")


def test_a_lost_india_session_is_not_folded_into_the_sleep_line():
    a, b = _t("2026-11-25 22:09"), _t("2026-11-26 00:11")
    lost = {"market": "india", "severity": "high", "source": "lost-runs check",
            "what": f"India's options session of Thu 26 Nov was lost: no options decision was recorded between 09:15 and 10:15 IST (first missed at {selfcheck._when(a + 2160)})"}
    other = {"market": "crypto", "severity": "medium", "source": "lost-runs check", "what": f"the Explorer did not run at {selfcheck._when(a + 600)}"}
    out = selfcheck.fold_sleep([lost, other], [(a, b)], [], b + 3600)
    assert out[0] is lost                                   # HIGH first, on its own
    sleep = [x for x in out if x.get("source") == "Mac asleep"]
    assert len(sleep) == 1 and "the Explorer" in sleep[0]["what"]
    assert "options session" not in sleep[0]["what"]
