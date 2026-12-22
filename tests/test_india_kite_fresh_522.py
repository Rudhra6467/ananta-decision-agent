"""22 Dec 2026 (found before the rehearsal job, flag 522, was installed; flag 561): a Kite client kept past 6 am IST, as a night with a lot
held to the next open keeps it, used the token it was made with, so at 09:15 IST the next morning every read was refused and a new
sign-in was forced. It now takes the token stored since, and the order module does the same before a send. Fakes only: no real token,
no real sign-in, nothing reaches the network."""
import datetime as dt
import json

import pytest
import requests

from india import kite, orders
from india.live import switches


class _R:
    def __init__(self, code, body):
        self.status_code, self._b, self.text = code, body, json.dumps(body)

    def json(self):
        return self._b

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code}")


def _store(tok: str, hours: float = 6.0) -> None:
    exp = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=hours)).isoformat()
    kite.TOKEN_FILE.write_text(json.dumps({"api_key": "key", "access_token": tok, "user_id": "U", "expires_at": exp}))


@pytest.fixture
def k(tmp_path, monkeypatch):
    for name, val in (("TOKEN_FILE", tmp_path / "t.json"), ("AUTO_ENV", tmp_path / "auto.env"), ("AGENT_REPO", tmp_path / "repo"),
                      ("AGENT_PY", tmp_path / "py"), ("ATTEMPTS_FILE", tmp_path / "attempts.json"), ("REFUSALS_LOG", tmp_path / "refusals.log"),
                      ("NOTE_STAMP", tmp_path / "note.json")):
        monkeypatch.setattr(kite, name, val)
    monkeypatch.setenv("ANANTA_NTFY_TOPIC", "")
    signed = []
    monkeypatch.setattr(kite, "try_auto_login", lambda force=False: signed.append(force) or False)
    _store("first")
    c = kite.Kite(rate_per_s=1e9)
    used = []

    def get(url, params=None, timeout=None):
        tok = c.s.headers["Authorization"].rsplit(":", 1)[-1]
        used.append(tok)
        if tok == "dead":
            return _R(403, {"status": "error", "error_type": "TokenException"})
        return _R(200, {"status": "success", "data": {"ok": tok}})
    monkeypatch.setattr(c.s, "get", get)
    c.used, c.signed = used, signed
    return c


def test_522_a_client_kept_past_6am_reads_with_the_token_stored_since(k):
    assert k.get("/quote") == {"ok": "first"}
    _store("second")                                    # the morning's sign-in, by the job or by hand
    assert k.get("/quote") == {"ok": "second"} and k.signed == []
    assert k.get("/quote") == {"ok": "second"}          # and stays on it


def test_522_an_expired_or_unchanged_store_changes_nothing(k):
    k.get("/quote")
    _store("old", hours=-1)                             # written, but already past its 6 am: not taken
    assert k.get("/quote") == {"ok": "first"} and k.used[-1] == "first"


def test_522_a_send_carries_the_token_stored_since(k, monkeypatch):
    sent = []

    def request(method, url, data=None, timeout=None):
        sent.append(k.s.headers["Authorization"].rsplit(":", 1)[-1])
        return _R(200, {"status": "success", "data": {"order_id": "1"}})
    monkeypatch.setattr(k.s, "request", request)
    monkeypatch.setattr(switches, "require_send", lambda reduce_only=False: None)
    _store("second")
    orders._http(k, {"method": "PUT", "path": "/orders/regular/1", "data": {"price": "1"}})
    assert sent == ["second"]


def test_522_a_refused_token_with_a_newer_one_stored_needs_no_sign_in(k, monkeypatch):
    k._use({"api_key": "key", "access_token": "dead"})   # the client's own token died; the stored one is newer and alive
    _store("second")
    k._stamp = None
    assert k.get("/quote") == {"ok": "second"} and k.signed == []
