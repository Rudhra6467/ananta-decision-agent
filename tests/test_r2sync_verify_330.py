"""Flag 330 (pre-live T11, 29 Nov 2026): the R2 check counts a same-size file changed after its upload as pending, not backed up."""
import os
import time

from india import r2sync


def test_same_size_but_newer_is_pending(tmp_path, monkeypatch):
    data = tmp_path / "data"
    (data / "manifests").mkdir(parents=True)
    a, b, c = (data / "manifests" / n for n in ("a.json", "b.json", "c.json"))
    for f in (a, b, c):
        f.write_text("1234")
    up = time.time()
    os.utime(a, (up - 100, up - 100))            # unchanged since its upload
    os.utime(b, (up + 100, up + 100))            # rewritten after its upload, same size
    os.utime(c, (up - 100, up - 100))            # older, but a different size in the bucket
    have = {"manifests/a.json": (4, up), "manifests/b.json": (4, up), "manifests/c.json": (9, up)}
    monkeypatch.setenv("INDIA_DATA_DIR", str(data))
    monkeypatch.setattr(r2sync, "client", lambda: None)
    monkeypatch.setattr(r2sync, "_existing", lambda cl, with_time=False: have)
    monkeypatch.setattr(r2sync, "REPO_PARTS", ())
    r = r2sync.verify()
    assert r["backed_up_same_size"] == 1 and r["changed_since_upload"] == 1 and r["size_mismatch"] == 1 and r["missing_in_bucket"] == 0
