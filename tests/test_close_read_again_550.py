"""Flag 550 (22 Dec 2026; Madhav in chat, 21 Dec: "Yes to all your recommendations, let's lock them"). Since 3 Nov the index closes were read once
a day, at 15:50 IST: the day's last trade, not the official close. They are read again until they are official, and a close is "not final yet" until
Zerodha's own answers prove it: technicals.is_final decides that, in one place, for every reader.

The expected results were written before the code (project doc plan-2026-12-22-what-we-expect-and-how-we-test.md). The second half of this file comes
from the breaker, a fresh Claude that Madhav asked for that morning: it graded the first version F, and each of its breaks (C1 to C9) stands here."""
from __future__ import annotations

import datetime as dt
import json
import threading
import time

import pandas as pd
import pytest

from india import kite, kite_index as ki, paths, technicals as tx

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
NAMES = ("NIFTY 50", "NIFTY BANK", "INDIA VIX")
N, B, V = NAMES


def ist(day: str, hhmm: str) -> dt.datetime:
    return dt.datetime.fromisoformat(f"{day}T{hhmm}:00").replace(tzinfo=IST)


@pytest.fixture
def lake(tmp_path, monkeypatch):
    """A made-up data folder: closes as the file holds them, and the record of each time Zerodha was asked."""
    data = tmp_path / "india"
    (data / "manifests").mkdir(parents=True)
    monkeypatch.setattr(paths, "data_dir", lambda: data)
    monkeypatch.setattr(paths, "manifest_dir", lambda: data / "manifests")
    store: dict = {}

    class Lake:
        dir = data
        record = data / "manifests/kite_index.jsonl"

        @staticmethod
        def ask(at: dt.datetime, closes: dict[str, dict[str, float]], live: dict | None = None, interval: str = "day", status: str = "ok",
                n: int | None = None, old: bool = False, file: bool = True):
            """Zerodha answers at `at` with these closes. The record gets its line, as india.kite_index writes it, and the file is built from it.
            live: its live number of that minute; old: a line written before 22 Dec 2026; file=False: the build of the file failed."""
            with Lake.record.open("a") as fh:
                for name, days in closes.items():
                    if file:
                        store.setdefault(name, {"2026-01-02": 1.0}).update(days)          # an older day: one close alone is no series
                    fh.write(json.dumps({"symbol": name, "token": 1, "interval": interval, "start": "2024-11-26", "end": "2026-12-22",
                                         "fetched_at": at.astimezone(dt.timezone.utc).isoformat(timespec="seconds"),
                                         "n": len(days) if n is None else n, "status": status,
                                         **({"last": [max(days), days[max(days)]]} if days and interval == "day" and not old else {}),
                                         **({"live": live[name]} if live and name in live else {})}) + "\n")

    def rows(names=None, since=None):
        out = [{"index_name": k, "date": pd.Timestamp(d), "open": 1.0, "close": c} for k, v in store.items() for d, c in v.items() if not names or k in names]
        return pd.DataFrame(out, columns=["index_name", "date", "open", "close"]).sort_values(["index_name", "date"]).reset_index(drop=True)
    monkeypatch.setattr(tx, "index_rows", rows)
    return Lake


def marks(*names) -> dict:
    return {k: v["provisional"] for k, v in tx.latest_index(list(names or NAMES)).items()}


# ------------------------------------------------------------------------------------------------- the written expectations

def test_in_the_afternoon_the_close_is_not_final_yet(lake):
    lake.ask(ist("2026-12-22", "15:50"), {n: {"2026-12-21": 100.0, "2026-12-22": 101.0} for n in NAMES}, live={n: 101.0 for n in NAMES})
    assert marks() == {n: True for n in NAMES}                                  # two equal numbers prove nothing at 15:50


def test_after_the_evening_reading_it_is_the_official_close(lake):
    lake.ask(ist("2026-12-22", "15:50"), {N: {"2026-12-21": 25562.55, "2026-12-22": 25446.30}})
    lake.ask(ist("2026-12-23", "06:55"), {N: {"2026-12-21": 25562.55, "2026-12-22": 25465.20}}, live={N: 25465.20})          # 20:25 Toronto on Tue 22 Dec
    got = tx.latest_index([N])[N]
    assert (got["date"], got["close"], got["provisional"]) == ("2026-12-22", 25465.20, False)


def test_a_rebuild_without_asking_never_makes_a_last_trade_final(lake):
    """Fri 18 to Mon 21 Dec: the nightly wrote the file again at 02:30 on Saturday, and the last trade lost its mark for the whole weekend."""
    lake.ask(ist("2026-12-18", "15:50"), {N: {"2026-12-17": 25660.25, "2026-12-18": 25808.10}})
    f = lake.dir / "sealed/silver/kite_index/day/day.parquet"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"written again, nobody asked")
    assert marks(N) == {N: True}


def test_when_zerodha_refuses_the_sign_in_the_mark_stays(lake):
    lake.ask(ist("2026-11-19", "15:50"), {N: {"2026-11-18": 1.0, "2026-11-19": 2.0}})
    assert marks(N) == {N: True}                                                # Thu 19 Nov: no sign-in all evening, no line in the record


def test_a_sign_in_that_dies_halfway_leaves_the_mark_on_what_was_not_read(lake):
    lake.ask(ist("2026-12-21", "15:50"), {n: {"2026-12-18": 1.0, "2026-12-21": 2.0} for n in NAMES})
    lake.ask(ist("2026-12-22", "06:55"), {N: {"2026-12-21": 2.5}}, live={N: 2.5})
    assert marks() == {N: False, B: True, V: True}


def test_an_empty_answer_and_a_refused_one_are_no_reading(lake):
    lake.ask(ist("2026-12-21", "15:50"), {N: {"2026-12-18": 1.0, "2026-12-21": 2.0}})
    lake.ask(ist("2026-12-22", "06:55"), {N: {}}, n=0, live={N: 2.0})
    lake.ask(ist("2026-12-22", "06:56"), {N: {"2026-12-21": 2.0}}, status="error", live={N: 2.0}, file=False)
    assert marks(N) == {N: True}


def test_only_the_daily_candles_count(lake):
    lake.ask(ist("2026-12-21", "15:50"), {N: {"2026-12-18": 1.0, "2026-12-21": 2.0}})
    lake.ask(ist("2026-12-22", "06:55"), {N: {}}, interval="minute", n=375, live={N: 2.0})
    assert marks(N) == {N: True}
    line = json.loads(lake.record.read_text().splitlines()[-1])                 # also if a minute line ever kept a day and a close
    lake.record.write_text(lake.record.read_text() + json.dumps({**line, "last": ["2026-12-21", 2.0]}) + "\n")
    assert marks(N) == {N: True}


def test_on_a_holiday_nothing_is_called_not_final(lake):
    """Fri 25 Dec: the market is shut. The Thursday close was read again on Thursday evening and stays final all through."""
    days = {"2026-12-23": 1.0, "2026-12-24": 2.0}
    lake.ask(ist("2026-12-24", "15:50"), {N: {"2026-12-23": 1.0, "2026-12-24": 1.9}})
    lake.ask(ist("2026-12-25", "06:55"), {N: days}, live={N: 2.0})
    lake.ask(ist("2026-12-25", "15:50"), {N: days}, live={N: 2.0})
    got = tx.latest_index([N])[N]
    assert got["date"] == "2026-12-24" and got["provisional"] is False


def test_after_toronto_s_clocks_change_the_evening_is_still_the_next_day_in_india(lake):
    lake.ask(ist("2027-03-15", "15:50"), {N: {"2027-03-12": 1.0, "2027-03-15": 2.0}})
    lake.ask(ist("2027-03-16", "06:55"), {N: {"2027-03-12": 1.0, "2027-03-15": 2.1}}, live={N: 2.1})          # 21:25 there: the job keeps its Indian hour
    assert marks(N) == {N: False}


# ------------------------------------------------------------------------------------------------- what proves a close

def test_the_day_s_last_trade_given_again_is_not_called_official(lake):
    """The hard case "the official close comes late". On Tue 22 Dec 2026 Zerodha's day candle still held the last trade (25,446.30) at 18:23 IST, two
    hours after its live number had the official close (25,465.20)."""
    lake.ask(ist("2026-12-22", "15:50"), {N: {"2026-12-21": 25562.55, "2026-12-22": 25446.30}}, live={N: 25446.30})
    lake.ask(ist("2026-12-23", "06:55"), {N: {"2026-12-21": 25562.55, "2026-12-22": 25446.30}}, live={N: 25465.20})
    assert marks(N) == {N: True}
    lake.ask(ist("2026-12-23", "07:12"), {N: {"2026-12-21": 25562.55, "2026-12-22": 25465.20}}, live={N: 25465.20})
    got = tx.latest_index([N])[N]
    assert (got["close"], got["provisional"]) == (25465.20, False)


def test_an_official_close_equal_to_the_last_trade_is_official(lake):
    """22 of the 35 evenings since 26 Oct: the first number read was already the close."""
    for at in (ist("2026-11-25", "15:50"), ist("2026-11-26", "06:55")):
        lake.ask(at, {N: {"2026-11-23": 25349.65, "2026-11-25": 25819.25}}, live={N: 25819.25})
    assert marks(N) == {N: False}


def test_without_a_live_number_only_a_close_that_moved_is_official(lake):
    """The breaker's C8: the same number again, and nothing to check it with, was called final. A changed expectation (written 22 Dec, 08:00)."""
    lake.ask(ist("2026-12-22", "15:50"), {N: {"2026-12-22": 25446.30}, B: {"2026-12-22": 62706.50}})
    lake.ask(ist("2026-12-23", "06:55"), {N: {"2026-12-22": 25446.30}, B: {"2026-12-22": 62739.00}})
    assert marks(N, B) == {N: True, B: False}


def test_an_answer_that_does_not_hold_the_day_is_no_reading_of_it(lake):
    """The hard case "it answers with yesterday's number again": the evening's answer ends at Monday."""
    lake.ask(ist("2026-12-22", "15:50"), {N: {"2026-12-21": 25562.55, "2026-12-22": 25446.30}})
    lake.ask(ist("2026-12-23", "06:55"), {N: {"2026-12-21": 25562.55}}, live={N: 25465.20})
    got = tx.latest_index([N])[N]
    assert (got["date"], got["provisional"]) == ("2026-12-22", True)


def test_only_the_next_morning_in_india_is_late_enough(lake):
    """The breaker's C11: at 23:00 in India Zerodha still gave the last trade on all 16 evenings from 30 Nov to 18 Dec that can be told, and at 06:55 the
    official close on all 16. Two equal numbers late the same evening could both be the last trade, and nobody would have asked again."""
    for at in ("17:32", "23:15"):
        lake.ask(ist("2026-12-22", at), {N: {"2026-12-22": 25446.30}}, live={N: 25446.30})
        assert marks(N) == {N: True}, at
    lake.ask(ist("2026-12-23", "05:59"), {N: {"2026-12-22": 25446.30}}, live={N: 25446.30})
    assert marks(N) == {N: True}
    lake.ask(ist("2026-12-23", "06:00"), {N: {"2026-12-22": 25465.20}}, live={N: 25465.20})
    assert marks(N) == {N: False}


def test_each_index_is_checked_with_its_own_live_number_to_the_paisa(lake):
    """The breaker's gap 4: a live number 15 points off, or another index's number and record, went unnoticed."""
    day = "2026-12-22"
    lake.ask(ist("2026-12-23", "06:55"), {N: {day: 25465.20}, B: {day: 62739.00}, V: {day: 13.38}}, live={N: 25465.20, B: 62754.00, V: 13.38})
    assert marks() == {N: False, B: True, V: False}
    lake.ask(ist("2026-12-23", "07:12"), {B: {day: 62739.00}}, live={B: 62739.02})
    assert marks(B) == {B: True}
    lake.ask(ist("2026-12-23", "07:14"), {B: {day: 62739.00}}, live={B: 62739.00})
    assert marks(B) == {B: False}


def test_zerodha_s_two_numbers_must_agree_and_be_the_one_on_file():
    """Only what is proven: a candle that moved but not to the live number, or a file that holds another number than the candle, is no official close."""
    day, at = "2026-12-22", ist("2026-12-23", "06:55")
    last = {"asked": ist(day, "15:50"), "day": day, "close": 25446.30, "live": 25446.30}
    moved = {"asked": at, "day": day, "close": 25450.00, "live": 25465.20}
    assert tx.is_final(N, day, 25450.00, [last, moved]) is False and tx.is_final(N, day, 25465.20, [last, moved]) is False
    assert tx.is_final(N, day, 25465.20, [last, {**moved, "close": 25446.30}]) is False
    assert tx.is_final(N, day, 25465.20, [last, {**moved, "close": 25465.20}]) is True
    assert tx.is_final(N, day, 25465.20, [last, {**moved, "close": 25450.00, "live": None}]) is False


def test_the_fear_gauge_s_live_number_is_not_proven_so_a_move_is_enough(lake):
    lake.ask(ist("2026-12-22", "15:50"), {V: {"2026-12-22": 13.33}})
    lake.ask(ist("2026-12-23", "06:55"), {V: {"2026-12-22": 13.33}}, live={V: 13.38})
    assert marks(V) == {V: True}                                                # not moved, and its live number says otherwise
    lake.ask(ist("2026-12-23", "07:12"), {V: {"2026-12-22": 13.36}}, live={V: 13.38})
    assert marks(V) == {V: False}                                               # it moved away from the last trade


def test_the_lines_written_before_today_prove_nothing_and_break_nothing(lake):
    """This afternoon's line is of the old kind, tonight's of the new."""
    lake.ask(ist("2026-12-22", "15:50"), {N: {"2026-12-21": 1.0, "2026-12-22": 2.0}}, old=True)
    assert marks(N) == {N: True}
    lake.ask(ist("2026-12-23", "06:55"), {N: {"2026-12-21": 1.0, "2026-12-22": 2.5}}, live={N: 2.5})
    assert marks(N) == {N: False}


def test_an_answer_whose_file_was_not_built_does_not_make_the_old_number_final(lake):
    """The breaker's C4: the reading worked, the second step crashed, and the note, the stock book and the scores called the last trade final."""
    lake.ask(ist("2026-12-22", "15:50"), {N: {"2026-12-21": 25562.55, "2026-12-22": 25446.30}})
    lake.ask(ist("2026-12-23", "06:55"), {N: {"2026-12-21": 25562.55, "2026-12-22": 25465.20}}, live={N: 25465.20}, file=False)
    got = tx.latest_index([N])[N]
    assert (got["close"], got["provisional"]) == (25446.30, True)


def test_a_half_written_or_odd_line_in_the_record_is_passed_over(lake):
    """The breaker's C7: a line cut by a crash sent the mark back to the file's date, and the 02:30 rebuild then made the last trade look final."""
    lake.ask(ist("2026-12-22", "15:50"), {N: {"2026-12-22": 25446.30}})
    good = lake.record.read_text()
    lake.ask(ist("2026-12-23", "06:55"), {N: {"2026-12-22": 25465.20}}, live={N: 25465.20}, file=False)
    cut = lake.record.read_text()[len(good):]
    lake.record.write_text(good + cut[: len(cut) // 2])
    assert marks(N) == {N: True}
    for odd in ({"last": []}, {"last": ["2026-12-22", "25,465"]}, {"last": ["2026-12-22", None]}, {"last": "x"}, {"live": "25,465.20", "last": ["2026-12-22", 25446.30]}, {"fetched_at": "?"}):
        lake.record.write_text(good + json.dumps({**json.loads(good), "fetched_at": "2026-12-23T01:25:40+00:00", **odd}) + "\n")
        assert marks(N) == {N: True}, odd
    lake.record.unlink()
    assert tx.answers() == [] and marks(N) == {N: True}                         # no record at all proves nothing: the file's date is never asked again


# ------------------------------------------------------------------------------------------------- the record of closes

def _df(day_closes: dict[str, float], name: str = N) -> pd.DataFrame:
    return pd.DataFrame([{"index_name": name, "date": pd.Timestamp(d), "open": 1.0, "close": c} for d, c in day_closes.items()])


@pytest.fixture
def kept(lake):
    """The record of closes beside the record of Zerodha's answers, as they lie on file. kept(at, name, day, close, live): Zerodha is asked, and the
    closes are read once, as every reader does."""
    p = lake.dir / "manifests/w.json"

    def go(at: dt.datetime, day: str, close: float, live: float | None = None, name: str = N, old: bool = False):
        lake.ask(at, {name: {day: close}}, live={name: live} if live is not None else None, old=old)
        return tx.watch_closes(_df({day: close}, name), now=at.astimezone(dt.timezone.utc), path=p)
    go.path = p
    go.said = lambda at: [c["words"] for c in tx.close_changes(now=at.astimezone(dt.timezone.utc), path=p)]
    return go


def test_the_official_close_taking_a_last_trade_s_place_is_no_correction(kept):
    """Without this the note would say "Zerodha revised ..." three times every morning: the day's last trade is read at 05:20 on purpose."""
    kept(ist("2026-12-21", "15:50"), "2026-12-21", 25553.70, live=25553.70)
    found = kept(ist("2026-12-22", "06:55"), "2026-12-21", 25562.55, live=25562.55)
    assert [(f["date"], f["was"], f["now"]) for f in found] == [("2026-12-21", 25553.70, 25562.55)]          # kept on record
    assert kept.said(ist("2026-12-22", "08:30")) == []                                                       # not said


def test_a_close_corrected_days_later_is_named(kept):
    kept(ist("2026-12-22", "06:55"), "2026-12-21", 25562.55, live=25562.55)
    kept(ist("2026-12-24", "15:50"), "2026-12-21", 25570.00)
    assert kept.said(ist("2026-12-25", "08:30")) == ["Zerodha revised Nifty's close of Mon 21 Dec from 25,562.55 to 25,570.00 after it was first read."]


def test_the_last_trade_the_official_close_and_then_a_correction(kept):
    """All three on one day's close: only the correction is said."""
    kept(ist("2026-12-21", "15:50"), "2026-12-21", 25553.70, live=25553.70)
    kept(ist("2026-12-22", "06:55"), "2026-12-21", 25562.55, live=25562.55)
    kept(ist("2026-12-22", "15:50"), "2026-12-21", 25570.00)
    assert kept.said(ist("2026-12-23", "08:30")) == ["Zerodha revised Nifty's close of Mon 21 Dec from 25,562.55 to 25,570.00 after it was first read."]


def test_the_closes_changed_before_22_dec_are_not_called_corrections(kept):
    """The breaker's N1: the first note would have said that Zerodha corrected nine closes. On the old lines nothing proves that a number was official, and
    it never was: Zerodha was asked once a day, at 15:50. No one-time marks are needed for it."""
    kept(ist("2026-12-18", "15:50"), "2026-12-18", 25808.10, old=True)
    kept(ist("2026-12-21", "15:50"), "2026-12-18", 25728.55, old=True)
    assert kept.said(ist("2026-12-22", "08:30")) == []


def test_after_a_way_back_and_in_again_nothing_is_made_up(kept):
    """The breaker's C17: yesterday's code writes the record again without anything it does not know. What is a correction is worked out from Zerodha's own
    answers each time it is asked, so there is nothing in the record to lose."""
    kept(ist("2026-12-22", "15:50"), "2026-12-22", 25446.30, live=25446.30)
    kept(ist("2026-12-23", "06:55"), "2026-12-22", 25465.20, live=25465.20)
    rec = json.loads(kept.path.read_text())
    kept.path.write_text(json.dumps({k: rec[k] for k in ("closes", "changes", "updated", "flag")}))          # one evening with the old code
    assert kept.said(ist("2026-12-23", "08:30")) == []
    kept(ist("2026-12-23", "15:50"), "2026-12-22", 25470.00)
    assert kept.said(ist("2026-12-24", "08:30")) == ["Zerodha revised Nifty's close of Tue 22 Dec from 25,465.20 to 25,470.00 after it was first read."]


def test_a_number_that_comes_back_later_does_not_make_the_last_trade_official(kept):
    """What was known when the change was seen decides, not what came after it."""
    kept(ist("2026-12-22", "15:50"), "2026-12-22", 25446.30, live=25446.30)
    kept(ist("2026-12-23", "06:55"), "2026-12-22", 25465.20, live=25465.20)
    kept(ist("2026-12-23", "15:50"), "2026-12-22", 25446.30, live=25446.30)
    assert kept.said(ist("2026-12-24", "08:30")) == ["Zerodha revised Nifty's close of Tue 22 Dec from 25,465.20 to 25,446.30 after it was first read."]


def test_reading_one_index_leaves_what_is_kept_of_the_others(kept):
    """The breaker's second suspicion: the market summary reads the fear gauge alone, and the Nifty's official close was then called a correction."""
    kept(ist("2026-12-22", "15:50"), "2026-12-22", 25446.30)
    kept(ist("2026-12-22", "15:51"), "2026-12-22", 13.33, name=V)
    kept(ist("2026-12-22", "23:15"), "2026-12-22", 13.33, name=V)
    kept(ist("2026-12-23", "06:55"), "2026-12-22", 25465.20, live=25465.20)
    assert kept.said(ist("2026-12-23", "08:30")) == []
    rec = json.loads(kept.path.read_text())
    assert set(rec["closes"]) == {N, V} and set(rec["official"]) == {N}


def test_each_index_is_judged_by_its_own_answers(kept):
    kept(ist("2026-12-22", "15:50"), "2026-12-22", 13.33, live=13.33, name=V)
    kept(ist("2026-12-23", "06:55"), "2026-12-22", 13.38, live=13.38, name=V)
    kept(ist("2026-12-23", "15:50"), "2026-12-22", 13.41, name=V)
    assert kept.said(ist("2026-12-24", "08:30")) == ["Zerodha revised the fear gauge's close of Tue 22 Dec from 13.38 to 13.41 after it was first read."]


def test_when_a_day_s_official_close_was_first_on_file_is_kept(kept):
    kept(ist("2026-12-22", "15:50"), "2026-12-22", 1.0, live=1.0)
    assert json.loads(kept.path.read_text())["official"] == {}
    for hhmm in ("06:55", "07:12", "08:00"):
        kept(ist("2026-12-23", hhmm), "2026-12-22", 2.0, live=2.0)
    assert json.loads(kept.path.read_text())["official"] == {N: {"2026-12-22": "2026-12-23T01:25:00+00:00"}}
    assert sorted(x.name for x in kept.path.parent.iterdir()) == ["kite_index.jsonl", "w.json"]          # written whole, nothing left beside it


# ------------------------------------------------------------------------------------------------- the reading itself

class Zerodha:
    """A stand-in for india.kite.Kite: what it was asked, and what it answers."""
    def __init__(self, days=None, live=None, dies_after=None):
        self.calls, self.asked, self.live, self.dies_after = 0, [], live, dies_after
        self.days = days or {"2026-12-21": 25562.55, "2026-12-22": 25446.30}

    def instruments(self, exchange=None):
        return "tradingsymbol,instrument_token,segment\nNIFTY 50,256265,INDICES\nNIFTY BANK,260105,INDICES\nINDIA VIX,264969,INDICES\n"

    def historical(self, tok, interval, a, b):
        if self.dies_after is not None and len(self.asked) >= self.dies_after:
            self.asked.append("refused")
            raise kite.NeedLogin("no sign-in")
        self.asked.append((tok, interval, str(b)))
        return [[f"{d}T00:00:00+0530", 1, 2, 0.5, c, 0] for d, c in sorted(self.days.items())]              # whatever was asked for: the reading cuts it

    def get(self, path, params=None, raw=False):
        self.asked.append(path)
        if isinstance(self.live, Exception):
            raise self.live
        return {f"NSE:{k}": {"last_price": v} for k, v in (self.live or {}).items()} if isinstance(self.live, dict) else self.live


REAL = (dt.date, dt.datetime)


@pytest.fixture
def reading(tmp_path, monkeypatch):
    """The reading with a stand-in Zerodha, at any hour. reading(z, "2026-12-22 20:25") runs it at that Toronto time."""
    data = tmp_path / "india"
    monkeypatch.setattr(paths, "ensure", lambda: (data / "manifests").mkdir(parents=True, exist_ok=True))
    monkeypatch.setattr(paths, "data_dir", lambda: data)
    monkeypatch.setattr(paths, "bronze", lambda d: data / "bronze" / d)
    monkeypatch.setattr(paths, "manifest_dir", lambda: data / "manifests")
    monkeypatch.setattr(ki, "PLAN", [("day", dt.date(2026, 12, 1), list(NAMES)), ("minute", dt.date(2026, 12, 1), [N])])
    from zoneinfo import ZoneInfo

    class Go:
        dir, record = data, data / "manifests/kite_index.jsonl"

        @staticmethod
        def clock(toronto: str):
            at = REAL[1].fromisoformat(toronto).replace(tzinfo=ZoneInfo("America/Toronto"))

            class Date(REAL[0]):
                @classmethod
                def today(cls):
                    return cls(at.year, at.month, at.day)

            class Time(REAL[1]):
                @classmethod
                def now(cls, tz=None):
                    return at.astimezone(tz) if tz else at.replace(tzinfo=None)
            monkeypatch.setattr(ki.dt, "date", Date)
            monkeypatch.setattr(ki.dt, "datetime", Time)

        def __call__(self, z, toronto: str, what: str = "run", **kw):
            self.clock(toronto)
            monkeypatch.setattr(kite, "Kite", z if not isinstance(z, Zerodha) else lambda *a, **k: z)
            try:
                return getattr(ki, what)(**kw)
            finally:
                monkeypatch.setattr(ki.dt, "date", REAL[0])
                monkeypatch.setattr(ki.dt, "datetime", REAL[1])

        def rows(self):
            return [json.loads(x) for x in self.record.read_text().splitlines()] if self.record.exists() else []

        def day(self, name=N):
            df = pd.read_parquet(data / "sealed/silver/kite_index/day/day.parquet")
            return {str(d): c for d, c in df[df["index_name"] == name][["date", "close"]].itertuples(index=False)}
    return Go()


def test_the_reading_keeps_the_newest_day_it_was_given_and_zerodha_s_live_number(reading):
    z = Zerodha(live={N: 25465.20, B: 0})
    reading(z, "2026-12-22 05:20")
    day = {r["symbol"]: r for r in reading.rows() if r["interval"] == "day"}
    assert day[N]["last"] == ["2026-12-22", 25446.30] and day[N]["live"] == 25465.20
    assert "live" not in day[B]                                                 # no number is not a number
    assert z.asked.count("/quote/ohlc") == 1                                    # asked once for all of them
    assert all("last" not in r and "live" not in r for r in reading.rows() if r["interval"] == "minute")


@pytest.mark.parametrize("trouble", [RuntimeError("Kite did not answer /quote/ohlc after 5 tries"), None, {}])
def test_no_live_number_never_stops_the_reading(reading, trouble):
    out = reading(Zerodha(live=trouble), "2026-12-22 05:20")
    assert "stopped" not in out and [r["last"][1] for r in reading.rows() if r["interval"] == "day"] == [25446.30] * 3
    assert not any("live" in r for r in reading.rows())


def test_a_dead_sign_in_is_met_once_not_twice(reading):
    """Each refused question rings his phone ("Kite login needed"): the live number is asked only after Zerodha has answered."""
    z = Zerodha(live={}, dies_after=0)
    assert reading(z, "2026-12-22 20:25")["stopped"] and reading.rows() == [] and z.asked == ["refused"]


def _no_sign_in(*a, **k):
    raise kite.NeedLogin("no Kite token on disk")


def test_no_sign_in_at_all_is_said(reading):
    assert reading(_no_sign_in, "2026-12-22 20:25")["stopped"] == "no Kite token on disk"


@pytest.mark.parametrize("toronto, last", [("2026-12-22 05:20", "2026-12-22"),        # 15:50 in India: Tuesday's session is over
                                           ("2026-12-22 20:25", "2026-12-22"),        # Wednesday 06:55
                                           ("2026-12-22 23:10", "2026-12-22"),        # Wednesday 09:40: India trades
                                           ("2026-12-23 00:30", "2026-12-22"),        # Wednesday 11:00: Toronto's date has turned too
                                           ("2026-12-23 04:59", "2026-12-22"),        # one minute before the bell
                                           ("2026-12-23 05:00", "2026-12-23")])
def test_a_running_session_is_never_kept_as_a_close(reading, toronto, last):
    """The breaker's C5: the Mac slept, the evening job ran after midnight, and the price of that minute was stored as Wednesday's close."""
    z = Zerodha(days={"2026-12-21": 1.0, "2026-12-22": 2.0, "2026-12-23": 3.0}, live={N: 9.0})
    reading(z, toronto)
    assert {r["last"][0] for r in reading.rows() if r["interval"] == "day"} == {last}
    assert {q[2] for q in z.asked if isinstance(q, tuple)} == {last}


@pytest.mark.parametrize("toronto, kept", [("2026-12-22 20:25", True), ("2026-12-22 22:29", True), ("2026-12-22 22:31", False), ("2026-12-23 04:59", False), ("2026-12-23 05:20", True)])
def test_the_live_number_counts_only_while_india_is_shut(reading, toronto, kept):
    """The breaker's C5: at 23:10 the running price of the new session made an official close look "not final"."""
    reading(Zerodha(live={N: 25465.20}), toronto)
    assert any("live" in r for r in reading.rows()) is kept


def test_a_cut_line_in_the_record_does_not_stop_the_next_reading(reading):
    """The breaker's C7: every later reading crashed at the start until someone repaired the file."""
    reading(Zerodha(), "2026-12-22 05:20")
    whole = reading.record.read_text()
    reading.record.write_text(whole + whole.splitlines()[0][:70])
    reading(Zerodha({"2026-12-22": 25465.20}, live={N: 25465.20}), "2026-12-22 20:25")
    good = [x for x in reading.record.read_text().splitlines() if x.startswith("{") and x.endswith("}")]
    assert [json.loads(x)["last"][1] for x in good if '"day"' in x and N in x] == [25446.30, 25465.20]


def test_a_cut_answer_in_the_compressed_file_costs_only_itself(reading):
    """The breaker's C4: 40 bytes missing at the end of one file, as after a power cut, and every later build of the index file crashed."""
    reading(Zerodha({"2026-12-21": 25562.55, "2026-12-22": 25446.30}), "2026-12-22 05:20")
    f = reading.dir / "bronze/kite_index/day/NIFTY 50.jsonl.gz"
    first = f.stat().st_size
    reading(Zerodha({"2026-12-22": 11111.0}), "2026-12-22 20:25")
    f.write_bytes(f.read_bytes()[:-40])                                          # the second answer is cut
    assert f.stat().st_size > first
    ki.silver()
    assert reading.day() == {"2026-12-21": 25562.55, "2026-12-22": 25446.30}
    reading(Zerodha({"2026-12-22": 25465.20}), "2026-12-22 20:42")               # and a whole one after it is read
    ki.silver()
    assert reading.day() == {"2026-12-21": 25562.55, "2026-12-22": 25465.20}


def test_two_builds_at_once_both_end_well(reading):
    """The breaker's C9: the second one crashed in two of three tries, because both used the same temporary name."""
    reading(Zerodha(), "2026-12-22 05:20")
    wrong = []

    def build():
        try:
            ki.silver()
        except Exception as e:  # noqa: BLE001
            wrong.append(repr(e))
    ts = [threading.Thread(target=build) for _ in range(6)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert wrong == [] and reading.day()["2026-12-22"] == 25446.30
    assert [x.name for x in (reading.dir / "sealed/silver/kite_index/day").iterdir()] == ["day.parquet"]


def test_a_second_reading_waits_for_the_first(reading):
    """The breaker's C5: the job started at 20:41, and the scores of 20:42 read the file before the reading had ended."""
    (reading.dir / "manifests").mkdir(parents=True)
    order = []

    def first():
        with ki._alone():
            order.append("first in")
            time.sleep(0.6)
            order.append("first out")
    t = threading.Thread(target=first)
    t.start()
    time.sleep(0.15)
    with ki._alone():
        order.append("second in")
    t.join()
    assert order == ["first in", "first out", "second in"]
    with ki._alone(), pytest.raises(RuntimeError, match="still running"):
        with ki._alone(wait_s=0.1):
            pass


# ------------------------------------------------------------------------------------------------- close: the one command

def _file(data, names):
    f = data / "sealed/silver/kite_index/day/day.parquet"
    if not f.exists():
        return pd.DataFrame(columns=["index_name", "date", "open", "close"])
    df = pd.read_parquet(f)
    df["date"] = pd.to_datetime(df["date"])
    return df[df["index_name"].isin(names or NAMES)][["index_name", "date", "open", "close"]].sort_values(["index_name", "date"]).reset_index(drop=True)


@pytest.fixture
def evening(reading, monkeypatch):
    """`close` on the made-up folder, with the real file, the real record, the real rule and the exchange's calendar; only the app's builds are stand-ins."""
    import os
    from india import dayplan, marketcontext, readmodel
    built = []
    monkeypatch.setattr(tx, "index_rows", lambda names=None, since=None: _file(reading.dir, names))
    monkeypatch.setattr(readmodel, "rm_dir", lambda: reading.dir / "readmodel")
    monkeypatch.setattr(dayplan, "holidays", lambda refresh=True: {REAL[0](2026, 12, 25)})

    def make(name, target):
        def go():
            built.append(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("{}")
            t = time.time() + 5
            os.utime(target, (t, t))
        return go
    monkeypatch.setattr(marketcontext, "build", make("market summary", reading.dir / "manifests/market_context.json"))
    monkeypatch.setattr(tx, "run", make("technicals", reading.dir / "manifests/technicals.json"))
    monkeypatch.setattr(readmodel, "refresh_closes", make("read model", reading.dir / "readmodel/latest.json"))
    reading(Zerodha(TUE), "2026-12-22 05:20")
    ki.silver()
    type(reading).built = built
    return reading


TUE = {"2026-12-21": 25562.55, "2026-12-22": 25446.30}
OFF = {"2026-12-21": 25562.55, "2026-12-22": 25465.20}
LIVE = {n: 25465.20 for n in NAMES}


def test_the_evening_brings_the_official_close_to_file_and_to_the_app(evening):
    """The breaker's C2: the close was on file at 20:26 and the app gave the last trade until 21:31, because nothing built what it reads."""
    got = evening(Zerodha(OFF, live=LIVE), "2026-12-22 20:25", "close")
    assert got["official"] is True and got["closes"] == {n: ["2026-12-22", 25465.20, True] for n in NAMES}
    assert got["refreshed"] == ["market summary", "technicals", "read model"] == evening.built
    assert not any(r["interval"] == "minute" and r["fetched_at"] > "2026-12-22T12" for r in evening.rows())      # the evening asks for the daily candles alone


def test_once_official_nothing_is_asked_and_nothing_is_built_again(evening):
    evening(Zerodha(OFF, live=LIVE), "2026-12-22 20:25", "close")
    z = Zerodha(OFF, live=LIVE)
    got = evening(z, "2026-12-22 20:42", "close")
    assert got["official"] is True and z.asked == [] and got["refreshed"] == [] and "asked" not in got


def test_a_sign_in_that_comes_late_is_used_by_the_next_door(evening):
    """The breaker's C3: at 20:25 there was no sign-in, at 20:40 there was, and nobody asked again until 05:20."""
    got = evening(_no_sign_in, "2026-12-22 20:25", "close")
    assert got["official"] is False and got["why"] == "no Kite token on disk" and [v[2] for v in got["closes"].values()] == [False] * 3
    assert evening(Zerodha(OFF, live=LIVE), "2026-12-22 20:42", "close")["official"] is True


def test_what_was_read_before_the_sign_in_died_is_used_and_the_rest_is_said(evening):
    got = evening(Zerodha(OFF, live=LIVE, dies_after=2), "2026-12-22 20:25", "close")           # the Nifty, the live numbers, then nothing
    assert got["official"] is False and got["why"] == "no sign-in"
    assert {n: v[2] for n, v in got["closes"].items()} == {N: True, B: False, V: False}


def test_an_official_close_that_has_not_come_is_said(evening):
    got = evening(Zerodha(TUE, live=LIVE), "2026-12-22 20:25", "close")
    assert got["official"] is False and got["why"] == "Zerodha has not given the official close yet for NIFTY 50, NIFTY BANK, INDIA VIX"


def test_zerodha_s_trouble_is_said_and_what_it_gave_is_kept(evening):
    z = Zerodha(OFF, live=LIVE)
    whole = z.historical

    def after_one(tok, *a):
        if tok != 256265:
            raise RuntimeError("Kite did not answer /instruments after 5 tries")
        return whole(tok, *a)
    z.historical = after_one
    got = evening(z, "2026-12-22 20:25", "close")
    assert got["official"] is False and got["why"].startswith("RuntimeError: Kite did not answer") and got["closes"][N] == ["2026-12-22", 25465.20, True]


def test_a_build_for_the_app_that_fails_never_loses_the_close(evening, monkeypatch):
    from india import readmodel
    monkeypatch.setattr(readmodel, "refresh_closes", lambda: (_ for _ in ()).throw(KeyError("market")))
    got = evening(Zerodha(OFF, live=LIVE), "2026-12-22 20:25", "close")
    assert got["official"] is True and got["refreshed"][:2] == ["market summary", "technicals"] and got["refreshed"][2].startswith("read model FAILED KeyError")
    assert evening(Zerodha(OFF, live=LIVE), "2026-12-22 20:42", "close")["refreshed"][0].startswith("read model FAILED")          # tried again at the next door


@pytest.mark.parametrize("what, got, code", [("close", {"official": True}, 0), ("close", {"official": False, "why": "x"}, 1), ("run", {"windows": 3}, 0),
                                             ("run", {"stopped": "no sign-in", "windows": 1}, 1), ("silver", {"day": {}}, 0)])
def test_the_command_says_by_its_exit_whether_it_worked(monkeypatch, what, got, code):
    """The breaker's C3: a reading that stopped after the Nifty ended as a success."""
    monkeypatch.setattr(ki, what, lambda: got)
    assert ki.main([what] if what != "run" else []) == code


def test_the_midday_build_does_not_ask(monkeypatch):
    """The breaker's C11: at 12:45 in Toronto it is 23:15 in India, Zerodha never has the official close by then, and a last trade could have been locked in."""
    import inspect
    from india import nightly
    assert "official" not in inspect.getsource(nightly.run) and "close(" not in inspect.getsource(nightly._kite_index_silver)


@pytest.mark.parametrize("module, argv, first_use", [("india.forecast", ["forecast", "score"], "pathlib.Path.exists"), ("india.paper", ["paper", "run"], "india.paths.ensure")])
def test_whoever_uses_a_close_asks_for_the_official_one_first(monkeypatch, capsys, module, argv, first_use):
    """20:42 the scores, 21:30 the stock book, 22:00 the note's facts. The breaker's C14: after 20:42 nobody asked again, so a late close gave two
    numbers all night. The job runs here as launchd runs it, up to its first step."""
    import runpy
    import sys
    import warnings
    order = []

    class Enough(Exception):
        pass

    def used(*a, **k):
        order.append("used")
        raise Enough
    monkeypatch.setattr(ki, "close", lambda refresh=True: order.append("asked") or {"official": False, "why": "no sign-in"})
    monkeypatch.setattr(sys, "argv", argv)
    monkeypatch.setattr(first_use, used)
    with warnings.catch_warnings(), pytest.raises(Enough):
        warnings.simplefilter("ignore")
        runpy.run_module(module, run_name="__main__")
    assert order == ["asked", "used"] and capsys.readouterr().out == "closes: not official yet: no sign-in\n"


def test_nobody_waits_for_a_close_that_cannot_be_had(monkeypatch):
    monkeypatch.setattr(ki, "close", lambda refresh=True: (_ for _ in ()).throw(RuntimeError("another reading of the index is still running")))
    assert tx.official_first().startswith("could not be read: RuntimeError")          # and they go on
    monkeypatch.setattr(ki, "close", lambda refresh=True: {"official": True})
    assert tx.official_first() == "official"


def test_the_note_s_facts_ask_first_too(monkeypatch, capsys):
    from india import dayplan, morningview as mv
    order = []
    monkeypatch.setattr(dayplan, "holidays", lambda refresh=True: set())
    monkeypatch.setattr(dayplan, "own_morning", lambda: "2026-12-23")
    monkeypatch.setattr(ki, "close", lambda refresh=True: order.append("close") or {"official": True})
    monkeypatch.setattr(mv, "build", lambda s=None: order.append("build") or {"lines": {"headline": "x"}})
    assert mv.main(["build"]) == 0 and order == ["close", "build"]
    order.clear()
    monkeypatch.setattr(dayplan, "own_morning", lambda: None)                   # a holiday or a weekend: nothing is built and nothing is asked
    mv.main(["build"])
    assert order == []


# ------------------------------------------------------------------------------------------------- the breaker's second round

def test_a_day_that_is_missing_on_file_is_asked_for(evening):
    """C10: the 05:20 reading of the day had failed, so the newest close on file was yesterday's official one, and the whole evening called that "official"."""
    f = evening.dir / "bronze/kite_index/day"
    for n in NAMES:
        (f / f"{n}.jsonl.gz").unlink()
    evening.record.unlink()
    evening(Zerodha({"2026-12-18": 25728.55, "2026-12-21": 25562.55}, live={n: 25562.55 for n in NAMES}), "2026-12-21 20:25")
    ki.silver()
    assert [v["date"] for v in tx.latest_index(list(NAMES)).values()] == ["2026-12-21"] * 3
    got = evening(_no_sign_in, "2026-12-22 20:25", "close")
    assert got["official"] is False and got["closes"][N] == ["2026-12-21", 25562.55, True] and got["why"] == "no Kite token on disk"
    got = evening(Zerodha({"2026-12-21": 25562.55}), "2026-12-22 20:30", "close")
    assert got["official"] is False and got["why"] == "no close of 2026-12-22 on file for NIFTY 50, NIFTY BANK, INDIA VIX"
    got = evening(Zerodha(OFF, live=LIVE), "2026-12-22 20:42", "close")
    assert got["official"] is True and got["closes"][N] == ["2026-12-22", 25465.20, True]


def test_one_index_missing_on_file_is_asked_for(evening):
    """Gap 1 of the second report."""
    (evening.dir / "bronze/kite_index/day/INDIA VIX.jsonl.gz").unlink()
    evening.record.write_text("\n".join(x for x in evening.record.read_text().splitlines() if V not in x) + "\n")
    ki.silver()
    got = evening(Zerodha(OFF, live=LIVE), "2026-12-22 20:25", "close")
    assert got["official"] is True and set(got["closes"]) == set(NAMES)


@pytest.mark.parametrize("toronto, day", [("2026-12-24 20:25", "2026-12-24"), ("2026-12-25 20:25", "2026-12-24"), ("2026-12-26 20:25", "2026-12-24"), ("2026-12-27 20:25", "2026-12-24"),
                                          ("2026-12-28 04:59", "2026-12-24"), ("2026-12-28 05:01", "2026-12-28"), ("2026-12-28 20:25", "2026-12-28")])
def test_the_last_session_follows_the_exchange_s_calendar(evening, toronto, day):
    evening.clock(toronto)
    try:
        assert ki._last_session(ki._now()) == day
    finally:
        ki.dt.date, ki.dt.datetime = REAL


def test_on_a_holiday_and_over_a_weekend_nothing_is_missing_and_nothing_is_asked(evening):
    thu = {"2026-12-23": 25500.0, "2026-12-24": 25543.67}
    evening(Zerodha({**thu, "2026-12-24": 25500.55}), "2026-12-24 05:20")
    ki.silver()
    assert evening(Zerodha(thu, live={n: 25543.67 for n in NAMES}), "2026-12-24 20:25", "close")["official"] is True
    for t in ("2026-12-25 20:25", "2026-12-26 20:25", "2026-12-27 20:25", "2026-12-27 21:30"):
        z = Zerodha(thu, live={n: 25543.67 for n in NAMES})
        got = evening(z, t, "close")
        assert got["official"] is True and z.asked == [], t


@pytest.mark.parametrize("trouble", [None, ValueError("Unterminated string"), KeyError("tradingDate"), OSError("gone"), AttributeError("no list")])
def test_without_the_holiday_list_the_newest_day_on_file_is_taken_and_it_is_said(evening, monkeypatch, trouble):
    """The breaker's C18: without the list a missing session could not be seen, and nobody said so; a list cut short stopped the step altogether."""
    from india import dayplan

    def holidays(refresh=True):
        if trouble:
            raise trouble
        return set()
    monkeypatch.setattr(dayplan, "holidays", holidays)
    got = evening(Zerodha(OFF, live=LIVE), "2026-12-22 20:25", "close")
    assert got["official"] is True and got["calendar"] == "the exchange's holiday list could not be read: a session with no close at all would not be seen"
    assert evening(Zerodha(OFF, live=LIVE), "2026-12-25 20:25", "close")["official"] is True          # no false alarm on Christmas


def test_one_index_that_always_fails_costs_nobody_else_anything(evening, monkeypatch):
    """The breaker's C18: one of the 45 other indices gave an error every time, the ones after it were not read, and every door said "not official yet"."""
    monkeypatch.setattr(ki, "PLAN", [("day", REAL[0](2026, 12, 1), [*NAMES, "NIFTY MEDIA", "NIFTY 500"])])
    more = "\nNIFTY MEDIA,263945,INDICES\nNIFTY 500,268041,INDICES\n"

    class Bad(Zerodha):
        broken = ()

        def instruments(self, exchange=None):
            return super().instruments().rstrip("\n") + more

        def historical(self, tok, interval, a, b):
            if tok in self.broken:
                self.asked.append(("failed", tok))
                raise RuntimeError("Kite did not answer /instruments/historical after 5 tries")
            return super().historical(tok, interval, a, b)
    (evening.dir / "bronze/kite_instruments/NSE_20261222.csv").unlink()
    evening(Bad(TUE), "2026-12-22 05:20")
    ki.silver()
    z = Bad(OFF, live=LIVE)
    z.broken = (263945,)
    got = evening(z, "2026-12-22 20:25", "close")
    assert got["official"] is True and got["left"] == ["NIFTY MEDIA"] and "NIFTY MEDIA" in got["why"] and evening.day("NIFTY 500")["2026-12-22"] == 25465.20
    monkeypatch.setattr(ki, "close", lambda: got)
    assert ki.main(["close"]) == 0                                              # the evening's job did its work, and its log names the index
    assert tx.official_first() == "official (not read again: NIFTY MEDIA)"
    monkeypatch.undo()


def test_two_dead_neighbours_do_not_stop_the_reading(reading, monkeypatch):
    """The breaker's C20: Zerodha answers at once that it does not know these two. That is not the trouble that two failures in a row stand for."""
    import requests
    names = [*NAMES, "DEAD ONE", "DEAD TWO", "DEAD THREE", "GOOD ONE"]
    monkeypatch.setattr(ki, "PLAN", [("day", dt.date(2026, 12, 1), names)])

    class Dead(Zerodha):
        status = 400

        def instruments(self, exchange=None):
            return "tradingsymbol,instrument_token,segment\n" + "".join(f"{n},{i + 1},INDICES\n" for i, n in enumerate(names))

        def historical(self, tok, interval, a, b):
            if tok in (4, 5, 6):
                r = requests.Response()
                r.status_code = self.status
                raise requests.HTTPError("invalid token", response=r)
            return super().historical(tok, interval, a, b)
    got = reading(Dead(), "2026-12-22 05:20")
    assert got["failed"] == ["DEAD ONE", "DEAD TWO", "DEAD THREE"] and "GOOD ONE" in {r["symbol"] for r in reading.rows()}
    monkeypatch.setattr(Dead, "status", 503)                                    # its own trouble: two in a row are enough
    with pytest.raises(requests.HTTPError):
        reading(Dead(), "2026-12-22 05:30")


def test_two_bad_indices_far_apart_are_no_trouble_of_zerodha_s(reading, monkeypatch):
    names = [*NAMES, "BAD ONE", "GOOD ONE", "BAD TWO", "GOOD TWO"]
    monkeypatch.setattr(ki, "PLAN", [("day", dt.date(2026, 12, 1), names)])

    class Two(Zerodha):
        def instruments(self, exchange=None):
            return "tradingsymbol,instrument_token,segment\n" + "".join(f"{n},{i + 1},INDICES\n" for i, n in enumerate(names))

        def historical(self, tok, interval, a, b):
            if tok in (4, 6):
                raise RuntimeError("no such index")
            return super().historical(tok, interval, a, b)
    got = reading(Two(), "2026-12-22 05:20")
    assert got["failed"] == ["BAD ONE", "BAD TWO"] and {r["symbol"] for r in reading.rows()} == set(names) - {"BAD ONE", "BAD TWO"}
    monkeypatch.setattr(ki, "run", lambda: got)
    assert ki.main([]) == 1                                                     # the afternoon's job says it


def test_when_zerodha_fails_twice_in_a_row_nobody_waits_for_the_other_fifty(evening, monkeypatch):
    """Each call that gets no answer takes up to four minutes. Two in a row are Zerodha's trouble, not an index's."""
    names = [*NAMES, *[f"NIFTY {i}" for i in range(20)]]
    monkeypatch.setattr(ki, "PLAN", [("day", REAL[0](2026, 12, 1), names)])
    tried = []

    class Down(Zerodha):
        def instruments(self, exchange=None):
            return "tradingsymbol,instrument_token,segment\n" + "".join(f"{n},{i + 1},INDICES\n" for i, n in enumerate(names))

        def historical(self, tok, interval, a, b):
            tried.append(tok)
            raise RuntimeError("Kite did not answer")
    (evening.dir / "bronze/kite_instruments/NSE_20261222.csv").unlink()
    got = evening(Down(), "2026-12-22 20:25", "close")
    assert tried == [1, 2] and got["official"] is False and got["why"].startswith("RuntimeError: Kite did not answer")


def test_the_other_indices_are_read_again_too_and_only_what_is_left(evening, monkeypatch):
    """The stock book reads the Nifty 500 and others. The sign-in died after the fear gauge, the three were official, and nobody asked for the rest again."""
    monkeypatch.setattr(ki, "PLAN", [("day", REAL[0](2026, 12, 1), [*NAMES, "NIFTY 500", "NIFTY 100", "NEVER SEEN"])])
    more = "\nNIFTY 500,268041,INDICES\nNIFTY 100,260617,INDICES\nNEVER SEEN,1,INDICES\n"
    z = Zerodha(TUE)
    monkeypatch.setattr(Zerodha, "instruments", lambda self, e=None, base=z.instruments(): base.rstrip("\n") + more)
    (evening.dir / "bronze/kite_instruments/NSE_20261222.csv").unlink()
    evening(z, "2026-12-22 05:20")
    evening.record.write_text("\n".join(x for x in evening.record.read_text().splitlines() if "NEVER SEEN" not in x) + "\n")
    ki.silver()
    got = evening(Zerodha(OFF, live=LIVE, dies_after=5), "2026-12-22 20:25", "close")            # the three, the live numbers, the Nifty 500; then nothing
    assert got["official"] is True and got["why"] == "no sign-in" and all(v[2] for v in got["closes"].values()) and got["left"] == ["NIFTY 100"]
    with monkeypatch.context() as m:
        m.setattr(ki, "close", lambda: got)
        assert ki.main(["close"]) == 1                                          # a sign-in that died is said by the job; the next door finishes it
    z = Zerodha(OFF, live=LIVE)
    got = evening(z, "2026-12-22 20:42", "close")
    assert got["official"] is True and [q[0] for q in z.asked if isinstance(q, tuple)] == [260617]


def test_a_name_that_is_gone_is_not_waited_for(evening, monkeypatch):
    """An index NSE renamed or stopped: it was read in November and Zerodha knows it no more. It must not make every evening a failure."""
    monkeypatch.setattr(ki, "PLAN", [("day", REAL[0](2026, 12, 1), [*NAMES, "OLD NAME", "LAST WEEK"])])
    for name, at in (("OLD NAME", "2026-11-27T10:20:00+00:00"), ("LAST WEEK", "2026-12-18T10:20:00+00:00")):
        ki._add_line(evening.record, {"symbol": name, "interval": "day", "start": "2026-12-01", "fetched_at": at, "n": 5, "status": "ok"})
    assert ki._left("2026-12-22") == ["LAST WEEK"]
    ki._add_line(evening.record, {"symbol": "LAST WEEK", "interval": "day", "start": "2026-12-01", "fetched_at": "2026-12-23T01:24:00+00:00", "status": "refused"})
    assert ki._left("2026-12-22") == ["LAST WEEK"]                              # refused is not read
    ki._add_line(evening.record, {"symbol": "LAST WEEK", "interval": "day", "start": "2026-12-01", "fetched_at": "2026-12-23T01:25:00+00:00", "n": 0, "status": "ok"})
    assert ki._left("2026-12-22") == []                                         # asked, whatever it answered


def test_a_damaged_day_file_is_built_again(evening):
    """C15: the step stopped before it could repair the file it was asked to build."""
    (evening.dir / "sealed/silver/kite_index/day/day.parquet").write_bytes(b"PAR1 half")
    got = evening(Zerodha(OFF, live=LIVE), "2026-12-22 20:25", "close")
    assert got["official"] is True and evening.day()["2026-12-22"] == 25465.20


def test_a_failed_build_for_the_app_is_no_silent_success(monkeypatch):
    """C15: only the log said that the app had not been given the close."""
    monkeypatch.setattr(ki, "close", lambda: {"official": True, "refreshed": ["technicals", "read model FAILED KeyError: 'market'"]})
    assert ki.main(["close"]) == 1
    monkeypatch.setattr(ki, "close", lambda: {"official": True, "refreshed": ["technicals", "read model"]})
    assert ki.main(["close"]) == 0


def test_only_what_the_close_changes_is_built_again_in_the_read_model(tmp_path, monkeypatch):
    """C12: a whole build at 20:26 looked for the replay check of a job that was still running, and called it lost until 21:31."""
    from india import marketcontext, readmodel
    monkeypatch.setattr(readmodel, "rm_dir", lambda: tmp_path)
    before = {"built_at": "2026-12-22T18:05:00+00:00", "data_through": "2026-12-21", "market": {"status": "ok", "newer_closes": {N: {"close": 25446.30}}},
              "jobs": {"status": "ok", "words": "every job ran"}, "stock_book": {"status": "ok"}, "technicals": {"old": 1}, "market_context": {"old": 1}, "brief": ["old"]}
    (tmp_path / "latest.json").write_text(json.dumps(before))
    monkeypatch.setattr(readmodel, "market", lambda day: {"status": "ok", "day": day, "newer_closes": {N: {"close": 25465.20}}})
    monkeypatch.setattr(readmodel, "brief", lambda rm: ["new, on " + str(rm["market"]["newer_closes"][N]["close"])])
    monkeypatch.setattr(tx, "section", lambda refresh=True: {"new": 1, "refresh": refresh})
    monkeypatch.setattr(marketcontext, "section", lambda: {"new": 1})
    monkeypatch.setattr(readmodel, "jobs", lambda: (_ for _ in ()).throw(AssertionError("the jobs are not looked at here")))
    monkeypatch.setattr(readmodel, "build", lambda day=None: (_ for _ in ()).throw(AssertionError("no whole build")))
    seen = []
    whole = paths.put_whole
    monkeypatch.setattr(paths, "put_whole", lambda target, text: seen.append(target.name) or whole(target, text))
    readmodel.refresh_closes()
    assert seen == ["2026-12-21.json", "latest.json"]                           # each in one move: the app may be reading
    got = json.loads((tmp_path / "latest.json").read_text())
    assert got["market"]["newer_closes"][N]["close"] == 25465.20 and got["technicals"] == {"new": 1, "refresh": False} and got["market_context"] == {"new": 1}
    assert got["brief"] == ["new, on 25465.2"] and got["jobs"] == before["jobs"] and got["built_at"] == before["built_at"] and got["closes_at"]
    assert json.loads((tmp_path / "2026-12-21.json").read_text()) == got and sorted(x.name for x in tmp_path.glob("[!.]*")) == ["2026-12-21.json", "latest.json"]


def test_a_whole_build_that_ends_meanwhile_is_not_undone(tmp_path, monkeypatch):
    """The breaker's C18: a Mac that wakes late runs two jobs at once. The small rebuild had read Monday's read model, the whole build put Tuesday's in its place,
    and Monday's was written back over it: the app was a day behind until the next build. And the other way round: a whole build that began before the
    official close came must not end with the last trade."""
    from india import marketcontext, readmodel
    latest = tmp_path / "latest.json"
    monkeypatch.setattr(readmodel, "rm_dir", lambda: tmp_path)
    monkeypatch.setattr(readmodel, "market", lambda day: {"status": "ok", "day": day})
    monkeypatch.setattr(readmodel, "brief", lambda rm: [rm["data_through"]])
    monkeypatch.setattr(tx, "section", lambda refresh=True: {})
    latest.write_text(json.dumps({"data_through": "2026-12-21", "market": {}}))
    order = []

    def whole():
        with readmodel._writing():
            order.append("whole")
            latest.write_text(json.dumps({"data_through": "2026-12-22", "market": {}}))
    t = threading.Thread(target=whole)

    def slow():
        t.start()                                                               # the whole build ends just now
        time.sleep(0.5)
        order.append("small")
        return {}
    monkeypatch.setattr(marketcontext, "section", slow)
    readmodel.refresh_closes()
    t.join()
    assert order == ["small", "whole"] and json.loads(latest.read_text())["data_through"] == "2026-12-22"


def test_a_whole_build_that_began_before_the_official_close_takes_it_along(tmp_path, monkeypatch):
    import inspect
    from india import marketcontext, readmodel
    monkeypatch.setattr(readmodel, "rm_dir", lambda: tmp_path)
    day = tmp_path / "day.parquet"
    monkeypatch.setattr(ki, "_day_file", lambda: day)
    monkeypatch.setattr(readmodel, "market", lambda d: {"now": "official"})
    monkeypatch.setattr(readmodel, "brief", lambda rm: [rm["market"]["now"]])
    monkeypatch.setattr(tx, "section", lambda refresh=True: {"now": "official"})
    monkeypatch.setattr(marketcontext, "section", lambda: {"now": "official"})
    rm = {"data_through": "2026-12-22", "market": {"now": "last trade"}, "technicals": {}, "market_context": {}, "brief": ["last trade"]}
    began = time.time()
    readmodel._put(dict(rm), began)                                             # nothing came meanwhile: as it was built
    assert json.loads((tmp_path / "latest.json").read_text())["brief"] == ["last trade"]
    day.write_text("x")
    readmodel._put(dict(rm), began - 60)
    got = json.loads((tmp_path / "latest.json").read_text())
    assert got["market"] == {"now": "official"} and got["brief"] == ["official"]
    assert "_put(rm, began)" in inspect.getsource(readmodel.build)


@pytest.mark.parametrize("on_file", [None, "", "{}", "[1]", '{"built_at": "x"'])
def test_with_no_read_model_on_file_it_is_built_whole(tmp_path, monkeypatch, on_file):
    from india import readmodel
    monkeypatch.setattr(readmodel, "rm_dir", lambda: tmp_path)
    if on_file is not None:
        (tmp_path / "latest.json").write_text(on_file)
    monkeypatch.setattr(readmodel, "build", lambda day=None: {"whole": True})
    assert readmodel.refresh_closes() == {"whole": True}


def test_the_chart_page_s_words_say_that_a_close_is_not_final(lake, monkeypatch):
    """C13: the chart page takes its words from the records, and they had no mark, before or after Saturday's restart."""
    days = [str(REAL[0](2026, 9, 1) + dt.timedelta(days=k)) for k in range(112)]          # to 21 Dec
    base = {d: 25000.0 + 7 * k for k, d in enumerate(days)}
    lake.ask(ist("2026-12-22", "15:50"), {N: {**base, "2026-12-22": 25446.30}, B: {**base, "2026-12-22": 25446.30}})
    lake.ask(ist("2026-12-23", "06:55"), {B: {"2026-12-22": 25465.20}}, live={B: 25465.20})
    monkeypatch.setattr(tx, "INDICES", [N, B])
    monkeypatch.setattr(tx, "names_to_follow", lambda: {"holdings": [], "picks": [], "picks_day": None})
    monkeypatch.setattr(tx, "history_crosses", lambda ix: [p.update(words=tx.words(p)) for p in ix.values()])
    p = tx.run()["indices"]
    assert p[N]["provisional"] is True and p[B]["provisional"] is False
    assert f"NIFTY 50 closed at 25,446.30 on Tue 22 Dec (" in p[N]["words"] and f", {tx.NOT_FINAL}): " in p[N]["words"]
    assert "final" not in p[B]["words"] and "25,465.20" in p[B]["words"]
    got = tx.section(refresh=False)["indices"]                                  # what the app, the voice and the connector are given
    assert [got[n]["provisional"] for n in (N, B)] == [True, False] and got[N]["words"] == p[N]["words"]
    # also when the dates of the old crosses can't be read, and the words of the panel stand as they were first made
    monkeypatch.setattr(tx, "history_crosses", lambda ix: (_ for _ in ()).throw(KeyError("x")))
    assert f", {tx.NOT_FINAL}): " in tx.run()["indices"][N]["words"]


# ------------------------------------------------------------------------------------------------- the mark on its way to the readers

def test_the_read_model_carries_the_mark_after_the_stock_book_s_run(lake, monkeypatch):
    """The breaker's C3 and gap 3: once the stock book had run, the read model called the last trade "close_final" and no test noticed."""
    from india import readmodel, sealed
    df = pd.DataFrame({"index_name": N, "date": pd.to_datetime(["2026-12-21", "2026-12-22"]), "close": [25562.55, 25446.30]})
    monkeypatch.setattr(sealed, "read_index", lambda purpose, since, names: df)
    lake.ask(ist("2026-12-22", "15:50"), {N: {"2026-12-21": 25562.55, "2026-12-22": 25446.30}})
    assert readmodel.final_close("2026-12-22", 25446.30) == {"close": 25446.30, "revised": None, "final": False}
    assert readmodel.final_close("2026-12-21", 25562.55)["final"] is True       # Tuesday's reading brought Monday's close again
    nc = readmodel.newer_closes("2026-12-21")
    assert nc[N]["provisional"] is True and "not final yet" in nc["words"]
    lake.ask(ist("2026-12-23", "06:55"), {N: {"2026-12-22": 25446.30}}, live={N: 25446.30})
    assert readmodel.final_close("2026-12-22", 25446.30)["final"] is True


def test_the_read_model_s_market_part_says_whether_its_close_is_final(tmp_path, monkeypatch):
    """The breaker removed the mark from the read model, and all 135 tests stayed green."""
    from india import readmodel
    monkeypatch.setattr(readmodel.paths, "data_dir", lambda: tmp_path)
    (tmp_path / "paper/decisions").mkdir(parents=True)
    (tmp_path / "paper/decisions/2026-12-22.json").write_text(json.dumps({"data_through": "2026-12-22", "context": {
        "nifty_close": 25446.30, "nifty_vs_sma50": 0.03, "nifty_vs_sma200": 0.06, "vix_close": 13.33, "vix_vs_sma50": -0.1, "breadth200_liq": 0.6, "breadth50_liq": 0.5}}))
    monkeypatch.setattr(readmodel, "newer_closes", lambda day: {})
    for final in (False, True):
        monkeypatch.setattr(readmodel, "final_close", lambda day, dec, final=final: {"close": dec, "revised": None, "final": final})
        got = readmodel.market("2026-12-22")
        assert got["status"] == "ok" and got["close_final"] == 25446.30 and got["close_not_final"] is (not final)


def test_the_words_of_the_read_model_say_it_too():
    from india import readmodel
    rm = {k: {} for k in ("call", "stock_book", "decisions_today", "sp1")} | {"learning": {}, "missing": [],
          "market": {"status": "ok", "data_through": "2026-12-22", "close_final": 25446.30, "close_not_final": True, "words": "above both averages"}}
    assert readmodel.brief(rm)[0] == f"Through 2026-12-22: Nifty 25,446 ({tx.NOT_FINAL}). above both averages."
    rm["market"]["close_not_final"] = False
    assert readmodel.brief(rm)[0] == "Through 2026-12-22: Nifty 25,446. above both averages."


@pytest.mark.parametrize("line_s, still", [(25446.30, True), (25465.20, False)])
def test_the_options_line_s_number_proves_the_close_only_when_it_moved(line_s, still):
    """The breaker's C6: the line had read the same last trade at 21:00, and the note dropped the mark because the line's number was called official."""
    from india import morningview as mv
    out = {"india": {"Nifty": {"date": "2026-12-22", "close": 25446.30, "d1": -0.0045, "vs_sma50": 0.03, "vs_sma200": 0.06, "provisional": True}}}
    mv.day_candle(out, "2026-12-23", read=lambda s: ({"NIFTY": {"prev_close": line_s, "prev_date": "2026-12-22"}}, "2026-12-23T07:31:08+05:30"))
    assert out["india"]["Nifty"]["close"] == line_s and out["india"]["Nifty"]["provisional"] is still
