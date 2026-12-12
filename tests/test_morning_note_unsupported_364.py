"""Flag 364 (2 Dec, seen 8 times): India's morning note said things its facts do not show; its own reviewer named them and held the note
back from the phone, but the words stayed in the note on file. A sentence the reviewer quotes as invented or unsupported is now taken out
of the stored note; what was taken out is kept beside it. Other corrections leave the words as written. Tested without the model."""
from jarvis.india import service

WORDS = ("Nifty looks set to open lower. None of your stocks filed anything since Tuesday's close, and the facts list no results meetings "
         "ahead for them. A good day leaves the paper account steady or higher; a bad day pushes toward the loss stop. "
         "With GIFT Nifty indicating down, the plan says no trade.")
REVIEW = ("Held back from the phone. Corrections: \"the facts list no results meetings ahead for them\": the facts only say nothing was filed "
          "since Tuesday's close.; \"A good day leaves the paper account steady or higher; a bad day pushes toward the loss stop\": this is "
          "invented.; \"With GIFT Nifty indicating down, the plan says no trade\": this holds only for Nifty.")


def test_unsupported_sentences_leave_the_note():
    kept, dropped = service.drop_unsupported(WORDS, REVIEW)
    assert len(dropped) == 2
    assert "results meetings" not in kept and "good day" not in kept
    assert kept.startswith("Nifty looks set to open lower.") and "the plan says no trade" in kept


def test_no_corrections_keeps_the_words():
    assert service.drop_unsupported(WORDS, "Faithful to the facts.") == (WORDS, [])


def test_the_seal_leaves_out_what_was_taken_out():
    assert {"words_as_written", "words_taken_out"} <= set(service.SEALED_OUT)
