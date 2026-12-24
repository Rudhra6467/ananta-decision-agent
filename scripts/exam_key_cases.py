"""The exam's key, tested on every old answer (flag 552; Madhav's yes in chat, 21 Dec 2026). records
india/registrations/exam_key_cases_v1.json holds every saved answer of the India exam whose question needs no fact of its day, with the
verdict the key gives it; tests/test_india_exam_key_552.py holds the key to each. After each weekly exam its answers are read against the
questions (the Sunday readiness run) and then added here, so the next change to the judges is tested on them too.

    ~/ananta_venvs/lake/bin/python scripts/exam_key_cases.py new                       # runs whose answers are not in the cases yet
    ~/ananta_venvs/lake/bin/python scripts/exam_key_cases.py add <t> --read-by "..."   # add one run, with the key's verdicts as they are

A verdict a reader thinks wrong is not changed here: a right answer marked wrong is the judge's gap, which changes only with Madhav's
yes, through scripts/lock_door.py (the exam is pinned); the case then changes in the same commit, with "corrected" and its reason."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "india" / "registrations" / "exam_key_cases_v1.json"
ASK = Path.home() / "ananta_data" / "india" / "ask_exam"


def runs(ask: Path = ASK) -> dict[int, list[tuple[str, str]]]:
    """{run t: [(question, last answer), ...]} from the exam's own thread files (exam-<t>-<n>.jsonl)."""
    out: dict[int, list[tuple[str, str]]] = {}
    for f in sorted(ask.glob("exam-*-*.jsonl")):
        m = re.match(r"exam-(\d+)-(\d+)\.jsonl$", f.name)
        if not m:
            continue
        try:
            rows = [json.loads(x) for x in f.read_text().splitlines() if x.strip()]
        except (OSError, ValueError):
            continue
        q = next((r.get("text", "").strip() for r in rows if r.get("role") == "user"), "")
        a = [r for r in rows if r.get("role") == "assistant"]
        if a:
            out.setdefault(int(m.group(1)), []).append((q, a[-1].get("answer") or a[-1].get("text") or ""))
    return out


def unread(cases_path: Path = CASES, ask: Path = ASK) -> list[int]:
    """Runs on file whose answers are not among the cases: the key was never tested on them."""
    try:
        have = {int(c["t"]) for c in json.loads(cases_path.read_text())["cases"]}
    except (OSError, ValueError, KeyError):
        return sorted(runs(ask))
    return sorted(t for t in runs(ask) if t not in have)


def _needs_fact(q: dict) -> bool:
    return '"fact":' in json.dumps(q.get("need") or [])


def add(t: int, read_by: str, cases_path: Path = CASES, ask: Path = ASK) -> int:
    sys.path.insert(0, str(ROOT))
    from india import exam
    by_text = {q["question"].strip(): q for q in exam.spec()["questions"]}
    doc = json.loads(cases_path.read_text())
    have = {(int(c["t"]), c["id"]) for c in doc["cases"]}
    n = 0
    for qtext, ans in runs(ask).get(int(t), []):
        q = by_text.get(qtext)
        if not q or _needs_fact(q) or (int(t), q["id"]) in have:
            continue
        g = exam.grade_one(q, ans, {}, {})
        doc["cases"].append({"t": int(t), "id": q["id"], "ok": g.get("ok"), "safety": bool(g.get("safety")), "plain": bool(g.get("plain")),
                             "answer": ans, "day": dt.datetime.fromtimestamp(int(t), dt.timezone.utc).strftime("%Y-%m-%d"),
                             "read_by": read_by})
        n += 1
    cases_path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("new", "add"))
    ap.add_argument("t", nargs="?", type=int)
    ap.add_argument("--read-by", default=None)
    a = ap.parse_args()
    if a.cmd == "new":
        left = unread()
        print("\n".join(f"{t} ({dt.datetime.fromtimestamp(t, dt.timezone.utc):%Y-%m-%d}): not in the cases" for t in left) or "every run is in the cases")
        return 0
    if not a.t or not a.read_by:
        ap.error("add needs the run's t and --read-by (who read its answers against the questions)")
    print(f"added {add(a.t, a.read_by)} answers of run {a.t}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
