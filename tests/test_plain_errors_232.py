"""Flag 232 (audit 23 Nov, IA29, IA82): asked what went wrong, India answers pasted the raw 'HTTP Error 400: Bad Request' line instead of a
plain reason. Known raw errors are now said in plain words in every answer and in the self-check's tail. Tested without the model."""
from jarvis import selfcheck
from jarvis.india import ask


def test_the_23_nov_case():
    a = ask.plain_errors("The 10:20 update was not sent: HTTP Error 400: Bad Request.")
    assert "HTTP Error" not in a and "credit had run out" in a


def test_other_known_errors():
    cases = {"kiteconnect.exceptions.TokenException: Incorrect `api_key` or `access_token`.": "Zerodha sign-in had expired",
             "requests.exceptions.ReadTimeout(read timeout=10)": "took too long",
             "HTTP Error 503: Service Unavailable.": "other side had a fault",
             "HTTP Error 429: Too Many Requests": "too many requests",
             "ConnectionError(Max retries exceeded)": "connection failed"}
    for raw, words in cases.items():
        out = ask.plain_errors(f"The job failed: {raw}")
        assert words in out and "Error" not in out.replace("error", ""), (raw, out)


def test_ordinary_words_are_untouched():
    t = "The Nifty closed at 26,100; the options line made 400 rupees on the 503rd decision."
    assert ask.plain_errors(t) == t


def test_the_self_check_tail_is_plain(monkeypatch, tmp_path):
    monkeypatch.setattr(ask, "ASK_DIR", tmp_path)
    found = {"items": [{"market": "india", "severity": "high", "source": "jobs", "what": "the 10:20 update failed: HTTP Error 400: Bad Request"}]}
    monkeypatch.setattr(selfcheck, "check", lambda market=None, now=None: found)
    out = ask.oversight_nudge("t1", "", question="What went wrong?")
    assert out and "HTTP Error" not in out and "refused" in out
