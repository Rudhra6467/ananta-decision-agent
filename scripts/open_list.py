"""Print the one open list (jarvis/service/openlist.py): what needs Madhav's yes, the work to do, what waits for a date or for evidence, and
what is parked on purpose. The morning review prints its "Waiting for Madhav" and "Board" from this; a work session reads it first.

  python scripts/open_list.py            the whole list as plain lines
  python scripts/open_list.py --json     the list as JSON
  python scripts/open_list.py --close 134 "what closed it" [--wont] [--by "commit abc1234"]    close one item (the only way to close);
                                         a bare number here is the stored one, "flag 53" is the flag

One job, one chat (flag 555, 23 Dec 2026). Here a number is always the flag's, as everybody says it:
  python scripts/open_list.py --take 562 --who "<the chat's name as Madhav sees it>" --where "<folder or branch>" --session "<the chat's link>"
         refused when another chat has it, and it says who. --run: a scheduled run takes over a job that is due and has stood since the day
         before. --his-words "...": he gave it to this chat.
  python scripts/open_list.py --free 562 --who "<the chat>" --left "<what is left, and where the work stands>"
  python scripts/open_list.py --note 562 --was "<the note as it was read>" --new "<the new note, up to 400 characters>"
  python scripts/open_list.py --notes 562        its note, and the older ones it took the place of

When two things collide (openlist.py, rule 11): the chat that meets the conflict decides by the first line that tells the two apart, and writes it down:
  python scripts/open_list.py --call "<what collided>" --decided "<what was decided>" --because both|safe|tonight|golive|finished|first
         --undo "<how to turn it around>" --who "<the chat>" [--flags 555,562] [--session "<the chat's link>"] [--tell]      --tell: one line on his phone
  python scripts/open_list.py --his-word 3 right|wrong ["<his words>"]
Run it in the service's environment (the same way the exam and the night test run): from ~/code/ananta-agent-research, with the jarvis python."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def arg(a: list[str], name: str) -> str:
    return a[a.index(name) + 1] if name in a and a.index(name) + 1 < len(a) else ""


def job(j, ref: str) -> int:
    """The stored number of a job named by its flag number."""
    from jarvis.service import requests_log

    r = requests_log.get(j, f"flag {ref.lower().replace('flag', '').strip()}")
    if not r:
        raise ValueError(f"no flag {ref} on the list")
    return int(r["num"])


def run(j, a: list[str]) -> int:
    from jarvis.service import openlist, requests_log

    who, session = arg(a, "--who"), arg(a, "--session")
    if "--close" in a:
        i = a.index("--close")
        by = arg(a, "--by") or "a work session"
        r = requests_log.get(j, a[i + 1] if not a[i + 1].isdigit() else f"request {a[i + 1]}")
        if not r:
            raise ValueError(f"no item {a[i + 1]}")
        r = openlist.close(j, int(r["num"]), a[i + 2], done="--wont" not in a, by=by)
        print("closed", r["label"], "as", r["status"], "|", r["note"])
    elif "--take" in a:
        r = openlist.take(j, job(j, arg(a, "--take")), who, session=session, where=arg(a, "--where"), his_words=arg(a, "--his-words"), run="--run" in a)
        print(f"{r['label']} is yours: {openlist.held_words(openlist.held_of(r))}\n  {r.get('line') or r['text'][:200]}\n  note: {r.get('note') or 'none'}")
    elif "--free" in a:
        r = openlist.free(j, job(j, arg(a, "--free")), who, arg(a, "--left"), session=session)
        print(f"{r['label']} is free again | {r['note']}")
    elif "--note" in a:
        r = openlist.write_note(j, job(j, arg(a, "--note")), arg(a, "--was"), arg(a, "--new"))
        print(f"{r['label']} | {r['note']}")
    elif "--notes" in a:
        n = job(j, arg(a, "--notes"))
        print("\n".join([f"now: {requests_log.get(j, f'request {n}').get('note') or 'no note'}", *(f"{x['when']}: {x['note']}" for x in openlist.notes_of(j, n))]))
    elif "--call" in a:
        push = None
        if "--tell" in a:
            from src.intelligence.paper_watch import push_phone

            push = lambda title, body: push_phone(title, body, level="EVENT")          # noqa: E731  its default level reaches no phone (found 23 Dec by driving it)
        c = openlist.call(j, who, arg(a, "--call"), arg(a, "--decided"), arg(a, "--because"), arg(a, "--undo"), session=session, push=push,
                          flags=[x for x in arg(a, "--flags").replace(" ", "").split(",") if x])
        print(f"call {c['num']}: {openlist.call_words(c)}")
        if push:
            print("his phone has it" if c["told"] == "sent" else f"HIS PHONE DOES NOT HAVE IT ({c['told']}): tell him in your answer")
    elif "--his-word" in a:
        i = a.index("--his-word")
        c = openlist.call_answer(j, int(a[i + 1]), a[i + 2], a[i + 3] if len(a) > i + 3 else "")
        print(f"call {c['num']}: he says {c['his']}")
    else:
        print(json.dumps(openlist.collect(j), indent=1, default=str) if "--json" in a else openlist.text(j))
    return 0


def main() -> int:
    if not os.getenv("JARVIS_DB") and not os.getenv("ANTHROPIC_API_KEY"):
        from scripts.run_agent_exam import load_env

        load_env()
    from jarvis.service import core

    try:
        return run(core.from_env(), sys.argv[1:])
    except ValueError as e:                       # a refusal is an answer, in one plain line
        print(f"NOT DONE: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
