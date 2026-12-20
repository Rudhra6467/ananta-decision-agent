"""20 Dec 2026 (Madhav in chat: "the notifications and stuff, all that just needs on my phone. No other phone needs it. 17 Pro ... only that one
gets the notifications and stuff. Remaining people only get to see when they open the app"). Until then every phone signed in as the owner got
every note: two phones from 17 Nov, three from 19 Dec."""
import json

import pytest

from jarvis.service import core


def _j(tmp_path, monkeypatch, db="jarvis.sqlite"):
    monkeypatch.setenv("ANANTA_EXPO_TOKENS", str(tmp_path / "keys" / "expo_push_tokens.json"))
    t = {"now": 1_800_000_000}
    j = core.Jarvis(tmp_path, owner_email="owner@x.com", password_hash=core.hash_password("correct horse 1"), secret="s" * 40, now=lambda: t["now"], db_file=db)
    return j, t, tmp_path / "keys" / "expo_push_tokens.json"


def _tok(n):
    return f"ExponentPushToken[{n}]"


def test_only_the_17_pro_rings(tmp_path, monkeypatch):
    j, t, f = _j(tmp_path, monkeypatch)
    for n, d in enumerate(("iPhone 17 Pro", "iPhone 14 Pro", "iPhone 16", "iPhone 17 Pro Max", "phone")):
        t["now"] += 60
        j.register_push("owner@x.com", _tok(n), d)
        assert json.loads(f.read_text()) == [_tok(0)], d + " signed in and changed who rings"


def test_a_new_install_on_his_phone_takes_over_and_he_is_never_rung_twice(tmp_path, monkeypatch):
    j, t, f = _j(tmp_path, monkeypatch)
    for n in ("old", "new"):
        t["now"] += 60
        j.register_push("owner@x.com", _tok(n), "iPhone 17 Pro")
    assert json.loads(f.read_text()) == [_tok("new")]
    t["now"] += 60
    j.register_push("owner@x.com", _tok("old"), "iPhone 17 Pro")
    assert json.loads(f.read_text()) == [_tok("old")]


def test_a_guest_never_touches_the_owners_phone_list(tmp_path, monkeypatch):
    j, t, f = _j(tmp_path, monkeypatch)
    j.register_push("owner@x.com", _tok("his"), "iPhone 17 Pro")
    (tmp_path / "g").mkdir()
    g = core.Jarvis(tmp_path / "g", owner_email="guest@x.com", password_hash=core.hash_password("correct horse 1"), secret="s" * 40,
                    now=lambda: 1_800_000_100, db_file="jarvis_guest_lee.sqlite")
    for d in ("iPhone 17 Pro", "iPhone 16"):
        g.register_push("guest@x.com", _tok("guest"), d)
        assert json.loads(f.read_text()) == [_tok("his")]


def test_another_phone_one_day(tmp_path, monkeypatch):
    j, t, f = _j(tmp_path, monkeypatch)
    monkeypatch.setenv("ANANTA_NOTES_PHONE", "iPhone 18 Pro")
    j.register_push("owner@x.com", _tok("18"), "iPhone 18 Pro")
    assert json.loads(f.read_text()) == [_tok("18")]
    with pytest.raises(ValueError):
        j.register_push("owner@x.com", "nothing", "iPhone 18 Pro")
