"""21 Dec 2026 (flag 510; live_path_design_v1.md part 8): a few seeds of every storm, alone and in pairs, on each test run. The full record
(20 seeds each) is written by tests/storm_drives.py to records india/registrations/prelive/storms_latest.json. All switched off: the storms
switch LIVE_ORDERS on in memory only, against the stand-in Zerodha, in a scratch live folder."""
import pytest

import storm_drives as S


@pytest.fixture(autouse=True)
def back(monkeypatch):
    for mod, name in ((S.switches, "LIVE_ORDERS"), (S.switches, "ENFORCE"), (S.orders, "enforce_block"), (S.orders, "capital_money"),
                      (S.orders, "HELD_PAUSE_S"), (S.orders, "ASK_POLL_S"), (S.orders, "_watch"), (S.switches, "_tell_phone"),
                      (S.switches, "PRESENCE"), (S.orders, "PAUSE")):
        monkeypatch.setattr(mod, name, getattr(mod, name))     # whatever the drives switch, put back after
    monkeypatch.setenv("INDIA_LIVE_DIR", "unused")
    monkeypatch.setenv("INDIA_DATA_DIR", "unused")


def test_510_every_storm_alone_and_in_pairs_keeps_the_four_truths():
    res = S.drive_all(seeds=2)
    assert res["drives"] > 200 and res["failed"] == [], res["failed"][:5]


def test_510_a_drop_at_a_send_is_the_same_night_as_without_it():
    """Found 21 Dec by the first full storm drive: a 40-second Wi-Fi drop as a send reached Zerodha left the outcome unknown, the kill
    switch on and the lot held. A lost answer is now settled by reading again for up to two minutes."""
    res = S.drive_all(seeds=4, only=[[S.drop_at_send]])
    assert res["failed"] == [], res["failed"][:5]


def test_510_the_wifi_flapping_is_the_same_night_as_without_it():
    """Found 21 Dec by the full storm drive (seed 106016): a time exit inside a 40-second drop could not read the option's price and paged
    Madhav, though a minute later all was well. The price is now read again for up to a minute first."""
    res = S.drive_all(seeds=20, only=[[S.wifi_flaps]])
    assert res["failed"] == [], res["failed"][:5]
