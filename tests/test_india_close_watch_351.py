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


def test_the_file_s_own_date_no_longer_decides():
    """22 Dec 2026 (flag 550): this rule of 8 Dec was the fault. The nightly writes the file again at 02:30 without asking Zerodha, and a last trade
    looked final from then on. technicals.is_final decides now, from Zerodha's own answers (tests/test_close_read_again_550.py)."""
    assert not hasattr(tx, "provisional_day")


def test_a_close_changed_between_two_reads_is_recorded_and_named(tmp_path):
    p = tmp_path / "watch.json"
    t1 = dt.datetime(2026, 12, 8, 3, 0, tzinfo=dt.timezone.utc)
    assert tx.watch_closes(_rows(25846.0), now=t1, path=p) == []               # first read: nothing to compare
    t2 = dt.datetime(2026, 12, 9, 3, 0, tzinfo=dt.timezone.utc)
    found = tx.watch_closes(_rows(25921.0), now=t2, path=p)                     # Kite revised Monday's close
    assert [(f["index"], f["date"], f["was"], f["now"]) for f in found] == [("NIFTY 50", "2026-12-07", 25846.0, 25921.0)]
    assert tx.watch_closes(_rows(25921.0), now=t2, path=p) == []                # the same read again finds nothing new
    # 22 Dec (flag 550): it is named as Zerodha's correction only when the first number had been official; until then it was the day's last trade
    assert tx.close_changes(now=t2, path=p) == []
    (tmp_path / "kite_index.jsonl").write_text(json.dumps({"symbol": "NIFTY 50", "interval": "day", "fetched_at": "2026-12-08T01:25:00+00:00", "n": 3, "status": "ok",
                                                           "last": ["2026-12-07", 25846.0], "live": 25846.0}) + "\n")
    ch = tx.close_changes(now=t2, path=p)
    assert len(ch) == 1 and ch[0]["words"] == "Zerodha revised Nifty's close of Mon 7 Dec from 25,846.00 to 25,921.00 after it was first read."
    assert tx.close_changes(now=t2 + dt.timedelta(days=6), path=p) == []        # old changes leave the morning view
    rec = json.loads(p.read_text())
    assert rec["closes"]["NIFTY 50"]["2026-12-07"] == 25921.0 and rec["flag"] == 351


def test_no_record_means_no_changes(tmp_path):
    assert tx.close_changes(path=tmp_path / "none.json") == []


def test_the_morning_view_says_provisional_and_names_a_change():
    import inspect
    from india import marketcontext, morningview
    src = inspect.getsource(morningview)
    assert "NOT_FINAL" in src and "NOT_FINAL" in inspect.getsource(marketcontext)          # 22 Dec (flag 550): one set of words, kept in one place
    assert tx.NOT_FINAL == "not final yet: the day's last trade, before Zerodha's official close"
    assert "close_changes" in src
