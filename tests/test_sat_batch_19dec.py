"""Built Fri 18 Dec 2026, landing Sat 19: flags 492 (the options scoring check), 473 (the open-high/open-low line's jobs watched), 468 (one plain
phone note per new fact-map failure), 471 and 494 (the morning note), 484 (crypto dates while frozen), 447 (prices paused before Zerodha's reset),
146 (the fear gauge, the older-close note and the failed step, said fully)."""
import datetime as dt
import gzip
import importlib.util
import json
import plistlib
import sys
import time
from pathlib import Path

import pytest

from jarvis.india import factmap, livesession as L, schedule, selfparts, service
from jarvis.service import openlist, runcheck, runcheck_parts

ROOT = Path(__file__).resolve().parents[1]
# the 12 trades of records prelive/check483_2026-12-17.json that stood over 0.1% from the decision's estimate, every one scored right:
# (day, the decision's estimate, the scored entry = its 09:16 bar's open)
CHECK483 = [("2026-11-05", 57086.70, 56887.45), ("2026-11-09", 59117.20, 59276.90), ("2026-11-17", 61559.95, 61741.05), ("2026-11-18", 62204.10, 62309.45),
            ("2026-11-20", 62656.65, 62756.75), ("2026-11-25", 63408.60, 63614.00), ("2026-11-27", 63326.20, 63585.85), ("2026-11-30", 63574.45, 63647.65),
            ("2026-12-07", 64198.75, 64120.10), ("2026-12-08", 64271.85, 64446.45), ("2026-12-15", 64519.70, 64589.60), ("2026-12-16", 63753.00, 63953.50)]


def _sp1(tmp_path, trades, at):
    (tmp_path / "sp1").mkdir(exist_ok=True)
    (tmp_path / "bars").mkdir(exist_ok=True)
    dec, out, candles = [], [], []
    for i, (day, est, scored, *bar) in enumerate(trades):
        dec.append({"hash": str(i), "date": day, "index": "BANKNIFTY", "entry_estimate": est, "entry_bar": 1})
        out.append({"decision_hash": str(i), "date": day, "index": "BANKNIFTY", "scored_at": at, "index_proxy": {"entry": scored}})
        candles += [[f"{day}T09:15:00+0530", est, est, est, est, 0]] + ([[f"{day}T09:16:00+0530", bar[0] if bar else scored, 1, 1, 1, 0]] if not bar or bar[0] else [])
    (tmp_path / "sp1" / "decisions.jsonl").write_text("\n".join(map(json.dumps, dec)))
    (tmp_path / "sp1" / "outcomes.jsonl").write_text("\n".join(map(json.dumps, out)))
    days = sorted(t[0] for t in trades)
    with gzip.open(tmp_path / "bars" / "NIFTY BANK.jsonl.gz", "wt") as f:
        f.write(json.dumps({"symbol": "NIFTY BANK", "token": 1, "interval": "minute", "start": "2015-01-01", "end": "2015-01-30", "candles": "never read"}) + "\n")
        f.write(json.dumps({"symbol": "NIFTY BANK", "token": 1, "interval": "minute", "start": days[0], "end": days[-1], "candles": candles}) + "\n")


def _at(days_ago):
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(time.time() - days_ago * 86400)) + "+05:30"


def test_492_the_twelve_that_raised_the_false_alarm_are_silent(tmp_path):
    _sp1(tmp_path, CHECK483, _at(2))
    assert selfparts.scoring_and_feed_checks(paper=tmp_path, manifests=tmp_path, bars=tmp_path / "bars") == []


def test_492_a_trade_scored_away_from_its_bar_is_said(tmp_path):
    _sp1(tmp_path, CHECK483[:3] + [("2026-12-16", 63753.00, 63753.00, 63953.50)], _at(2))            # scored at the estimate, not the bar's open
    f = selfparts.scoring_and_feed_checks(paper=tmp_path, manifests=tmp_path, bars=tmp_path / "bars")
    assert len(f) == 1 and f[0]["severity"] == "high" and "1 options trade scored this week at a wrong entry" in f[0]["what"] and "BANKNIFTY on 2026-12-16" in f[0]["what"]


def test_492_a_day_with_no_bars_is_said_not_passed(tmp_path):
    _sp1(tmp_path, [("2026-12-16", 63753.00, 63953.50, None)], _at(3))
    f = selfparts.scoring_and_feed_checks(paper=tmp_path, manifests=tmp_path, bars=tmp_path / "bars")
    assert len(f) == 1 and f[0].get("cannot_look") and "could not be checked" in f[0]["what"]


TOR = schedule.TOR


def test_473_the_two_jobs_keep_their_installed_times_and_are_watched(tmp_path, monkeypatch):
    monkeypatch.setattr(schedule, "AGENTS", tmp_path)
    winter = dt.date(2026, 12, 18)
    for label, hh, mm, days in (("com.ananta.india.ohl1paper.signal", 23, 44, range(0, 6)), ("com.ananta.india.ohl1paper.score", 6, 20, range(1, 7))):
        (tmp_path / f"{label}.plist").write_bytes(plistlib.dumps({"Label": label, "StartCalendarInterval": [{"Hour": hh, "Minute": mm, "Weekday": d} for d in days]}))
    assert [o for o in schedule.audit(winter) if "ohl1" in o["label"]] == []                        # as installed on 14 Dec: nothing is rewritten
    summer = schedule.wanted("com.ananta.india.ohl1paper.signal", dt.date(2027, 3, 17))
    assert {(e["Hour"], e["Minute"]) for e in summer} == {(0, 44)}                                    # after the clock change it stays at 10:14 IST
    assert {"com.ananta.india.ohl1paper.signal", "com.ananta.india.ohl1paper.score"} <= {j for j, _ in schedule.DAY}


def test_473_a_missed_session_is_named(tmp_path):
    parts = [p for p in runcheck_parts.PARTS if p["id"] in ("india_ohl1_signal", "india_ohl1_score")]
    assert len(parts) == 2
    folder = tmp_path / "india" / "paper" / "ohl1"
    folder.mkdir(parents=True)
    for day in ("2026-12-15", "2026-12-16"):
        (folder / f"{day}_signals.json").write_text("x" * 2000)
        (folder / f"{day}_scored.json").write_text("x" * 2000)
    (folder / "2026-12-17_signals.json").write_text("x" * 2000)                                      # Thu 17 Dec: signalled, never scored
    paths = {**runcheck.default_paths(), "runs": str(tmp_path), "india": str(tmp_path / "india")}
    now = int(dt.datetime(2026, 12, 17, 18, 0, tzinfo=TOR).timestamp())
    by = runcheck.run(paths, now=now, parts=parts, hold={})["windows"]["7d"]["by_part"]
    assert (by["india_ohl1_signal"]["expected"], by["india_ohl1_signal"]["missed"]) == (3, 0)
    assert (by["india_ohl1_score"]["expected"], by["india_ohl1_score"]["missed"]) == (3, 1)


def _fail(c):
    return {"check": c, "state": "FAIL", "words": c}


def test_468_a_failure_is_told_once_in_plain_words(tmp_path, monkeypatch, capsys):
    sent = []
    from jarvis.india import replay
    monkeypatch.setattr(replay, "_ntfy", lambda t, b: sent.append((t, b)))
    monkeypatch.setattr(factmap, "PUSHED", tmp_path / "pushed.json")
    monkeypatch.setattr(sys, "argv", ["factmap", "--push"])
    now = {"checks": [_fail("route: paper/lossreview/lossreview_DATE.json"), {"check": "x", "state": "PASS", "words": ""}]}
    monkeypatch.setattr(factmap, "run", lambda: {"words": "w", "fails": sum(c["state"] == "FAIL" for c in now["checks"]), "checks": now["checks"]})
    assert factmap.main() == 1 and len(sent) == 1
    assert "lossreview" not in sent[0][1] and "/" not in sent[0][1] and "1 new kind of record that Ananta cannot talk about yet" in sent[0][1]
    assert factmap.main() == 1 and factmap.main() == 1 and len(sent) == 1                           # the same failure, three runs a day: one note
    now["checks"].append(_fail("fresh: manifests/market_context.json"))
    factmap.main()
    assert len(sent) == 2 and "1 summary older than the data behind it" in sent[1][1] and "kind of record" not in sent[1][1]
    now["checks"] = []
    assert factmap.main() == 0 and len(sent) == 2
    now["checks"] = [_fail("route: paper/lossreview/lossreview_DATE.json")]
    factmap.main()
    assert len(sent) == 3                                                                            # it cleared and came back: new again


def test_468_a_note_that_did_not_go_is_tried_again(tmp_path, monkeypatch):
    from jarvis.india import replay
    monkeypatch.setattr(factmap, "PUSHED", tmp_path / "pushed.json")
    monkeypatch.setattr(sys, "argv", ["factmap", "--push"])
    monkeypatch.setattr(factmap, "run", lambda: {"words": "w", "fails": 1, "checks": [_fail("route: a")]})
    monkeypatch.setattr(replay, "_ntfy", lambda t, b: 1 / 0)
    factmap.main()
    assert factmap.new_failures([_fail("route: a")])


def _mv():
    spec = importlib.util.spec_from_file_location("india_morningview_19dec", ROOT / "scripts" / "india_morningview.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


# the real sentences of the notes of 23 Oct, 13 and 30 Nov, 11, 14, 16, 17 and 18 Dec
BAD = ["A good day would be Nifty above 22,756 with the practice buys holding up; a bad day is Nifty below 22,620.", "A good day for the paper account is Nifty above 25,375.",
       "A good day: Nifty above 25,684 with the paper account holding; a bad day: below 25,530.", "A bad day hits the 5% loss stop.",
       "A good day leaves the paper account steady with no guardrail hit; a bad day hits the 5% loss stop.", "A good day leaves the paper account higher; a bad day nears the 5% loss stop.",
       "A bad day runs into the 5% loss stop."]


def test_471_the_made_up_line_is_not_asked_for_and_is_taken_out():
    mv = _mv()
    assert "end with what a good day" not in mv.WRITER and "Say nothing of what a" in mv.WRITER
    for s in BAD:
        kept, out = mv.drop_good_bad_day(f"Our chances, honestly\nThe forecast is even. {s}\nWatch today\nGuardrails: a 5% loss stops the day.")
        assert out == [s] and s not in kept and "The forecast is even." in kept and "Watch today\nGuardrails: a 5% loss stops the day." in kept, s
    plain = "Yesterday was a good day for banks.\nGuardrails: a 5% loss stops the day."
    assert mv.drop_good_bad_day(plain) == (plain, [])


def test_471_what_the_reviewer_names_leaves_the_note():
    words = "The trend is up. A good day leaves the account (₹256,710) ahead with the guardrails untouched; a bad day hits the 5% loss stop. I give those forecasts no weight today."
    dots = 'Corrections: "a good day leaves the account (₹256,710) ahead.. a bad day hits the 5% loss stop": this is invented; the facts only give the guardrails.'      # 18 Dec
    single = "Corrections: 'a good day leaves the account (₹256,710) ahead' is not in the facts, which give only the guardrail."                                        # 16 Dec
    nowhere = 'Corrections: "A good day leaves the account (₹256,710) ahead with the guardrails untouched" appears nowhere in the facts.'                          # 14, 17 Dec
    for r in (dots, single, nowhere):
        kept, out = service.drop_unsupported(words, r)
        assert len(out) == 1 and "good day" not in kept and "The trend is up." in kept, r
    nuance = "Corrections: 'The trend is up' implies it is known, but the US data on file ends at the 9 Dec close, before the decision, and the outcome is not in the facts."   # 10 Dec
    assert service.drop_unsupported(words, nuance) == (words, [])


@pytest.mark.parametrize("second,stop,want", [("A whole shorter note.", "end_turn", "A whole shorter note."), ("cut agai", "max_tokens", "A long note that was cut in the mid"), (None, None, "A long note that was cut in the mid")])
def test_494_a_cut_note_is_asked_for_once_more(monkeypatch, second, stop, want):
    mv = _mv()
    asked = []

    def claude(prompt, model, room=0):
        asked.append((prompt, room))
        if len(asked) == 1:
            mv.LAST_STOP = "max_tokens"
            return "A long note that was cut in the mid"
        if second is None:
            raise RuntimeError("no answer")
        mv.LAST_STOP = stop
        return second
    monkeypatch.setattr(mv, "claude", claude)
    note, why = mv.write_note("FACTS")
    assert note == want and len(asked) == 2 and "under 280 words" in asked[1][0] and asked[1][1] > asked[0][1]
    assert mv.note_fit(note, "", why)[0] is (stop == "end_turn")


def test_494_a_whole_note_is_asked_for_once(monkeypatch):
    mv = _mv()
    asked = []
    monkeypatch.setattr(mv, "claude", lambda *a: asked.append(a) or "A whole note.")
    assert mv.write_note("FACTS")[0] == "A whole note." and len(asked) == 1


@pytest.mark.parametrize("cold", [True, False])
def test_484_crypto_dates_rest_while_crypto_is_frozen(monkeypatch, cold):
    from jarvis.service import crypto_hold, due_list
    monkeypatch.setattr(crypto_hold, "frozen", lambda: cold)
    monkeypatch.setattr(due_list, "rows", lambda j: [{"id": "GATE-REDATE", "what": "Monthly re-dating", "state": "overdue", "due": "2026-12-04"},
                                                     {"id": "Q-F6", "what": "Quarterly", "state": "later", "due": "2027-01-01"}, {"id": "Z", "what": "z", "state": "done"}])
    monkeypatch.setattr(due_list, "load", lambda j: {"items": []})
    got = {r["id"]: r for r in openlist._due(None)}
    assert set(got) == {"GATE-REDATE", "Q-F6"}
    assert {r["kind"] for r in got.values()} == ({"PARKED"} if cold else {"DATE"}) and bool(got["GATE-REDATE"].get("overdue")) is (not cold)


class _Refused(Exception):
    def __init__(self, kind="PermissionException", status=403):
        self.response = type("R", (), {"status_code": status, "json": lambda s: {"error_type": kind}})()


@pytest.fixture
def at_ist(monkeypatch):
    L._CACHE.clear()
    L._PAUSE["until"] = 0.0
    clock = {"t": dt.datetime(2026, 12, 11, 5, 50, tzinfo=L.IST).timestamp()}                         # Thu 10 Dec 7:20 pm Toronto
    monkeypatch.setattr(L.time, "time", lambda: clock["t"])
    yield clock
    L._CACHE.clear()
    L._PAUSE["until"] = 0.0


def test_447_a_refusal_before_the_reset_stops_the_asking_for_a_minute(at_ist):
    calls = []

    def fetch(syms):
        calls.append(syms)
        raise _Refused()
    q = L.quotes(["NSE:NIFTY 50"], fetch)
    assert q["paused"] and "paused until the 06:40 IST sign-in" in q["error"]
    for s in ("NSE:TCS", "NSE:INFY", "NSE:NIFTY 50"):
        assert L.quotes([s], fetch)["paused"]
    with pytest.raises(L.PricesPaused):
        L.index_bars("NIFTY 50", "minute", dt.date(2026, 12, 11), dt.date(2026, 12, 11), fetch=lambda *a: calls.append(a))
    assert len(calls) == 1
    at_ist["t"] += 61
    L.quotes(["NSE:NIFTY 50"], fetch)
    assert len(calls) == 2                                                                           # asked again after a minute


def test_447_only_that_refusal_in_that_window(at_ist):
    def other(syms):
        raise _Refused("NetworkException", 503)
    q = L.quotes(["NSE:NIFTY 50"], other)
    assert q["error"] and not q.get("paused") and not L.paused()
    at_ist["t"] = dt.datetime(2026, 12, 11, 11, 0, tzinfo=L.IST).timestamp()                          # in the session a refusal is a fault and is said as one

    def fetch(syms):
        raise _Refused()
    q = L.quotes(["NSE:TCS"], fetch)
    assert q["error"] and not q.get("paused") and not L.paused()


def test_447_the_screen_says_paused_and_shows_the_last_close(at_ist, monkeypatch):
    from jarvis.india import surfaces
    clk = {"state": "before_open", "latest_session": "2026-12-10", "latest_session_words": "Thursday 10 Dec", "today_india": "2026-12-11"}
    monkeypatch.setattr(L, "_closing_bars", lambda c: {"live": False, "kind": "k (from the closing bars on file)", "rows": {"NIFTY 50": {"last": 25723.0, "prev_close": 25963.0}},
                                                       "words": "Thursday 10 Dec, at the close (the live feed is signed out until the morning sign-in, so ...): Nifty 25,723.00."})

    def fetch(syms):
        raise _Refused()
    ix = L.index_now(clk, fetch)
    assert ix["paused"] and "paused until the 06:40 IST sign-in" in ix["words"] and "signed out" not in ix["words"] and "25,723" in ix["words"]
    t = surfaces._index_tile({}, clk, fetch)
    assert "live prices paused until 06:40 IST" in json.dumps(t["pages"][0], ensure_ascii=False)


def test_146_the_fear_gauge_stays_on_markets_with_its_own_day():
    from jarvis.india import surfaces
    clk = {"state": "before_open", "latest_session": "2026-12-18", "latest_session_words": "Friday 18 Dec", "today_india": "2026-12-19"}
    rm = {"data_through": "2026-12-17", "market": {"vix_close": 14.17}}

    def down(syms):
        raise RuntimeError("down")
    L._CACHE.clear()
    v = surfaces._index_tile(rm, clk, down)["vix"]
    L._CACHE.clear()
    assert v == {"value": "14.17", "when": "Thu 17 Dec close", "change_pct": None}
    assert surfaces._index_tile(rm, {**clk, "state": "open"}, down)["vix"] is None            # never an old close in the session
    L._CACHE.clear()


def test_146_the_older_close_note_names_companies_and_survives_a_failed_evening(tmp_path, monkeypatch):
    from jarvis.india import surfaces, views
    monkeypatch.setattr(views, "_names", lambda: {"LICI": "Life Insurance Corporation"})
    n = surfaces._older_close_note({"frozen_day": "2026-10-22", "frozen_older_close": {"LICI": "2026-12-16"}, "frozen_stale": ["IEX"]})
    assert n == "Life Insurance Corporation at the Wed 16 Dec close; IEX with no close on file, so it stays at its Thu 22 Oct price"
    assert surfaces._older_close_note({"frozen_older_close": {}, "frozen_stale": []}) is None
    monkeypatch.setattr(surfaces, "DATA", tmp_path)
    (tmp_path / "paper" / "account").mkdir(parents=True)
    (tmp_path / "paper" / "account" / "benchmark.jsonl").write_text(json.dumps({"frozen_older_close": {"LICI": "2026-12-16"}, "frozen_stale": []}) + "\n")
    assert surfaces._last_benchmark({"status": "error"})["frozen_older_close"] == {"LICI": "2026-12-16"}
    assert surfaces._last_benchmark({"frozen_older_close": {}})["frozen_older_close"] == {}


def test_146_the_run_check_names_the_step_that_failed(tmp_path):
    f = tmp_path / "india_nightly.err"
    f.write_text("=== a nightly\nindia.nightly old_step FAILED x\n=== b nightly\nindia.nightly managed_mark FAILED HTTPError: secret words (the evening run will mark the book instead)\n")
    assert runcheck._failed_step(f) == ", at its step managed mark"
    f.write_text("=== b nightly\nTraceback\n")
    assert runcheck._failed_step(f) == ""


def _fetch(table):
    return lambda syms: {s: {"last_price": table[s][0], "ohlc": {"open": table[s][0], "high": table[s][0], "low": table[s][0], "close": table[s][1]}} for s in syms if s in table}


def test_147_a_pre_open_price_is_never_called_a_close():
    from jarvis.india import surfaces
    L._CACHE.clear()
    t0 = dt.datetime(2026, 12, 18, 9, 9, tzinfo=L.IST)
    clk = {"state": "pre_open", "latest_session": "2026-12-17", "latest_session_words": "Thursday 17 Dec", "today_india": "2026-12-18", "next_session_words": "Friday 18 Dec",
           "ts": t0.timestamp()}
    # Zerodha's real read of 18 Dec, 09:09 IST (paper/preopen/2026-12-18.json)
    t = surfaces._index_tile({}, clk, _fetch({"NSE:NIFTY 50": (25709.6, 25660.25), "NSE:NIFTY BANK": (63697.2, 63579.75), "NSE:INDIA VIX": (14.1, 14.17)}))
    L._CACHE.clear()
    for p in t["pages"]:
        said = json.dumps(p, ensure_ascii=False)
        assert "Pre-open · 09:09 IST" in said and "17 Dec close" not in said, said
    assert "last price" in t["vix"]["when"]


def test_147_a_muhurat_print_is_never_the_last_regular_days(monkeypatch):
    from jarvis.india import surfaces
    L._CACHE.clear()
    monkeypatch.setattr(L, "_closing_bars", lambda c: None)                                       # the closing-bars file is behind
    sp = {"name": "Muhurat", "day": "2026-11-08", "day_words": "Sunday 8 Nov", "open": "18:00", "close": "19:00", "phase": "over"}
    clk = {"state": "no_session", "latest_session": "2026-11-06", "latest_session_words": "Friday 6 Nov", "today_india": "2026-11-08", "next_session_words": "Monday 9 Nov",
           "special_session": sp, "ts": dt.datetime(2026, 11, 8, 20, 0, tzinfo=L.IST).timestamp()}
    t = surfaces._index_tile({}, clk, _fetch({"NSE:NIFTY 50": (24700.0, 24610.0), "NSE:NIFTY BANK": (57600.0, 57500.0), "NSE:INDIA VIX": (17.56, 17.4)}))
    L._CACHE.clear()
    said = json.dumps(t, ensure_ascii=False)
    assert "6 Nov close" not in said and "6 Nov · last price" not in said
    assert "Sun 8 Nov · Muhurat hour" in json.dumps(t["pages"][0], ensure_ascii=False) and t["vix"]["when"] == "Sun 8 Nov · Muhurat hour"
