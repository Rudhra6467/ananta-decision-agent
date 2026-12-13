"""25 Oct audit: the firewall's allowlist names each India-app reference by file and pattern; anything else still fails, and order endpoints
built on a base constant are now seen by the sign-in scope check."""
from pathlib import Path

from india import firewall


def _agent(tmp_path: Path) -> Path:
    b = tmp_path / "ananta-agent-research"
    (b / "jarvis" / "india").mkdir(parents=True)
    (b / "src" / "india").mkdir(parents=True)
    return b


def test_allowlisted_reference_passes_and_a_new_one_fails(tmp_path, monkeypatch):
    b = _agent(tmp_path)
    (b / "jarvis/india/views.py").write_text('DATA = "~/ananta_data/india"\n')
    monkeypatch.setattr(firewall, "AGENT_DIRS", [b])
    ok, note, extra = firewall.check_static()
    assert ok and len(extra["allowed"]) == 1
    (b / "jarvis/india/views.py").write_text('DATA = "~/ananta_data/india"\nimport duckdb; duckdb.connect("india.duckdb")\n')   # a new pattern in an allowed file
    assert firewall.check_static()[0] is False
    (b / "jarvis/other.py").write_text('p = "~/ananta_data/india/silver"\n')                                                      # any other file
    (b / "jarvis/india/views.py").write_text('DATA = "~/ananta_data/india"\n')
    assert firewall.check_static()[0] is False


def test_order_endpoint_on_a_base_constant_is_caught(tmp_path, monkeypatch):
    b = _agent(tmp_path)
    ka = b / "src/india/kite_auth.py"
    ka.write_text('KITE_WEB = "https://kite.zerodha.com"\nu = f"{KITE_WEB}/api/login"\nv = f"{KITE_WEB}/api/twofa"\n')
    monkeypatch.setattr(firewall, "AGENT_DIRS", [b])
    assert firewall.check_kite_auth()[0]
    ka.write_text(ka.read_text() + 'w = f"{KITE_WEB}/oms/orders/regular"\n')
    ok, note, _ = firewall.check_kite_auth()
    assert not ok and "oms/orders" in note


def test_preopen_read_is_named_with_its_reason():
    """6 Nov morning review: jarvis/india/preopen.py (5 Nov) shipped without its allowlist line and the static scan failed on it."""
    reason = firewall.ALLOWED_REFS[("jarvis/india/preopen.py", r"ananta_data/india")]
    assert "paper/preopen" in reason
    assert ("jarvis/selfknow.py", r"ananta_data/india") not in firewall.ALLOWED_REFS   # outside the India app: Madhav's call, not allowed here


def test_askwords_is_named_and_selfcheck_is_not():
    """9 Nov morning review: jarvis/india/askwords.py (8 Nov) shipped without its allowlist line; selfcheck.py's India path moved into
    jarvis/india/selfparts.py instead of being allowed (a file outside the India app is Madhav's call)."""
    reason = firewall.ALLOWED_REFS[("jarvis/india/askwords.py", r"ananta_data/india")]
    assert "quotebook_names" in reason and "read-only" in reason
    assert ("jarvis/selfcheck.py", r"ananta_data/india") not in firewall.ALLOWED_REFS


def test_readiness_plan_readers_are_named_for_records_only(tmp_path, monkeypatch):
    """7 Dec morning review (flag 418; Madhav's yes in the app, 6 Dec): the three files of 5 Dec that read the readiness plan are allowed for
    the records checkout only; the same files reaching India's data still fail."""
    for rel in ("jarvis/service/openlist.py", "tests/test_india_liveready_facts.py", "tests/test_india_golive_facts_t6.py"):
        reason = firewall.ALLOWED_REFS[(rel, r"ananta-records")]
        assert "read-only" in reason and "no India data" in reason
        assert (rel, r"ananta_data/india") not in firewall.ALLOWED_REFS
    b = _agent(tmp_path)
    (b / "jarvis/service").mkdir(parents=True)
    f = b / "jarvis/service/openlist.py"
    f.write_text('RECORDS = "~/code/ananta-records"\n')
    monkeypatch.setattr(firewall, "AGENT_DIRS", [b])
    assert firewall.check_static()[0]
    f.write_text('RECORDS = "~/code/ananta-records"\nD = "~/ananta_data/india"\n')
    assert firewall.check_static()[0] is False


def test_duet_connector_is_named_and_a_sealed_folder_still_fails(tmp_path, monkeypatch):
    """13 Dec (flag 465; Madhav's yes in the app, Sun 13 Dec 8:19 Toronto): the read-only Duet connector may name the records checkout and
    India's data folder; the same file naming a sealed folder or the ledger still fails."""
    for pat in (r"ananta-records", r"ananta_data/india"):
        reason = firewall.ALLOWED_REFS[("jarvis/service/connector.py", pat)]
        assert "read-only" in reason and "writes nothing" in reason and "sealed folder" in reason
    b = _agent(tmp_path)
    (b / "jarvis/service").mkdir(parents=True)
    f = b / "jarvis/service/connector.py"
    f.write_text('R = "~/code/ananta-records"\nD = "~/ananta_data/india"\n')
    monkeypatch.setattr(firewall, "AGENT_DIRS", [b])
    assert firewall.check_static()[0]
    f.write_text('R = "~/code/ananta-records"\nD = "~/ananta_data/india"\nS = "sealed/silver"\n')
    assert firewall.check_static()[0] is False
