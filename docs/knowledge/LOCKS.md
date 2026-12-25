# The lock book: every lock Ananta works under (from 13 Nov 2026)

One page for every lock. A lock that is not on this page stops nothing, with one exception: what Madhav has decided about real money stands
from the moment he says it, also when this page is behind. Madhav's yes of 13 Nov 2026 ("Yes to all") set the page up; the list it came
from and the reasons are in the project document `claude/review-2026-11-13-the-locks-and-a-plan.md`.

**Read against the decisions up to 24 Dec 2026.** The decisions themselves, with their words and numbers, stand in the records'
`docs/INDIA_LOCK.md`; a row here only says that the lock is there, what it leaves free and when it ends. On 24 Dec eight of the twelve rows of
13 Nov were over or replaced, among them the first one, and nobody had noticed. Since then the morning hunt says when a lock here is past
its end, and when a decision is newer than the date above (the records' `scripts/pattern_check.py`, the kind P15).

## The four kinds

- **A strict lock** protects something that cannot be undone. Only Madhav opens it, and no repair door opens it.
- **A test lock** protects a rule while it is being tested on paper. It freezes the decisions, not the file they sit in. It has a repair
  door and an end date; on that date it lapses unless Madhav renews it.
- **A lock on the work** keeps new things out while something is being proven. It never stops a fix, and it ends with what it waits for.
- **A habit** is how the work is done. A habit never blocks a fix.

## The repair door

A fault in a locked thing is fixed the same day. One question decides how: does the fix change any decision Ananta would have made?

- **No** (a crash, a wrong record, wrong words): it is fixed at once, the pin's history gets an entry that starts "Repair, no rule
  change", and Madhav is told after, in the change book and the next message.
- **Yes** (it changes what Ananta buys, sells or sizes): it is fixed now too, on Madhav's one-word yes for that repair. The record is
  split at that day: one record up to the fix, a clean one after.

Both doors are opened with one tool, `scripts/lock_door.py` (`repair` and `change`; `status` shows every pin), so a pin's history is
written the same way every time and nobody edits a lock file by hand. A rule Madhav changes after seeing how it did goes through
the `change` door too: his own yes, and the record split at that day. A door opens only on committed work, and the entry names the
commit. A lock past its end day is said by `status` and stops nothing: Madhav renews it or it is dropped. Since 13 Dec 2026 (flag
425) a renewal has its own command, `renew <pin> --until ... --yes ... --when ...`: the pin must be unchanged, its end is rewritten,
its history names his words, and the record is not split.

The tool cannot tell whether a change alters a decision. Calling a change a repair is the builder's word, and the guard on that
word is the one outside check every repair gets: it reads each door entry against the commit it names and says whether any
decision changes. (A check that replays the stored history through the old and the new code was planned on 13 Nov and dropped
the same day: Madhav asked for the simplest method that still gives the proof, and two doors with one outside read are that.)

## Strict locks

| Lock | What it protects | What it does not stop | Who opens it | Decided |
|---|---|---|---|---|
| No real money before the live-ready check finds every line met, and then only on Madhav's written yes on that day | Real money | Any work on paper; the practice nights; building the live code with its switches off | Madhav | 23 Nov (first 30 clean sessions in a row: met on 4 Dec) and 20 Dec (the check is on 10 Jan 2027; five clean days before the live day) |
| No order goes to Zerodha before the live day. The account is only read, and the live code's two switches stay off | The account | Reading it for the paper books | Madhav, on the live day | 25 Nov, 20 Dec |
| The money rules of the first live test: the budget, one lot, the cap, the stops, nothing that expires held overnight, no bigger bets, a pause after 20 live trades | The money once it is live | The paper line, which runs on beside it | Madhav, in writing | 4, 12, 13, 15, 20 and 24 Dec |
| The sealed India years (2024 on) are not looked at without a purpose on record; India's data and crypto's stay apart | A look cannot be taken back | Research on 2000 to 2023; the paper books | Madhav | 17 Oct |
| Keys, passwords and tokens are never opened or printed | Safety | Nothing | Nobody | from the start |

## Test locks

| Lock | Where it is kept | What it protects | What it does not stop | Ends |
|---|---|---|---|---|
| The India lock: 13 pins, among them the rules of the stock book, the managed book and the options line, the costs, the exam's judges and the rule that no code may order | the records checkout's `india/registrations/india_lock.json` | India's paper rules through their tests | Repairs through the door; words on screens | With the managed book's 60-session judgement, about 27 Jan 2027. By 22 Jan Madhav says whether the pins stay until the read at 30 live trades (flag 548) |
| The options line keeps its 2026 model | the records' `india/registrations/patterns_v1.json` (decided) | One model through the whole first live test | The 2027 refit, on paper beside it | At the read of 30 live trades, at the latest 31 Mar 2027 |
| Claude Sonnet 5.5 writes Ananta's answers | the same place | What the exam and the clean days have proven | A newer model sitting the same exam beside it, once the check is over | 10 Jan 2027 |

## Locks on the work

| Lock | What it protects | What it does not stop | Ends |
|---|---|---|---|
| Only fixes, dated reads and the items the check needs go in (flag 435) | The code the practice nights are proving | Any fix | With the first live step |
| Crypto is frozen: no paid work, and its own jobs are off (flag 408; `crypto_hold.json`) | Attention and cost | Backups and the records | When India is live and settled, on Madhav's word |
| No restart of the main Mac from Sunday evening, 27 Dec | The practice nights: a lot held to the next open lives in that night's own process | The Saturday restart of the services | When the last practice night is read, 9 Jan 2027 |

## No longer locks

Over or replaced since 13 Nov 2026 (`docs/knowledge/crypto_lock.json` and `docs/LOCK.md` keep crypto's history):

- "No real money before 60 paper sessions have passed their test" (13 Nov): replaced on 23 Nov by Madhav, "let's wait for 30 clean sessions as mentioned and
  decide after that", and on 20 Dec by the check of 10 January. This page still carried the old line on 24 Dec.
- The options line's own end of 25 Nov: renewed on 13 Dec with the other India pins.
- Crypto's ten pins, its window without new strategies, the scorecard's marks and the brain's fixed words: ended on 14 Dec, while crypto is frozen. The early
  looks at its measuring books: ended on 15 Dec. When crypto comes back, Madhav renews them or they are dropped.

Dropped on 13 Nov 2026:

- India's feature freeze to 23 Nov. In its place, one test for new work: does it help Ananta make or explain a portfolio call, or keep
  what it says true? If not, it waits.
- "Repairs only" until version 1's finish line. The finish line stays as a measure of health, not as a gate.
- Wording that waited for 14 Dec because its file is pinned. Words are fixed now, at the source, through the repair door.
- India decisions that waited for the 23 Nov review. They are Madhav's to make on any day.
- "Never edit the due list". Nobody knew where it came from.

## Habits (they never block a fix)

- One outside check for each repair. A fault that touches money, a decision or a locked rule gets a second check; a fault in words or
  labels is fixed, read on the live screen, and does not hold the go-live.
- Every code change has a line in the change book the same day.
- The tests run behind their wall; privacy checks run before every commit; the main branch is never merged into.
- The Mac is kept light in its quiet hours, and nothing of India's goes live during India's session night.
- Zerodha-calling code and the allocator are never run by hand.
- What Ananta answers with (the Ask's own files) goes in on Saturdays, with the replay and the exam after it; the services restart Saturday at 14:00.
- Before a chat changes something, it looks whether another chat's work hangs on it.
- The open list is the only place that says what is open.

## Adding a lock

A new lock goes on this page with the thing it protects, what it does not stop, who opens it and the day it ends. When Madhav decides
something, this page is read against it the same day, and the date at its top moves. When one rule takes the place of another, the old one is
looked for everywhere it was written. A caution after an incident is a habit, kept in the working notes, and blocks nothing.
