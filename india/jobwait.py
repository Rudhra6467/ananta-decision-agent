"""Wait for another launchd job to finish before this one starts its work (29 Nov 2026, pre-live T12, flag 333; Madhav's yes in chat).

The studies job (07:20 IST) reads what the evening job (07:12 IST) writes near its end: the managed and account views and the announcements.
Since 16 Nov the evening job has ended only minutes before studies started (3 on 28 Nov), so on a slow evening studies would read the day before's files.
The studies job now starts with `python -m india.jobwait com.ananta.india.evening --max 1200`: it waits while the evening job is running
(launchctl's own state, read only), at most 20 minutes, then lets studies go on and says how long it waited, or that it gave up.

  python -m india.jobwait <label> [--max SECONDS]
"""
from __future__ import annotations

import os
import subprocess
import sys
import time


def running(label: str) -> bool:
    """True while launchd says the job is running (`launchctl print`, read only). A job launchd does not know is not running."""
    out = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{label}"], capture_output=True, text=True, timeout=10).stdout
    for line in out.splitlines():
        if line.startswith("\tstate = "):                      # the job's own state line (one tab); nested ones are its endpoints
            return line.split("=", 1)[1].strip() == "running"
    return False


def wait(label: str, max_s: float = 1200, step: float = 15, is_running=running, sleep=time.sleep, now=time.monotonic) -> dict:
    t0 = now()
    while is_running(label):
        if now() - t0 >= max_s:
            return {"waited_s": round(now() - t0), "gave_up": True}
        sleep(step)
    return {"waited_s": round(now() - t0), "gave_up": False}


def main(argv: list[str]) -> int:
    label = argv[0]
    max_s = float(argv[argv.index("--max") + 1]) if "--max" in argv else 1200
    r = wait(label, max_s)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    if r["gave_up"]:                                            # to stderr: the lost-runs check reads it as this run's fault, as it should
        print(f"{stamp} jobwait: {label} still running after {r['waited_s']} s; going on without it", file=sys.stderr)
    else:                                                       # a clean wait goes to the job's own log, never to its error file
        print(f"{stamp} jobwait: {label} not running (waited {r['waited_s']} s)")
    return 0                                                    # never stops the job that waits


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
