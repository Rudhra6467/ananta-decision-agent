"""Pre-live T4 (27 Nov 2026), flag 303: two India blocks showed an older figure without its time, beside a live count on the same page: the
morning view's 'Our chances, honestly' (21 sessions) next to the options row's '22 of 20 sessions', and the allocation's options grade ('21
sessions traded so far; the fear gauge is at 17.6', built 01:46 UTC). Each now says when it was built. Display code only."""
import datetime as dt
import inspect
import json

from jarvis.india import places, views


def test_as_of_words():
    now = dt.datetime.now(dt.timezone.utc).replace(second=0, microsecond=0)
    ist = now.astimezone(views.IST)
    assert views.as_of_words(now.isoformat()) == f"as of the {ist:%H:%M} IST build"
    old = now - dt.timedelta(days=3)
    assert views.as_of_words(old.isoformat(), "view").endswith(f"IST view of {old.astimezone(views.IST):%-d %b}")
    assert views.as_of_words(None) == "" and views.as_of_words("not a time") == ""
    assert views.as_of_words("2026-12-03T01:47:11+00:00").startswith("as of the 07:17 IST build")


def test_the_allocation_options_grade_carries_its_build_time():
    opt = {"grade": "A", "why": "25 sessions traded so far; the fear gauge is at 15.8"}
    out = views.options_with_time(opt, "2026-12-03T01:47:11+00:00")
    assert out["why"].startswith("25 sessions traded so far; the fear gauge is at 15.8 (as of the 07:17 IST build") and out["grade"] == "A"
    assert views.options_with_time(out, "2026-12-03T01:47:11+00:00") == out                  # never said twice
    assert views.options_with_time(opt, None) == opt and views.options_with_time(None, "2026-12-03T01:47:11+00:00") is None
    assert "options_with_time(out.get(\"options\"), v.get(\"built_at\"))" in inspect.getsource(views.allocation_plan)


def test_the_morning_page_says_when_the_view_was_built():
    m = {"session_words": "Thu 3 Dec", "view": ["a"], "chances": ["The options line has 21 sessions on record."], "watch": [],
         "built_at": "2026-12-03T03:00:09+00:00"}
    page = json.dumps(places.morning_page(m), ensure_ascii=False)
    assert "Our chances, honestly · as of the 08:30 IST view" in page
