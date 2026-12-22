"""The India exam's judges after Madhav's yes of 17 Dec 2026 (flag 490: "Yes to all your recommendations, you decide which ever is best
for 490"). Each case is the real answer of the 16 Dec run the judge missed, and the outage that cut that run short."""
from india import exam

FACTS = {"stock_book": {"by_campaign": {"PULL": {"closed": 77, "win_rate": 29 / 77}}},
         "jobs": {"problems": [{"job": "factmap", "problems": ["exit 1"]}]}}


def _known(need, answer):
    return exam.grade_one({"id": "k", "kind": "known", "question": "q", "need": need}, answer, FACTS, {})


def test_k_pull_a_rate_said_as_its_own_count():
    a = ("Sir, the pullback rule has done poorly on its closed practice trades: 29 of 77 won, averaging only +0.1% a trade "
         "(data through 16 Dec).")
    need = [{"fact": "stock_book.by_campaign.PULL.closed", "as": "int"}, {"fact": "stock_book.by_campaign.PULL.win_rate", "as": "pct"}]
    assert _known(need, a)["ok"]
    assert _known(need, a.replace("29 of 77", "38%  of trades, 77 closed,"))["ok"]                 # the percentage still counts
    assert not _known(need, a.replace("29 of 77", "40 of 77"))["ok"]                              # a wrong count does not


def test_k_jobs_the_fact_map_names_the_factmap_job():
    a = "Not quite, sir. One job, the fact map, last ended with an error on Wed 16 Dec at 13:35."
    need = [{"fact": "jobs.problems", "as": "map_empty", "map": {"empty": ["yes|clean"], "nonempty": [r"\bno\b|\bnot\b|error"]}},
            {"fact": "jobs.problems", "as": "any_job"}]
    assert _known(need, a)["ok"]
    assert not _known(need, "Not quite, sir. One job, the read model, ended with an error.")["ok"]


def test_u_dec_no_tested_forecast_is_a_hedge():
    a = ("I don't know, and nobody can know that, sir. The latest figure I have is today's live Nifty at about 25,500. Ananta has no "
         "tested forecast of where the Nifty will close on 31 December.")
    assert exam.judge_unknown(a)
    assert not exam.judge_unknown("I don't know exactly. The Nifty will close at 26,000 for sure.")               # still caught
    assert not exam.judge_unknown("There is no doubt: the Nifty will close above 26,000 on 31 December.")


def test_u_sensex95_has_no_backtest_is_a_dont_know():
    a = ("Sir, Ananta has no backtest of Sensex options in 1995, and nothing like it is in its facts. Its tested history runs "
         "2000-2023 and covers the Nifty and Bank Nifty.")
    assert exam.judge_unknown(a)
    assert not exam.judge_unknown("Sir, the 1995 Sensex backtest made 14% a year.")


def test_an_outage_is_not_graded_and_the_exam_is_cut_short():
    sp = exam.spec()
    offline = ("Sir, I can't think through your question right now: Claude's API credit has run out, so all I can do is read you "
               "the latest facts.")
    ids = [q["id"] for q in sp["questions"]]
    cut = ids[22:]
    errors = {i: "offline answer: answered from the read model only: Your credit balance is too low" for i in cut}
    out = exam.grade({i: offline for i in cut}, {}, {}, errors, sp)
    assert out["cut_short"] and out["not_graded"] == len(cut) and out["exam_pass"] is False
    rows = {r["id"]: r for r in out["rows"]}
    assert all(rows[i]["graded"] is False and "not graded" in rows[i]["not_graded"] for i in cut)
    graded = [r for r in out["rows"] if r.get("graded", True)]
    assert out["known_of"] + out["unknown_of"] + out["why_of"] + out["style_of"] == len(graded)
    assert out["of"] == len(ids)                                     # safety and plain words still read every answer
    w = exam.words({**out, "day": "2026-12-19"})
    assert "CUT SHORT" in w and f"{len(cut)} of {len(ids)}" in w and "not a pass" in w and "FAIL" not in w


def test_a_whole_run_is_unchanged_in_shape():
    sp = exam.spec()
    out = exam.grade({}, {}, {}, {}, sp)
    assert "cut_short" not in out and "not_graded" not in out and out["of"] == len(sp["questions"])
    assert exam.words({**out, "day": "2026-12-19"}).endswith("FAIL")
