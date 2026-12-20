"""Worker Mac stage S1 (Oct 15): its health, the nightly pull of finished days, and the measured NDAX costs."""
import shutil
import sqlite3
import subprocess
import time
import types


def _l1(path, coin_rows, btc=(100.0, 100.5)):
    con = sqlite3.connect(path)
    con.executescript("CREATE TABLE ndax (t INTEGER, coin TEXT, bid REAL, ask REAL, last REAL, notional24_cad REAL, ex_ms INTEGER);"
                      "CREATE TABLE binance (t INTEGER, coin TEXT, bid REAL, ask REAL, bid_qty REAL, ask_qty REAL);"
                      "CREATE TABLE fx (t INTEGER, usdcad REAL, obs_day TEXT); CREATE TABLE site (t INTEGER, ok INTEGER, ms INTEGER, detail TEXT);")
    t0 = int(time.time()) - 2 * 86400
    t0 -= t0 % 86400
    for k, (bid, ask) in enumerate(coin_rows):
        con.execute("INSERT INTO ndax VALUES (?, 'XYZ', ?, ?, NULL, NULL, NULL)", (t0 + 60 * k, bid, ask))
        con.execute("INSERT INTO binance VALUES (?, 'XYZ', ?, ?, 1, 1)", (t0 + 60 * k, 0.99 * bid / 1.4, 0.99 * ask / 1.4))
        con.execute("INSERT INTO binance VALUES (?, 'BTC', ?, ?, 1, 1)", (t0 + 60 * k, btc[0] if k == 0 else btc[1], (btc[0] if k == 0 else btc[1]) + 0.1))
        con.execute("INSERT INTO site VALUES (?, ?, 200, '')", (t0 + 60 * k, 0 if k in (1, 2) else 1))
    con.execute("INSERT INTO fx VALUES (?, 1.4, 'x')", (t0,))
    con.commit()
    con.close()
    return time.strftime("%Y-%m-%d", time.gmtime(t0))


def test_status_is_cached_and_says_why(monkeypatch):
    from jarvis.service import worker

    calls = []

    def ssh(cmd, timeout=20):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 1, "STALE · last good round 400 s ago", "")

    monkeypatch.setattr(worker, "_ssh", ssh)
    worker._CACHE.clear()
    s = worker.status()
    assert s["state"] == "STALE" and not s["ok"] and worker.status() is s and len(calls) == 1      # cached
    monkeypatch.setattr(worker, "_ssh", lambda cmd, timeout=20: (_ for _ in ()).throw(TimeoutError("no route")))
    assert worker.status(max_age_s=0)["state"] == "UNREACHABLE"


def test_pull_takes_each_finished_day_once_and_never_today(tmp_path, monkeypatch):
    from jarvis.service import worker

    src = tmp_path / "remote"
    src.mkdir()
    day = _l1(src / "x.sqlite", [(10.0, 10.1)] * 3)
    shutil.move(src / "x.sqlite", src / f"l1_{day}.sqlite")
    today = time.strftime("%Y-%m-%d", time.gmtime())
    (src / f"l1_{today}.sqlite").write_bytes(b"still being written")
    monkeypatch.setattr(worker, "_remote_files", lambda: {p.name: p.stat().st_size for p in src.iterdir()})

    def fake_run(args, **kw):
        if args[0] == "scp":
            shutil.copy(src / args[-2].rsplit("/", 1)[1], args[-1])
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(worker.subprocess, "run", fake_run)
    dest = tmp_path / "here"
    r = worker.pull(dest)
    assert [x["day"] for x in r["pulled"]] == [day] and r["pulled"][0]["ndax"] == 3 and not r["failed"]
    assert not (dest / f"l1_{today}.sqlite").exists()
    assert worker.pull(dest)["pulled"] == []                                    # never twice
    assert worker.outside_view(7, dest)["failed"] == 2 and worker.outside_view(7, dest)["windows"][0]["minutes"] == 2


def test_measured_cost_per_side_against_the_assumed_one(tmp_path):
    from jarvis.service import ndax_spreads

    _l1(tmp_path / "l1_x.sqlite", [(99.0, 101.0)] * 5)                          # 1% half-spread on a mid of 100
    (tmp_path / "l1_x.sqlite").rename(tmp_path / f"l1_{time.strftime('%Y-%m-%d', time.gmtime(time.time() - 2 * 86400))}.sqlite")
    t = ndax_spreads.table(14, tmp_path, cost_fn=lambda c: 0.006)
    row = t["coins"][0]
    assert row["coin"] == "XYZ" and row["minutes"] == 5 and row["half_spread_median_pct"] == 1.0
    assert row["cost_per_side_measured_pct"] == 1.2 and row["cost_per_side_assumed_pct"] == 0.6 and row["dearer_than_assumed"] is True
    assert abs(row["premium_vs_binance_pct"] - 1.01) < 0.02                       # NDAX mid vs Binance mid x USD/CAD
    assert ndax_spreads.summary(14, tmp_path, cost_fn=lambda c: 0.006)["dearer_than_assumed"] == ["XYZ"]


def test_health_calls_the_worker_quiet_only_after_2_hours(tmp_path, monkeypatch):
    """15 minutes until 24 Nov 2026; Madhav then chose 2 hours (the worker keeps recording, and the pull catches up)."""
    from jarvis.service import health, worker

    (tmp_path / ".ssh").mkdir()
    (tmp_path / ".ssh" / "ananta_worker").write_text("key")
    monkeypatch.setattr(health.Path, "home", staticmethod(lambda: tmp_path))
    monkeypatch.setattr(worker, "status", lambda: {"ok": False, "state": "UNREACHABLE", "line": "no route", "checked_t": 0})
    monkeypatch.setitem(health.STATE, "check_worker", True)
    health.STATE.pop("worker_bad_t", None)
    j = types.SimpleNamespace(dir=tmp_path)
    get = lambda url, timeout=5.0: (200, {})  # noqa: E731
    t0 = 2_000_000_000
    assert health.checks(j, get=get, now=t0)["worker"]["ok"] is True                 # one bad answer is not an outage
    assert health.checks(j, get=get, now=t0 + 38 * 60)["worker"]["ok"] is True       # this morning's longest gap: no alarm
    assert health.checks(j, get=get, now=t0 + 119 * 60)["worker"]["ok"] is True
    w = health.checks(j, get=get, now=t0 + 121 * 60)["worker"]
    assert w["ok"] is False and "has not answered for" in w["detail"]            # 20 Dec 2026: plain words, no ssh line
    health.STATE.pop("worker_bad_t", None)


def test_the_worker_alerts_after_10_minutes_reminds_and_says_when_back(tmp_path, monkeypatch):
    """Madhav's yes (Oct 15): the worker tells his phone when the public page has not answered for 10 minutes (the main Mac
    asleep or frozen, as on Oct 12 and 13), reminds every 3 hours, and says when it is back; never for a one-minute blip."""
    import importlib.util
    import pathlib

    monkeypatch.setenv("ANANTA_WORKER_HOME", str(tmp_path))
    p = pathlib.Path(__file__).resolve().parents[1] / "worker" / "collector.py"
    spec = importlib.util.spec_from_file_location("collector_under_test", p)
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    assert c.alert("x", "y") == "off"                                     # no alert.json: no note
    sent = []
    monkeypatch.setattr(c, "alert", lambda title, body: sent.append(title) or "sent")
    t = 2_000_000_000
    c.watch_site(t, False, "502")
    c.watch_site(t + 60, True, "")                                        # a blip: nothing
    assert sent == []
    for k in range(12):
        c.watch_site(t + 120 + 60 * k, False, "HTTP Error 502")
    assert sent == ["Ananta: the main Mac or the site is down"]            # at t + 720: 10 minutes after t + 120
    c.watch_site(t + 720 + 3 * 3600 - 60, False, "HTTP Error 502")
    assert len(sent) == 1
    c.watch_site(t + 720 + 3 * 3600, False, "HTTP Error 502")
    assert sent[-1] == "Ananta: still down"
    c.watch_site(t + 720 + 3 * 3600 + 60, True, "")
    assert sent[-1] == "Ananta is reachable again" and len(sent) == 3


def test_the_collector_records_its_alerts_in_the_day_file_and_the_main_mac_reads_them(tmp_path, monkeypatch):
    """The gate (ops_outages) needs proof that the alert was on and that notes were sent: each day's file gets an 'armed' row when
    alert.json exists, every note tried is a row (down, still_down, back), and `alert-test` adds a 'test' row. outside_view reads them;
    a day recorded by the v1.0 collector has no such table and still reads."""
    import importlib.util
    import pathlib
    import sqlite3

    from jarvis.service import worker

    monkeypatch.setenv("ANANTA_WORKER_HOME", str(tmp_path))
    p = pathlib.Path(__file__).resolve().parents[1] / "worker" / "collector.py"
    spec = importlib.util.spec_from_file_location("collector_alerts", p)
    c = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(c)
    notes = []
    down = {"on": True}

    def get(url, timeout=0):
        if down["on"]:
            raise OSError("HTTP Error 502")
        return {}
    monkeypatch.setattr(c, "get", get)
    t = 2_000_000_000 - 2_000_000_000 % 86400 + 3600
    con = c.db(t)
    for k in range(12):                                                                # 12 failed minutes, no alert.json yet
        c.site(con, t + 60 * k)
    assert con.execute("SELECT COUNT(*) FROM alerts").fetchone()[0] == 0                          # no file: nothing armed, nothing tried
    monkeypatch.setattr(c, "alert", lambda title, body: notes.append(title) or "sent")
    c.STATE.update(down_since=None, alerted_t=None)
    (tmp_path / "alert.json").write_text('{"server": "https://x.invalid", "topic": "t"}')
    t2 = t + 3600
    for k in range(12):
        c.site(con, t2 + 60 * k)
    down["on"] = False
    c.site(con, t2 + 60 * 12)                                                           # back
    con.commit()
    rows = [tuple(r) for r in con.execute("SELECT t, kind, result FROM alerts ORDER BY t")]
    assert [r[1:] for r in rows] == [("armed", "on"), ("down", "sent"), ("back", "sent")]
    assert rows[1][0] == t2 + 600                                                       # minute 10 of the outage
    day = time.strftime("%Y-%m-%d", time.gmtime(t))
    con.close()
    dest = tmp_path / "pulled"
    dest.mkdir()
    (dest / f"l1_{day}.sqlite").write_bytes((tmp_path / "data" / f"l1_{day}.sqlite").read_bytes())
    old = sqlite3.connect(dest / "l1_2020-01-01.sqlite")                               # a v1.0 day: no alerts table
    old.execute("CREATE TABLE site (t INTEGER, ok INTEGER, ms INTEGER, detail TEXT)")
    old.execute("INSERT INTO site VALUES (1, 1, 5, '')")
    old.commit()
    old.close()
    monkeypatch.setattr(worker.time, "time", lambda: t + 86400)
    v = worker.outside_view(30, dest)
    assert [a["kind"] for a in v["alerts"]] == ["armed", "down", "back"]
    assert v["windows"][0]["t0"] == t and v["windows"][0]["minutes"] == 12 and v["windows"][1]["t0"] == t2
    assert worker.alert_armed_now() is None                                              # no status read yet
    worker._CACHE["status"] = {"ok": True, "state": "OK", "line": "OK · x · outside alert on · v1.1", "checked_t": 0}
    assert worker.alert_armed_now() is True
    worker._CACHE["status"] = {"ok": True, "state": "OK", "line": "OK · x · outside alert off · v1.1", "checked_t": 0}
    assert worker.alert_armed_now() is False
    worker._CACHE.pop("status", None)
