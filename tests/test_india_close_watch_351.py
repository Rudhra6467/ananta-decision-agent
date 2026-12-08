"""Flag 351 (8 Dec 2026): the 15:50 IST index fetch can hold a provisional close (Kite raised 30 Nov's Nifty close from 25,971.55 to 26,150.55,
and 7 Dec's from 25,846 to 25,921, after the morning note had said the first figure). The readers mark a close fetched the same afternoon as
provisional, and a close that changed between two reads is recorded and named in the morning view."""
from __future__ import annotations

import datetime as dt
import json

import pandas as pd

from india import technicals as tx

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def _rows(nifty_7dec: float) -> pd.DataFrame:
    return pd.DataFrame({"index_name": ["NIFTY 50"] * 3 + ["NIFTY BANK"] * 3,
                         "date": pd.to_datetime(["2026-12-04", "2026-12-07", "2026-12-08"] * 2),
                         "open": [1.0] * 6,
                         "close": [26186.45, nifty_7dec, 25960.55, 64118.75, 64265.60, 64164.00]})


def test_the_day_the_file_was_written_is_the_provisional_day():
    written = dt.datetime(2026, 12, 8, 15, 50, 57, tzinfo=IST).timestamp()      # the 15:50 IST fetch of Tue 8 Dec
    assert tx.provisional_day(written) == "2026-12-08"
    late = dt.datetime(2026, 12, 9, 15, 50, tzinfo=IST).timestamp()            # the next day's fetch rewrote it: 8 Dec is final
    assert tx.provisional_day(late) == "2026-12-09"


def test_a_close_changed_between_two_reads_is_recorded_and_named(tmp_path):
    p = tmp_path / "watch.json"
    t1 = dt.datetime(2026, 12, 8, 3, 0, tzinfo=dt.timezone.utc)
    assert tx.watch_closes(_rows(25846.0), now=t1, path=p) == []               # first read: nothing to compare
    t2 = dt.datetime(2026, 12, 9, 3, 0, tzinfo=dt.timezone.utc)
    found = tx.watch_closes(_rows(25921.0), now=t2, path=p)                     # Kite revised Monday's close
    assert [(f["index"], f["date"], f["was"], f["now"]) for f in found] == [("NIFTY 50", "2026-12-07", 25846.0, 25921.0)]
    assert tx.watch_closes(_rows(25921.0), now=t2, path=p) == []                # the same read again finds nothing new
    ch = tx.close_changes(now=t2, path=p)
    assert len(ch) == 1 and ch[0]["words"] == "Zerodha revised Nifty's close of Mon 7 Dec from 25,846.00 to 25,921.00 after it was first read."
    assert tx.close_changes(now=t2 + dt.timedelta(days=6), path=p) == []        # old changes leave the morning view
    rec = json.loads(p.read_text())
    assert rec["closes"]["NIFTY 50"]["2026-12-07"] == 25921.0 and rec["flag"] == 351


def test_no_record_means_no_changes(tmp_path):
    assert tx.close_changes(path=tmp_path / "none.json") == []


def test_the_morning_view_says_provisional_and_names_a_change():
    import inspect
    from india import morningview
    src = inspect.getsource(morningview)
    assert "provisional: fetched the same afternoon, Zerodha can still revise it" in src
    assert "close_changes" in src
