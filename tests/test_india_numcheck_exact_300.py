"""Pre-live T7 (27 Nov 2026), flag 300: the answer guard let a made-up figure through. IA79's Rs 63,766 (Rs 58,355 + Rs 5,411, the model's
own sum) passed because any rupee figure within 2% of a fact figure passed (Rs 62,576 and Rs 64,797 were in the facts for other reasons).
A rupee figure said to the rupee must now equal a fact figure, and one that is the sum or difference of two is named as worked out."""
from jarvis.india import numcheck

FACTS = {"book": {"value_inr": 58355, "cash_inr": 5411, "other_inr": 62576, "peak_inr": 64797, "premium_paid_inr_per_lot": 24699,
                  "net_rs": -7253.5, "fill": "bought near Rs 124.50"}}


def test_ia79_a_sum_said_to_the_rupee_is_caught_and_named():
    p = numcheck.check("Your book is worth Rs 63,766 now.", FACTS)
    assert len(p) == 1 and p[0].startswith("the figure Rs 63,766 is not in the facts") and "worked out (Rs 5,411 + Rs 58,355)" in p[0]
    assert numcheck.figures(p) == ["Rs 63,766"]


def test_a_fact_said_to_the_rupee_passes():
    assert numcheck.check("It is worth Rs 58,355 with Rs 5,411 in cash; the premium was Rs 24,699; it bought near Rs 124.50.", FACTS) == []
    assert numcheck.check("The trade lost Rs 7,253 after costs.", FACTS) == []          # a fact in paise, said to the rupee
    assert numcheck.check("The trade lost Rs 7,254 after costs.", FACTS) == []


def test_about_and_round_figures_keep_their_rounding():
    assert numcheck.check("About Rs 63,000 in all.", {"x_inr": 62576}) == []
    assert numcheck.check("Roughly Rs 64,800 at its peak.", FACTS) == []
    assert numcheck.check("It is worth about Rs 63,766.", {"x_inr": 63500}) == []      # said as 'about': within 2% stands


def test_the_3_nov_case_is_still_caught():
    assert numcheck.check("A Bank Nifty lot's premium was about Rs 53,500.", FACTS) != []
