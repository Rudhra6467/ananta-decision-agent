"""Flag 320 (18 Dec 2026; pre-live T8): the selection report says which VALIDATED results held again on a later look."""
from india import selection as S

ROWS = [("OC1", "STOCKS|k15|E1|X1|vs_base", "VALIDATED"), ("W500", "OC1|STOCKS|k15|E1|X1|vs_base", "VALIDATED"), ("T-TWT-H12", "good|fail5", "VALIDATED"),
        ("T-TWT-H12F", "good|p5net20", "REJECTED"), ("T-TWT-H12F", "good|p5net60", "OPPOSITE"), ("NC1", "A|results|edge", "VALIDATED"), ("OS1", "ALL|ret", "OPPOSITE")]
MAIN = S.main_verdicts([{"kind": "result", "study": s, "variant": v, "verdict": x} for s, v, x in ROWS]
                       + [{"kind": "result", "study": "NC1", "variant": "A|results|edge", "verdict": "REJECTED", "rule": "holdout"}])
MD = """# Selection bias

- Tests in the ledger (latest result per study and variant): **6**

| study | variant | registry | dev t | val t | BH q | checks failed | tested | survives |
|---|---|---|---|---|---|---|---|---|
| OC1 | STOCKS|k15|E1|X1|vs_base | VALIDATED | +1.0 | +1.0 | 0 | none | fdr only | **yes** |
| T-TWT-H12 | good|fail5 | VALIDATED | -1.0 | -1.0 | 0 | none | fdr only | **yes** |
| NC1 | A|results|edge | VALIDATED | +1.0 | +1.0 | 0 | none | fdr only | **yes** |
| W500 | OC1|STOCKS|k15|E1|X1|vs_base | VALIDATED | +1.0 | +1.0 | 0 | none | fdr only | **yes** |
| OS1 | ALL|ret | OPPOSITE | -1.0 | -1.0 | 0 | none | fdr only | **yes** |

## Survivors: 3

| study | period |
|---|---|
| E04 | dev |
"""


def test_the_marks():
    assert S.later_look("OC1", "STOCKS|k15|E1|X1|vs_base", MAIN) == S.HELD_AGAIN
    assert S.later_look("T-TWT-H12", "good|fail5", MAIN) == S.NOT_HELD
    assert S.later_look("NC1", "A|results|edge", MAIN) == S.ONE_LOOK
    assert S.later_look("OS1", "ALL|ret", MAIN) is None and S.later_look("W500", "OC1|STOCKS|k15|E1|X1|vs_base", MAIN) is None


def test_the_report_carries_them_and_nothing_else_moves():
    md = S.mark_report(MD, MAIN)
    row = {ln.split(" | ")[0][2:]: ln for ln in md.splitlines() if ln.startswith("| ") and "fdr only" in ln}
    assert "later: held on a later look" in row["OC1"] and "a later look did not hold" in row["T-TWT-H12"] and "(one look)" in row["NC1"]
    assert "the later look itself" in row["W500"] and "later: n/a" in row["OS1"]
    assert "of the 3 VALIDATED results" in md and "1 held again" in md
    assert "| E04 | dev |" in md and "## Survivors: 3" in md                              # other tables and lines as they were
    for ln in MD.splitlines():
        if "fdr only" in ln:
            assert ln[:-2].rstrip() in md
    assert S.mark_report(md, MAIN) == md                                                  # run twice, the same text
