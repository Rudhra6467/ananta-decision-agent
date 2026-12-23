"""23 Dec 2026 (flag 566): three loose ends of flags 550 and 551, found by Ananta's own night checks and by looking at the app's page.
1. The sealed-data firewall's code scan was red: the note's script named India's data folder itself, and a test was not on the list.
2. The fact map was red: a kept copy and a file lock were on no list (its test is in the app, tests/test_factmap.py).
3. The app's Nifty page showed half a sentence: the words are cut into lines at semicolons, and the mark stood behind one, inside the brackets."""
import json
import re
from pathlib import Path

import pytest

from india import firewall
from india import technicals as tx

APP = Path.home() / "code" / "ananta-agent-research"
PLACES = APP / "jarvis" / "india" / "places.py"
CUT = r';\s+|:\s+(?=above|below)'          # how the app cuts these words into the page's lines (jarvis/india/places.py index_page)


def _panel():
    p = Path.home() / "ananta_data" / "india" / "manifests" / "technicals.json"
    if not p.exists():
        pytest.skip("no technicals on this Mac")
    return json.loads(p.read_text())["indices"]["NIFTY 50"]


def _whole(line: str) -> bool:
    return line.count("(") == line.count(")")


@pytest.mark.parametrize("provisional", [True, False])
def test_every_line_the_app_cuts_from_the_words_is_whole(provisional):
    words = tx.words({**_panel(), "provisional": provisional})
    assert (tx.NOT_FINAL in words) is provisional
    lines = [x for x in re.split(CUT, words.rstrip(".")) if x.strip()]
    assert len(lines) > 4 and all(_whole(x) for x in lines), [x for x in lines if not _whole(x)]
    if provisional:
        assert lines[0].endswith(f", {tx.NOT_FINAL})"), lines[0]


def test_the_old_words_would_have_been_cut():
    """The case itself, as the Nifty page showed it on Wed 23 Dec at 7:30: the test above has to see it."""
    old = tx.words({**_panel(), "provisional": True}).replace(f", {tx.NOT_FINAL})", f"; {tx.NOT_FINAL})")
    assert [x for x in re.split(CUT, old) if not _whole(x)], "the check cannot see the fault it is there for"


def test_the_app_still_cuts_where_this_test_thinks():
    if not PLACES.exists():
        pytest.skip("no app checkout on this Mac")
    assert CUT in PLACES.read_text(), "the app cuts the words elsewhere now: bring CUT up to date and read the page again"


def _agent(tmp_path, rel, text):
    f = tmp_path / "ananta-agent-research" / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    return tmp_path / "ananta-agent-research"


def test_the_scan_knows_the_note_test_and_nothing_more(tmp_path, monkeypatch):
    rel = "tests/test_india_note_by_code_551.py"
    monkeypatch.setattr(firewall, "AGENT_DIRS", [_agent(tmp_path, rel, 'monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))\n')])
    ok, note, more = firewall.check_static()
    assert ok, more
    _agent(tmp_path, rel, 'monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))\nP = "~/ananta_data/india"\n')
    assert firewall.check_static()[0] is False                       # the same file reaching the real folder still fails
    _agent(tmp_path, rel, "")
    _agent(tmp_path, "scripts/india_morningview.py", 'P = "~/ananta_data/india"\n')
    assert firewall.check_static()[0] is False                       # the note's script goes through jarvis/india/views.py, and is on no list


def test_the_real_note_script_names_no_folder_of_its_own():
    s = APP / "scripts" / "india_morningview.py"
    if not s.exists():
        pytest.skip("no app checkout on this Mac")
    side = Path.home() / "code" / "ananta-agent-research-memory" / "scripts" / "india_morningview.py"
    src = (side if side.exists() else s).read_text()
    assert not [p for p in firewall.PATTERNS if re.search(p, src)]
