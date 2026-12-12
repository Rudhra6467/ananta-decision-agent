"""Flag 364 with flag 448: the morning note's seal and the Duet connector's seal check leave out the same keys, so a note with sentences
taken out still reads as sealed."""
from jarvis.india import service
from jarvis.service import connector


def test_the_seal_leaves_out_the_same_keys_on_both_sides():
    assert tuple(connector.SEALED_OUT) == tuple(service.SEALED_OUT)
