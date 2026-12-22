"""Flag 329 (pre-live T11, 29 Nov 2026; Madhav's yes in chat): India's paper record and the catalog reach the private R2 bucket."""
import shutil
import time

import duckdb

from india import r2sync


class FakeR2:
    def __init__(self, keep):
        self.up, self.keep = [], keep

    def upload_file(self, path, bucket, key):
        assert bucket == r2sync.BUCKET
        dst = self.keep / f"up{len(self.up)}.duckdb"
        shutil.copy(path, dst)
        self.up.append((key, dst))


def test_the_paper_record_is_among_the_parts():
    for part in ("paper", "readmodel", "reports", "ask", "ask_exam", "bronze/kite_depth", "bronze/kite_1m_fo", "bronze/ledger", "gold/teachers"):
        assert part in r2sync.PARTS
    assert {"silver", "sealed/silver", "manifests"} <= set(r2sync.PARTS)


def test_catalog_snapshot_uploads_a_whole_copy_then_waits_for_a_change(tmp_path):
    src = tmp_path / "india.duckdb"
    con = duckdb.connect(str(src))
    con.execute("create table test_ledger as select range as a from range(5)")
    con.close()
    c = FakeR2(tmp_path)
    assert r2sync.catalog_snapshot(c, {}, src).startswith("uploaded")
    key, copy = c.up[0]
    assert key == r2sync.CATALOG_KEY
    assert duckdb.connect(str(copy), read_only=True).execute("select count(*) from test_ledger").fetchone()[0] == 5
    have = {r2sync.CATALOG_KEY: (1, time.time() + 60)}
    assert r2sync.catalog_snapshot(c, have, src) == "unchanged since its upload"
    assert len(c.up) == 1


def test_a_catalog_that_cannot_be_read_is_skipped_not_a_failure(tmp_path):
    src = tmp_path / "india.duckdb"
    src.write_bytes(b"not a database")
    c = FakeR2(tmp_path)
    assert r2sync.catalog_snapshot(c, {}, src).startswith("skipped tonight")
    assert c.up == []
    assert r2sync.catalog_snapshot(c, {}, tmp_path / "none.duckdb") == "no catalog"
