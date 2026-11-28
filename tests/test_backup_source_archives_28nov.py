"""28 Nov 2026 (Madhav: "make sure we don't lose progress and process"): ~/ananta_runs and the iPhone build copy, which are in no git
repository, go into the nightly backup as source archives, without logs, packages, builds or anything that looks like a key."""
import importlib.util
import tarfile
from pathlib import Path

spec = importlib.util.spec_from_file_location("backup_db", Path(__file__).resolve().parents[1] / "scripts" / "backup_db.py")
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)


def _w(p: Path, text: str = "x") -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def test_source_archives_keep_source_and_leave_out_the_rest(tmp_path):
    home = tmp_path / "home"
    runs, app = home / "ananta_runs", home / "code" / "ananta-xcode-app"
    _w(runs / "prelive" / "t2_calendar.py")
    _w(runs / "hs1_draft" / "hs1_v1.md")
    _w(runs / "backup.log")                                   # a log: left out
    _w(runs / "t2_records.json")                              # an output: left out of ananta_runs
    _w(runs / "lintenv" / "lib" / "x.py")                     # an installed package: left out
    _w(runs / "kite_token_note.py")                           # looks like a sign-in file: left out
    _w(app / "src" / "theme.ts")
    _w(app / "ios" / "Ananta" / "Info.plist")
    _w(app / "node_modules" / "a" / "index.js")              # packages: left out
    _w(app / "ios" / "Pods" / "b.m")
    _w(app / "ios" / "dist.p12")                              # a signing key: left out
    dst = tmp_path / "out"
    dst.mkdir()
    got = {p.name: sorted(tarfile.open(p).getnames()) for p in B.source_archives(dst, home)}
    assert got["ananta_runs_src.tar.gz"] == ["ananta_runs/hs1_draft/hs1_v1.md", "ananta_runs/prelive/t2_calendar.py"]
    assert got["xcode_app_src.tar.gz"] == ["ananta-xcode-app/ios/Ananta/Info.plist", "ananta-xcode-app/src/theme.ts"]


def test_missing_folders_are_skipped(tmp_path):
    dst = tmp_path / "out"
    dst.mkdir()
    assert B.source_archives(dst, tmp_path / "nobody") == []
