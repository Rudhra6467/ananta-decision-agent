"""Flag 152, second half (Madhav in chat, 13 Dec 2026 ~10:25 Toronto: 'Yes to all recommendations'; display only). On 5 of 11 sessions
(27 Nov, 2, 4, 10 and 11 Dec) the ten heavy stocks still showed their previous closes at 09:09 and the stock half said nothing. Then the
stocks alone are read again at 09:14 and the stock half is replaced, named; no second phone note; a first read with prices is left alone."""
import datetime as dt

from jarvis.india import preopen

IST = preopen.IST


def _fetch(stocks_moved: bool):
    from jarvis.india import livesession

    def f(syms):
        livesession._CACHE.clear()
        out = {}
        for s in syms:
            last = 101.0 if (stocks_moved or s.startswith("NSE:NIFTY")) else 100.0
            if stocks_moved and s in ("NSE:SBIN", "NSE:ITC"):
                last = 99.0
            out[s] = {"last_price": last, "ohlc": {"close": 100.0}}
        return out
    return f


def _clock(*times):
    it = iter(times)
    last = [None]

    def now():
        try:
            last[0] = next(it)
        except StopIteration:
            pass
        return last[0]
    return now


def test_an_empty_stock_half_is_read_again_at_0914_and_named():
    from jarvis.india import livesession
    livesession._CACHE.clear()
    d = preopen.read(_fetch(False), now=dt.datetime(2026, 12, 11, 9, 9, 5, tzinfo=IST))
    assert d["heavy"]["n"] == 0 and d["index_moved"]
    livesession._CACHE.clear()                  # quotes are cached for a minute; the real second read comes five minutes later
    slept = []
    d = preopen.heavy_again(d, fetch=_fetch(True), now=_clock(dt.datetime(2026, 12, 11, 9, 9, 6, tzinfo=IST),
                                                            dt.datetime(2026, 12, 11, 9, 14, 5, tzinfo=IST)), sleep=slept.append)
    assert slept == [299.0] and d["heavy"]["n"] == 10 and d["heavy"]["up"] == 8 and d["heavy"]["read_at"] == "09:14"
    assert d["heavy_second_read"] == "taken" and d["taken_at"].startswith("2026-12-11T09:09")      # the 09:09 index read stands
    w = preopen.words(d)
    assert "8 of 10 heavy stocks indicated higher" in w and "read again at 09:14 IST" in w and "nothing trades on them" in w


def test_a_first_read_with_prices_is_left_alone():
    from jarvis.india import livesession
    livesession._CACHE.clear()
    d = preopen.read(_fetch(True), now=dt.datetime(2026, 12, 9, 9, 9, 5, tzinfo=IST))
    before = dict(d)
    slept = []
    assert preopen.heavy_again(d, fetch=_fetch(True), sleep=slept.append) == before and slept == []


def test_never_after_0914_45():
    d = {"heavy": {"n": 0}}
    out = preopen.heavy_again(d, fetch=_fetch(True), now=_clock(dt.datetime(2026, 12, 11, 9, 15, 2, tzinfo=IST)), sleep=lambda s: None)
    assert out["heavy"] == {"n": 0} and out["heavy_second_read"].startswith("not taken")


def test_no_second_phone_note(tmp_path, monkeypatch):
    """main(): the note goes once, at 09:09; the second read only rewrites the file."""
    from jarvis.india import livesession
    monkeypatch.setattr(preopen, "OUT", tmp_path)
    monkeypatch.setattr(livesession, "is_session", lambda day: True)
    monkeypatch.setattr(preopen, "second_look", lambda d: d)
    monkeypatch.setattr(preopen, "read", lambda fetch=None, now=None: {"day": "2026-12-11", "taken_at": "2026-12-11T09:09:05+05:30", "error": None,
                                                                       "indexes": {}, "stocks": {}, "index_moved": False, "heavy": {"n": 0}})
    calls = []
    monkeypatch.setattr(preopen, "heavy_again", lambda d: calls.append(1) or {**d, "heavy": {"n": 10, "up": 6, "down": 4, "avg_pct": 0.2, "read_at": "09:14"}})
    assert preopen.main([]) == 0 and calls == [1]
    import json
    saved = json.loads((tmp_path / "2026-12-11.json").read_text())
    assert saved["heavy"]["read_at"] == "09:14" and "pushed_at" not in saved          # no index move: no note at all, and none added later
