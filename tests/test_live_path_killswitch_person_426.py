"""Flag 426 (live-path review LOW): 'only Madhav turns the kill switch off' was a word any script could write. Now a call from a script (no
terminal), a wrong typed phrase, or a name other than Madhav's is refused and the switch stays on; a person typing TURN OFF at a terminal
turns it off, and the record keeps the Mac's user and the terminal."""
import io
import sys

import pytest

from india.live import switches


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    monkeypatch.setattr(switches, "PRESENCE", switches._terminal_presence)   # the real check, not the suite's stand-in


class _Tty(io.StringIO):
    def isatty(self):
        return True


def test_a_script_cannot_turn_it_off(monkeypatch):
    monkeypatch.setattr(sys, "stdin", io.StringIO("TURN OFF\n"))              # piped words are not a person at a terminal
    with pytest.raises(PermissionError, match="no terminal a person is typing in"):
        switches.turn_off(by="Madhav")
    assert switches.kill_on()


def test_wrong_words_keep_it_on(monkeypatch):
    monkeypatch.setattr(sys, "stdin", _Tty("yes\n"))
    monkeypatch.setattr(sys, "stdout", _Tty())
    with pytest.raises(PermissionError, match="not TURN OFF"):
        switches.turn_off(by="Madhav")
    assert switches.kill_on()


def test_only_madhav(monkeypatch):
    with pytest.raises(PermissionError, match="only Madhav"):
        switches.turn_off(by="agent")


def test_a_person_typing_turns_it_off(monkeypatch):
    monkeypatch.setattr(sys, "stdin", _Tty("TURN OFF\n"))
    monkeypatch.setattr(sys, "stdout", _Tty())
    monkeypatch.setattr(switches.os, "ttyname", lambda fd: "/dev/ttys003")
    d = switches.turn_off(by="Madhav")
    assert not switches.kill_on()
    assert d["terminal"] == "/dev/ttys003" and d["user"]
