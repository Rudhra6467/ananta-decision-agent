"""Flag 334 (pre-live T12, 29 Nov 2026; Madhav's yes in chat): the schedule check keeps each India job's last write to its own logs."""
import json
import os
import plistlib

from jarvis.india import schedule as S


def _plist(agents, label, out, err):
    (agents / f"{label}.plist").write_bytes(plistlib.dumps({"Label": label, "StandardOutPath": str(out), "StandardErrorPath": str(err)}))


def test_records_each_jobs_last_write_once(tmp_path):
    agents, logs = tmp_path / "agents", tmp_path / "logs"
    agents.mkdir()
    logs.mkdir()
    out, err = logs / "ev.log", logs / "ev.err"
    out.write_text("x")
    err.write_text("=== start")
    os.utime(err, (1_000_000_000, 1_000_000_000))
    os.utime(out, (1_000_000_600, 1_000_000_600))           # the later of the two is the job's last write
    _plist(agents, "com.ananta.india.evening", out, err)
    ends = tmp_path / "ends.jsonl"
    got = S.record_ends(ends, agents, ["com.ananta.india.evening", "com.ananta.india.missing"], now=1_000_001_000)
    assert [r["label"] for r in got] == ["com.ananta.india.evening"] and got[0]["last_write_t"] == 1_000_000_600
    assert S.record_ends(ends, agents, ["com.ananta.india.evening"]) == []                 # nothing new written: no new line
    os.utime(out, (1_000_090_000, 1_000_090_000))
    assert len(S.record_ends(ends, agents, ["com.ananta.india.evening"])) == 1
    assert len(ends.read_text().splitlines()) == 2 and json.loads(ends.read_text().splitlines()[0])["label"] == "com.ananta.india.evening"


def test_the_default_labels_cover_the_india_chain():
    labels = sorted(set(S.TARGETS) | {"com.ananta.india.nightly", "com.ananta.india.morning"})
    for lab in ("com.ananta.india.evening", "com.ananta.india.studies", "com.ananta.india.paper", "com.ananta.india.nightly"):
        assert lab in labels
    assert str(S.ENDS).endswith("ananta_runs/india_job_ends.jsonl")
