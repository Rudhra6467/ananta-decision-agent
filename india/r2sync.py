"""Uploads-only backup of the India lake to Cloudflare R2 (bucket ananta-india-lake). Never deletes, never overwrites a file whose size matches.

  python -m india.r2sync            silver/, sealed/silver/ and manifests/
  python -m india.r2sync restore-check <dir>   download a few objects to <dir> and compare sizes (the restore test)
R2 keys come from ~/code/ananta-decision-agent/.env (R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY); the bucket name is fixed here
so the crypto bucket named in that file is never touched. Nothing secret is printed.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import boto3
from botocore.config import Config

from india import paths

BUCKET = "ananta-india-lake"
# 19 Oct firewall: an R2 API token scoped to this bucket only, in ~/ananta_private/r2_india.env (same R2_* key names), is used when present;
# until Madhav creates it, the crypto agent's account key is the fallback and india.firewall reports r2_credentials FAIL.
_OWN = Path("~/ananta_private/r2_india.env").expanduser()
ENV = _OWN if _OWN.exists() else Path("~/code/ananta-decision-agent/.env").expanduser()
PARTS = ("silver", "sealed/silver", "manifests",
         # 29 Nov 2026 (pre-live T11, flag 329; Madhav's yes in chat): India's paper record was on the Mac only. The books, the SP1 decisions
         # and outcomes, the trials, the managed book and the shadow trader (paper/), the read model, the reports and the Ask's records
         # now go to the same private bucket under the same never-delete rule.
         "paper", "readmodel", "reports", "ask", "ask_exam",
         # the same day, after the first restore: the raw files that exist only because Ananta recorded them live and that no source
         # serves again (the recorder's books and option minutes, the account snapshots, the daily instrument lists, Kite's index candles,
         # the live results filings, the daily flows and events), and the teachers' forward record; the read model reads several of them
         "bronze/kite_depth", "bronze/kite_1m_fo", "bronze/ledger", "bronze/kite_instruments", "bronze/kite_index", "bronze/xbrl_live",
         "bronze/fiidii", "bronze/events", "gold/teachers")
# the catalog (india.duckdb) holds tables a rebuild from silver may not make again (the test ledger, the evidence log, the heartbeats): a consistent
# snapshot of it is uploaded under catalog/ whenever the catalog changed since the last upload (catalog_snapshot below)
CATALOG_KEY = "catalog/india.duckdb"
# 25 Oct audit: the generated registration files in the repo (verification.md, evidence_staircase.json, missed_drafts.jsonl, ...) change every
# night and were only on this Mac. They are uploaded under repo/india/registrations/ so a lost Mac does not lose the evidence trail.
REPO = Path(__file__).resolve().parent.parent
REPO_PARTS = ("india/registrations", "registrations")


def _env() -> dict:
    out = {}
    for line in ENV.read_text().splitlines():
        if line.startswith("R2_") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def client():
    e = _env()
    return boto3.client("s3", endpoint_url=f"https://{e['R2_ACCOUNT_ID']}.r2.cloudflarestorage.com",
                        aws_access_key_id=e["R2_ACCESS_KEY_ID"], aws_secret_access_key=e["R2_SECRET_ACCESS_KEY"],
                        region_name="auto", config=Config(retries={"max_attempts": 5}))


def _existing(c, with_time: bool = False) -> dict:
    out = {}
    for page in c.get_paginator("list_objects_v2").paginate(Bucket=BUCKET):
        for o in page.get("Contents", []):
            out[o["Key"]] = (o["Size"], o["LastModified"].timestamp()) if with_time else o["Size"]
    return out


def sync() -> dict:
    c = client()
    have = _existing(c, with_time=True)
    root = paths.data_dir()
    up = skipped = nbytes = 0
    jobs = [(root, root / part, "") for part in PARTS] + [(REPO, REPO / part, "repo/") for part in REPO_PARTS]
    for top, base, prefix in jobs:
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.name.startswith(".") or "__pycache__" in p.parts:
                continue
            key = prefix + str(p.relative_to(top))
            size = p.stat().st_size
            old = have.get(key)
            # same size and not modified since the upload: skip. A rebuilt file of the same size (newer on disk) is uploaded again.
            if old and old[0] == size and p.stat().st_mtime <= old[1]:
                skipped += 1
                continue
            c.upload_file(str(p), BUCKET, key)
            up += 1
            nbytes += size
    cat = catalog_snapshot(c, have)
    return {"uploaded": up, "skipped_same_size": skipped, "bytes_uploaded": nbytes, "objects_in_bucket_before": len(have), "catalog": cat}


def catalog_snapshot(c, have: dict, src: Path | None = None) -> str:
    """29 Nov 2026 (flag 329): a consistent copy of the catalog, made through DuckDB itself (read-only on the live file), uploaded when the
    catalog changed after its last upload. A catalog another job holds open is skipped for the night and said so; never a build failure."""
    import tempfile

    import duckdb

    src = src or paths.data_dir() / "india.duckdb"
    if not src.exists():
        return "no catalog"
    old = have.get(CATALOG_KEY)
    if old and src.stat().st_mtime <= old[1]:
        return "unchanged since its upload"
    with tempfile.TemporaryDirectory() as td:
        snap = Path(td) / "india.duckdb"
        try:
            con = duckdb.connect(":memory:")
            con.execute(f"ATTACH '{src}' AS src (READ_ONLY)")
            con.execute(f"ATTACH '{snap}' AS dst")
            con.execute("COPY FROM DATABASE src TO dst")
            con.close()
        except Exception as e:  # noqa: BLE001  most often: another job holds the catalog open
            return f"skipped tonight ({type(e).__name__})"
        c.upload_file(str(snap), BUCKET, CATALOG_KEY)
        return f"uploaded ({snap.stat().st_size} bytes)"


NEW_GRACE_S = 30 * 60


def verify() -> dict:
    """25 Oct audit: every local file that should be backed up is checked against the bucket by size (no download). Missing or different-size
    objects are listed; a local file newer than its upload counts as 'pending' (the next sync uploads it), not as a failure."""
    c = client()
    have = _existing(c, with_time=True)
    root = paths.data_dir()
    ok = pending = new = 0
    missing, wrong = [], []
    import time as _time
    now = _time.time()
    jobs = [(root, root / part, "") for part in PARTS] + [(REPO, REPO / part, "repo/") for part in REPO_PARTS]
    for top, base, prefix in jobs:
        if not base.exists():
            continue
        for p in sorted(base.rglob("*")):
            if not p.is_file() or p.name.startswith(".") or "__pycache__" in p.parts:
                continue
            key = prefix + str(p.relative_to(top))
            old = have.get(key)
            st = p.stat()
            if old is None:
                # 14 Dec 2026 (morning review): on session days the check runs at about 13:17 IST while the recorder is still writing; the
                # 3 depth files of the last minutes (written after the sync) were reported as 'missing in R2' every session day since 7 Dec.
                # A file first written in the last NEW_GRACE_S is 'new since the sync' (the next sync uploads it); older still counts missing.
                if now - st.st_mtime < NEW_GRACE_S:
                    new += 1
                else:
                    missing.append(key)
            elif st.st_mtime > old[1]:
                # 29 Nov 2026 (pre-live T11, flag 330): changed since its upload, whatever its size. A same-size file rewritten after its
                # upload was counted as backed up (13 such on 29 Nov while the review said '619 of 619'); the next sync uploads it.
                pending += 1
            elif old[0] == st.st_size:
                ok += 1
            else:
                wrong.append(key)
    return {"local_files": ok + pending + new + len(missing) + len(wrong), "backed_up_same_size": ok, "changed_since_upload": pending,
            "new_since_sync": new,
            "missing_in_bucket": len(missing), "size_mismatch": len(wrong), "missing_examples": missing[:10], "mismatch_examples": wrong[:10],
            "objects_in_bucket": len(have)}


def restore_check(dest: str, n: int = 8) -> dict:
    """Download a spread of objects into `dest` (never into the lake) and prove they are the same files: size, sha256 against the local copy, and,
    for Parquet, that the file opens and has the same row count."""
    import hashlib
    import pyarrow.parquet as pq

    c = client()
    have = _existing(c)
    pqk = sorted(k for k in have if k.endswith(".parquet") and have[k] < 300_000_000)
    keys = pqk[:: max(1, len(pqk) // n)][:n] + [k for k in sorted(have) if k.startswith("manifests/")][:2]
    res = []
    for k in keys:
        t = Path(dest) / k
        t.parent.mkdir(parents=True, exist_ok=True)
        c.download_file(BUCKET, k, str(t))
        local = paths.data_dir() / k
        r = {"key": k, "size_match": t.stat().st_size == have[k]}
        if local.exists():
            h1 = hashlib.sha256(t.read_bytes()).hexdigest()
            h2 = hashlib.sha256(local.read_bytes()).hexdigest()
            r["sha_matches_local"] = h1 == h2  # False only if the local file was rebuilt after its last upload
        if k.endswith(".parquet"):
            r["rows_restored"] = pq.ParquetFile(t).metadata.num_rows
            if local.exists():
                r["rows_local"] = pq.ParquetFile(local).metadata.num_rows
        res.append(r)
    return {"checked": len(res), "size_match": sum(r["size_match"] for r in res), "sha_match": sum(bool(r.get("sha_matches_local")) for r in res), "objects": len(have), "files": res}


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "restore-check":
        import json
        r = restore_check(sys.argv[2])
        (paths.manifest_dir() / "r2_restore_check.json").write_text(json.dumps(r, indent=1, default=str))
        print(json.dumps(r, indent=1, default=str))
    elif len(sys.argv) > 1 and sys.argv[1] == "verify":
        import json
        r = verify()
        (paths.manifest_dir() / "r2_verify.json").write_text(json.dumps(r, indent=1, default=str))
        print(json.dumps(r, indent=1, default=str))
    else:
        print(sync())
