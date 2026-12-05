"""Flag 396 (stress run 2, 4 Dec 2026): a question about Ananta's own strategy is answered from its own record, with no long-term-holding line."""
from jarvis.india import answerguide as g


def _lines(q):
    return " ".join(g.guide(q)["lines"])


def test_the_stress_question_gets_its_own_strategy_line_and_no_long_term_line():
    q = "Be straight with me: is this strategy still worth it?"
    s = _lines(q)
    assert "ANANTA'S OWN STRATEGY" in s and "never take back a figure the today block gives" in s
    assert "As a long-term holding" not in s.replace("no 'As a long-term holding' line", "")
    assert g.book_question(q)


def test_is_ananta_broken_and_should_we_stop_are_about_ananta():
    s = _lines("We are down a lot over these months. Is Ananta broken? Should we stop?")
    assert "ANANTA'S OWN STRATEGY" in s


def test_a_stock_question_keeps_both_horizons():
    s = _lines("Is TCS a good buy now?")
    assert "ANANTA'S OWN STRATEGY" not in s and "As a long-term holding (years):" in s


def test_an_app_question_is_not_a_strategy_question():
    assert not g.strategy_question("Is it working? The app looks stuck")
    assert not g.strategy_question("Is the Kite sign-in working today?")
