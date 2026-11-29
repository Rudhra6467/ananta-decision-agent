"""Flag 333 (pre-live T12, 29 Nov 2026; Madhav's yes in chat): studies waits for the evening job to finish, at most 20 minutes."""
from india import jobwait


class Clock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s


def test_waits_while_running_then_goes_on():
    c, states = Clock(), iter([True, True, True, False])
    r = jobwait.wait("com.ananta.india.evening", 1200, 15, is_running=lambda label: next(states), sleep=c.sleep, now=c.now)
    assert r == {"waited_s": 45, "gave_up": False}


def test_gives_up_at_the_limit():
    c = Clock()
    r = jobwait.wait("x", 60, 15, is_running=lambda label: True, sleep=c.sleep, now=c.now)
    assert r["gave_up"] and r["waited_s"] == 60


def test_not_running_goes_at_once():
    c = Clock()
    assert jobwait.wait("x", 1200, 15, is_running=lambda label: False, sleep=c.sleep, now=c.now) == {"waited_s": 0, "gave_up": False}


def test_reads_launchd_state_line(monkeypatch):
    class R:
        def __init__(self, out):
            self.stdout = out
    outs = {"run": "gui/501/x = {\n\tactive count = 1\n\tstate = running\n\tendpoints = {\n\t\tstate = active\n\t}\n}\n",
            "idle": "gui/501/x = {\n\tstate = not running\n\tendpoints = {\n\t\tstate = active\n\t}\n}\n", "none": ""}
    for key, want in (("run", True), ("idle", False), ("none", False)):
        monkeypatch.setattr(jobwait.subprocess, "run", lambda *a, _o=outs[key], **k: R(_o))
        assert jobwait.running("x") is want


def test_main_never_stops_the_waiting_job_and_only_a_give_up_reaches_stderr(monkeypatch, capsys):
    monkeypatch.setattr(jobwait, "wait", lambda label, max_s: {"waited_s": 1200, "gave_up": True})
    assert jobwait.main(["com.ananta.india.evening", "--max", "1200"]) == 0
    assert "going on without it" in capsys.readouterr().err
    monkeypatch.setattr(jobwait, "wait", lambda label, max_s: {"waited_s": 30, "gave_up": False})
    assert jobwait.main(["com.ananta.india.evening"]) == 0
    got = capsys.readouterr()
    assert got.err == "" and "waited 30 s" in got.out
