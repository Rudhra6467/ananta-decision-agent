"""10 Dec 2026, Madhav's screenshots of build 26: (1) "The new icon is not the same as inside the app, why?": the phone's icon is the mark the
app shows (AnantaMark, full: the A over the trishul), as build 25's was; (2) More's India exam tile said "Pass · 30 Nov" while the exam of
8 Dec failed (flag 432): it reads the exam's own file now; (3) More's tile said "0 need you", the open list page "1 need you": the page
counts this market's items only."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_the_phone_icon_is_the_full_mark_the_app_shows():
    # 16 Dec 2026 (flag 485): the mark is Madhav's own logo now (19 Dec: his own A with the ribbon); the rule stays: the phone's icon is the symbol the app itself shows
    src = (ROOT / "jarvis" / "app" / "scripts" / "make_icons.py").read_text()
    assert 'if png.name == "icon.png":\n            text = svg5(splash=False)' in src
    assert '(ROOT / "assets" / "icon.png", 1024, 0.0)' in src
    logo = (ROOT / "jarvis" / "app" / "src" / "logo.tsx").read_text()
    mark = logo.split("export function AnantaMark(", 1)[1].split("\n}\n", 1)[0]
    assert "<Symbol5 id={id} />" in mark, "inside the app the mark is the same symbol"


def test_india_exam_tile_reads_the_exams_own_file():
    src = (ROOT / "jarvis" / "india" / "surfaces.py").read_text()
    assert "exam_now = (rp.exam_line() or {}).get(\"words\")" in src
    assert '"words": exam_now or (replay.get("words") if replay else None)' in src


def test_open_list_page_counts_this_market_only(monkeypatch):
    from jarvis.service import places as P
    from jarvis.service import openlist
    col = {"you": [{"market": "crypto", "line": "A crypto book"}], "work": [{"market": "india", "line": "Fix: a thing"}, {"market": "crypto", "line": "x"}],
           "dated": [], "parked": [], "counts": {"YOU": 1, "WORK": 2, "DATE": 0, "PARKED": 0}}
    monkeypatch.setattr(P, "you_rows", lambda c, m="crypto": [])
    monkeypatch.setattr(P, "_item_sheet", lambda j, it, right: None)
    page = P.openlist_page(None, {"list": col}, market="india")
    hero = page["parts"][0]
    assert hero["value"] == "0 need you" and hero["since"].startswith("1 to do")
