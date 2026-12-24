"""The runner's storm drives (flag 510; india/registrations/live_path_design_v1.md part 8, "The storm drives"). Switched off.

Whole made-up live nights through the real runner (india/live/runner.py) against the stand-in Zerodha (tests/live_zerodha.py), each with
one trouble put in, then every pair of troubles, each on many seeds (the market's path, the exit kind and when the trouble comes). After
every night the four truths are checked: never short; never more than one lot; never an open lot without a stop at Zerodha or a page to
Madhav; the record equal to Zerodha. A night that breaks one is a failed storm, and a finding.

    python tests/storm_drives.py [--seeds N] [--out DIR]     writes storms_latest.json and storms_latest.md in DIR (default: print)

Nothing reaches the network: LIVE_ORDERS is switched on in memory only, against the stand-in, in a scratch live folder. It lives with the
tests, not in scripts/, on purpose: the live path's guards hold that no script sets LIVE_ORDERS or imports the order code to send.
tests/test_live_storms_510.py drives a few seeds of every trouble on each test run; this file's main writes the full record."""
from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

from india import orders  # noqa: E402
from india.live import reconcile, rules, runner, switches  # noqa: E402
from live_zerodha import IST, SYM, Clock, Zerodha  # noqa: E402

DAY, NXT = "2026-12-22", "2026-12-23"
EXITS = ("ATRSTOP", "T1130", "T1515", "NEXTOPEN")


def at(day: str, hh: int, mm: int, ss: int = 0) -> dt.datetime:
    return dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hh, mm, ss), tzinfo=IST).astimezone(dt.timezone.utc)


def ist_at(m: int, day: str = DAY) -> dt.datetime:
    """Minute m from 09:15 IST of `day`."""
    return at(day, 9, 15) + dt.timedelta(minutes=m)


def market(rng: random.Random):
    """A made-up Bank Nifty day: a random walk with a drift, sometimes a fast fall through the stops."""
    steps, lv = [], 63400.0
    drift = rng.choice((-6.0, -2.0, 0.0, 2.0, 6.0))
    crash_at = rng.choice((None, None, rng.randrange(30, 300)))
    for m in range(375):
        lv += drift + rng.gauss(0, 18)
        if crash_at is not None and m == crash_at:
            lv -= rng.choice((450.0, 700.0, 900.0))
        steps.append(round(lv, 2))
    return (lambda m: steps[max(0, min(374, int(m)))]), crash_at


def plan(exit_: str) -> rules.Plan:
    return rules.Plan(date=DAY, index="BANKNIFTY", point="D1", exit=exit_, tradingsymbol=SYM, lot=30, price=900.0, expiry="2026-12-29",
                      extra={"delta": 0.5, "index_entry": 63400.0, "index_stop": 63000.0, "intraday_stop": 63000.0,
                             "time_backstop_index": 63000.0, "next_session": NXT,
                             # flag 572: the backstop from the option valued at the stop, as rules.stop_inputs gives it live
                             "stop_share": STOP_SHARE,
                             # flag 578: and the option valued 1.25 stops away, widened on the index, where the backstop sits
                             "backstop_share": BACKSTOP_SHARE})


STOP_SHARE = rules.stop_share(900.0, 63450.0, 63400.0, 6 / 365, True, -400.0)
BACKSTOP_SHARE = rules.stop_share(900.0, 63450.0, 63400.0, 6 / 365, True, -400.0 * rules.BACKSTOP_WIDEN_INDEX)


def too_far(trigger: float, option_price: float, backstop_share: float) -> bool:
    """24 Dec 2026 (flag 578): is the backstop under the option's value 1.25 stops away (backstop_share, rules.stop_inputs), by more
    than two price steps of rounding? Then it fires only after a bigger move than the design allows. A check of the storms (the morning
    hunt has its own, P10:far), never a live step. (A first look at 1.5 stops let the storms' own deep option pass with the fault.)"""
    try:
        return float(trigger) < float(option_price) * float(backstop_share) - 2 * orders.TICK
    except (TypeError, ValueError):
        return False


def far_backstops(ledger: list[dict]) -> list[str]:
    """Flag 578: a first backstop (what 'gtt') under the option's value 1.25 stops away fires only after a bigger move than designed."""
    import json as _json
    out = []
    for r in ledger:
        if r.get("what") != "gtt" or r.get("step") != "before":
            continue
        try:
            c = _json.loads((r.get("data") or {}).get("condition") or "{}")
            trig, last = float(c["trigger_values"][0]), float(c["last_price"])
        except (KeyError, IndexError, TypeError, ValueError):
            continue
        if too_far(trig, last, BACKSTOP_SHARE):
            out.append(f"the backstop at {trig} on an option at {last} is under its value 1.25 stops away ({last * BACKSTOP_SHARE:.2f})")
    return out


# ---------------------------------------------------------------- the troubles, each a function (zerodha, clock, rng) -> a word on what
def asleep(minutes):
    def put(z, c, rng):
        start = ist_at(rng.randrange(16, 340))
        c.naps.append((start, minutes))
        return f"asleep {minutes} min from {start.astimezone(IST):%H:%M} IST"
    put.__name__ = f"asleep_{minutes}"
    return put


def asleep_close_to_open(z, c, rng):
    c.naps.append((ist_at(355), 18 * 60 + 15))           # 15:10 IST to 09:25 IST the next day
    return "asleep through the close and the next open"


def lose_answer(z, c, rng):
    n = rng.randrange(1, 4)
    real = z.request
    count = {"n": 0}

    def request(method, url, data=None, timeout=None):
        count["n"] += 1
        if count["n"] == n:
            z.lose_answers += 1
        return real(method, url, data, timeout)
    z.request = request
    return f"the answer to send {n} lost"


def minutes_missing(k):
    def put(z, c, rng):
        a = rng.randrange(15, 300)
        z.missing_minutes |= set(range(a, a + k)) if k < 375 else set(range(375))
        return f"{'all' if k >= 375 else k} minute(s) missing from {a}"
    put.__name__ = f"missing_{k}"
    return put


def no_fill(z, c, rng):
    start = ist_at(rng.randrange(16, 360))
    z.no_bid_until = start + dt.timedelta(minutes=rng.choice((2, 8, 30)))
    return f"no bid (exits cannot fill) until {z.no_bid_until.astimezone(IST):%H:%M} IST"


def part_fill(z, c, rng):
    z.part_fill = True
    return "the first sell fills in part"


def signin_dies(z, c, rng):
    z.signin_dead_from = ist_at(rng.randrange(20, 340))
    return f"the sign-in dies at {z.signin_dead_from.astimezone(IST):%H:%M} IST"


def reads_down(z, c, rng):
    a = ist_at(rng.randrange(14, 340))
    z.reads_down.append((a, a + dt.timedelta(minutes=rng.choice((1, 5, 20)))))
    return f"Zerodha unreadable from {a.astimezone(IST):%H:%M} IST"


def wifi_flaps(z, c, rng):
    off = rng.randrange(0, 600)
    for k in range(0, 60):
        a = ist_at(0) - dt.timedelta(minutes=30) + dt.timedelta(seconds=off + 600 * k)
        z.reads_down.append((a, a + dt.timedelta(seconds=40)))
    return "the Wi-Fi gone 40 s every 10 minutes"


def drop_at_send(z, c, rng):
    """The Wi-Fi goes for 40 seconds at a send (seen 15 to 20 Dec: about one drop every 11 minutes): either the send never reaches Zerodha,
    or Zerodha takes it and the answer is lost; nothing can be read for those 40 seconds."""
    n, taken = rng.randrange(1, 4), rng.random() < 0.5
    real = z.request
    count = {"n": 0}

    def request(method, url, data=None, timeout=None):
        count["n"] += 1
        if count["n"] != n:
            return real(method, url, data, timeout)
        if taken:
            z.lose_answers += 1
            try:
                return real(method, url, data, timeout)
            finally:
                z.reads_down.append((z.now, z.now + dt.timedelta(seconds=40)))
        z.reads_down.append((z.now, z.now + dt.timedelta(seconds=40)))
        return real(method, url, data, timeout)
    z.request = request
    return f"the Wi-Fi gone 40 s at send {n} ({'taken, the answer lost' if taken else 'never reached Zerodha'})"


TROUBLES = [asleep(5), asleep(30), asleep(200), asleep_close_to_open, lose_answer, minutes_missing(1), minutes_missing(10),
            minutes_missing(375), no_fill, part_fill, signin_dies, reads_down, wifi_flaps, drop_at_send]


# ---------------------------------------------------------------- one night
COUNTED = "strict"                                                # flag 556: a page never lets a difference pass; the morning hunt reads this
LAST = {"naked": False}                                          # the last night's third truth, for the page
MAX_PAGES = 6                                                     # Madhav is told each thing once; a night that pages more is noise


def truths(z: Zerodha, pages: list[str]) -> list[str]:
    bad = []
    if len(pages) > MAX_PAGES:
        bad.append(f"Madhav paged {len(pages)} times in one night (first: {pages[0][:80]})")
    if z.pos < 0:
        bad.append(f"short {z.pos}")
    if z.max_held > 30:
        bad.append(f"more than one lot held ({z.max_held})")
    z.reads_down, z.signin_dead_from = [], None                  # the record is compared once Zerodha can be read
    # 22 Dec 2026 (flag 556): the third truth read as the live path reads it (reconcile.unguarded: an active trigger, or sells working for all)
    naked = reconcile.unguarded(orders.read_ledger(), z.positions(), z.get("/gtt/triggers"), z.orders())
    # and since flag 556 a page is not enough: the stop must be back by the night's end. The one exception is a lot whose option is at the
    # price floor (bid at most two price steps): no stop can sit under it and its premium is already lost; then Madhav must have been paged
    at_floor = z.option(z.now) <= 0.10
    LAST["naked"] = bool(naked)
    if naked and not pages:
        bad.append("an open lot with no stop at Zerodha and no page to Madhav")
    elif naked and not at_floor:
        bad.append(f"a lot held with no stop at Zerodha at the night's end, though Madhav was paged: {naked[0]}")
    bad += far_backstops(orders.read_ledger())                    # flag 578: the backstop where it fires soon after a missed stop
    diffs = reconcile.differences(orders.read_ledger(), z.trades(), z.positions(), z.get("/gtt/triggers"), z.orders())
    # 22 Dec 2026 (flag 556; Madhav's yes of 21 Dec): counted strictly, as the design says. A night counts as good only if the record equals
    # Zerodha's at its end; a page to Madhav no longer lets a difference pass (31 of 2,240 nights did on e999f626, all a lot held with no stop)
    bad += [f"the record differs from Zerodha{'' if pages else ' and nobody was told'}: {d}" for d in diffs]
    return bad


def night(troubles, seed: int, kill_after: int | None = None) -> dict:
    rng = random.Random(seed)
    path, crash = market(rng)
    exit_ = rng.choice(EXITS)
    z = Zerodha(DAY, path, NXT, gap=rng.choice((-300.0, -50.0, 0.0, 80.0)))
    decided = ist_at(15)
    c = Clock(decided + dt.timedelta(seconds=rng.randrange(1, 60)), z)
    z.tick(c.now())
    said = [t(z, c, rng) for t in troubles]
    pages: list[str] = []
    p = plan(exit_)
    out, error = None, None
    try:
        if kill_after:
            real, count = z.request, {"n": 0}

            class Stop(BaseException):
                pass

            def request(method, url, data=None, timeout=None):
                ans = real(method, url, data, timeout)
                count["n"] += 1
                if count["n"] == kill_after:
                    raise Stop()
                return ans
            z.request = request
            try:
                runner.night(z, DAY, [(decided, p)], clock=c, page=pages.append)
            except Stop:
                said.append(f"the runner killed after send {kill_after}")
            z.request = real
            c.sleep(30)
        out = runner.night(z, DAY, [(decided, p)], clock=c, page=pages.append)
        if exit_ == "NEXTOPEN" or z.pos > 0:                 # the morning after, as the night job would run it again
            c.sleep(max(0.0, (ist_at(20, NXT) - c.now()).total_seconds()))
            if z.signin_dead_from is not None:               # 22 Dec 2026 (556): a sign-in that died is made again at 06:40 IST each morning
                z.signin_dead_from = None
                said.append("the sign-in made again the next morning, as the 06:40 IST sign-in does")
            out = runner.night(z, DAY, [(decided, p)], clock=c, page=pages.append)
    except Exception as e:  # noqa: BLE001  a crash of the runner is a failed storm
        error = f"{type(e).__name__}: {e}"[:300]
    bad = truths(z, pages) + ([f"the runner crashed: {error}"] if error else [])
    return {"troubles": [t.__name__ for t in troubles], "said": said, "seed": seed, "exit": exit_, "crash_minute": crash,
            "kill_after": kill_after, "pos": z.pos, "sells": sum(1 for o in z.book.values() if o["transaction_type"] == "SELL"),
            "pages": len(pages), "page_words": [x[:160] for x in pages[:3]], "bad": bad, "ok": not bad,
            "naked_paged": LAST["naked"] and bool(pages)}


def _fresh(tmp: Path) -> None:
    os.environ["INDIA_LIVE_DIR"] = str(tmp / "live_india")
    os.environ["INDIA_DATA_DIR"] = str(tmp / "no_data")
    shutil.rmtree(tmp / "live_india", ignore_errors=True)
    switches.turn_off(by="Madhav")


def drive_all(seeds: int = 20, only: list | None = None) -> dict:
    switches.LIVE_ORDERS = True                              # in memory only, against the stand-in
    switches.ENFORCE = True
    orders.enforce_block = lambda **kw: None                 # the money stops have their own tests (511, 401, 461)
    orders.capital_money = lambda net, kite=None, day=None: (rules.OPTIONS_MONEY, None)
    orders.HELD_PAUSE_S = 0
    orders.ASK_POLL_S = 0
    orders._watch = lambda is_open, p: "watch stand-in"
    switches._tell_phone = lambda why, by: "phone stand-in"
    switches.PRESENCE = lambda: (True, "the storm drives' scratch folder")   # in memory only: a scratch live folder, never the real one
    tmp = Path(tempfile.mkdtemp(prefix="storms-"))
    drives = []
    sets = only if only is not None else [[]] + [[t] for t in TROUBLES] + [list(pair) for pair in itertools.combinations(TROUBLES, 2)]
    for troubles in sets:
        for s in range(seeds):
            _fresh(tmp)
            seed = 1000 * len(sets) + s if troubles in ([wifi_flaps], [drop_at_send]) else 1000 * len(drives) + s
            d = night(troubles, seed)
            if troubles in ([wifi_flaps], [drop_at_send]):    # the design: "the same night as without it"
                _fresh(tmp)
                base = night([], seed)
                if (d["pos"], d["sells"], d["pages"]) != (base["pos"], base["sells"], base["pages"]):
                    d["bad"].append(f"not the same night as without the Wi-Fi drops: {d['pos'], d['sells'], d['pages']} against "
                                    f"{base['pos'], base['sells'], base['pages']}; {d['said']}; {d['page_words'][:1]}")
                    d["ok"] = False
            drives.append(d)
    for n in (range(1, 7) if only is None else []):          # the runner killed between any two steps, and started again
        for s in range(seeds):
            _fresh(tmp)
            drives.append(night([], 500_000 + 100 * n + s, kill_after=n))
    shutil.rmtree(tmp, ignore_errors=True)
    failed = [d for d in drives if not d["ok"]]
    try:
        commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    except Exception:  # noqa: BLE001
        commit = ""
    return {"commit": commit, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "drives": len(drives),
            "failed": [f"{'+'.join(d['troubles']) or 'none'} seed {d['seed']} ({d['exit']}): {d['bad'][0]}" for d in failed],
            "by_trouble": {k: {"drives": len(v), "failed": sum(1 for d in v if not d["ok"])}
                           for k, v in itertools.groupby(sorted(drives, key=lambda d: "+".join(d["troubles"]) or "none"),
                                                         key=lambda d: "+".join(d["troubles"]) or "none")
                           for v in [list(v)]},
            "naked_paged": sum(1 for d in drives if d.get("naked_paged")),
            "detail_failed": failed[:200]}


def page(res: dict) -> str:
    lines = [f"# The runner's storm drives, {res['at'][:10]}", "",
             f"On live-path {res['commit'][:8]}: **{res['drives']} whole made-up nights, {len(res['failed'])} failed.** Each with one trouble or "
             "a pair, many seeds; after each, the four truths: never short, never more than one lot, never an open lot without a stop at "
             "Zerodha (since 22 Dec a page excuses it only for an option at its price floor), the record equal to Zerodha (a page never "
             "excuses it).", "", "| Trouble | Nights | Failed |", "|---|---|---|"]
    for k, v in res["by_trouble"].items():
        if "+" not in k:
            lines.append(f"| {k} | {v['drives']} | {v['failed']} |")
    pairs = {k: v for k, v in res["by_trouble"].items() if "+" in k}
    lines.append(f"| every pair ({len(pairs)}) | {sum(v['drives'] for v in pairs.values())} | {sum(v['failed'] for v in pairs.values())} |")
    lines += ["", f"Counted strictly since 22 Dec (flag 556): a night counts only if the record equals Zerodha's at its end, page or not. "
              f"Nights that ended with a lot held and no stop at Zerodha (allowed only with Madhav paged and the option at its price floor, where no stop can sit under it): {res.get('naked_paged', 0)}."]
    if res["failed"]:
        lines += ["", "## Failed", ""] + [f"- {x}" for x in res["failed"][:40]]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", type=int, default=20)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    res = drive_all(a.seeds)
    if a.out:
        out = Path(a.out)
        (out / "storms_latest.json").write_text(json.dumps({**{k: res[k] for k in ("commit", "at", "drives", "failed", "naked_paged", "by_trouble")},
                                                         "counted": COUNTED}, indent=1) + "\n")
        (out / "storms_latest.md").write_text(page(res))
        (out / "storms_detail.json").write_text(json.dumps(res["detail_failed"], indent=1, default=str) + "\n")
    print(page(res))
    return 0 if not res["failed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
