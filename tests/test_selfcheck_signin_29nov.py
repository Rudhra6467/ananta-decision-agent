"""Flags 165 and 210 (29 Nov 2026): a refused Kite sign-in is a HIGH India self-check line, in plain words, until a later sign-in works."""
import datetime as dt

from jarvis import selfcheck


def _t(s: str) -> float:
    return dt.datetime.fromisoformat(s).timestamp()


def _log(tmp_path, lines):
    p = tmp_path / "kite_autologin.log"
    p.write_text("\n".join(lines) + "\n")
    return p


def test_password_refused_is_high_until_a_later_ok(tmp_path):
    log = _log(tmp_path, ["2026-11-15T00:35:08+00:00 auto sign-in ok until 2026-11-16 06:00 IST",
                          "2026-11-15T02:01:20+00:00 auto sign-in FAILED: password step refused: Invalid username or password."])
    items = selfcheck._signin(_t("2026-11-15T03:00:00+00:00"), log)
    assert len(items) == 1 and items[0]["severity"] == "high" and items[0]["market"] == "india"
    assert "saved password" in items[0]["what"] and "Invalid username" not in items[0]["what"]
    log2 = _log(tmp_path, ["2026-11-15T02:01:20+00:00 auto sign-in FAILED: password step refused: Invalid username or password.",
                           "2026-11-15T17:47:58+00:00 auto sign-in ok until 2026-11-16 06:00 IST"])
    assert selfcheck._signin(_t("2026-11-15T18:00:00+00:00"), log2) == []


def test_redirect_400_has_plain_words(tmp_path):
    log = _log(tmp_path, ["2026-11-19T01:40:06+00:00 auto sign-in FAILED: no request_token in the Kite redirect chain (last status 400)",
                          "2026-11-19T02:40:10+00:00 on-demand sign-in FAILED: no request_token in the Kite redirect chain (last status 400)"])
    items = selfcheck._signin(_t("2026-11-19T03:00:00+00:00"), log)
    assert items and items[0]["severity"] == "high"
    w = items[0]["what"]
    assert "sent no sign-in code back" in w and "request_token" not in w and "Toronto" in w


def test_old_failure_and_missing_log_say_nothing(tmp_path):
    log = _log(tmp_path, ["2026-11-19T02:40:10+00:00 on-demand sign-in FAILED: no request_token in the Kite redirect chain (last status 400)"])
    assert selfcheck._signin(_t("2026-11-21T03:00:00+00:00"), log) == []       # older than 24 hours
    assert selfcheck._signin(_t("2026-11-21T03:00:00+00:00"), tmp_path / "none.log") == []


def test_listed_among_the_checks():
    assert ("signin", "the latest Kite sign-in worked") in selfcheck.CHECKS
    assert selfcheck.SOURCE_CHECK["Kite sign-in"] == "signin"
