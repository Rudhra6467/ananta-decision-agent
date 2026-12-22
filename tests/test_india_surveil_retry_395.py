"""7 Dec 2026, flag 395: NSE's surveillance list answered 403 at 12:45 and 02:30 and 200 later; one try made two nights unclean. The fetch
now tries once more after a pause on a new session; a second refusal still raises (the clean-night rule is Madhav's). No network."""
import pytest

from india import surveil


class _Resp:
    def __init__(self, code):
        self.code = code

    def raise_for_status(self):
        if self.code >= 400:
            raise RuntimeError(f"HTTP {self.code}")

    def json(self):
        return {"data": [1, 2]}


def _patch(monkeypatch, codes):
    calls = {"sessions": 0}

    class _S:
        def get(self, url, headers=None, timeout=None):
            return _Resp(codes.pop(0))

    def sess():
        calls["sessions"] += 1
        return _S()
    monkeypatch.setattr(surveil.results, "_session", sess)
    monkeypatch.setattr(surveil.nse, "_global_slot", lambda *a, **k: None)
    return calls


def test_a_403_then_200_is_fetched_on_the_second_try_after_a_pause(monkeypatch):
    calls = _patch(monkeypatch, [403, 200])
    waits = []
    assert surveil._get("u", sleep=waits.append) == {"data": [1, 2]}
    assert waits == [surveil.RETRY_WAIT_S] == [60] and calls["sessions"] == 2


def test_two_refusals_still_fail_the_step(monkeypatch):
    _patch(monkeypatch, [403, 403])
    waits = []
    with pytest.raises(RuntimeError, match="403"):
        surveil._get("u", sleep=waits.append)
    assert waits == [60]


def test_a_first_success_never_waits(monkeypatch):
    _patch(monkeypatch, [200])
    waits = []
    surveil._get("u", sleep=waits.append)
    assert waits == []
