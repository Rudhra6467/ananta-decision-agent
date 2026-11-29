"""29 Nov 2026 (India morning review): the India gate line ended India answers with field names ("the sealed-data firewall fails on
git_branches", "the data integrity check fails on fills"); the nightly replay of 28 Nov marked it JARGON and the exam's plain-words judge
counted it. The part is now said in words; the field names stay in "parts"."""
import json
import re

from jarvis import selfcheck


def test_gate_line_says_the_part_in_words(tmp_path):
    (tmp_path / "firewall.json").write_text(json.dumps({"static_scan": {"ok": False}, "git_branches": {"ok": False}, "canary": {"ok": True},
                                                        "_at": "2026-11-29T07:42:57"}))
    (tmp_path / "integrity.json").write_text(json.dumps({"fills": {"ok": False}, "calendar": {"ok": True}, "_at": "2026-11-29T01:45:00"}))
    items = {x["source"]: x for x in selfcheck._gates(tmp_path)}
    fw, ig = items["firewall"], items["integrity"]
    assert fw["severity"] == "high" and fw["parts"] == ["static_scan", "git_branches"]
    assert "its scan of the app's code and its check of which branches hold India files" in fw["what"]
    assert ig["severity"] == "medium" and ig["parts"] == ["fills"] and "fails on the paper fills" in ig["what"]
    for x in (fw, ig):
        assert not re.search(r"\b[a-z]+_[a-z_]+\b", x["what"]), x["what"]          # no field name with an underscore is said


def test_an_unknown_part_is_still_said_without_underscores():
    assert selfcheck.gate_part_words("new_check_name") == "new check name"
