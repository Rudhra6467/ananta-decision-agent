"""What the first real order needs from the world outside the code (flags 534 to 541, 21 Dec 2026, Madhav: "Look out for dependencies and other possible patterns of
errors we might encounter"). On that day the live path was built, reviewed and rehearsed against a stand-in Zerodha, and the real account could not have
placed the order. Each case found is here with its clean state."""
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import link_check as L  # noqa: E402
import pattern_check as P  # noqa: E402

from india import ledger, tracker  # noqa: E402

REG = ROOT / "india" / "registrations"
READY = {"kind": "NRO", "address_registered": "2027-01-06", "live_sign_in": "by hand", "sign_in_road": "2026-12-29"}
SEEN_21_DEC = {"read_at": "2026-12-21T21:29:12+00:00", "kind": "individual/res_no_nn", "exchanges": ["BSE", "MF", "NSE"]}


# ---------------------------------------------------------------- the account itself
def test_21_dec_the_account_could_not_have_placed_the_order():
    got = P.account(SEEN_21_DEC, {"kind": "NRO", "address_registered": None, "live_sign_in": None})
    assert "switched off" in got["P2:fno"][0] and "a resident one" in got["P2:kind"][0]
    assert "would refuse every one" in got["P2:address"][0] and "no decision on file" in got["P2:signin"][0]


def test_an_account_that_is_ready_says_nothing():
    nro = {"read_at": "2027-01-20T15:00:00+00:00", "kind": "individual/nri_nro", "exchanges": ["BSE", "NFO", "NSE"]}
    assert not any(P.account(nro, READY).values())
    res = {**SEEN_21_DEC, "exchanges": ["BSE", "MF", "NFO", "NSE"]}
    assert not any(P.account(res, {**READY, "kind": "resident"}).values()), "if he decides to keep the resident account, that is no longer a finding"
    assert P.account(nro, {**READY, "kind": "resident"})["P2:kind"], "and the other way round it is one"


def test_an_account_nobody_has_read_never_passes():
    for a in (None, {}, {"exchanges": ["NFO"]}, {"error": "RuntimeError"}):
        assert "has not been read" in P.account(a, READY)["P2:fno"][0]
    nro = {"read_at": "2027-01-20T15:00:00+00:00", "kind": "individual/nri_nro", "exchanges": ["NFO"]}
    t = dt.datetime.fromisoformat(nro["read_at"]).timestamp()
    assert not any(P.account(nro, READY, t + 90 * 3600).values()) and "last read 110 hours ago" in P.account(nro, READY, t + 110 * 3600)["P2:fno"][0]
    assert P.account(SEEN_21_DEC, None)["P2:kind"] and P.account(SEEN_21_DEC, None)["P2:address"]
    assert "whose account" in P.account(None, {"kind": None})["P2:kind"][0], "the open choice is said even when the account was not read"


def test_561_a_sign_in_by_hand_away_from_the_mac_needs_its_road():
    """22 Dec 2026 (Madhav: his father signs in each trading day; flag 561): the Kite sign-in pages answer only a browser on the Mac itself."""
    nro = {"read_at": "2027-01-20T15:00:00+00:00", "kind": "individual/nri_nro", "exchanges": ["BSE", "NFO", "NSE"]}
    got = P.account(nro, {**READY, "sign_in_road": None})["P2:signin"]
    assert got and "only in a browser on the Mac itself" in got[0]
    assert not any(P.account(nro, {**READY, "live_sign_in": "automatic", "sign_in_road": None}).values())
    real = json.loads((REG / "patterns_v1.json").read_text())["decided"]["live_account"]
    assert real["whose"] == "his father's" and real["live_sign_in"] == "by hand" and real["kind"] == "resident"


class _Kite:
    user_id = "XX0000"

    def __init__(self, fail=False):
        self.fail = fail

    holdings = trades = orders = lambda self: []
    positions = lambda self: {"net": [], "day": []}
    margins = lambda self: {"equity": {"enabled": True}}

    def get(self, path):
        assert path == "/user/profile"
        if self.fail:
            raise RuntimeError("Kite did not answer")
        return {"user_id": "XX0000", "user_name": "A Name", "email": "a@b.c", "user_type": "individual/res_no_nn", "exchanges": ["NSE", "BSE", "MF"], "products": ["CNC", "NRML"]}


def test_the_evening_job_writes_what_the_account_may_trade_and_nothing_that_names_him(tmp_path, monkeypatch):
    monkeypatch.setattr(ledger.paths, "ensure", lambda: None)
    monkeypatch.setattr(ledger.paths, "bronze", lambda name: tmp_path / "bronze" / name)
    beats = []
    monkeypatch.setattr(ledger.catalog, "heartbeat", lambda *a: beats.append(a))
    monkeypatch.setattr(ledger.kite, "Kite", _Kite)
    assert "account" not in ledger.snapshot()
    got = ledger.newest_account()
    assert got["exchanges"] == ["BSE", "MF", "NSE"] and got["kind"] == "individual/res_no_nn" and set(got) == {"read_at", "kind", "exchanges", "products"}
    assert not re.search(r"A Name|a@b\.c|XX0000", json.dumps(got))
    monkeypatch.setattr(ledger.kite, "Kite", lambda: _Kite(fail=True))
    counts = ledger.snapshot()                                                      # the read fails: the day's ledger is written all the same, and it is said
    assert counts["account"] == "not read: RuntimeError" and len(beats) == 2 and ledger.newest_account() == {"error": "RuntimeError"}
    assert P.account(ledger.newest_account(), READY)["P2:fno"]


def test_a_need_that_waits_on_madhav_names_its_item_on_the_open_list():
    """D28 (the account's status, 'before live') waited on him in the tracker from October and stood on no list."""
    waits = [r for r in tracker.DATA if r[2] == "WAIT_MADHAV"]
    assert waits and all(re.search(r"\bflag \d+\b", r[4]) for r in waits), [r[0] for r in waits if not re.search(r"\bflag \d+\b", r[4])]


def test_every_need_on_the_go_live_page_is_done_or_names_its_flag():
    rows = [r for r in (REG / "golive_requirements_v1.md").read_text().splitlines() if re.match(r"\| \d+ \|", r)]
    assert len(rows) >= 15
    for r in rows:
        cells = [c.strip() for c in r.strip("|").split("|")]
        assert re.search(r"\bdone\b|built|not needed|replaced", cells[3], re.I) or re.search(r"\b\d{3}\b", cells[4]), r


def test_no_file_says_its_data_stays_on_the_mac_when_the_backup_takes_it():
    """21 Dec 2026 (P1): five files still said so three weeks after Madhav's yes sent their folders to the private backup (29 Nov, flag 329)."""
    from india import r2sync
    where = {"ledger": "bronze/ledger", "spreads": "bronze/kite_depth", "sp1paper": "paper", "forecast": "paper", "portfolio": "reports"}
    assert set(where.values()) <= set(r2sync.PARTS)
    bad = [n for n in where if re.search(r"not (?:in the R2 sync|synced)|(?:never )?leaves? th(?:e|is) Mac|stays? on the Mac", (ROOT / "india" / f"{n}.py").read_text())]
    assert bad == []


# ---------------------------------------------------------------- the turn of the year, the Budget and the model that answers
KEPT = {"year": 2026, "until": "2027-03-31"}


def test_534_a_model_of_last_year_needs_a_decision_that_has_not_run_out():
    m = {"year": 2026}
    assert P.model_year(m, dt.date(2026, 12, 31), None) == []
    assert "no decision on file" in P.model_year(m, dt.date(2027, 1, 1), None)[0]
    assert P.model_year(m, dt.date(2027, 1, 1), KEPT) == [] and P.model_year(m, dt.date(2027, 3, 31), KEPT) == []
    assert "ran out on 2027-03-31" in P.model_year(m, dt.date(2027, 4, 1), KEPT)[0]
    assert P.model_year({"year": 2027}, dt.date(2027, 6, 1), None) == [] and "could not be read" in P.model_year(None, dt.date(2027, 1, 1), KEPT)[0]
    assert P.model_year({"year": 2027}, dt.date(2028, 1, 3), KEPT), "a decision about another year's model does not cover this one"


def test_541_an_event_day_the_options_line_reads_is_official_before_it_comes():
    rows = [{"date": "2027-02-01", "kind": "union_budget", "status": "expected", "what": "Union Budget"},
            {"date": "2027-02-05", "kind": "rbi_policy", "status": "official", "what": "RBI"}, {"date": "2027-01-30", "kind": "us_cpi", "status": "expected", "what": "US CPI"}]
    assert P.open_events(rows, dt.date(2027, 1, 21)) == []                          # eleven days before: not yet
    got = P.open_events(rows, dt.date(2027, 1, 22))
    assert len(got) == 1 and "Union Budget on Mon 1 Feb" in got[0]
    assert P.open_events(rows, dt.date(2027, 2, 1)) and P.open_events(rows, dt.date(2027, 2, 2)) == []
    rows[0]["status"] = "official"
    assert P.open_events(rows, dt.date(2027, 1, 30)) == [] and "could not be read" in P.open_events(None, dt.date(2027, 1, 30))[0]


def test_546_a_rule_with_an_end_is_said_before_it_runs_out():
    files = {"answered.json": {"answered": [{"prefix": "a", "until": "2027-01-27"}, {"prefix": "b", "until": "2027-01-27"}, {"prefix": "c", "until": "2027-03-31"}]},
             "words.json": {"until": "when Madhav says"}, "gone.json": None}
    assert P.runs_out(files, dt.date(2027, 1, 16)) == []
    assert P.runs_out(files, dt.date(2027, 1, 17)) == ["answered.json: 2 entries run out on Wed 27 Jan; decide before then what follows"]
    assert P.runs_out(files, dt.date(2027, 1, 28)) == [], "after the day there is nothing left to decide beforehand"
    real = {p.name: json.loads(p.read_text()) for p in REG.glob("*.json")}
    assert any("patterns_v1.json" in x for x in P.runs_out(real, dt.date(2027, 3, 25))), "the decision to keep the 2026 model is one of them"


def test_the_calendar_and_the_hunt_mean_the_same_event_kinds():
    from india import calendar_ahead
    assert set(P.EVENT_KINDS) == set(calendar_ahead.SCHEDULED)


def test_answers_come_only_from_the_models_the_exam_has_proven():
    ok = ["claude-sonnet-5-5", "claude-haiku-5-5"]
    rows = [{"t": 10, "model": "claude-old"}, {"t": 100, "model": "claude-sonnet-5-5"}, {"t": 101, "model": "claude-haiku-5-5"}]
    assert P.answer_models(rows, ok, 50) == []
    assert "claude-sonnet-5-6" in P.answer_models(rows + [{"t": 102, "model": "claude-sonnet-5-6"}], ok, 50)[0]
    assert "no decided model" in P.answer_models(rows, None, 50)[0]


def test_the_decisions_the_checks_lean_on_are_whole():
    x = json.loads((REG / "patterns_v1.json").read_text())["decided"]
    assert x["options_model"]["by"] and dt.date.fromisoformat(x["options_model"]["until"]) and x["answer_models"]["models"] and x["live_account"]["by"]


# ---------------------------------------------------------------- what waits, and what comes first
def _r(flag, due, words="", kind="WORK", status="OPEN", market="india"):
    return {"flag": flag, "status": status, "kind": kind, "due": due, "market": market, "text": f"item {flag}.", "note": "", "words": words}


PLAN = {"first_live_step": {"earliest": "2027-01-14"}, "after_first_live_step": {"order": [534, 470, 343]}, "needs": {"455": [479]}}


def test_21_dec_eight_items_were_due_before_the_step_they_wait_for():
    rows = {f: _r(f, "2027-01-11", w) for f, w in ((343, "started after the first live step."), (210, "we keep watching until the first live week."), (406, "Make the watch better."))}
    got = L.check_waiting(rows, PLAN)
    assert len(got) == 2 and "flag 210" in got[0] and "flag 343" in got[1] and "earliest Thu 14 Jan" in got[1]
    assert L.check_waiting(rows, {}) and "no earliest day" in L.check_waiting(rows, {})[0]
    for r in rows.values():
        r["due"] = "2027-01-15"
    assert L.check_waiting(rows, PLAN) == []
    parked = {1: _r(1, "2027-01-01", "after the first live step", kind="PARKED"), 2: _r(2, "2027-01-01", "after the first live step", status="DONE"),
              3: _r(3, "2027-01-01", "after the first live step", market="crypto")}
    assert L.check_waiting(parked, PLAN) == []


def test_nothing_is_due_before_what_it_needs():
    rows = {f: _r(f, due) for f, due in ((534, "2027-01-25"), (470, "2027-02-08"), (343, "2027-02-15"), (479, "2027-02-17"), (455, "2027-02-22"))}
    assert L.check_order(rows, PLAN) == []
    rows[470]["due"] = "2027-02-20"
    assert "flag 343" in L.check_order(rows, PLAN)[0] and "before flag 470" in L.check_order(rows, PLAN)[0]
    rows[470]["status"] = "DONE"                                                    # done: the next one in the order is compared with the one before it
    assert L.check_order(rows, PLAN) == []
    rows[455]["due"] = "2027-02-01"
    assert len(L.check_order(rows, PLAN)) == 1 and "flag 479" in L.check_order(rows, PLAN)[0]


def test_the_real_plan_carries_the_day_the_order_and_the_needs():
    plan = json.loads((REG / "liveready_plan_v1.json").read_text())
    assert L.d(plan["first_live_step"]["earliest"]) and len(plan["after_first_live_step"]["order"]) == 5
    assert all(str(k).isdigit() and v and all(isinstance(x, int) for x in v) for k, v in plan["needs"].items())
