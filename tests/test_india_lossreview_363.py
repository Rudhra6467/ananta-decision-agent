"""The weekly loss review (flag 363): each group with fixtures, the fail-safe for a missing card, and that it writes nothing on its own."""
import json

from india import lossreview

S = ["2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-30", "2026-12-01"]


def _dec(date, point, dir_, trend="up", pred=10.0, se=2.0, late=5.0, tradable="True"):
    return {"kind": "decision", "date": date, "index": "BANKNIFTY", "point": point, "late_s": str(late), "tradable": tradable,
            "levels": {"trend": trend}, "choice": {"dir": dir_, "pred_net": pred, "se": se}}


def _out(date, point, dir_, net):
    return {"kind": "outcome", "date": date, "index": "BANKNIFTY", "point": point, "dir": dir_, "exit": "ATRSTOP", "exit_day": date,
            "legs": {"option": {"net_rs_realistic": net}}}


def _paper(tmp_path, decs, outs, cards=None):
    sp1 = tmp_path / "sp1"
    sp1.mkdir(parents=True)
    (sp1 / "decisions.jsonl").write_text("".join(json.dumps(d) + "\n" for d in decs))
    (sp1 / "outcomes.jsonl").write_text("".join(json.dumps(o) + "\n" for o in outs))
    (tmp_path / "reconstruction").mkdir()
    for day in S:
        card = (cards or {}).get(day, {"reviews": {"status": "ok", "trades": []}})
        if card is not None:
            (tmp_path / "reconstruction" / f"{day}.json").write_text(json.dumps(card))
    return tmp_path


def test_followed_slip_and_pattern(tmp_path):
    decs = [_dec("2026-11-25", "D0", -1), _dec("2026-11-26", "D0", -1), _dec("2026-11-27", "D0", -1),     # shorts in an uptrend
            _dec("2026-11-30", "D1", 1, trend="up", late=120.0),                                          # 120 s late: a slip
            _dec("2026-12-01", "D1", 1, trend="up")]                                                       # a long with the trend
    outs = [_out("2026-11-25", "D0", -1, -500), _out("2026-11-26", "D0", -1, -600), _out("2026-11-27", "D0", -1, -700),
            _out("2026-11-30", "D1", 1, -100), _out("2026-12-01", "D1", 1, -50)]
    r = lossreview.review("2026-12-01", paper=_paper(tmp_path, decs, outs), sessions=S, queue=[])
    g = {x["id"]: x["group"] for x in r["rows"]}
    assert g["2026-11-25|BANKNIFTY|D0"] == g["2026-11-27|BANKNIFTY|D0"] == "PATTERN"
    assert g["2026-11-30|BANKNIFTY|D1"] == "SLIP" and g["2026-12-01|BANKNIFTY|D1"] == "FOLLOWED"
    assert r["pattern_counts"]["options_against_trend"]["losing_in_window"] == 3
    assert "Reporting only" in lossreview.words(r)


def test_two_is_not_a_pattern_and_winners_are_not_reviewed(tmp_path):
    decs = [_dec("2026-11-26", "D0", -1), _dec("2026-11-27", "D0", -1), _dec("2026-11-30", "D0", -1)]
    outs = [_out("2026-11-26", "D0", -1, -500), _out("2026-11-27", "D0", -1, -600), _out("2026-11-30", "D0", -1, +900)]
    r = lossreview.review("2026-12-01", paper=_paper(tmp_path, decs, outs), sessions=S, queue=[])
    assert r["losing_trades"] == 2 and r["groups"] == {"FOLLOWED": 2, "SLIP": 0, "PATTERN": 0}


def test_edge_smaller_than_its_error_is_a_pattern_at_three(tmp_path):
    decs = [_dec(d, "D0", 1, trend="up", pred=1.0, se=3.0) for d in S[1:4]]
    outs = [_out(d, "D0", 1, -10) for d in S[1:4]]
    r = lossreview.review("2026-12-01", paper=_paper(tmp_path, decs, outs), sessions=S, queue=[])
    assert {x["group"] for x in r["rows"]} == {"PATTERN"} and all("options_edge_under_error" in x["patterns"] for x in r["rows"])


def test_unscored_trade_and_missing_card_are_slips(tmp_path):
    decs = [_dec("2026-11-30", "D2", 1, trend="up")]
    cards = {"2026-11-27": None}
    r = lossreview.review("2026-12-01", paper=_paper(tmp_path, decs, [], cards), sessions=S, queue=[])
    whats = {x["what"]: x["group"] for x in r["rows"]}
    assert whats["an options decision with no score"] == "SLIP" and whats["the reconstruction card for this day"] == "SLIP"


def test_stock_losses_use_the_reconstruction_tags_and_its_forwarded_findings(tmp_path):
    t1 = {"id": "a", "symbol": "X", "campaign": "CTL", "signal_date": "2026-10-20", "exit_date": "2026-11-20", "reason": "stop", "net_inr": -100, "tag": "GAVE_BACK"}
    t2 = {**t1, "id": "b", "campaign": "BRK", "tag": "NEVER_WORKED"}
    win = {**t1, "id": "c", "net_inr": 50}
    cards = {"2026-11-25": {"reviews": {"status": "ok", "trades": [t1, t2, win]}}, "2026-11-26": {"reviews": {"status": "ok", "trades": [t1]}}}
    q = [{"type": "EXIT_LESSON", "key": "EXIT_LESSON:CTL:GAVE_BACK", "words": "5 closed random control trades ..."}]
    r = lossreview.review("2026-12-01", paper=_paper(tmp_path, [], [], cards), sessions=S, queue=q)
    g = {x["id"]: x for x in r["rows"]}
    assert set(g) == {"a", "b"}                                              # deduplicated; the winner is not reviewed
    assert g["a"]["group"] == "PATTERN" and g["b"]["group"] == "FOLLOWED"


def test_review_writes_nothing(tmp_path):
    p = _paper(tmp_path, [], [])
    before = sorted(x.name for x in p.rglob("*"))
    lossreview.review("2026-12-01", paper=p, sessions=S, queue=[])
    assert sorted(x.name for x in p.rglob("*")) == before
