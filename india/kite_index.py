"""Kite candles for the indices and India VIX into bronze/kite_index/<interval>/<NAME>.jsonl.gz.

  python -m india.kite_index          minute and 5-minute from 2015-02-02, daily from 2003-01-01 (15:50 IST, com.ananta.india.postclose)
  python -m india.kite_index silver   the files every reader uses, made from what Zerodha answered
  python -m india.kite_index close    the last session's OFFICIAL closes on file and in front of every reader (flag 550, 22 Dec 2026): asks Zerodha only
                                      while a close is not final, rebuilds what the app reads when it changed, and says plainly when it could not
At 15:50 IST Zerodha's day candle holds the day's last trade; the official close comes in the night: at 23:00 IST the last trade still stood on 16 of 16
evenings, at 06:55 IST the official close was there on 16 of 16. `close` is asked first at 06:55 IST (20:25 Toronto in winter, com.ananta.india.
evening_zerodha), and again by everyone who is about to use a close (technicals.official_first: the scores 20:42, the stock book 21:30, the morning note's facts
22:00). It asks Zerodha nothing once the closes are official.
Indices: NIFTY 50, NIFTY BANK, NIFTY FIN SERVICE, NIFTY MIDCAP SELECT, NIFTY NEXT 50, NIFTY MIDCAP 100, NIFTY SMLCAP 100, INDIA VIX.
Windows already fetched (manifest status ok) are skipped except the last one. Stops with NeedLogin when the token dies.
"""
from __future__ import annotations

import contextlib
import csv
import datetime as dt
import gzip
import io
import json
import os
import time
import zlib

from india import kite, paths

NAMES = ["NIFTY 50", "NIFTY BANK", "NIFTY FIN SERVICE", "NIFTY MID SELECT", "NIFTY NEXT 50", "NIFTY MIDCAP 100", "NIFTY SMLCAP 100", "INDIA VIX"]
# daily-only extras: broad indices, sector and thematic indices (the sector relative-strength and breadth studies, D29)
DAILY_EXTRA = ["NIFTY 100", "NIFTY 200", "NIFTY 500", "NIFTY TOTAL MKT", "NIFTY MIDCAP 50", "NIFTY MIDCAP 150", "NIFTY SMLCAP 50", "NIFTY SMLCAP 250", "NIFTY MIDSML 400", "NIFTY LARGEMID250",
               "NIFTY IT", "NIFTY AUTO", "NIFTY PHARMA", "NIFTY FMCG", "NIFTY METAL", "NIFTY REALTY", "NIFTY ENERGY", "NIFTY INFRA", "NIFTY MEDIA", "NIFTY PSU BANK", "NIFTY PVT BANK",
               "NIFTY FINSRV25 50", "NIFTY HEALTHCARE", "NIFTY CONSR DURBL", "NIFTY OIL AND GAS", "NIFTY CPSE", "NIFTY PSE", "NIFTY MNC", "NIFTY SERV SECTOR", "NIFTY COMMODITIES",
               "NIFTY CONSUMPTION", "NIFTY INDIA MFG", "NIFTY CAPITAL MKT", "NIFTY CHEMICALS", "NIFTY HIGHBETA 50", "NIFTY LOW VOL 50", "NIFTY500 EQUAL WEIGHT", "NIFTY50 EQL WGT",
               "NIFTY100 LIQ 15", "NIFTY MID LIQ 15", "NIFTY IND DEFENCE", "NIFTY RAILWAYS PSU", "NIFTY HOUSING", "NIFTY EV", "NIFTY MOBILITY"]
PLAN = [("day", dt.date(2003, 1, 1), NAMES + DAILY_EXTRA), ("5minute", dt.date(2015, 1, 1), NAMES), ("minute", dt.date(2015, 1, 1), NAMES)]


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
CLOSES = ("NIFTY 50", "NIFTY BANK", "INDIA VIX")       # the three whose close Ananta works with


def _now() -> dt.datetime:
    return dt.datetime.now(IST)


def _last_over(now: dt.datetime) -> dt.date:
    """The last day whose session is over in India. A running session is never asked for: its price of that minute would be kept as a close
    (the breaker's C5, 22 Dec 2026: the evening job of a Mac that wakes after midnight)."""
    return now.date() if now.time() >= dt.time(15, 30) else now.date() - dt.timedelta(days=1)


def _last_session(now: dt.datetime) -> str | None:
    """The last session that is over in India, by the exchange's own calendar; None when no calendar is on file. The newest close on file must be this
    day's: when the 15:50 IST reading had failed, the evening called the day before's close official and asked nothing (the breaker's C10)."""
    from india import dayplan

    try:
        shut = dayplan.holidays(refresh=False)
    except Exception as exc:  # noqa: BLE001  a list cut short: as if there were none, and close() says it
        print(f"the exchange's holiday list could not be read ({type(exc).__name__})", flush=True)
        shut = set()
    d = _last_over(now)
    while shut and (d.weekday() >= 5 or d in shut):
        d -= dt.timedelta(days=1)
    return d.isoformat() if shut else None


@contextlib.contextmanager
def _alone(wait_s: float = 300.0):
    """One reading or build at a time. The evening job, the scores' own check and a nightly can meet when the Mac wakes late: the second waits."""
    import fcntl

    p = paths.manifest_dir() / "kite_index.lock"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w") as fh:
        t0 = time.time()
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() - t0 > wait_s:
                    raise RuntimeError("another reading of the index is still running") from None
                time.sleep(0.5)
        yield


def _add_line(path, rec: dict) -> None:
    """One line at the end of a record. When the line before it was cut short (a crash, a full disk) the new one still starts on its own line."""
    with path.open("ab+") as fh:
        fh.seek(0, 2)
        if fh.tell():
            fh.seek(-1, 2)
            if fh.read(1) != b"\n":
                fh.write(b"\n")
        fh.write((json.dumps(rec) + "\n").encode())


def _live(k) -> dict:
    """Zerodha's live number of each index, asked once a run (GET /quote/ohlc). After the session it turns into the official close hours before the
    day candle does (22 Dec 2026: at 16:31 IST at the latest, the candle still not at 18:23), so it shows whether a candle is still the day's last
    trade (technicals.is_final). Not while India trades, when it is a running price. No answer, no number: the reading never stops for it."""
    if dt.time(9, 0) <= _now().time() < dt.time(15, 30):
        return {}
    try:
        got = k.get("/quote/ohlc", params=[("i", f"NSE:{n}") for n in NAMES]) or {}
        return {n: float(x) for n in NAMES if (x := (got.get(f"NSE:{n}") or {}).get("last_price"))}
    except Exception as exc:  # noqa: BLE001
        print("no live numbers:", type(exc).__name__, flush=True)
        return {}


def run() -> dict:
    with _alone():
        return _run(PLAN)


def _run(plan) -> dict:
    paths.ensure()
    try:
        k = kite.Kite()
    except kite.NeedLogin as exc:
        print("stopped:", exc, flush=True)
        return {"stopped": str(exc), "windows": 0, "rows": 0}
    p = paths.bronze("kite_instruments") / f"NSE_{dt.date.today():%Y%m%d}.csv"
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(k.instruments("NSE"))
    idx = {r["tradingsymbol"]: int(r["instrument_token"]) for r in csv.DictReader(io.StringIO(p.read_text())) if r.get("segment") == "INDICES"}
    man = paths.manifest_dir() / "kite_index.jsonl"
    done = set()
    if man.exists():
        for line in man.read_text(errors="replace").splitlines():
            try:
                r = json.loads(line)
                if r.get("status") == "ok":
                    done.add((r["symbol"], r["interval"], r["start"]))
            except (ValueError, KeyError, AttributeError):          # a line cut short by a crash: that window is simply asked for again
                continue
    today = min(dt.date.today(), _last_over(_now()))
    n = rows = 0
    # One index that gives an error costs that index alone. Two in a row are Zerodha's own trouble and stop the reading, unless it answers at once that it
    # does not know them (400 to 499).
    failed: list[str] = []
    in_a_row = 0
    live = None                            # asked after Zerodha's first answer, so a dead sign-in rings his phone once
    t0 = time.time()
    for interval, start, names in plan:
        step = dt.timedelta(days=kite.DAYS_PER_REQUEST[interval] - 1)
        for name in names:
            tok = idx.get(name)
            if not tok:
                print("no token for", name, flush=True)
                continue
            out = paths.bronze("kite_index") / interval / f"{name}.jsonl.gz"
            out.parent.mkdir(parents=True, exist_ok=True)
            a = start
            while a <= today:
                b = min(a + step, today)
                if (name, interval, a.isoformat()) in done and b < today:
                    a = b + dt.timedelta(days=1)
                    continue
                try:
                    candles = k.historical(tok, interval, a, b)
                except kite.NeedLogin as exc:
                    print("stopped:", exc, flush=True)
                    return {"stopped": str(exc), "windows": n, "rows": rows}
                except Exception as exc:  # noqa: BLE001
                    in_a_row += 0 if 400 <= (getattr(getattr(exc, "response", None), "status_code", None) or 0) < 500 else 1
                    print(f"{interval:8} {name:22} failed: {type(exc).__name__}: {str(exc)[:100]}", flush=True)
                    if in_a_row > 1:
                        raise
                    failed.append(name)
                    break
                in_a_row = 0
                candles = [c for c in candles if str(c[0])[:10] <= b.isoformat()]          # never more than was asked for
                rec = {"symbol": name, "token": tok, "interval": interval, "start": a.isoformat(), "end": b.isoformat(),
                       "fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "n": len(candles), "status": "ok"}
                if candles and interval == "day":        # flag 550: the newest day this answer holds, its close, and the live number beside it
                    live = _live(k) if live is None else live
                    rec["last"] = [str(candles[-1][0])[:10], candles[-1][4]]
                    if name in live:
                        rec["live"] = live[name]
                if candles:
                    with out.open("ab") as fh:           # one piece, safely on disk before its line is written
                        fh.write(gzip.compress((json.dumps({**rec, "candles": candles}) + "\n").encode()))
                        fh.flush()
                        os.fsync(fh.fileno())
                _add_line(man, rec)
                n += 1
                rows += len(candles)
                a = b + dt.timedelta(days=1)
            print(f"{interval:8} {name:22} windows={n} rows={rows} calls={k.calls} {round(time.time() - t0)}s", flush=True)
    return {"windows": n, "rows": rows, "calls": k.calls, "seconds": round(time.time() - t0), **({"failed": failed} if failed else {})}


def _left(day: str) -> list[str]:
    """The other daily indices that Zerodha was asked for before that session's close had settled, and not since. The stock book reads some of them, and a
    sign-in can die after the first three. A name it has not answered for ten days is left out: that one is gone."""
    from india import technicals

    last: dict[str, dt.datetime] = {}
    try:
        lines = (paths.manifest_dir() / "kite_index.jsonl").read_text(errors="replace").splitlines()
    except OSError:
        return []
    for line in lines:
        if '"interval": "day"' not in line:
            continue
        try:
            r = json.loads(line)
            if r.get("status") == "ok":
                last[r["symbol"]] = dt.datetime.fromisoformat(r["fetched_at"])
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    until = technicals.settled(day)
    names = [n for interval, _start, ns in PLAN if interval == "day" for n in ns if n not in CLOSES]
    return [n for n in names if n in last and until - dt.timedelta(days=10) < last[n] < until]


def close(refresh: bool = True) -> dict:
    """The last session's official closes on file, and in front of every reader (flag 550). Everyone who is about to use a close calls it; once the
    closes are official nothing is asked. "official" speaks of the three Ananta works with (CLOSES); when it is False, "why" says what is missing, and every
    reader still says "not final yet" or names the day. "left": other indices that were not read again; the next door asks for those alone."""
    from india import technicals

    session = _last_session(_now())

    def on_file() -> dict:
        try:
            got = technicals.latest_index(list(CLOSES))
        except Exception as exc:  # noqa: BLE001  a damaged day file: it is built again below
            print(f"the day file could not be read ({type(exc).__name__}); it is built again", flush=True)
            return {}
        return {n: [v["date"], v["close"], not v["provisional"]] for n, v in got.items()}

    def look() -> tuple[dict, str | None, list[str], list[str], list[str]]:
        have = on_file()
        day = session or max((v[0] for v in have.values()), default=None)
        gone = [n for n in CLOSES if n not in have or (day and have[n][0] < day)]
        waiting = [n for n in CLOSES if n not in gone and not have[n][2]]
        return have, day, gone, waiting, _left(day) if day else []

    out: dict = {}
    with _alone():
        have, day, gone, waiting, left = look()
        if gone or waiting or left:
            only = None if gone or waiting else left                 # the three are official: only what the first door did not reach
            try:
                out["asked"] = _run([(i, start, [n for n in names if only is None or n in only]) for i, start, names in PLAN if i == "day"])
                out["why"] = out["asked"].get("stopped")
            except Exception as exc:  # noqa: BLE001  what was answered before it is kept, and used below
                out["why"] = f"{type(exc).__name__}: {str(exc)[:120]}"
            _silver(("day",))
            have, day, gone, waiting, left = look()
    out["closes"] = have
    out["official"] = not (gone or waiting)
    if session is None:
        out["calendar"] = "the exchange's holiday list could not be read: a session with no close at all would not be seen"
    if left:
        out["left"] = left
    if gone:
        out["why"] = out.get("why") or f"no close of {day or 'any day'} on file for {', '.join(gone)}"
    elif waiting:
        out["why"] = out.get("why") or f"Zerodha has not given the official close yet for {', '.join(waiting)}"
    elif left:
        out["why"] = out.get("why") or f"not read again: {', '.join(left[:5])}{' and others' if len(left) > 5 else ''}"
    if refresh:
        out["refreshed"] = _refresh()
    return {k: v for k, v in out.items() if v is not None}


def _refresh() -> list[str]:
    """What the app, the voice and Claude's connector read gets the new closes when it is older than the index file. Until 22 Dec 2026 an evening's
    official close waited an hour, for the stock book's run at 21:30 (the breaker's C2)."""
    from india import marketcontext, readmodel, technicals

    day = _day_file()
    built = []
    for name, target, build in (("market summary", marketcontext._out(), marketcontext.build), ("technicals", technicals._out(), technicals.run),
                                ("read model", readmodel.rm_dir() / "latest.json", readmodel.refresh_closes)):
        try:
            if day.exists() and (not target.exists() or target.stat().st_mtime < day.stat().st_mtime):
                build()
                built.append(name)
        except Exception as exc:  # noqa: BLE001  the close is on file all the same; the next build brings it to the app
            built.append(f"{name} FAILED {type(exc).__name__}: {str(exc)[:80]}")
    return built


def _day_file():
    return paths.data_dir() / "sealed/silver/kite_index/day/day.parquet"


def _whole(table, target) -> None:
    """Written beside the old file, then put in its place in one move (flag 550, 22 Dec 2026): a reader finds the old file or the new one, never
    half of one, also when two builds meet."""
    import pyarrow.parquet as pq

    beside = target.with_name(f".{target.name}.{os.getpid()}.new")
    try:
        pq.write_table(table, beside, compression="zstd")
        os.replace(beside, target)
    finally:
        beside.unlink(missing_ok=True)


def _candles(path) -> list[tuple]:
    """Every candle in one compressed file. Each answer was added as a piece of its own, so a piece cut short by a crash is passed over and the whole
    ones before and after it are read (the breaker's C4: one cut answer stopped every later build until somebody repaired the file)."""
    def of(line) -> list[tuple]:
        r = json.loads(line)
        return [(r["symbol"], c[0][:19], c[1], c[2], c[3], c[4], c[5]) for c in r["candles"]]
    rows: list[tuple] = []
    try:
        with gzip.open(path, "rt") as gz:
            for line in gz:
                rows += of(line)
        return rows
    except (OSError, EOFError, zlib.error, ValueError) as exc:
        print(f"{path.name}: a cut answer is passed over ({type(exc).__name__})", flush=True)
    raw, at, rows = path.read_bytes(), 0, []
    while 0 <= at < len(raw):
        d = zlib.decompressobj(31)
        try:
            text = d.decompress(raw[at:])
            if d.eof:
                for line in text.decode().splitlines():
                    rows += of(line)
                at = len(raw) - len(d.unused_data)
                continue
        except (zlib.error, ValueError):
            pass
        at = raw.find(b"\x1f\x8b\x08", at + 1)
    return rows


def silver() -> dict:
    """bronze/kite_index -> silver/kite_index/<interval>/ (daily: one file; 5-minute and 1-minute: one per year). 2024+ rows go under sealed/silver. Index times are IST, stored as naive IST."""
    with _alone():
        return _silver()


def _silver(intervals=("day", "5minute", "minute")) -> dict:
    import pandas as pd
    import pyarrow as pa

    out_n = {}
    hold = pd.Timestamp(paths.HOLDOUT_START)
    for interval in intervals:
        frames = []
        for f in sorted((paths.bronze("kite_index") / interval).glob("*.jsonl.gz")):
            rows = _candles(f)
            if rows:
                frames.append(pd.DataFrame(rows, columns=["index_name", "ts", "open", "high", "low", "close", "volume"]))
        if not frames:
            continue
        df = pd.concat(frames, ignore_index=True)
        df["ts"] = pd.to_datetime(df["ts"])
        df = df.drop_duplicates(["index_name", "ts"], keep="last").sort_values(["index_name", "ts"]).reset_index(drop=True)
        df["date"] = df["ts"].dt.date
        if interval == "day":
            # Kite answers some older days twice (a 00:00 bar with open=high=low=close and a 09:15 bar with the real range); keep one bar per index-day,
            # the one with a range (integrity check 18 Oct 2026 found 7,992 such pairs, NIFTY 100 / 200 / AUTO and others; closes agree)
            df["_rng"] = (df["high"] > df["low"]).astype(int)
            df = df.sort_values(["index_name", "date", "_rng", "ts"]).drop_duplicates(["index_name", "date"], keep="last").drop(columns="_rng").reset_index(drop=True)
        base = paths.data_dir()
        if interval == "day":
            for part, sub in (("silver", df[df["ts"] < hold]), ("sealed/silver", df[df["ts"] >= hold])):
                if len(sub):
                    t = base / part / "kite_index" / "day" / "day.parquet"
                    t.parent.mkdir(parents=True, exist_ok=True)
                    _whole(pa.Table.from_pandas(sub, preserve_index=False), t)
        else:
            for y, sub in df.groupby(df["ts"].dt.year):
                part = "sealed/silver" if y >= hold.year else "silver"
                t = base / part / "kite_index" / interval / f"year={y}" / "part.parquet"
                t.parent.mkdir(parents=True, exist_ok=True)
                _whole(pa.Table.from_pandas(sub, preserve_index=False), t)
        out_n[interval] = {"rows": len(df), "indices": int(df["index_name"].nunique()), "first": str(df["ts"].min()), "last": str(df["ts"].max())}
    return out_n


def main(argv: list[str]) -> int:
    got = {"run": lambda: run(), "silver": lambda: silver(), "close": lambda: close()}[argv[0] if argv else "run"]()
    print(got)
    asked = got.get("asked") or got                          # "run" and "silver" say it themselves, "close" passes on what its reading said
    failed = (asked.get("stopped") or got.get("official") is False or any("FAILED" in x for x in got.get("refreshed") or []) or ("asked" not in got and got.get("failed")))
    return 1 if failed else 0                                 # a reading that stopped halfway, or a build that failed, is no success


if __name__ == "__main__":
    import sys

    sys.exit(main(sys.argv[1:]))
