"""Flag 550 (22 Dec 2026), the hard case written before the code: the evening reading writes the index files at 20:26 Toronto, and the evening run starts
reading them at 20:42. A Mac that wakes late starts both at once. A reader must find the old file or the new one, whole, never half of one."""
from __future__ import annotations

import gzip
import json

import pandas as pd
import pyarrow.parquet as pq
import pytest

from india import kite_index, paths


@pytest.fixture
def lake(tmp_path, monkeypatch):
    data = tmp_path / "india"
    monkeypatch.setattr(paths, "data_dir", lambda: data)
    monkeypatch.setattr(paths, "bronze", lambda d: data / "bronze" / d)
    for interval, ts in (("day", "2026-12-21T00:00:00+0530"), ("5minute", "2026-12-21T09:15:00+0530"), ("minute", "2026-12-21T09:15:00+0530")):
        p = data / "bronze/kite_index" / interval / "NIFTY 50.jsonl.gz"
        p.parent.mkdir(parents=True)
        with gzip.open(p, "at") as gz:
            gz.write(json.dumps({"symbol": "NIFTY 50", "candles": [[ts, 1.0, 2.0, 0.5, 25553.70, 0]]}) + "\n")
    return data


def _again(data, close):
    with gzip.open(data / "bronze/kite_index/day/NIFTY 50.jsonl.gz", "at") as gz:
        gz.write(json.dumps({"symbol": "NIFTY 50", "candles": [["2026-12-21T00:00:00+0530", 1.0, 2.0, 0.5, close, 0]]}) + "\n")


def test_the_later_reading_wins_and_a_second_run_changes_nothing(lake):
    kite_index.silver()
    f = lake / "sealed/silver/kite_index/day/day.parquet"
    assert pd.read_parquet(f)["close"].tolist() == [25553.70]
    _again(lake, 25562.55)
    kite_index.silver()
    once = pd.read_parquet(f)
    kite_index.silver()
    assert once["close"].tolist() == [25562.55] and pd.read_parquet(f).equals(once)
    assert [p.name for p in f.parent.iterdir()] == ["day.parquet"]                      # nothing is left beside it


def test_a_write_that_dies_halfway_leaves_the_old_file_whole(lake, monkeypatch):
    kite_index.silver()
    f = lake / "sealed/silver/kite_index/day/day.parquet"
    before = f.read_bytes()
    _again(lake, 25562.55)
    real = pq.write_table

    def dies(table, where, *a, **k):
        real(table, where, *a, **k)
        whole = open(where, "rb").read()
        with open(where, "wb") as fh:
            fh.write(whole[: len(whole) // 2])                                          # half a file, then the power goes
        raise OSError("No space left on device")
    monkeypatch.setattr(pq, "write_table", dies)
    with pytest.raises(OSError):
        kite_index.silver()
    assert f.read_bytes() == before and pd.read_parquet(f)["close"].tolist() == [25553.70]


def test_a_text_file_is_put_in_its_place_in_one_move(tmp_path, monkeypatch):
    """The read model, the technicals and the market summary: two jobs that woke late can build them while the app reads (the breaker's third suspicion)."""
    f = tmp_path / "latest.json"
    paths.put_whole(f, '{"a": 1}')
    was = f.stat().st_ino
    paths.put_whole(f, '{"a": 2}')
    assert f.read_text() == '{"a": 2}' and f.stat().st_ino != was and [x.name for x in tmp_path.iterdir()] == ["latest.json"]
    real = paths.Path.write_text

    def full(self, text, *a, **k):                                              # the disk is full halfway
        real(self, text[: len(text) // 2])
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(paths.Path, "write_text", full)
    with pytest.raises(OSError):
        paths.put_whole(f, '{"a": 3}')
    assert f.read_text() == '{"a": 2}' and [x.name for x in tmp_path.iterdir()] == ["latest.json"]


def test_the_files_the_app_reads_are_written_that_way():
    import inspect
    from india import marketcontext, readmodel, technicals
    for fn in (marketcontext.build, technicals.run, technicals.watch_closes, readmodel._keep):
        src = inspect.getsource(fn)
        assert "paths.put_whole(" in src and ".write_text(" not in src, fn.__qualname__
