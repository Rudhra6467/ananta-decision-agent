"""14 Dec 2026 (morning review): a file first written in the last half hour (after the sync) is 'new since the sync', not 'missing in R2';
an older file absent from the bucket still counts as missing."""
import os
import time

from india import r2sync


def test_fresh_file_is_new_not_missing(tmp_path, monkeypatch):
    data = tmp_path / "data"
    (data / "manifests").mkdir(parents=True)
    fresh, stale = (data / "manifests" / n for n in ("fresh.json", "stale.json"))
    for f in (fresh, stale):
        f.write_text("1234")
    now = time.time()
    os.utime(fresh, (now - 60, now - 60))                # written a minute ago, after the sync
    os.utime(stale, (now - 7200, now - 7200))            # two hours old and never uploaded
    monkeypatch.setenv("INDIA_DATA_DIR", str(data))
    monkeypatch.setattr(r2sync, "client", lambda: None)
    monkeypatch.setattr(r2sync, "_existing", lambda cl, with_time=False: {})
    monkeypatch.setattr(r2sync, "REPO_PARTS", ())
    r = r2sync.verify()
    assert r["new_since_sync"] == 1
    assert r["missing_in_bucket"] == 1 and r["missing_examples"] == ["manifests/stale.json"]
    assert r["local_files"] == 2
