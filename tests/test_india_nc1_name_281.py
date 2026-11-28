"""Flag 281 (28 Nov 2026): the India Ask and voice say 'the news study', never the code NC1."""
from jarvis.india import askwords


def test_nc1_has_a_plain_name():
    assert askwords.name("NC1").startswith("the news study")
    assert "NC1" not in askwords.name("NC1")


def test_nc1_is_caught_as_a_code_in_answers():
    assert askwords.CODE_RE.search("as NC1 found, moves fade")
    assert not askwords.CODE_RE.search("NC12 is not a study")
