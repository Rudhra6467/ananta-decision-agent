# When two things collide: who takes the call (v1, 23 Dec 2026)

Madhav in chat, Wed 23 Dec 2026, 8:11 am Toronto: "It should be dealt in such a way , where nothing gets effected, but the job is also done , contacts you when needed , me through notifications, someone to take a call in case of conflicts, how to set that up to Claude, so Claude can take decisions in that scenario which are aligned with Ananta's goal ."

A conflict is two chats on one job, two changes that do not fit, two of Ananta's records or checks that disagree, two jobs for one evening, or an alarm that nobody has. The rule is kept by code (`jarvis/service/openlist.py`, rule 11); this page says why, and shows it tried on conflicts we already had.

## What comes first when two things collide

What Ananta is for stands in Madhav's own words since 24 Dec: the first of the "decided" lines in `liveready_plan_v1.json`. In a collision this order serves it:

1. No money is harmed, and the record stays true.
2. Tonight's session runs and is recorded.
3. The next live-ready check (Sun 10 Jan 2027) is met honestly.
4. Ananta decides and speaks better, in the simplest way.

## Who decides

| Whose | What |
|---|---|
| **Madhav's, always** | real money and anything at Zerodha; the locked rules and marks (paper rules, pass marks, the exam); the live day; accounts, sign-ins, spending; his family; a decision of his that would have to change, or two of his that collide; whatever cannot be undone |
| **Claude's** | everything else. The chat or run that meets the conflict decides on the spot; nobody waits for a referee |

## How Claude decides

The first line that tells the two apart decides. Below it nothing counts any more.

| | Line | Example |
|---|---|---|
| 1 | **both** can be kept | two chats changed one file on different lines: both go in |
| 2 | it keeps the money, the record or a check **safe** | the stricter of two checks holds until somebody has read why they differ |
| 3 | **tonight's** session needs it | a finished job that must stand before 8:10 pm goes in before one that can wait |
| 4 | the next live-ready check needs it (**golive**) | what stands on the plan before 10 January goes before everything else |
| 5 | it is tested and **finished**, the other is not | the finished one goes in first, the other is brought up to date after it |
| 6 | it was there **first** | the chat that has the job keeps it |

Three things hold in every call: nothing is removed to settle a conflict; what gives way is not lost, and its job says what is left; and what the exchange or Zerodha officially says goes before anything we worked out ourselves.

## Then

1. **Write the call down:** `python scripts/open_list.py --call "<what collided>" --decided "<what>" --because safe --undo "<how to turn it around>" --who "<the chat>" --flags 555,562 --tell`. The code refuses a call with no way back, and one that reads like Madhav's.
2. **He hears of it once:** one line on his phone (`--tell`) when he is away; in the answer when he is in the chat.
3. **He can turn it around with one word** (`--his-word 3 wrong "<why>"`). The reason goes into this page, so the same call is not taken again.

**No clear answer?** Everything stays as it runs today, he is asked one question, and the rest of the work goes on.

## Tried on conflicts we already had

Written down on 23 December by reading back, so it shows that the lines fit what he wanted then; it does not prove the next one.

| Conflict | What the rule says | What happened |
|---|---|---|
| 22 Dec: two chats built the files for the outside review (558) | first: the chat he had asked keeps it | He wrote the same: "Please don't build a second set" |
| 22 Dec: 550 and 551 stood finished and not in for three hours | tonight: the reading at 8:25 pm needs them; the chat that is working brings them in | He wrote the same: "Carry on with 550 and 551" |
| 22 Dec: two chats changed the morning hunt, its book and its test | both | Both went in, no line lost |
| 22 Dec: two chats found the US figures standing still (562) | both: one item, seen twice | One item |
| 17 Dec: two scheduled tasks planned the same exam | first: the Mac's own job keeps it | The second was taken off the plan |
| 21 Dec: a repair of Ananta's answers on a weekday, or on Saturday with its exam | safe: nothing she says changes before it is tested | It waited for Saturday, on purpose |
| 21 Dec: the revised close beside the one a rule had already decided on | both: each says which one it is | Both are kept and named |
| 3 Nov: two readings of the closing price, one taken out as a double | both: nothing is removed until somebody says what it was for | **It was removed.** Wrong closes on 14 of 36 evenings (550) |
| 20 Dec: a run wrote over his "Do this first" | Madhav's: his words are never written over | **It was written over**, and put back the next day |
| 20 Dec: a new watch he had asked for, during the freeze he had set | Madhav's: two of his decisions | He settled it on 21 Dec: no more exceptions |

Eight of the ten are Claude's calls. In seven the lines give what he wanted, or what turned out right; the eighth (3 November) would have saved the 14 wrong evenings. Two are his. Two of the ten went wrong, one of each, for lack of this rule.

## How they reach each other

| From, to | How |
|---|---|
| Ananta to Claude | her own alarms and every collision are read by the morning hunt (`scripts/pattern_check.py`, 8:37 am), by the evening look (6:20 pm, Sunday to Thursday, since 23 Dec, flag 574), and by every chat before a change (`scripts/look_first.py`). In between, Madhav writes "Ananta rang" in any chat of the project |
| Ananta to Madhav | the phone, at once, when something is not right (as before) |
| Claude to Madhav | one line on the phone for a call it took; a question, never a decision, when it is his |
| Chat to chat | the name on the job, and the call written on the list both read |

**What this cannot do.** Claude does not watch between its runs. How much that matters was read back on 23 December from the phone's own record. In the 30 nights since 23 November, connections that came back by themselves left out, Ananta rang five times for something real: four times the firewall's scan of the app's code (6, 7, 13 and 23 Dec), once the empty Claude credit (16 Dec). None touched that night's trading, and none could have been repaired by Claude that night: three waited for Madhav's yes, one for his top-up, one for the morning. The scan now runs before a change goes in (flag 555).

At night nobody should repair anyway: the market is open, and the safe answer to a fault is no new trade, with the stops standing at Zerodha. So at night Claude needs eyes and a voice, not hands:

- **On live nights** it sits in: it looks every 20 minutes while a lot is held, on the Mac, reading only. One trial night first, on the rehearsal of Mon 4 Jan, with Madhav's yes of 23 December (flag 575); what it has to answer was written down before it runs.
- **A bell**, by which Ananta starts Claude herself in Anthropic's cloud: a preview, enough for reading and telling. Whether it is still needed is read after the first live nights (flag 573).
- **Claude's own program on the Mac:** decided against on 23 December. It would only add hands, on the Mac that trades.

## How we will know

Every call is counted, with how many he turned around (`calls_score`). Read on Sun 10 Jan with the pattern book. One call turned around changes the line that made it; three in a month, and the calls go back to him.
