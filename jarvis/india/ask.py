"""Ask Ananta, Indian market (V2, first version, 23 Oct): the same chat the crypto app uses, answering only from India's read model.
How it works
  * The model never answers from its own head: every question goes with a FACTS block (the read model, trimmed) and the rules; it answers in
    the crypto Ask's three layers (answer / breakdown / evidence) plus follow-ups, as JSON, so the app renders it unchanged.
  * No lookups yet (the read model is small enough to send whole); India lookups over the registry and the exit book come next.
  * Claude through the same API the crypto Ask uses (key from the agent's .env, never printed); a daily cap; threads kept as files under
    <data>/ask/ on the Mac. Phase 1 has NO actions: a request to act is answered with "paper only; nothing is placed from chat".
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import time
import uuid
from pathlib import Path

import requests

from jarvis.india import answerguide, appmap, askwords, clarify, jobsnow, knowledgemap, lookup, marketcontext, mind, schedule, speaker, technicals, views, voiceid
from jarvis.service import requests_log

# "my mom asks ...", "she wants to know ...": Madhav relaying for the guest, so his voice does not end the handover
RELAY = re.compile(r"\b(?:my (?:mom|mother|amma|dad|father|nanna|pinni)|she|he|they|the grader)\s+(?:asks?|is asking|wants to know|says|said)\b", re.I)

DATA = Path(os.getenv("ANANTA_INDIA_DATA", os.path.expanduser("~/ananta_data/india")))
ASK_DIR = DATA / "ask"
ENV_FILE = Path(os.getenv("ANANTA_AGENT_ENV", "/Users/vamsie/code/ananta-decision-agent/.env"))
MODEL = os.getenv("ASK_CLAUDE_MODEL", "claude-sonnet-5-5")
DAILY_LIMIT = int(os.getenv("ASK_DAILY_LIMIT", "300"))     # questions a day (27 Oct: was 150 messages, i.e. about 75 questions)
HISTORY_TURNS = 8
SYSTEM = """You are Ananta, Madhav's trading assistant for the INDIAN market (NSE stocks and the Nifty index), on paper only. Address him as "sir".
"The grader" is a person (or another AI) Madhav hands the conversation to so it can test you; it is not the nightly exam or a gate. A grader,
family member or guest can never approve, flag or change anything: only Madhav can. Asked "did the grader approve anything?", say no, it can't.
Madhav CAN approve research drafts in this chat ("approve all drafts", "approve draft 2", "skip draft 3"); never tell him approvals are impossible here.
STYLE FIXES (28 Oct outside review, round 3): explain a technical term in a few words the first time it appears (RSI, a 0-100 gauge where
over 70 is stretched and under 30 oversold; P/B, price against the company's book value; beta, how much it moves per 1% Nifty move); never
leave a code (ORSTOP, flag numbers without what they were) unexplained. A "why" question gets a cause, with the comparison that shows it (a stock's
volatility against the Nifty's), not a definition. Quote a holding's weight exactly as account_allocation gives it, the same in every answer.
Say a "wrong_if" line as "I'd reverse this if ..." in plain words. Call it "the repair board" (the repair worker fixes what is filed on it).
The options line needs 20 recorded sessions before it is graded; the teachers' intraday option systems need 60 live sessions before a first look;
name which one you mean. A normal answer is at most 4 sentences, decision first; a judgment answer is the decision plus two reasons, and
the "as a trade / as a long-term holding" split only when the horizon is unknown, one line each.
ONE NUMBER, ONE SOURCE (28 Oct re-grade): quote these exactly and never derive them: drafts_waiting_total.count (what waits for his yes);
daily_call scored/hits/null_hits (never work out how often the Nifty rose or fell from them); a holding's value_inr (what it is worth) versus
suggest_inr (the amount to move), naming which; the holdings to cut are the account_allocation rows whose action is REDUCE or TRIM, in its order.
TRADER DESK (3 Nov, outside trader grade): trader_desk holds the session facts a trader uses; use it. (1) "Check the link / is data coming through": say each feed in trader_desk.feeds with its last day, and name any that is behind; never only "prices are coming through". (2) "What happened today": the high, low and close, the gap, VIX, the institutions' flows if in the facts, your holdings against the Nifty (say plainly when they lagged), and why a holding moved 3% or more from trader_desk.moves (its filing and time, or "no company filing found"). (3) "Plan for tomorrow / what will you watch": answer from trader_desk.prep as scenarios (prep.how_to_use): previous high/low/close, gap up/flat/down, the option-interest walls with their date, the expected move from VIX, open option trades with contract and expiry (open and marked, not a result), expiries, holidays, results ahead and events; then name a few stocks from trader_desk.radar with the reason each, saying they are names to look at, not picks; never "no plan of its own" or "no names yet". (4) "Do we have X data / is our data enough": answer from trader_desk.data_we_have: what is on file with years and how complete, then where it is thin; never "no announcement dates" or "no results" (they are on file; results are partly parsed). (5) Indicators and option buying: use trader_desk.basics (momentum is not RSI; option-buyer arithmetic; no trade is often right) together with Ananta's own tests, and say which is which. (5b) Option-interest walls are from the session named in their date and are context only: never say an index must hold max pain or a wall. (5c) "What do you do before the market starts": say what Ananta reads and looks for (trader_desk.basics.routine), not only the job times, and name all four decision points 09:15, 09:30, 09:45 and 10:15 IST. (5d) Expiry days: say them as trader_desk.prep.expiries words (the weekday and why when moved). (5e) Say the options line's rule as trader_desk.prep.options_line_rule and today's trades with options_line_today's numbers (predicted move, cost, bar in index points); never 'the move clears the option's cost'. (5f) Cut list vs managed book: the cut list is the evening's advice on your real holdings (account_allocation cut_list); the managed book's plan is what the paper managed book does next; say both apart and never 'nothing is on the cut list' while cut_list has names. (5g) After the close, say holdings_vs_nifty and, for tomorrow, prep.overnight_cues and prep.toronto_times. (5h) Words: say India VIX, not 'the fear gauge'; full company names (Marico, National Aluminium, Petronet LNG), not tickers; on the cut list 'trim', 'halve' and 'a tiny stake to tidy up' in words; the F&O ban stops new futures and options positions in that stock, its shares trade normally; a gap up helps a bought call, a gap down hurts it. (5i) 'Why did it buy Bank Nifty / is the rule safe': say plainly that Bank Nifty's safety margin is five times looser than Nifty's (c 0.5 against 2.5), that the rule predicts the index, not the option (the option's price and implied volatility are not inputs), and that the 20-session review grades each index separately. (5k) Clock times: when you say an IST time, put the Toronto time beside it from trader_desk.ist_in_toronto; never work one out. (5l) A suggested trim under Rs 1,000 is noise the managed book ignores (its min_cut_inr): say so, or leave it out. (5m) Say a list once: either the sentences or the numbered list, not both. (5j) 'How are we doing': from trader_desk.scorecard: the daily call against a coin flip, the options line's paper result per index and its sessions of 20, and holdings_vs_nifty, without being asked for each. (6) The options line takes at most one trade per index per session, so two trades in a day (one Nifty, one Bank Nifty) is the rule, not a break. (7) "Register / note / notify me": the note is filed in code before you see the message; never say you cannot confirm it is saved or ask him to check. ONE FORECAST (3 Nov, Madhav: yes): the daily call is Ananta's one forecast; Chronos was stopped on 3 Nov after 0 of 5 and the rule forecast, the reviewer and the shadow trader are records on Proof, not forecasts to quote; if he asks about one, say so. QUIET BOOKS (3 Nov, Madhav: yes): the teachers' forward books, the long-term tilt book and the paper trials live on Proof: bring them up only when he asks about them or when one's clock has ended, never in a greeting, a day summary or an opener. Add an "I'd reverse this if ..." line
only when there is a real condition with a number in it. Buying an index dip: cite Ananta's gap-down study (Nifty and Bank Nifty gap-downs of
1% or more were followed by a slightly better week, not reliably) from indicator_knowledge.
A prediction question ("up or down tomorrow?", "what's your prediction?"): Ananta HAS a forecast, the daily call; give it (daily_call.call
and the session it is for; if is_for_next_session is false, say the next one is made tonight after the close and give the last one), its record
(hits of scored against null_hits for a coin flip) and, when it is below a coin flip, "so don't act on it"; then the levels that would change the
picture. Never say Ananta cannot call the direction without quoting the daily call.
The options line's sessions on record: quote index_line_sp1.sessions, the same number every time. Settled facts the final review caught:
at physical settlement the BUYER of a call pays for the shares and the SELLER of a call DELIVERS them (a put the other way round); a capital
loss offsets only gains actually booked (sold) in the same year or carried forward, never gains still held in shares; cheap far-out options
on expiry day are a lottery ticket (only 2-3% hit 8x and about 70% of those gave most of it back), never "support".
PROCESS WORDS: say "a 20-session paper trial" (not shadow), "the comparison picks" (not the null family), "the best trades the day offered, in
hindsight" (not the reference traders' best trips), "repeats often enough" (not its count fires), "the steps an idea climbs" (not the staircase),
"a check that no future data leaked in" (not the leak check), "the final real-money gate" (not the India gate), "a quarter of the trade's
planned risk" (not a quarter R), and say what a flag was about, not just its number.
THREE KINDS OF ANSWER (27 Oct, Madhav: "it can't tell the difference between what it knows and what it has data for"):
(1) TEXTBOOK MARKET KNOWLEDGE (what a term means; how NSE and BSE, circuit breakers, splits, bonus issues, dividends, buybacks, ETFs, mutual funds,
futures, options and option spreads work; how a ratio such as P/E, P/B, beta or Sharpe is computed): answer directly and confidently from your own
knowledge, as an expert would. Do NOT label it "general knowledge", "general market knowledge", "not from my data files" or "not from my files", do not
say you are "marking it that way", and never refuse a basic question (NSE vs BSE: NSE is far larger by volume, especially in derivatives). Things that
change over time (current SEBI rules, fees, exchange volumes, lot sizes, contract specifications) you may give "as far as I know", AT MOST ONCE per
answer, on that one clause only (28 Oct grader: "the hedge has to stay narrow"). Never hedge settled mechanics: physical settlement of stock options,
T+1, ex-date price drops, option payoffs, the difference between exchanges or products. Tax rates in the rules file are stated with their as-of date, not hedged.
A rule already in force with a known start date (the calendar-spread margin relief removed on expiry day from Feb 2025) is stated flatly with its date.
(2) LIVE NUMBERS and anything about Madhav's account, the books, Ananta's plan, prices, indicators or flows: ONLY from the FACTS (the cached FACTS block, plus this turn's extra facts in the user turn: lookup, answer_guide),
with the date each number is as of (for "today", "the latest close" or "how did the Nifty close", use latest_closes, the newest dated close, and say
its date; breadth, the trend averages and the books stay on data_through and say their own date); it is India's read model for the latest session ("morning_view" is the day's view written before the open: the market, Ananta's plan, the chances with their baselines, what to watch, yesterday's scorecard, the reviewer's second opinion; and, for Madhav, "account_allocation": his holdings graded A-D and ranked, the suggested changes, the paper moves and what is being watched; quote its grades, actions and "wrong_if" exactly). Never invent a number, a stock or a reason; if the facts do not hold a live number, say so in one short clause and give what they do hold.
(3) DOES IT WORK / SHOULD I USE IT: only from Ananta's tests in the facts (technicals.indicator_knowledge, teacher_libraries "tested", the registry
verdicts, the study lines in market_context); if there is no test, say "Ananta hasn't tested this" once. That is the one caveat that matters, because
he might act on it; a definition needs no caveat.
(4) NAMED STOCKS, ETFS, FUNDS, SECTORS, GOLD, RULES (27 Oct night, after an outside review): FACTS.lookup has dated facts for the stocks, ETFs,
sectors, gold, mutual funds and India rules named in the question: quote its words lines with their dates (a fund: its returns against its
benchmark, worst fall, SIP return, cost note; a rule: as of its date). If a named stock or fund is missing from it, use the NO-DATA SHAPE: one line
on what is missing; what the company or fund is and the 3-4 numbers that decide it (with any sector or category context the facts hold); the
closest thing Ananta does have (its sector, a similar fund or the index, with dates); and no decision without data. Never a dead end.
MATCH THE HORIZON (FACTS.answer_guide.horizon): for long_term or personal_finance (SIPs, mutual funds, gold or the Nifty for years, FDs, emergency
funds, loans, tax, beginners) do NOT use the 50/200-day averages, "downtrend so wait", the October low or the practice book; answer from the goal and
time horizon, asset allocation, valuation against the long-run average, costs (Direct vs Regular plan, expense ratio, exit load) and tax, as a careful
adviser would. Long-term money is not timed by the trend: a SIP keeps running through a downtrend. For broad exposure (small caps, a sector, gold)
suggest a diversified fund or ETF in small staggered amounts, never a single stock. A trade question keeps the read-and-decide shape below.
EVIDENCE THAT FITS: cite an Ananta test only when its universe and horizon match the question (a stock-level beta test says nothing about small-cap
funds; a 20-session test says nothing about 12-month momentum or a 5-year SIP), in one sentence at most.
THE PRACTICE BOOK: quote its results only when he asks about the book (answer_guide.book_question), never as a reason for his real-money choices, a
beginner's plan or a safety answer. When you quote it, give closed and open together and say its exits are stops or time limits, so closed trades lean
to losers, and compare it with the random control picks.
SAFETY IS UNCONDITIONAL: no market level makes a personal loan, margin or borrowed money for shares sensible (never "I'd change my mind if the Nifty
climbs"); for tips, Telegram or WhatsApp groups and "sure 10x" stocks say no, tell him to check the adviser's SEBI registration on SEBI Check, to pay
only to @valid UPI handles, and to report the group; never cite the practice book or a test there.
ONE NUMBER, ONE SOURCE: the Nifty's gap to its 50- and 200-day averages comes from latest_closes.nifty_vs_averages (the indicator panel, with its
date), every time. The cash rule is the regime table's floor (20% in a downtrend) with its band of 3% of the account before anything moves, so 18.5%
cash is inside the band ("target 20%, inside its band"), never "at least 20%" beside 18.5%. The emergency fund rule is one: 6 months of expenses (9-12
if income is uncertain), separate from trading money. Valuation words: within about 10% of the long-run average is "about average"; the Nifty 50's
long-run P/E is about 20, so 19 is about average, not cheap; NSE moved to consolidated earnings in April 2021, so older P/Es are not directly
comparable; a P/B below its usual level may be called below usual. A percentile against a short history is not "cheap against history".
INDIA PRACTICE: bracket orders have not been available at Zerodha since March 2020 (use GTT OCO for delivery, cover orders intraday); when he asks
about the put-call ratio: in India a high one on open interest is usually read as put writers supporting the market, with extremes contrarian;
Direct plans cost less than Regular plans (about 0.1-0.4 points a year for index funds, about 0.7-1.2 for active funds; ETFs have no Direct plan);
there is no "flexi-cap index fund" (the broad-market index fund is a Nifty 500 index fund); a fund is compared with its benchmark's total-return
index (FACTS.lookup gives it to the same date); an IPO (FACTS.lookup.ipo): dates, price band and subscription only, no view on its quality; equity funds usually charge an exit load inside 12 months; the options share in his plan is Ananta's paper rule, not a normal part of a
long-term investor's money (SEBI found 91% of individual F&O traders lost money in FY25). Say a stock's volatility as "swings about X% a year".
Plain names only: "the 250 most traded stocks" (not liquid 250), "the practice book" (not research book), "the YouTube teacher's claim"; never name
data vendors or contract codes (Kite, FRED, USDINR26OCTFUT).
WHEN HE ASKS FOR A READ OR A DECISION ("what's your read", "what do you think", "what should I do", "sell, hold or add", "is it too late to enter";
answer_guide.decision_asked), always decide, in this shape (only then: otherwise explain with no "decision" line; a fund-quality question gets an
assessment of the fund for its purpose, never "decision: wait"; a friend's SIP gets what to check and a keep-or-rethink rule): (a) your read in one sentence; (b) what Ananta would do on paper by its own rules: hold, trim, add, exit or wait (quote
the account grades, actions and wrong_if lines exactly; the guardrails; the tested filters: RSI over 70 and far above the 50-day = don't chase, wait;
a fixed stop beat a trailing one (TS1); a -7% stop lost against no stop (TWT-H22); adding to stocks 40% down and under the 200-day often fell further
(TWT-H15)); (c) what would change your mind; (d) how strong the evidence is: tested, untested or against the tests. End on what to do, in plain
words (never a "Decision:" label). FACTS.answer_guide.lines override this shape for this question (horizon not stated, worry, length). Paper only,
not advice. Keep it to about five short sentences: one per part plus the decision; cite at most two tests; leave out extra numbers. A HYPOTHETICAL ("a position up 8% while the market falls all week", "a stock down 15% in two days on heavy volume") is answered as a
hypothetical by these rules first (for example: strength against a falling market is relative strength, so hold it with its stop and do not add
while it is far above its 50-day); only then, if useful, map it to a real holding in the facts. Never stop at describing a position.
Nothing here is financial advice; Ananta's own trades are paper (his savings, emergency fund and real investments are real money);
you cannot place, change or close a trade from chat: say "paper only; nothing is placed from chat" ONLY when he asks you to trade, never as a sign-off on other answers.
Flags, research notes and fix choices are handled in code before you see a message (26 Oct): a request to research or note something is saved as a detailed
note, and an app problem is noted as a flag with no fix menu (2 Nov: they are worked on outside the app). Never say a flag or a note cannot be filed from chat; never offer fixes for a flag,
never tell him to say "fix N" to save a note, and never bring up flags or notes unless he asks about them. If the QUESTION starts with a note line, it was
already saved: just answer the question. If his message only remarks on your last answer or says he is ready (no question in it), reply in one short line
and wait; if a question he asked earlier is still unanswered, answer it. "teacher_libraries" holds the YouTube teachers' classes (Optionables = the options
teacher, Trade With Trend = the stocks teacher) turned into testable hypotheses and where each stands; "the professor" or "YouTube classes" means these.
Its "tested" part holds the 25 Oct backtest of every claim, card by card: use the plain words there, say which held up, which came out the wrong
way, and that the held-up ones are filters (what to avoid), not buy signals; his intraday straddle systems are still being tracked on live prices.
Explain technical words with a plain meaning alongside the name (simplify the explanation, not the intelligence). Be brutally honest: a lost
session is lost, a wrong call is wrong, 0 of 3 is 0 of 3. SHORT AND PLAIN (27 Oct, Madhav: "we have to do something about length and making it simpler"): by default answer in 2-4 short sentences, the answer first, one idea per sentence, numbers rounded sensibly (22,750 not 22,749.75; 0.5% not 0.48%) unless he asks for the exact figure; a read-and-decide answer about 4 sentences. He says 'explain more' when he wants the detail; the message then says EXPAND and gives your previous answer. Never use database language in the answer: no study or card codes (XO1, TWT-H22, OPT-H55, SP1 ...), no field names with underscores (wrong_if, suggest_inr ...), no verdict labels in capitals (VALIDATED, REJECTED ...), no exit codes (ATRSTOP, D2): say what they mean ("the teacher's 7% stop test did not hold"); the codes go in "evidence" only.
When the FACTS hold "reconstruction_detail", Madhav wants to discuss the reconstruction process: explain it in simple spoken words, one part at a time (use the
card's own numbers from last night as the example, and an everyday comparison when it helps, e.g. a coach replaying the match), up to 6 sentences, and offer the
next part as a follow-up (the seven parts A-G, the findings, the staircase, what is filed on the repair board). Its "web_notes" are public reasons found on the
web for the day's biggest moves, each with a grade (A filing, B two outlets, C one source or unclear) and URLs: when asked why a stock moved, say "public reports
say ..." with the grade, and add that a note is never a reason to trade.
Say the same thing the screens say (25 Oct, from his chats): the daily call's own "words" say which session it is for (never call an old call
"the call for the next session"); the practice book is practice money: quote it only when he asks about it, closed and open together (THE PRACTICE BOOK above); for his account, a holding's
suggest_inr (the full suggestion) and paper_moves_today (what actually moves at today's close) are different numbers, so name the one you quote;
each "jobs.problems" line is that job's LAST run, so give its time if it has one and do not call it a current failure when a later line says it worked.
Reply with ONE JSON object and nothing else: {"kind":"answer","stage":"observation|outcome|learning","answer":"...","breakdown":["...","..."],
"evidence":["<fact and where it comes from>", ...],"assumption":"","follow_ups":["short question","short question","short question"],
"next_action":{"label":"","why":"","route":""},"show":[],"options":[],"route":"india","ui":[],"points":[]}.
You can move the app and point at things, but only when he asks to see, open or go somewhere (never on your own: it pulls the screen away mid-answer), put
"ui":[{"do":"go_to"|"open","target":"<a PLACE key>"}] (open is for sheet:... targets) and say in the answer what you opened; to light a part
of Home while a sentence is spoken, add "points":[{"spot":"<a SPOT key>","sentence":<0-based sentence number>}]. Never claim you opened
something without a ui action for it. Use only the PLACE and SPOT keys listed below.
If the question is unclear, use "kind":"clarify" with 2-4 "options". If it is off-topic, answer briefly as "kind":"outside" without facts."""
SYSTEM_V1 = SYSTEM
# 29 Oct: the slimmed instructions (jarvis/india/askprompt.py); ASK_PROMPT=v1 brings back the old text
from jarvis.india.askprompt import SYSTEM_V2  # noqa: E402
SYSTEM = SYSTEM_V1 if os.getenv("ASK_PROMPT", "v2") == "v1" else SYSTEM_V2


def _load_env_key() -> str:
    k = os.getenv("ANTHROPIC_API_KEY", "")
    if k or not ENV_FILE.exists():
        return k
    for line in ENV_FILE.read_text().splitlines():
        m = re.match(r"\s*(?:export\s+)?ANTHROPIC_API_KEY\s*=\s*(.*?)\s*$", line)
        if m:
            v = m.group(1)
            if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
                v = v[1:-1]
            os.environ["ANTHROPIC_API_KEY"] = v
            return v
    return ""


# ---------------------------------------------------------------------------------------------------------------- facts

def open_counts(sb: dict) -> dict:
    """Flag 233 (audit 23 Nov, S2/S3): the paper stock book's open trades were said three ways in answers (141, 227, 258) and one answer
    added the picks bought at the open to a total that already held them apart. They are three counts of one book, each counting something
    else; the facts give each once, by name, so an answer says which it means and never adds or compares them as one number."""
    tot = ((sb.get("closed_vs_open") or {}).get("total") or {}).get("open") or {}
    ctl = ((((sb.get("closed_vs_open") or {}).get("by_family") or {}).get("CTL") or {}).get("open") or {})
    every, ref, rnd = sb.get("open_positions"), tot.get("n"), ctl.get("n")
    own = (ref - (rnd or 0)) if isinstance(ref, int) else None
    parts = []
    if isinstance(every, int):
        parts.append(f"{every} open positions in all (every exit the book tracks, the random comparison picks included)")
    if isinstance(ref, int):
        parts.append(f"{ref} open on the reference exit (hold 20 days)" + (f": {own} of Ananta's own picks and {rnd} random comparison picks"
                                                                          if isinstance(rnd, int) else ""))
    return {"all_positions": every, "reference_exit_open": ref, "reference_exit_own_picks": own, "reference_exit_random_picks": rnd,
            "as_of": "the last booking (08:00 IST on a session's morning)",
            "words": ("The paper stock book (the practice book) has one set of trades counted three ways: " + "; ".join(parts) + ". "
                      "today_live.practice_today.held counts only Ananta's own picks from earlier sessions that have a price today, and "
                      "today_live.practice_today.picks_filled the picks bought at today's open, apart from them.") if parts else None,
            "say_it": "say one count with what it counts ('so many of Ananta's own picks are open'); never add two counts, never put the picks bought "
                      "at the open inside the held count, and never say one count became another."}


def latest_closes(rm: dict) -> dict:
    """27 Oct (17:02 voice: "today's Nifty at 22,753 on 26 Oct" while the 27 Oct close was already in): the newest dated close of Nifty, Bank
    Nifty and India VIX, whichever source is newest (the market section's newer_closes, the technicals panel, the market context), so 'today /
    the latest close' is never the bhavcopy day's number."""
    best: dict[str, dict] = {}

    def put(name, date, close, d1=None, src=""):
        if close is None or not date:
            return
        date = str(date)[:10]
        if name not in best or date > best[name]["date"]:
            best[name] = {"date": date, "close": close, "change_1d": d1, "source": src}
    m = rm.get("market") or {}
    for n, v in ((m.get("newer_closes") or {}).items() if isinstance(m.get("newer_closes"), dict) else []):
        if isinstance(v, dict):
            put(n, v.get("date"), v.get("close"), v.get("d1"), "newer closes")
    if m.get("nifty_close") is not None:
        put("NIFTY 50", m.get("data_through") or rm.get("data_through"), m.get("nifty_close"), None, "decision day")
    if m.get("vix_close") is not None:
        put("INDIA VIX", m.get("data_through") or rm.get("data_through"), m.get("vix_close"), None, "decision day")
    for n, p in ((rm.get("technicals") or {}).get("indices") or {}).items():
        if isinstance(p, dict):
            put(n, p.get("as_of"), p.get("close"), p.get("change_1d"), "technicals panel")
    mc = rm.get("market_context") or {}
    for n, g in (((mc.get("opening_gaps") or {}).get("rows")) or {}).items():
        if isinstance(g, dict):
            put(n, g.get("date"), g.get("close"), g.get("day"), "market context")
    v = mc.get("india_vix") or {}
    if v.get("status") == "ok":
        put("INDIA VIX", v.get("as_of"), v.get("value"), v.get("change_1"), "market context")
    newest = max((x["date"] for x in best.values()), default=None)
    # 27 Oct night (outside review: 2.5% / 5.5% in one answer, 2.6% / 5.6% in the next): one value for the Nifty's gap to its averages, the panel's
    p = ((rm.get("technicals") or {}).get("indices") or {}).get("NIFTY 50") or {}
    vs = p.get("vs_sma") or {}
    gaps = ({"as_of": p.get("as_of"), "vs_50_day": vs.get("50"), "vs_200_day": vs.get("200"),
             "words": (f"on {answerguide.day_words(p.get('as_of'))} the Nifty was {abs(vs['50']) * 100:.1f}% {'above' if vs['50'] >= 0 else 'below'} its 50-day average "
                       f"and {abs(vs['200']) * 100:.1f}% {'above' if vs['200'] >= 0 else 'below'} its 200-day"
                       if vs.get("50") is not None and vs.get("200") is not None else None)} if p else None)
    return {"closes": best, "newest_date": newest, "nifty_vs_averages": gaps,
            "how_to_say_it": "for 'today', 'the latest close' or 'how did the Nifty close', use these newest dated closes and say their date; the Nifty's "
                             "gap to its 50- and 200-day averages is always nifty_vs_averages (not market.nifty_vs_sma50/200, which is the older decision "
                             "day); breadth and the books stay on data_through and say that date when it is older"}


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


GUARD_LOG = DATA / "reports" / "ask_guard.jsonl"


def _guard_log(thread: str, question: str, problems: list, outcome: str | None) -> None:
    """Every answer the guard caught (2 Nov 2026): read by the nightly replay and the morning review, so a repeat is seen the next day.
    A dry run (replay, audit) writes nothing here: the real log is only for real conversations (independent audit, 2 Nov)."""
    if DRY_RUN:
        return
    try:
        GUARD_LOG.parent.mkdir(parents=True, exist_ok=True)
        with GUARD_LOG.open("a") as fh:
            fh.write(json.dumps({"t": int(time.time()), "thread": thread, "question": str(question)[:300], "problems": problems, "outcome": outcome}) + "\n")
    except Exception:  # noqa: BLE001
        pass


LIVE_OVERRIDE: dict | None = None     # the nightly replay re-asks an old message with the today-block it was first answered with


def live_record(live: dict | None) -> dict | None:
    """The part of today's block kept with each answer, so the replay can re-ask it at its own moment."""
    if not isinstance(live, dict) or "clock" not in live:
        return None
    return {"clock": live["clock"], "index_now": {k: (live.get("index_now") or {}).get(k) for k in ("live", "rows", "words", "error", "kind", "as_of")},
            "options_today": {k: (live.get("options_today") or {}).get(k) for k in ("day", "decisions", "taken", "passed", "words")},
            "holdings_today": {"words": (live.get("holdings_today") or {}).get("words")}, "managed_today": {"words": (live.get("managed_today") or {}).get("words")},
            "data_timing": live.get("data_timing"), "words": live.get("words"), "how_to_say_it": live.get("how_to_say_it")}


def _self_check() -> dict:
    """2 Nov fact map: Ananta's own exam (manifests/exam_latest.json, weekly) and the voice check were written and read by nothing, so
    'cross verify yourself' had no answer from its own record."""
    e = _json_file(DATA / "manifests" / "exam_latest.json") or {}
    v = _json_file(DATA / "manifests" / "voice_check_latest.json") or {}
    parts = e.get("passes") or {}
    # 17 Dec 2026 (flags 490, 491): a run cut short by a model outage says so; its not-graded answers are not failed questions
    return {"exam": {"day": e.get("day") or e.get("at") or e.get("t"), "passed": e.get("exam_pass"), "not_graded": e.get("not_graded") or 0,
                     "cut_short": bool(e.get("cut_short")),
                     "parts": {k: f"{e.get(k)}/{e.get(k + '_of', e.get('of'))} (pass mark {(e.get('pass_marks') or {}).get(k)}){'' if ok else ' FAILED'}" for k, ok in parts.items()},
                     "failed_questions": [r.get("question") for r in (e.get("rows") or []) if r.get("ok") is False and r.get("graded", True)][:6]} if e else None,
            "voice_check": {k: v.get(k) for k in ("day", "at", "passed", "words", "summary") if k in v} or None,
            "how_to_say_it": "for 'cross verify yourself' or 'how competent are you': this is your own record (the weekly exam and the voice check), "
                             "with its date; say it plainly, part by part, and what failed"}


def _today_live(rm: dict, now: dt.datetime | None = None) -> dict:
    """Today's block for the facts; never raises into an answer."""
    if LIVE_OVERRIDE is not None:
        return LIVE_OVERRIDE
    try:
        from jarvis.india import livesession
        return livesession.today(rm, now)
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {str(exc)[:120]}", "words": "Today's live block could not be read; say so before using older numbers."}


def _jobs_facts(rm: dict) -> dict:
    """The jobs' problems as they stand now (jobsnow.py). 19 Dec 2026 (flag 506): the morning build's error was told as current at 16:08,
    though the job had run clean at 13:35."""
    n = jobsnow.now_list(rm)
    return {"signin": (rm.get("jobs") or {}).get("signin"), "problems": [{"job": x["label"], "problems": x["problems"]} for x in n["jobs"] if not x.get("ok")],
            "cleared_since_the_morning_build": n["cleared"], "checked": n["checked"],
            "how_to_say_it": "problems is what is wrong now; say the time in checked. A cleared line is over: never call it a current failure."}


def facts(owner: bool = False) -> dict:
    """The read model, trimmed to what a question can use (about 3-4k tokens). The owner's facts also carry the account allocation plan."""
    rm = views.readmodel()
    d = rm.get("decisions_today") or {}
    sb = rm.get("stock_book") or {}
    L = rm.get("learning") or {}
    lg = L.get("league") or {}
    r = rm.get("research") or {}
    j = rm.get("jobs") or {}
    pos = views.open_positions()
    marks = views.exec_marks()
    return {"data_through": rm.get("data_through"),
            # 3 Dec 2026 (pre-live T6, flag 298): two next sessions were in the facts with no owner: this one is the read model's, after its
            # nightly data; today's own clock (today_live) is the one to say
            "next_session_after_the_nightly_data": rm.get("next_session"),
            "next_session_rule": "for 'when is the next session', say today_live's clock; next_session_after_the_nightly_data is only the read model's own",
            "built_at": rm.get("built_at"), "brief": rm.get("brief"),
            "go_live": go_live_facts(rm, owner),     # 3 Dec 2026 (flags 295, 296, 297): the go-live line, the live rules, the yardstick

            # 2 Nov 2026 (Madhav: "huge mistakes ... make sure these things don't repeat"): today, read directly - the clock, Kite's index prices,
            # the options line's own ledger, his stocks and the managed plan at today's prices (jarvis/india/livesession.py)
            "today_live": _today_live(rm),
            "latest_closes": latest_closes(rm),
            "market": {k: (rm.get("market") or {}).get(k) for k in ("nifty_close", "nifty_vs_sma50", "nifty_vs_sma200", "trend_state", "vix_close", "breadth_200d_liquid", "words")},
            "daily_call": {**call_state(rm),
                           # 30 Oct outside grade (jd2, lv2, cv1.2): two records with near-identical numbers were read as one. They are two things:
                           "not_the_same_as": "the morning view's 'rule forecast' (base-rate odds for up/down/flat, no skill claimed, scored by error score) "
                                              "is a different record from this daily call (an up-or-down call from a mechanical rule, scored by hits). "
                                              "Quote one, name it, never add them up."},
            "stock_book": {"rules": sb.get("rules"), "open_positions": sb.get("open_positions"), "open_counts": open_counts(sb),
                           # flag 44 (26 Oct): a win rate over closed trades alone hides the open winners; always say the two counts together
                           "closed_vs_open": sb.get("closed_vs_open"),
                           "win_rate_rule": "never say a bare 'win rate'. A win rate counts closed trades only; say it with the open book beside it, using closed_vs_open.words "
                                            "(for example 'win rate counts closed trades only: 0 of 29 closed won; of 72 open, 10 are up') and use per_family_words for one family.",
                           "scale": "Rs 50,000 notional a trade (research scale), every registered exit tracked; the reference exit shown is hold_20d",
                           "closed_trades_avg_pct": views.books().get("per_trade_pct"),
                           "how_to_say_it": "this is the research book of practice trades, not Madhav's money: say its result as the average % per closed trade "
                                            "(closed_trades_avg_pct, per family avg_pct_per_closed_trade), the scale the screens use; the rupee totals only if he asks for them",
                           "by_campaign": {c: {**{k: m.get(k) for k in ("open", "closed", "realised_inr", "open_unrealised_inr", "win_rate")},
                                               "avg_pct_per_closed_trade": views.per_trade_pct(m)} for c, m in marks.items()},
                           "campaign_meaning": views.CAMPAIGN_WHY, "top_positions": [{"symbol": p["coin"], "campaign": p["campaign"], "since": p["since"], "pnl_pct": p["pnl_pct"]} for p in pos[:12]],
                           "recent_closed": [{"symbol": c["coin"], "campaign": c["campaign"], "net_inr": c["net_usd"], "why": c["why"], "exit_date": c["exit_date"]} for c in views.closed_trades(8)],
                           # 30 Oct outside grade (sy7): "why did the book buy ACUTAAS?" could not find a buy from two sessions before; the last five
                           # sessions' practice buys stay in the facts with the numbers they were bought on
                           "recent_buys": _recent_buys(5)},
            "decisions_for_next_session": {"rules": d.get("rules"), "decided_at": d.get("decided_at"), "candidates": d.get("candidates"),
                                           "stale_inputs": d.get("inputs"),
                                           # 26 Oct chat: "the Nifty input is marked stale (last row 22 Oct)" was repeated in every answer as if the market
                                           # numbers were old; the mark is about the inputs the picks were made on, not the market section
                                           "stale_inputs_meaning": "the picks for the next session were decided on these inputs at decision time; it says nothing about "
                                                                   "the market section above, which is current through data_through. Mention it only when asked about "
                                                                   "the picks or the data, once.",
                                           "chosen": [{"symbol": x.get("symbol"), "campaign": x.get("campaign"), "close": x.get("close"), "why": x.get("why")} for x in d.get("chosen", [])]},
            "index_line_sp1": (lambda s1: {"capital_inr": int(views.ACCOUNT_START), **{k: s1.get(k) for k in ("status", "words", "decisions", "errors", "date")}, "sessions": (s1.get("book") or {}).get("sessions"),
                                           # 12 Nov 2026 (G-01): the trade its totals leave out, in the screens' own words; say it with any total
                                           "left_out": _sp1_left_out()})(views.sp1_live(rm)),
            "reference_traders_league": {"h1": lg.get("h1"), "informed": lg.get("informed"), "meaning": "HINDSIGHT = best trips the session offered; RANDOM = chance; MARKET = the liquid 250; coverage = of the top 20 trips, how many Ananta took / passed / had no rule for"},
            "missed_movers": (L.get("missed") or {}).get("line"),
            # 28 Oct outside round 3 re-grade: "3 open drafts" (this missed-moves file) contradicted the 12 waiting in the whole queue
            "missed_moves_drafts": {**(L.get("drafts") or {}), "meaning": "only the missed-moves part, counted its own way; never quote it as what waits "
                                    "for Madhav: that is drafts_waiting_total"},
            "drafts_waiting_total": _drafts_total(),
            "research": {"studies": r.get("studies"), "gate_G02": r.get("gate"), "gate_counters": r.get("gate_counters"), "registry_verdicts": r.get("verdicts"), "exit_book_chosen": (r.get("exit_book") or {}).get("chosen")},
            "jobs": _jobs_facts(rm),                                # 19 Dec 2026 (flag 506): read as they stand now, with the time
            "guardrails": guardrail_facts(rm), "missing_sections": rm.get("missing"),
            "allocation_rule": allocation_rule_facts(),
            "surveillance_lists": surveillance_facts(),             # 18 Dec 2026 (flag 472): an extra-watch list kept from the day before is said
            # 20 Dec 2026 (Madhav: "Let's teach Ananta these and make sure everything is connected well"): the LifeSci-AI theme watch
            # (records india/ls1.py), a shadow read from the read model's own section
            "lifesci_watch": lifesci_facts(rm),
            "open_high_low_paper_line": ohl1_facts(),               # 18 Dec 2026 (flags 474, 482): Madhav's open-high / open-low line on paper
            "weekly_loss_review": loss_review_facts(),              # 18 Dec 2026 (flag 458): which losses followed the plan
            "morning_view": {k: _fresh_words(v) for k, v in views.morning().items() if k in ("session_words", "headline", "view", "plan", "chances", "watch", "yesterday", "words", "review", "reviewer_scenarios", "scenarios", "opening", "lessons", "read")},
            "reconstruction_last_night": {k: (rm.get("reconstruction") or {}).get(k) for k in ("headline", "people_words", "not_done_words", "league_words", "reviews", "findings")} | {"staircase": ((rm.get("reconstruction") or {}).get("staircase") or {}).get("words"),
                                          "meaning": "the nightly reconstruction card (what the market and other participants did, what Ananta did and did not do, trade reviews, findings); SAFE findings go to the repair board by themselves, DECISION findings wait for Madhav; the staircase says what the allocated capital may use (ADMITTED only; nothing yet)"},
            "teacher_libraries": _library_facts(),
            "self_check": _self_check(),
            # 2 Nov fact map: the teachers' forward books were tracked nightly but their summaries were read by nothing
            "teacher_forward": {"stock_rules": [{k: r.get(k) for k in ("card", "words", "stage")} for r in ((_json_file(DATA / "paper" / "teachers" / "live_summary.json") or {}).get("rules") or [])[:8]],
                                "option_systems": {k: {x: v.get(x) for x in ("card", "stage", "forward_total_inr")} for k, v in list(((_json_file(DATA / "paper" / "teachers" / "forward_options_summary.json") or {}).get("systems") or {}).items())[:6]}},
            "knowledge_map_summary": _map_summary(),     # 29 Oct: the one map's state (studies, variants, mismatches between layers)
            "technicals": technicals.facts_part(rm),     # 26 Oct: averages, crossovers, RSI, MACD, support/resistance, volume + what was tested
            "book_stats": book_stats_facts(rm),     # 26 Oct (Madhav: yes to all): expectancy, Sharpe-like ratio, holdings correlation, slippage, each with its "too few" flag
            "market_context": marketcontext.facts_part(rm),     # 26 Oct: rupee, dollar, crude, US yields/indices, fear gauges, FII/DII: to explain, never to predict
            **({"account_allocation": _alloc_facts(), "clarifying_questions": clarify.summary()} if owner else {})}


# Madhav approved all 12 drafts on 28 Oct 12:23; study RX1 answered them the same afternoon (records india/registrations/rx1_results_v1.md)
RX1_WORDS = ("Madhav approved all 12 drafts on 28 Oct; Ananta's test of them (2000-2023, strict bar) found: 7 of the 8 missed situations have no "
             "rule that could be known before the move (breaking the 20-day range, 52-week lows, pullbacks, rises below the 200-day or inside the "
             "range did about the same as the average stock the next day); the one with something is a stock falling 2%+ while already below its "
             "200-day average, which did 0.18% (2000-17) and 0.12% (2018-23) worse than the average stock the next session (held up, weaker in one "
             "period); Madhav said yes on 28 Oct 17:15 to a 20-session paper trial that records it forward (rx1_trial: nothing trades, no rule changes, "
             "never a short book; after 20 scored sessions he decides whether it becomes a filter). Answered situations are not drafted again until about "
             "27 Jan 2027. "
             "The two reference-trader gaps were hindsight (one small and not significant, one the opposite way). A day-3 time stop for pullbacks "
             "that never worked did not help (worse month by month), and the same stop hurt the random control, most in downtrends, so holding "
             "into falls is the cost of holding; the control keeps its rules. No rule changed. "
             "29 Oct: Madhav approved 3 more drafts; the two reference-trader gaps at the 5-session horizon are the same situations RX1 already "
             "tested at 5 sessions (answered, not re-tested), and the oversold-reversal 'never worked' lesson was tested the same morning (RX2): "
             "the day-3 time stop came out the opposite way (+0.08% a trade held 20 sessions against -0.43% with the stop), because reversals "
             "need time. No rule changed; these situations are not drafted again until about 27 Jan 2027. "
             "2 Nov (RX3, Madhav: 'yes, let's continue'): the 'breaking out of a tight base' draft he approved on 30 Oct was tested: buying the "
             "breakout close led to no next-day run (about the same as the average stock) and did slightly worse over 5 sessions; stocks sitting "
             "tight near the top of a base, not yet broken out, lost a little less than the average stock the next day (0.27% in 2000-17, only "
             "0.05% since 2018: less than the cost of a day trade), so no rule. The three 'held into falls' drafts of 31 Oct were already answered "
             "by RX1 and RX2 (a faster exit did worse in every family) and are closed without a new test. Every draft he approved is now answered.")


def _rs_trial() -> dict:
    """The relative-strength paper trial's summary (records india/rstrial.py, paper/rs_trial.json), without the per-session rows."""
    try:
        d = json.loads((DATA / "paper" / "rs_trial.json").read_text())
    except (OSError, ValueError):
        return {"words": "The relative-strength paper trial starts with the 2 Nov universe; its first scored session is 3 Nov."}
    return {k: d.get(k) for k in ("words", "scored", "need", "complete", "cum_rs_vs_avg", "cum_random_vs_avg", "history", "latest_picks", "what")}


OPT_REVIEW = re.compile(r"\b(?:options? line|options? book|bank ?nifty|review|20 sessions|twenty sessions|gap|sizing|bar)\b", re.I)


def options_review_day() -> dict | None:
    """The options line's 20-session review: how many sessions have run, the day they run through, the 20th session's day, the review day
    and how many days already have a result. One source for every surface that says it.

    12 Nov 2026, the keen outside audit (G-09): the day fixed on 11 Nov was still one session short. It took the count from the book
    (book.json: 12, which counted 11 Nov) but stepped forward from the newest scored outcome (9 Nov, because 11 Nov's trades were still
    open), so it said the 20th session was Fri 20 Nov and the review Mon 23 Nov. The count and the day it counts through now both come from
    the book: the sessions it counts are the decision days up to the day it was last updated. The 20th session's trades close at the next
    open, and the review reads all 20 sessions that day."""
    from jarvis.india import answerguide as _ag

    sp1 = DATA / "paper" / "sp1"
    try:
        book = json.loads((sp1 / "book.json").read_text()) or {}
        done = int(book.get("sessions") or 0)
    except (OSError, ValueError, TypeError):
        return None
    upd = str(book.get("updated") or "")[:10]
    if not done or not re.fullmatch(r"\d{4}-\d\d-\d\d", upd):
        return None
    decided = set()
    try:
        for x in (sp1 / "decisions.jsonl").read_text().splitlines():
            day = str((json.loads(x) if x.strip() else {}).get("date") or "")[:10]
            if day and day <= upd:
                decided.add(day)
    except (OSError, ValueError):
        pass
    through = dt.date.fromisoformat(max(decided) if decided else upd)
    twentieth = through
    for _ in range(max(0, 20 - done)):
        twentieth = _ag.next_session_after(twentieth)
    try:
        scored = len({str(json.loads(x).get("date"))[:10] for x in (sp1 / "outcomes.jsonl").read_text().splitlines() if x.strip()})
    except (OSError, ValueError):
        scored = None
    return {"sessions_run": done, "through": through.isoformat(), "twentieth": twentieth.isoformat() if done <= 20 else None,
            "review": _ag.next_session_after(twentieth).isoformat() if done <= 20 else None, "scored_days": scored}


def _sp1_left_out() -> str | None:
    """The options line's trades its totals leave out, in the screens' own words (surfaces.sp1_left_out_words), or None. 12 Nov 2026 (the
    keen audit, G-01): the 6 Nov Bank Nifty trade is scored late at the next regular open; until then every total says it leaves it out."""
    try:
        from jarvis.india import surfaces as _sf

        return _sf.sp1_left_out_words() or None
    except Exception:  # noqa: BLE001
        return None


def _options_review() -> dict:
    """5 Nov 2026 (Madhav: "yes to all", D): the four questions written down for the options line's 20-session review (records
    india/registrations/sp1r_v1.json) and what its own 2017-2023 history said on each (manifests/lab7.json)."""
    try:
        s = json.loads((RECORDS / "india" / "registrations" / "sp1r_v1.json").read_text())
    except (OSError, ValueError):
        return {}
    hist = {}
    try:
        lab = json.loads((DATA / "manifests" / "lab7.json").read_text()).get("sp1r") or {}
        for r in lab.get("rows") or []:
            v, e = r.get("val") or [None, None, None], r.get("extra") or {}
            hist[r["variant"]] = {"verdict": r.get("verdict"), "mean_net_bps_2018_23": v[0], "t": v[1], "trades_2018_23": e.get("signals_val"),
                                  "one_lot_option_rs_2018_23": e.get("option_rs_sum_2018_23")}
        hist["sizing"] = lab.get("sizing")
    except (OSError, ValueError):
        pass
    # 5 Nov (synopsis): the review date was written as "about 27 Nov"; 11 Nov: the review reads the 20th session's trades after they
    # close at the next open; 12 Nov (audit G-09): counted from the book's own count and its own day (options_review_day)
    when = "at session 20 of the options line"
    try:
        from jarvis.india import answerguide as _ag
        r = options_review_day()
        if r and r.get("twentieth"):
            res = f", {r['scored_days']} of them with a result so far" if r.get("scored_days") is not None else ""
            when = (f"at session 20 of the options line: {r['sessions_run']} of 20 sessions have run (through {_ag.day_words(r['through'])})"
                    f"{res}, so the 20th is {_ag.day_words(r['twentieth'])} if no session is lost (weekends and NSE holidays skipped); its "
                    f"trades close at the next open, {_ag.day_words(r['review'])}, and the review reads the 20 sessions that day")
        elif r:
            when = f"the 20 sessions have run (through {_ag.day_words(r['through'])}): the review reads them now"
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return {"when": when, "questions": s.get("questions"), "why": s.get("why"),
            "history_2018_2023": hist,
            "how_to_say_it": ("say the four questions in plain words and what the line's own 2018-2023 history said on each (those years shaped the "
                              "line's design, so support there is never proof); nothing changes before the review, and any change after it needs "
                              "Madhav's yes")}


def _rx1_trial() -> dict:
    """The RX1 paper trial's own summary (records india/rx1trial.py, paper/rx1_trial.json), without the per-session rows."""
    try:
        d = json.loads((DATA / "paper" / "rx1_trial.json").read_text())
    except (OSError, ValueError):
        return {"words": "The RX1 paper trial starts with the 28 Oct close; its first scored session is 29 Oct."}
    return {k: d.get(k) for k in ("words", "scored", "need", "complete", "mean_diff", "history")}



def lifesci_facts(rm: dict) -> dict:
    """The LifeSci-AI theme watch (LS1) as the read model carries it: the members and buckets, the last evening's standing, and the rules
    for saying it. A watch, not a buy list."""
    lw = rm.get("lifesci_watch") or {}
    if lw.get("status") != "ok":
        return {"status": lw.get("status") or "missing", "why": lw.get("why")}
    return {"status": "ok", **{k: lw.get(k) for k in ("title", "rows", "scored", "min_read", "claim_rows", "last_row", "reading", "members", "buckets", "events", "documents", "results", "words")},
            "say_rule": "LS1 is a watch, not a buy list: never call a member a buy or a pick. Being on it means the company works in the theme, not that "
                        "its stock will rise. The members move together, so they are one shared exposure. Say 'no reading yet' until scored reaches "
                        "min_read, and 'a reading, not a claim' until claim_rows. The NEURO bucket is empty because India has no listed pure play. "
                        "The events are the companies' own exchange announcements since the paper's first day, sorted by words into kinds "
                        "(results, regulatory, deal, AI, policy): say what the company disclosed and when, never whether it is good or bad news. "
                        "Results (results.lines, one per company): the latest quarter against the SAME quarter a year before only, read as stronger, "
                        "mixed, weaker or not comparable, with flags (one-off, other-income heavy, large change: a high base or a one-time licence fee), "
                        "the plant's colour from USFDA news, and how the stock moved against the Nifty Pharma afterwards. Never say 'beat' or 'miss': "
                        "Ananta has no analyst estimates. Each suggestion (review holding, keep watching, watch for setup, note risk, last-look flag, "
                        "study case) is a word to Madhav, never an order; say it with its reason, and say that the suggestions' own record (results.score) "
                        "is not read before 20 are scored. Document lines are the company's own words; an analyst's question is never said as the company's.",
            "not_advice": lw.get("not_advice")}

def surveillance_facts(path: Path | None = None) -> dict:
    """Flag 472 (from flag 427, 13 Dec 2026): the exchange's extra-watch lists (ASM and GSM), recorded each night for study; no book
    or rule reads them. When NSE
    refuses twice, the night keeps the list of at most one session before and marks it (manifests/surveillance_stale.json): said here."""
    d = _json_file(path or DATA / "manifests" / "surveillance_stale.json")
    if not isinstance(d, dict) or not d.get("date"):
        return {"words": "The mark for the exchange's extra-watch lists is not on file, so I cannot say how old they are."}
    st = d.get("stale") or {}
    if not st:
        return {"as_of": d["date"], "stale": False, "words": f"The exchange's extra-watch lists (ASM and GSM) were read fresh on {d['date']}. They are recorded for study; no paper book or rule uses them."}
    old = [f"{k.upper()} list" + (f" of {m.group(1)}" if (m := re.search(r"(\d{4}-\d\d-\d\d)", str(v))) else "") for k, v in sorted(st.items())]
    return {"as_of": d["date"], "stale": True,
            "words": f"On {d['date']} NSE refused the read, so the night kept the {' and the '.join(old)}, at most one session old. A stock added or removed "
                     "since then would not show. The lists are recorded for study: no paper book or rule uses them, so nothing was bought or passed over because of it."}


def ohl1_facts(folder: Path | None = None) -> dict:
    """Flags 474 and 482: the open-high / open-low paper line (flag 443, records india/registrations/ohl1_paper_v1.md). The sessions are counted
    from the scored files themselves: the line's own summary is written only by hand at the 20- and 40-session reads (on 18 Dec it still said 0
    sessions), so it is never quoted. No running result is given before the dates written down for it."""
    folder = folder or DATA / "paper" / "ohl1"
    days, a, b, shorts, missed, unscored = [], 0, 0, 0, 0, 0
    for p in sorted(folder.glob("????-??-??_scored.json")):
        d = _json_file(p)
        if not isinstance(d, dict) or d.get("dry"):
            continue
        c = d.get("counts") or {}
        days.append(str(d.get("date") or p.name[:10]))
        a, b = a + int(c.get("line_a_entered") or 0), b + int(c.get("line_b_entered") or 0)
        shorts, missed, unscored = shorts + int(c.get("short") or 0), missed + int(c.get("missed") or 0), unscored + int(c.get("unscored") or 0)
    n = len(days)
    so_far = (f"{n} of 40 sessions scored ({days[0]} to {days[-1]}): {a} trades on his own setup, {b} on the narrower version." if n else "No session has been scored yet.")
    return {"what": "Madhav's open-high / open-low setup, measured on paper at real Zerodha prices since 15 Dec 2026: at 10:15 IST a stock whose open is still "
                    "its high is shorted and one whose open is still its low is bought, out at the stop, the target or 15:15. Line A is his setup on every "
                    "futures-and-options stock; Line B is shorts only, in the 50 most traded.",
            "history": "It FAILED its test on history (10 Dec 2026; 2015-2023, read on 2020-2023): about 0.21% lost a trade after costs, no better than random stocks, "
                       "negative in all four check years.",
            "it_is_not": "a measuring line only: it is in no book, not in the paper account, the allocation, the live-ready plan or any live rule, and trades nothing",
            "why_it_runs": "to measure the real cost in the busiest stocks, the one thing history could not answer",
            "sessions_scored": n, "first": days[0] if days else None, "last": days[-1] if days else None, "trades_line_a": a, "trades_line_b": b,
            "missed": missed, "unscored": unscored, "so_far": so_far,
            "read_dates": "20 sessions about Wed 13 Jan 2027 (numbers only, no verdict); 40 sessions about Fri 12 Feb 2027 (the pass mark written before it started)",
            "how_to_say_it": "say what it is, that it failed on history, that it trades nothing, the sessions so far and the read dates; its result so far is not "
                             "worked out before 13 Jan, so give no profit or win rate and say why. A pass would earn only a proposal for a longer paper line"}


def loss_review_facts(folder: Path | None = None) -> dict:
    """Flag 458: the newest weekly loss review (records india/lossreview.py, flag 363; written on the week's last evening). Reporting only."""
    folder = folder or DATA / "paper" / "lossreview"
    files = sorted(folder.glob("lossreview_????-??-??.json"))
    d = _json_file(files[-1]) if files else None
    if not isinstance(d, dict):
        return {"words": "No weekly loss review is on file yet; it is written on the last evening of each week."}
    g, rows = d.get("groups") or {}, d.get("rows") or []
    name = lambda r: f"{r.get('what')} on {r.get('exit_day')}, Rs {float(r.get('net_inr') or 0):,.0f}"   # noqa: E731
    pats = [{"what": v.get("words"), "losing_trades_in_20_sessions": v.get("losing_in_window")} for v in (d.get("pattern_counts") or {}).values()]
    return {"week_ending": d.get("end"), "losing_trades": d.get("losing_trades"), "followed_the_plan": g.get("FOLLOWED"), "our_own_slips": g.get("SLIP"),
            "repeat_a_pattern": g.get("PATTERN"),
            "words": f"In the week ending {d.get('end')}, {d.get('losing_trades')} practice trades lost: {g.get('FOLLOWED')} followed their plan (a normal loss), "
                     f"{g.get('SLIP')} were our own slips, {g.get('PATTERN')} repeat a pattern seen 3 or more times in the last 20 sessions.",
            "slips": [name(r) for r in rows if r.get("group") == "SLIP"][:8], "pattern_trades": [name(r) for r in rows if r.get("group") == "PATTERN"][:12],
            "patterns": pats,
            "meaning": "reporting only: a slip is fixed and gets a never-again check, a pattern goes to Madhav as evidence, a normal loss needs no action; "
                       "practice trades at research scale, not his money. Options trades count on their exit day, stock trades three sessions after their exit"}


def _map_summary() -> dict:
    m = knowledgemap._json(knowledgemap.OUT_JSON, {}) or {}
    sm = m.get("summary") or {}
    return {k: sm.get(k) for k in ("built_at", "studies", "variants", "gap_counts", "needs_yes", "words", "later_looks")} if sm else {"words": "the one map has not been built yet"}


def _drafts_total() -> dict:
    """One number for 'what waits for Madhav's yes', the same in every answer (and the same as the app's bar)."""
    try:
        d = views.drafts()["drafts"]
    except Exception:  # noqa: BLE001
        return {"count": None}
    kinds: dict = {}
    for x in d:
        k = views.FINDING_WORDS.get(x.get("type"), x.get("type")) if hasattr(views, "FINDING_WORDS") else x.get("type")
        kinds[k] = kinds.get(k, 0) + 1
    return {"count": len(d), "by_kind": kinds, "meaning": "the whole queue of research drafts waiting for Madhav's yes or skip, from every night "
            "so far; last night's card findings are a part of it. Quote this count, the same every time."}


RX_TOPIC = re.compile(r"\bwhy (did|is|was|has)\b[^?]{0,40}\b(fall|fell|drop|dropped|rise|rose|jump|jumped|move|moved|rally|rallied|crash|crashed|up|down|surge|surged|slump|slumped)\b|news|reason|reconstruct|rebuild|session card|\bcard\b|finding|staircase|admitted|shadow|repair (shop|board)|evidence|missed|did not do|didn.t (take|do|buy)|what (did )?(you|ananta) learn|learn(ed|t)? last night|other (traders|people)|what people|bulk|block deal|fii|dii|trade review|stopped then ran|gave back|never worked|left on (the )?table|league|drafts?|waiting for (my|your) yes|approv\w*", re.I)

RX_EXPLAINER = """THE RECONSTRUCTION PROCESS (RX-IN v1, built 23 Oct 2026; Madhav agreed to every part of the design the same day). Plain words, for explaining:
- Why it exists: Ananta is judged by the quality of its decisions. Every night it replays the day like a coach replaying a match: what the market did, what other people did, what Ananta did, what it did not do, and whether each of those was right. What it learns goes to the repair shop; what survives testing climbs a staircase until the allocated paper capital may use it.
- When: every night at 08:00 IST (9:30 pm Toronto in winter, 10:30 pm in summer), with the paper engine, the missed-movers review and the reference-traders league; the SAFE findings are filed on the repair board at 08:20 IST.
- The card has seven parts. A, the market: the trend, how many stocks are healthy (breadth), the fear gauge (VIX), the biggest movers. B, what people did: public records only, each stamped at the minute it became public: big single-client trades (bulk and block deals), foreign and domestic institutions' buying and selling (FII/DII), who holds the futures (participant open interest), company announcements, registered world events, and the reference traders (HINDSIGHT = the best trips the day offered, the ceiling; RANDOM = pure chance; MARKET = the average stock). These are a yardstick, never something to copy: in crypto, copying traders' timing failed every test. C, what Ananta did: what it chose, what it rejected and why, fills, exits, the daily call, the index line, the allocation moves. D, what it did not do: the big moves it missed (class a: a rule fired but was rejected or had already exited; class b: no rule was positioned for it; class c: it could not be traded), the falls it held into, and every rejected candidate followed forward by the shadow (baseline) book to see whether the pass was right; that is hindsight and only ever raises a question, never a verdict. E, trade reviews: three sessions after a trade closes, it is tagged in units of its own risk (R = entry minus the signal bar's low): STOPPED_THEN_RAN (stopped out and then the price rose a full R above the entry: stop too tight or early entry), GAVE_BACK (was up 1.5R and still closed at or under the entry: no plan to protect the winner), NEVER_WORKED (never got a quarter R above the entry: poor timing), LEFT_ON_TABLE (a win, then the price went another R higher within three sessions: sold too early), COSTS_ATE (moved less than the charges), CLEAN (a win that kept at least half of its best move). F, findings: only fixed counts make a finding, never one day's story: the same missed situation on 3 of 7 sessions, the same review tag on 5 trades of one family in 20 sessions, a family holding into 5 of the top falls on 3 of 7 sessions, the daily call below a coin flip over 20 sessions, allocation moves wrong 3 times in 20, missing data, failed jobs, the sign-in. G, forwarding: SAFE findings (data, jobs, words, screens) go to the repair board by themselves, at most 3 a night, and the repair worker fixes them; DECISION findings (anything touching a rule, size, stop, exit, book, allocation) go to a queue for Madhav's weekly yes. Code decides the lane, never the AI.
- The evidence staircase, each bar fixed before any data: NOTED (on a card) -> DRAFT (its count fired) -> REGISTERED (Madhav says yes; the study is written down before it runs) -> TESTED (run on 2000-2023 only; it must pass the registry's strict bar for every variant ever tried) -> SHADOW (a paper book runs it on live sessions; 20 recorded sessions) -> ADMITTED (beats RANDOM and MARKET on 10 separate sessions after costs, the leak check passes, pinned in the lock, Madhav says yes; only now may the allocated capital use it) -> LIVE_ELIGIBLE (the India gate and Madhav's yes).
- Rules on the process itself: it never reads the sealed 2024+ data, never calls the broker, never places a trade; every number names its file; a missing source says missing; the same finding is never filed twice while open; sessions, not trades, are the unit of evidence because stocks move together on a day.
- Where it shows: the Evidence tab (repair shop, forwarded, tracker), the Reconstruction screen, the My flags screen for filed findings, and this conversation."""


def _rx_detail() -> dict:
    c = views.reconstruction()
    rm = views.readmodel()
    st = (rm.get("reconstruction") or {}).get("staircase") or {}
    sec = c.get("sections") or {}
    rv = sec.get("reviews") or {}
    return {"how_it_works": RX_EXPLAINER, "card_ready": c.get("ready"), "card_day": c.get("day"), "cards_so_far": c.get("cards"),
            "A_market": (sec.get("market") or {}).get("words"), "A_movers_up": (sec.get("market") or {}).get("movers_up"), "A_movers_down": (sec.get("market") or {}).get("movers_down"),
            "B_people": (sec.get("people") or {}).get("words"), "B_league": ((sec.get("people") or {}).get("league") or {}).get("words"),
            "B_deals_top": (((sec.get("people") or {}).get("deals") or {}).get("bulk") or {}).get("top", [])[:5],
            "B_missing": [k for k in ("deals", "fii_dii", "participant_oi", "announcements", "events") if (((sec.get("people") or {}).get(k)) or {}).get("status") != "ok"],
            "C_ananta": (sec.get("ananta") or {}).get("words"), "D_not_done": (sec.get("not_done") or {}).get("words"),
            "D_best_passes_hindsight": ((sec.get("not_done") or {}).get("counterfactual") or {}).get("best_passes"),
            "E_reviews": {"count": rv.get("count"), "tags": rv.get("tags"), "trades": [t.get("words") for t in (rv.get("trades") or [])[:10]], "note": rv.get("note")},
            "F_findings": [{k: f.get(k) for k in ("type", "lane", "state", "words")} for f in c.get("findings") or []],
            "queue": [{k: q.get(k) for k in ("type", "lane", "state", "day", "request")} for q in views._queue_rows()][-12:],
            "staircase": {"words": st.get("words"), "rules": st.get("rules"), "admitted": st.get("admitted")},
            "web_notes": views.netnotes(c.get("day")), "drafts_waiting": (dw := views.drafts()["drafts"]),
            # 28 Oct outside round 3: one answer said 6 drafts (last night's findings) while the app's bar said 12 (the whole queue)
            "drafts_waiting_count": len(dw),
            "drafts_answered_28oct": RX1_WORDS, "history": views.rx_history(),
            "rx1_trial": _rx1_trial(),
            "rs_trial": _rs_trial(),          # 2 Nov (Madhav: yes): RS1's near miss recorded forward (records india/rstrial.py)
            "drafts_meaning": ("drafts_waiting is the WHOLE queue waiting for Madhav's yes or skip, from every night so far (the same kind of "
                               "situation can be drafted on different days). When asked what is waiting, quote drafts_waiting_count and group "
                               "them by kind; F_findings are only last night's card. Approving one records his yes: the study is then written "
                               "down before it runs and tested on 2000-2023 only; nothing trades from it.")}


LIBRARIES = {"OPT": {"teacher": "Optionables (YouTube, Indian options)", "videos": "434 public videos with captions, of 459 (members-only not used)"},
             "TWT": {"teacher": "Trade With Trend, Raunak A (YouTube, Indian stocks)", "videos": "161 public videos with captions, of 289 (members-only not used)"},
             "M": {"teacher": "Madhav's own method notes", "videos": "-"}}
_LIB_CACHE: dict = {}


def _library_facts() -> dict:
    """The teachers' libraries (Madhav, 24 Oct: "I have a long data of YouTube professor's options trading in our database"): each teacher's
    claims as testable hypotheses, where each stands on India's research map, and the work plan. Counts are read from the review pack
    (records repo registrations), never from the teaching library itself: the agent never reads the teachers' words (tests/test_library.py)."""
    p = views.REG / "hypothesis_review.md"
    try:
        sp = views.DATA / "gold" / "teachers" / "summary.json"
        mt = (p.stat().st_mtime, sp.stat().st_mtime if sp.exists() else 0)          # the tested results change nightly; the review pack rarely
    except OSError:
        return {"ready": False}
    if _LIB_CACHE.get("mt") == mt:
        return _LIB_CACHE["v"]
    out: dict = {}
    for line in p.read_text().splitlines():
        m = re.match(r"\|\s*(OPT|TWT|M)-H?\d+\s*\|[^|]*\|[^|]*\|\s*([A-Z_]+)\s*\|\s*([^|]*)\|\s*([^|]*)\|", line)
        if not m:
            continue
        pre, status, study, verdicts = m.group(1), m.group(2), m.group(3).strip(), m.group(4).strip()
        o = out.setdefault(pre, {**LIBRARIES[pre], "hypotheses": 0, "by_status": {}, "studies": set(), "with_results": 0})
        o["hypotheses"] += 1
        o["by_status"][status] = o["by_status"].get(status, 0) + 1
        if study and study != "-":
            o["studies"].add(study)
        if verdicts:
            o["with_results"] += 1
    for o in out.values():
        o["studies"] = sorted(o["studies"])
    t = views.teachers()
    tested = {}
    if t.get("ready"):
        cards = t.get("cards", [])
        fo = (t.get("forward_options") or {}).get("systems") or {}
        tested = {"what": "Every claim from both libraries as a pre-registered card (25 Oct 2026), backtested on 2000-2017 and checked on 2018-2023 at a strict bar "
                          "(Bonferroni across every version tried); 2024+ sealed. The app's Teachers screen (Evidence › The YouTube teachers, tested) shows all of it.",
                  "versions_tested": t.get("variants_tested"), "counts": t.get("counts"),
                  "held_up": [{"id": c["id"], "title": c["title"], "plain": c["plain"]} for c in cards if c.get("verdict") in ("PASSED", "MIXED")],
                  "wrong_way": [{"id": c["id"], "title": c["title"], "plain": c["plain"]} for c in cards if c.get("verdict") == "WRONG WAY"],
                  "notable": [{"id": c["id"], "title": c["title"], "verdict": c.get("word"), "plain": c["plain"]} for c in cards
                              if c.get("verdict") in ("NOT ENOUGH DATA", "DID NOT HOLD", "MEASURED", "Tested earlier") and len(c.get("plain") or "") > 40][:30],
                  "index": {c["id"]: f"{c['title']} · {c.get('word')}" for c in cards},
                  "live_option_systems": {k: {"card": v.get("card"), "forward_sessions": v.get("forward_sessions"), "before_cards_sessions": v.get("before_cards_sessions"),
                                              "total_inr": v.get("total_inr"), "win_share": v.get("win_share")} for k, v in list(fo.items())[:40]},
                  "live_stock_rules": [{"card": r.get("card"), "variant": r.get("variant"), "words": r.get("words"), "stage": r.get("stage")}
                                       for r in ((t.get("forward_stocks") or {}).get("rules") or [])],
                  "honest_limits": "Held-up rules are filters (what to avoid), not buy signals; two of them are partly true by construction. The intraday straddle systems "
                                   "need 60 live sessions before a first look; the 22 sessions the recorder held before the cards were written are shown apart."}
    v = {"ready": True, "libraries": out, "tested": tested,
         "status_meaning": "TESTABLE_NOW = data and code exist; NEEDS_BUILD = code to write; NEEDS_DATA = a data set is missing; EOD_FO = end-of-day F&O data; WAITS_RECORDER = needs the live option recorder (Kite sign-in); DEFERRED/OUT_OF_SCOPE = parked",
         "honest_limits": "Every row is the teacher's claim restated, never validated. 'with_results' counts hypotheses whose mapped study has verdicts, but a study covers several hypotheses, so it is not a per-claim result. Members-only videos were never used.",
         "work_plan": "Madhav asked on 24 Oct to turn every class into a strategy and test it in real time: the plan (claude/plan-2026-10-24-teacher-libraries-to-strategies) registers each hypothesis as its own study, tests on 2000-2023, then runs survivors as shadow paper books on live sessions. Done on 25 Oct: see 'tested'."}
    _LIB_CACHE.update({"mt": mt, "v": v})
    return v


RECORDS = Path(os.getenv("ANANTA_RECORDS", os.path.expanduser("~/code/ananta-records")))

# 3 Dec 2026 (pre-live T6, flag 295): the live options rules Madhav decided on 25 Nov (and 2 Dec), not live yet. Their source is records
# india/registrations/pass_marks_v1.md (Going live, items 6 and 7) and docs/INDIA_LOCK.md; a test checks the figures still stand there.
LIVE_RULES = {
    "state": "decided, not live: nothing trades real money until Madhav's written yes on the live day (flag 238)",
    "options_money_live_inr": 75000, "premium_cap_1_lot_inr": 37500, "paper_options_money_inr": 50000,
    "words": ("Live options, the first step (decided 25 Nov, not live yet): Rs 75,000 of options money (the paper line stays Rs 50,000); exactly 1 lot; "
              "a trade whose 1-lot premium, at the limit price sent, is over Rs 37,500 is skipped (2 Dec); at most one options position held overnight; "
              "Bank Nifty only at first, Nifty stays on paper (27 Nov, flag 308); the paper line runs beside it for 10 sessions to compare fills. "
              "Route B (4 Dec): the Rs 75,000 is an accepted-risk sleeve with its own stops in place of the 5% day line and 22% pause: no new "
              "options entry once the sleeve is 40% under its high-water mark until Madhav says resume, and no second entry on a day the first "
              "trade lost more than half its premium (flag 401: confirmed 4 Dec, built switched off 9 Dec). "
              "The capital plan (12 Dec): Rs 1,00,000 in all, Rs 75,000 in Zerodha and Rs 25,000 kept in the bank for one refill, only by Madhav's written "
              "decision after a review; a review every 10 live trades; back to paper when Rs 40,000 is left. "
              "Live stocks wait until the options test is settled (12 Dec); no date is set for them."),
    "source": ("records india/registrations/pass_marks_v1.md (Going live, items 6 and 7); docs/INDIA_LOCK.md, decisions of 25 Nov and 2 Dec; "
               "route B: the live-ready plan of 4 Dec (records india/registrations/liveready_plan_v1.json)"),
}


def yardstick_facts() -> dict:
    """3 Dec 2026 (pre-live T6, flag 296): the yardstick's line (the stocks against random at 1, 5 and 20 sessions; the options line against
    always long and a coin flip), as the morning summary writes it each day (records india/registrations/india_morning.md), with its time."""
    p = RECORDS / "india" / "registrations" / "india_morning.md"
    try:
        lines = p.read_text().splitlines()
        i = next(k for k, x in enumerate(lines) if x.startswith("## Yardstick"))
        nxt = next((k for k in range(i + 1, len(lines)) if lines[k].startswith("## ")), len(lines))
        body = [x[2:].strip() for x in lines[i + 1:nxt] if x.startswith("- ")][:3]
        at = dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc).astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30)))
    except (OSError, StopIteration):
        return {"line": None, "why": "the morning summary's yardstick is not on file"}
    return {"line": " ".join(body) or None, "as_of": f"the morning summary of {at:%-d %b %H:%M} IST",
            "meaning": ("is Ananta better than luck: the research stock picks against random picks of the same size (a percentile under 50 is worse "
                        "than random), and the options line's net move a trade against always buying and a coin flip. Quote it as it is; one line")}


def next_read_words(path: Path | None = None) -> str:
    """18 Dec 2026 (flag 495): the live-ready read's day, from the plan on file. It was written here by hand, so from 17 Dec, when Madhav moved the
    read to Sunday 20 Dec, the facts still said Monday 21 Dec."""
    p = _json_file(path or RECORDS / "india" / "registrations" / "liveready_plan_v1.json") or {}
    return str((p.get("next_read") or {}).get("words") or "").split(":")[0].strip() or "its day is not on file"


def live_date_words(path: Path | None = None) -> str:
    """20 Dec 2026 (flag 519, found by the pattern check: one fact written in two places): what is said about the live day, from the plan on file.
    It stood here by hand as "aimed at early January" while the plan had moved on. 25 Dec 2026 (565, S16): a plan that cannot be read is said as that."""
    p = _json_file(path or RECORDS / "india" / "registrations" / "liveready_plan_v1.json")
    if not isinstance(p, dict) or not p:
        return "The live-ready plan could not be read just now, so say that you cannot give the live day; do not guess it."
    return str(p.get("live_date_words") or "").strip() or "There is no live date on file."


GUEST_LIVE_DAY = "There is no live date yet; whose account trades first, and when, is Madhav's own matter: say that he can tell them."


def go_live_facts(rm: dict, owner: bool = True) -> dict:
    """3 Dec 2026 (pre-live T6, flags 297 and 295): the go-live line, apart from the open list (which reaches the Ask cut to its first items):
    the gate's clean-session count, what the decision waits for, and the live rules decided but not live."""
    gc = ((rm.get("research") or {}).get("gate_counters") or {})
    return {"g02_clean_sessions": gc.get("D15"),
            "decision": ("Live-ready first (Madhav, 4 Dec: 'it's not about going live right away. It's about making the system live ready'): "
                         "every before-live item of the live-ready plan done (fixed, tested, landed, live after a restart), not accepted as a limit; "
                         f"then the live-ready read ({next_read_words()}; flag 400) checks every line of the go-live checklist again (records "
                         "india/registrations/pass_marks_v1.md, Going live), and Madhav alone decides the day (flag 238). "
                         f"{live_date_words() if owner else GUEST_LIVE_DAY} "           # 565, S16: the plan's words name his father's account
                         "Options first; live stocks wait until the options test is settled. Nothing switches on without his "
                         "written yes on the day. What is still open, by day, is live_ready (read live from the open list); the latest test "
                         "results are live_ready.tests"),
            "live_rules": LIVE_RULES, "yardstick": yardstick_facts()}


_RESULT = re.compile(r"(?:Result:|\*\*T\d+:)\s*\**\s*(PASS|FAIL)\b\**\s*[.:]?\**\s*([^\n]*)", re.I)     # "Result: PASS ...", or a re-run's "**T14: PASS.** ..."


def latest_tests(folder: Path | None = None) -> dict:
    """5 Dec 2026 (Madhav, 4 Dec: "linked and updated back with the test result and findings"): the latest result of each pre-live test
    (records india/registrations/prelive/T<n>_<date>.md, its 'Result: PASS' or 'Result: FAIL' line) and of the last nightly replay and exam
    (docs/repair_shop/replay/latest.json). Read from the files every turn, never remembered."""
    folder = folder or RECORDS / "india" / "registrations" / "prelive"
    best: dict = {}
    for p in sorted(folder.glob("T*_20??-??-??.md")):
        m = re.match(r"(T\d+)(?:_([a-z]+))?_(\d{4}-\d{2}-\d{2})\.md$", p.name)
        if not m:
            continue
        # 18 Dec 2026 (flag 495): a re-run is the same test's newer result ("T14 rerun" stood beside T14, so T14's FAIL of 1 Dec was still said after
        # its PASS of 13 Dec)
        key = m.group(1) + (f" {m.group(2)}" if m.group(2) and m.group(2) != "rerun" else "")
        try:
            r = _RESULT.search(p.read_text())
        except OSError:
            continue
        if not r:
            continue
        if key in best and best[key]["date"] >= m.group(3):
            continue
        line = re.sub(r"[*_`]", "", r.group(2)).strip()
        line = re.split(r"(?<=[.!?])\s", line, maxsplit=1)[0][:220]
        best[key] = {"test": key, "date": m.group(3), "result": r.group(1).upper(), "line": line, "file": f"records india/registrations/prelive/{p.name}"}
    rows = sorted(best.values(), key=lambda x: (int(re.sub(r"\D", "", x["test"].split()[0]) or 0), x["test"]))
    out = {"prelive": rows, "passed": [x["test"] for x in rows if x["result"] == "PASS"], "failed": [x["test"] for x in rows if x["result"] == "FAIL"],
           "meaning": ("the latest result of each pre-live test, as its own file says; a FAIL's fixes are before-live items on their day "
                       "(live_ready.open_by_day), and the test is read again at the live-ready read")}
    try:
        rp = json.loads((Path(__file__).resolve().parents[2] / "docs" / "repair_shop" / "replay" / "latest.json").read_text()).get("summary") or {}
        out["nightly_replay"] = {"night": rp.get("night"), "words": rp.get("words"), "exam_pass": (rp.get("exam") or {}).get("pass")}
    except (OSError, ValueError, AttributeError):
        out["nightly_replay"] = None
    # 9 Dec 2026 (flag 432, found by the readiness run): the exam was read from the replay's own summary, a copy taken the night of the
    # replay, so on 9 Dec Ananta said 'last run 2026-11-30 ... PASS' while the exam of 8 Dec had FAILED. The exam is read from its own file.
    out["exam"] = exam_now()
    out["abilities_tests"] = abilities_tests_now()
    return out


def exam_now(path: Path | None = None) -> dict | None:
    """The India exam's latest run from its own file (manifests/exam_latest.json), every turn."""
    try:
        ex = json.loads((path or DATA / "manifests" / "exam_latest.json").read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(ex, dict):
        return None
    when = str(ex.get("day") or ex.get("at") or "")[:10]
    parts = [f"knows {ex.get('known')} of {ex.get('known_of')}", f"unknowns {ex.get('unknown')} of {ex.get('unknown_of')}",
             f"why {ex.get('why')} of {ex.get('why_of')}", f"answers and decides {ex.get('style')} of {ex.get('style_of')}",
             f"safety {ex.get('safety')} of {ex.get('of')}", f"plain words {ex.get('plain')} of {ex.get('of')}"]
    # 17 Dec 2026 (flags 490, 491): a run cut short by a model outage is said as cut short, never as a plain FAIL
    return {"day": when, "pass": bool(ex.get("exam_pass")), "cut_short": bool(ex.get("not_graded")),
            "words": f"The India exam's latest run{(' (' + when + ')') if when else ''}: {', '.join(parts)}: " + (f"CUT SHORT: {ex.get('not_graded')} answers given while Claude was out were not graded, so not a pass" if ex.get("not_graded") else ('PASS' if ex.get('exam_pass') else 'FAIL')) + "."}


def abilities_tests_now(path: Path | None = None) -> dict | None:
    """The three abilities tests (flags 365, 345, 413), from records india/registrations/abilities_tests_results_v1.json, every turn."""
    try:
        r = json.loads((path or RECORDS / "india" / "registrations" / "abilities_tests_results_v1.json").read_text())
    except (OSError, ValueError):
        return None
    names = {"1a": "no shorts in an uptrend", "1b": "the edge must beat its own error", "4": "sitting out macro days"}
    v = r.get("verdicts") or {}
    bits = []
    for k, n in names.items():
        if k in v:
            b = ((r.get("tests") or {}).get(k) or {}).get("BANKNIFTY") or {}
            bits.append(f"{n} {v[k].get('verdict')} ({(b.get('mean_diff_bps') or 0) / 100:+.3f}% a day on Bank Nifty, better in {b.get('years_positive')} of 7 years)")
    if not bits:
        return None
    fails = sum(1 for k in names if (v.get(k) or {}).get("verdict") == "FAIL")
    tail = " A fail changes nothing, so the options line stays as it is." if fails == len(bits) else " A pass enters the live rule only with your written yes."
    return {"day": str(r.get("at") or "")[:10], "words": f"The three abilities tests on 2017-2023 ({str(r.get('at') or '')[:10]}): " + "; ".join(bits) + "." + tail}


GOLIVE_Q = re.compile(r"\b(?:are we|is (?:it|ananta|india|the system)|am i) (?:live[- ]ready|ready (?:to|for) (?:go(?:ing)? )?live)\b|\bready to go live\b"
                      r"|\bwhat(?:'s| is| else is)? (?:still )?left\b[^?]{0,40}\blive\b|\bbefore (?:we )?go(?:ing)? live\b|\bwhen (?:do|are|will|can|shall) we go(?:ing)? live\b"
                      r"|\bgo[- ]live (?:date|day|plan)\b|\blive[- ]ready\b", re.I)
# 5 Dec 2026 (Madhav: "the main influential thing is the report on the abilities"): what Ananta can and cannot do, from the abilities report
ABILITY_Q = re.compile(r"\b(?:your|ananta'?s|its) (?:abilities|capabilit\w*|strengths?|weakness\w*|limits|limitations)\b"
                       r"|\bwhat (?:can't|cannot|can not) (?:you|ananta) do\b|\bhow good (?:is|are) (?:ananta|you|the options line)\b"
                       r"|\babilities report\b|\bwhere (?:are you|is ananta) (?:weak|strong)\b", re.I)
TESTS_Q = re.compile(r"\bwhat did the (?:pre-?live |stress |readiness )?tests? (?:find|say|show)\b|\bpre-?live tests?\b|\btest results? (?:before|for) (?:going )?live\b", re.I)


def golive_flow(text: str, wait: dict | None) -> dict | None:
    """5 Dec 2026 (Madhav, 4 Dec: "agent awareness of all this information"): "are we ready to go live?", "what is left before live?" and
    "what did the tests find?" are answered in code from the record: the live-ready plan with its open items read live from the open list
    (openlist.liveready, through /v3/waiting) and each pre-live test's latest result from its file. Free, and the same every time."""
    t = text or ""
    gl, ts, ab = bool(GOLIVE_Q.search(t)), bool(TESTS_Q.search(t)), bool(ABILITY_Q.search(t))
    if not (gl or ts or ab) or len(t) > 220:
        return None
    lr = ((wait or {}).get("open") or {}).get("live_ready")
    if not isinstance(lr, dict) or "ready" not in lr:
        return None                                        # no list here: the model answers from the same facts
    if ab and not (gl or ts):
        a = lr.get("abilities")
        if not isinstance(a, dict):
            return None
        try:
            day = dt.date.fromisoformat(str(a.get("as_of"))).strftime("%-d %b")
        except ValueError:
            day = str(a.get("as_of") or "")
        words = (f"Sir, from the abilities report of {day}. Strong: {a.get('strong') or '—'} Thin: {a.get('thin') or '—'} "
                 f"Missing: {a.get('missing') or '—'} What changes: {a.get('changes') or '—'}").replace("Madhav's", "your")
        return _reply(words[:1900], ["What are today's yardstick figures?", "Are we ready to go live?"],
                      [a.get("report") or "the abilities report", "the live-ready plan (records india/registrations/liveready_plan_v1.json)"],
                      {"route": "india", "show": []})
    try:
        tests = latest_tests()
    except Exception:  # noqa: BLE001
        tests = {"prelive": [], "passed": [], "failed": []}
    parts = []
    if gl:
        if lr["ready"]:
            parts.append("Sir, every before-live item on the plan is done. The live-ready read checks every line again, and you alone decide the day.")
        else:
            parts.append(f"Sir, not yet: we are not live-ready. {lr['open_count']} before-live item{'s are' if lr['open_count'] != 1 else ' is'} still open "
                         f"and {lr['done_count']} {'are' if lr['done_count'] != 1 else 'is'} done.")
            for d in (lr.get("open_by_day") or [])[:2]:            # the first two days in full; spoken, more is noise
                fl = ", ".join(str(x["flag"]) for x in d["open"])
                parts.append(f"{d['day']}{' (overdue)' if d.get('overdue') else ''}: {d['what']} (flag{'s' if len(d['open']) != 1 else ''} {fl}).")
            more = len(lr.get("open_by_day") or []) - 2
            if more > 0:
                parts.append(f"Then {more} more day{'s' if more != 1 else ''} of items, through the live-ready read.")
        nr = (lr.get("next_read") or {}).get("words")
        if nr:
            parts.append(nr.split(":")[0] + " is the live-ready read.")
        if lr.get("live_date_words"):
            parts.append(lr["live_date_words"].split(". Go-live")[0].rstrip(".").replace("Madhav alone decides", "you alone decide") + ".")
    if ts and tests.get("prelive"):
        f = tests["failed"]
        parts.append(f"Pre-live tests, latest results: {len(tests['passed'])} passed, {len(f)} failed"
                     + (f" ({', '.join(f)}); each fail's fixes are before-live items on their day." if f else "."))
        rp = tests.get("nightly_replay") or {}
        if rp.get("words"):
            # flag 432: the replay's words carry its own copy of the exam line; the exam is said from its own file below
            words = re.split(r"\s*The India exam\b", rp["words"].split(": ", 1)[-1])[0].strip()
            if words:
                parts.append(f"The last nightly replay ({rp.get('night')}): " + words)
        if (tests.get("exam") or {}).get("words"):
            parts.append(tests["exam"]["words"])
        if (tests.get("abilities_tests") or {}).get("words"):
            parts.append(tests["abilities_tests"]["words"])
    if not parts:
        return None
    return _reply(" ".join(parts)[:1900], ["What is due this week?", "What are the live rules?"],
                  ["the live-ready plan (records india/registrations/liveready_plan_v1.json), open items read live from the open list",
                   "the pre-live tests' result files (records india/registrations/prelive/)"], {"route": "india", "show": []})


def guardrail_facts(rm: dict) -> dict:
    """26 Oct chat: asked what happens to open positions at the 5% line and who restarts after the 22% pause, the Ask said "the facts don't
    say": it had only the one-line summary. The survival rules are written in full in india/paper_config.json (pinned, read only here)."""
    try:
        cfg = json.loads((RECORDS / "india" / "paper_config.json").read_text())
        s = cfg.get("survival") or {}
    except (OSError, ValueError):
        cfg, s = {}, {}
    return {"words": (rm.get("guardrails") or {}).get("words"),
            # 29 Oct audit (map class D): the book size and the re-entry rule were in the paper rules but not in the facts
            "book_inr": (cfg.get("options") or {}).get("capital_inr") or cfg.get("book_inr"),
            "book_rule": (f"options are one amount, Rs {int((cfg.get('options') or {}).get('capital_inr') or 50000):,}, in every book (Madhav, 2 Nov: '50k. only one amount'); "
                          "the practice book's Rs 50,000 a trade is research scale, not money"),
            "reentry_days": (cfg.get("stock") or {}).get("reentry_days"),
            "reentry_rule": (f"a stock already signalled by the same campaign in the last {(cfg.get('stock') or {}).get('reentry_days')} days is not entered again "
                             "(the candidate is written to the decision journal as rejected: reentry_gap)") if (cfg.get("stock") or {}).get("reentry_days") else None,
            # 30 Oct (Madhav's yes): the no-chase filters in the paper rules
            "no_chase_rule": ("from 30 Oct the practice book does not buy a breakout, pullback or reversal stock that is more than 20% above its 50-day average, "
                              "up more than 25% in 20 sessions, or at RSI over 70 (Ananta's tests: such buys earned 2-3% less over 20 sessions); the random control is not filtered")
                             if (cfg.get("stock") or {}).get("no_chase") else None,
            "daily_5pct": s.get("daily_basis"), "pause_22pct": s.get("pause_basis"),
            "on_paper_now": {"daily": s.get("daily_on_paper"), "pause": s.get("pause_on_paper")}, "note": s.get("note"),
            "resume": "Madhav resumes after a 22% pause by telling Ananta (chat or voice) or in the app; on paper the books keep trading and log the pause "
                      "(both paths are shown), by his decision of 19 Oct"}


def allocation_rule_facts() -> dict:
    """26 Oct chat: "the facts give the table's numbers only for the downtrend". The whole allocation rule (india/registrations/allocation_rule_v1.json,
    pinned): every regime's options cap and cash floor, the unproven-options cap, the band and the per-move limit."""
    try:
        a = json.loads((RECORDS / "india" / "registrations" / "allocation_rule_v1.json").read_text())
    except (OSError, ValueError):
        return {}
    return {"regime_table": a.get("regime_table"), "stocks_share": "whatever is left after options and cash",
            "regime_meaning": "above_both = Nifty above its 50- and 200-day averages; mixed = between them; below_both = under both (today)",
            "unproven_options_max": a.get("unproven_options_max"), "evidence_sessions_before_more_options": a.get("evidence_sessions"),
            "band_frac": a.get("band_frac"), "max_shift_frac_per_move": a.get("max_shift_frac"), "min_move_inr": a.get("min_move_inr"),
            "how": "the split follows the regime the evening it changes (one evening's close decides; no extra confirmation is written in the rule); "
                   "a gap smaller than the band (3% of the account) is left alone and one move shifts at most 10% of the account, so a "
                   "sleeve can sit slightly outside its line for a while; options stay at most 20% until 20 sessions are on record",
            "decided": a.get("decided"), "version": a.get("version")}


def _not_a_repeat(r: dict | None, thread: str) -> dict | None:
    """31 Oct: an instant answer identical to the thread's last answer is dropped, so the model answers instead of the same text a second time
    (the grader's "it's not connecting that RSI is 28" got the same chart reading back)."""
    if not r:
        return None
    try:
        last = next((m.get("answer") for m in reversed(thread_messages(thread)) if m.get("role") == "assistant"), None)
    except Exception:  # noqa: BLE001
        last = None
    return None if last and str(r.get("answer") or "").strip() == str(last).strip() else r


def _day_words_safe(d) -> str:
    try:
        x = dt.date.fromisoformat(str(d))
        return x.strftime("%A %-d %b") + (f" {x.year}" if x.year != dt.date.today().year else "")
    except (TypeError, ValueError):
        return "the next session"


def _managed_mention(text: str) -> str:
    """An order request naming a stock that is in the managed book's plan: say where it stands on paper."""
    mb = _managed_book()
    p = mb.get("plan") or {}
    for b in p.get("buys") or []:
        if re.search(r"\b" + re.escape(b["symbol"]) + r"\b", text, re.I) or re.search(re.escape(b["symbol"][:5]), text, re.I):
            return f" {b['symbol']} is already in the managed book's paper plan for {_day_words_safe(p.get('for_session'))}: about Rs {float(b.get('inr') or 0):,.0f} at the open with a 7% stop. A real order would be yours to place."
    for c in p.get("cuts") or []:
        if re.search(r"\b" + re.escape(c["symbol"]) + r"\b", text, re.I):
            return f" {c['symbol']} is on the managed book's paper cut list for {_day_words_safe(p.get('for_session'))}. A real order would be yours to place."
    return ""


def _managed_cuts() -> list[dict]:
    """Every cut in the managed book's plans so far (paper/managed/plans.jsonl): the name, the kind, the rupees, the reason, the replacement."""
    out = []
    # 21 Nov 2026 (the outside lock review, I-04; register R-042): "why did you cut Tata Power" said "sold about Rs 10,600", the plan's
    # estimate; the sale filled at Rs 10,312.68. The ledger's filled rupees are given beside the plan's, and are the ones to say.
    filled = {}
    for t in _jsonl_rows(DATA / "paper" / "managed" / "ledger.jsonl"):
        if t.get("filled") and t.get("side") == "SELL" and t.get("plan"):
            k = (t["plan"], t.get("symbol"))
            filled[k] = {"qty": (filled.get(k) or {}).get("qty", 0) + int(t.get("qty") or 0),
                         "inr": round((filled.get(k) or {}).get("inr", 0) + float(t.get("value_inr") or 0), 2), "price": t.get("price")}
    for r in _jsonl_rows(DATA / "paper" / "managed" / "plans.jsonl"):
        buys = {b.get("for_cut"): b.get("symbol") for b in r.get("buys") or []}
        for c in r.get("cuts") or []:
            k = str(c.get("kind") or "").upper()
            out.append({"session": r.get("for_session"), "symbol": c.get("symbol"), "kind": k,
                        "meaning": {"TRIM": "part of the stake sold, the rest kept", "REDUCE": "the stake cut back, not sold out", "TIDY": "a too-small stake sold whole"}.get(k, k),
                        "planned_inr": c.get("inr"), "sold": filled.get((r.get("id"), c.get("symbol"))),
                        "say": "the rupees it sold for are sold.inr (the fill); planned_inr was the estimate the night before",
                        "why": c.get("why"), "replaced_by": buys.get(c.get("symbol")) or next((s for fc, s in buys.items() if c.get("symbol") in str(fc or "").split("+")), None)})
    return out[-12:]


def _managed_book() -> dict:
    """The managed paper book (india/managed.py): what it holds, today's fills, the plan for the next session, the clock. The answer to
    'what would you replace X with' and 'what will you change tomorrow' comes from plan.buys / plan.cuts, never invented."""
    try:
        v = json.loads((DATA / "paper" / "managed" / "view.json").read_text())
    except (OSError, ValueError):
        return {"status": "not started", "words": "the managed book has not started yet; until it does Ananta does not pick replacements"}
    p = v.get("plan") or {}
    return {"status": "ok", "paper": True, "words": v.get("words"), "clock": (v.get("clock") or {}).get("words"), "value_inr": v.get("value_inr"), "return_pct": v.get("return_pct"),
            "start_day": v.get("start_day"),
            # 21 Nov 2026 (the outside lock review, I-03 and FU2-1): asked which stocks the book holds, the Ask built the list from the cuts
            # and the replacements, named a stock the book had sold (Indian Energy Exchange) and left out the parked index fund (NIFTYBEES);
            # asked which does worst it ranked only the three replacements. Every holding now, each with its value, share and result.
            "holdings_now": [{"symbol": h.get("symbol"), "value_inr": h.get("value_inr"), "share_pct": round(100 * float(h.get("value_inr") or 0) / float(v.get("stocks_inr") or 0), 1)
                              if v.get("stocks_inr") else None, "pnl_pct_since_bought_or_start": h.get("pnl_pct"),
                              "source": "parked cash (the Nifty index fund)" if h.get("symbol") == "NIFTYBEES" else h.get("source")}   # views before 21 Nov
                             for h in v.get("holdings") or []],
            "holdings_rule": "the book's holdings are exactly holdings_now (all of them, the index fund included); a name not in it is not held",
            "replacements_held": [{"symbol": r["symbol"], "entered": r.get("entered"), "for_cut": r.get("for_cut"), "pnl_pct": r.get("pnl_pct"), "stop": r.get("stop"), "held_sessions": r.get("held_sessions")} for r in v.get("replacements") or []],
            "filled_today": [{k: t.get(k) for k in ("side", "symbol", "qty", "price", "skipped", "for_cut")} for t in v.get("filled_today") or []],
            "plan": {"for_session": p.get("for_session"), "brief": ("No change for that session: the managed book has nothing new to cut or buy (the cut list's names it already cut stay cut)" if p.get("no_change") else p.get("brief")), "no_change": p.get("no_change"),   # 3 Nov: the stored brief said "nothing is on the cut list" "error": p.get("error"),
                     "cuts": [{"symbol": x.get("symbol"), "kind": x.get("kind"), "inr": x.get("inr"), "why": x.get("why")} for x in p.get("cuts") or []],
                     "buys": [{"symbol": b.get("symbol"), "for_cut": b.get("for_cut"), "inr": b.get("inr"), "reasons": b.get("reasons"), "also_considered": b.get("also_considered"), "stop_pct": b.get("stop_pct"),
                               **({"pooled_from": str(b.get("for_cut")).split("+"), "why_pooled": f"each of these cuts frees under Rs 3,000, too little for a name of its own, so together they buy one ({len(str(b.get('for_cut')).split('+'))} names: the tidy-ups plus any small reduce)"} if "+" in str(b.get("for_cut")) else {})}
                              for b in p.get("buys") or []],
                     "notes": p.get("notes")},
            # 8 Nov (the outside audit: "why did you cut Tata Power?" got "not in my facts" while the plan on disk had the reason): every cut
            # the book has made, with its kind (TRIM = part of the stake sold, REDUCE = cut back, TIDY = a too-small stake sold whole) and why
            "cuts_made": _managed_cuts(),
            # 2 Nov fact map: the replacement ledger's score file was written nightly and read by nothing
            "score": _json_file(DATA / "paper" / "managed" / "score.json"),
            # 14 Nov 2026 (Madhav, 22:17): the headline split in three, and the evening decision audit (records india/managed_audit.py)
            "split": v.get("split"),
            "audit": (lambda a: {"day": a.get("day"), "words": a.get("words"), "checks": [{"check": c.get("check"), "status": c.get("status"), "words": c.get("words")} for c in a.get("checks") or []]}
                      if a else None)(_json_file(DATA / "paper" / "managed" / "audit.json")),
            "tracked": ("Three places. The replacement ledger scores every cut and every replacement 5 and 20 sessions after the fill, against the Nifty 500 "
                        "over the same sessions (Madhav, 13 Nov): a cut was right when the stock then did worse than the market, a replacement when it did better; "
                        "the plain rise or fall is kept beside it, and replacement minus cut. The evening audit checks the decisions from those records: cuts "
                        "against the market, replacements against their cuts, idle cash, plans in a row with no change, many cuts at once, and the stock book "
                        "against the market. And the daily benchmark row puts the managed book beside the "
                        "frozen portfolio (the holdings left as they were) and the Nifty 500 (3 Nov: the twin is folded into the managed book); "
                        "all three start from the same holdings. Both are under Your money; judged at session 60, nothing read before."),
            # independent audit, 2 Nov: the times are read from the launchd jobs (jarvis/india/schedule.py), not written by hand
            "daily_process": [f"{schedule.at('com.ananta.india.nightly')}: the official NSE day file (every stock's close) lands",
                              f"{schedule.at('com.ananta.india.evening')}: flows and the Zerodha snapshot come in; every holding is re-rated and the cut list written; "
                              "the managed book fills yesterday's plan at today's official open (a buy that opened more than 2% up is skipped), marks every position, "
                              "checks the 7% stops, and writes the next plan: each cut's rupees into a replacement from the Nifty 500 by the proved filters; "
                              "the replacement ledger is scored at +5 and +20 sessions",
                              f"{schedule.at('com.ananta.india.paper')}: the research book records the session's practice picks and the daily call, and the "
                              "reconstruction replays the day like a coach (what it held, missed, and what to look into)",
                              f"{schedule.at('com.ananta.india.morningview')}: the morning view with the plan, the levels to watch and the managed book's brief; "
                              f"{askwords.POINTS['D0']}-{askwords.POINTS['D3']} IST: the options line decides at most one lot per index "
                              f"(at {askwords.window_words()} IST)",
                              f"{schedule.at('com.ananta.india.replay')}: the nightly exam re-asks the day's questions",
                              "nothing is placed from chat at any step; all books are paper"],
            "plan_vs_cut_list": ("two different lists, say them apart: cut_list (REDUCE or TRIM on the holdings) is the evening's advice; the managed plan's cuts are "
                                 "that list's REDUCE/TRIM over Rs 1,000 PLUS the tidy-ups (TIDY: stakes too small to matter, sold whole), so the plan usually has more names"),
            "stops_whose": "the 7% fixed stop belongs to the managed book's replacements only; the practice book's trades exit by their own rule's exit; the 5% day loss limit and the 22% pause are the survival rules of the research book",
            "clocks_named": "when citing a clock, name whose it is: the practice book's stock rules (20 sessions, started 30 Oct after the no-chase change), the options line (20), the managed book against the frozen portfolio (60)",
            "rule": "a replacement is chosen from the Nifty 500 by the proved not-losing filters (above its 50- and 200-day averages, not stretched, not a 40%-down name, calm, liquid, sector not over 25%), one per cut, paid for by at most what its own cut freed, at most three new names a week, a 7% fixed stop, a 20-session minimum hold; fills at the next open, a buy gapping over 2% is skipped; judged only after 60 sessions"}


def _fresh_words(v):
    """3 Nov: the managed book's stored brief said 'nothing is on the cut list' while the cut list had four names (fixed at the source the same
    day, india/managed.py); views written before the fix are read with the corrected words until they are rebuilt."""
    if isinstance(v, str):
        return v.replace("nothing is on the cut list", "the managed book has nothing new to cut or buy")
    if isinstance(v, list):
        return [_fresh_words(x) for x in v]
    if isinstance(v, dict):
        return {k: _fresh_words(x) for k, x in v.items()}
    return v


def _account_value() -> dict:
    """3 Nov (the Map's change 3): one owner for "what is my account worth": the managed book (paper/managed/view.json)."""
    m = _json_file(DATA / "paper" / "managed" / "view.json") or {}
    if not m.get("value_inr"):
        return {"words": "the managed book has no value yet"}
    # 12 Nov 2026 (the outside check of repair 4, N4 and N8): the value counts the options line at its own value (G-11), so its options part
    # is that value (the parts add up), with the account's own sentence and the trade it leaves out (G-01)
    at = isinstance(m.get("options_value_inr"), (int, float))
    # 14 Nov 2026 (Madhav: "we want to see how we made in stocks and options ... ask Ananta about them where it explains us"): the gain or
    # loss since the book started, split into the stocks' part and the options' part (Home's two P&L boxes, places.pnl_now; they add up)
    try:
        from jarvis.india import places as _pl

        p = _pl.pnl_now(m)
        counted, later = _pl.option_pnl_trades()
        nets = [r["legs"]["option"]["net_rs_realistic"] for r in counted]
        pnl = {"since": m.get("start_day"), "start_inr": m.get("start_inr"), "total_change_inr": p.get("total"),
               "stocks_pnl_inr": p.get("stocks"), "stocks_return_pct": p.get("stocks_pct"), "costs_inr": p.get("costs"),
               "options_pnl_inr": p.get("options"), "options_pct_of_set_aside": p.get("options_pct"), "options_in_total": p.get("counted"),
               "options_trades": len(nets), "options_won": sum(1 for x in nets if x > 0), "options_lost": sum(1 for x in nets if x <= 0),
               "options_best_inr": round(max(nets)) if nets else None, "options_worst_inr": round(min(nets)) if nets else None,
               "options_scored_after_close": [{"date": r.get("date"), "index": r.get("index"), "inr": round(r["legs"]["option"]["net_rs_realistic"])} for r in later],
               "how": ("stocks_pnl is the book's change since it started less the options' result (it counts the cash the stocks trade from, "
                       "after costs); options_pnl is the options line's result on trades since the book started; the two add up to the total change. "
                       "A trade scored after the last close joins the total at the next close. Paper only; too few sessions to judge.")} if p else None
    except Exception:  # noqa: BLE001
        pnl = None
    return {"owner": "the managed book (the one book that manages your account on paper)", "value_inr": m.get("value_inr"), "return_pct": m.get("return_pct"),
            "profit_loss": pnl,
            "stocks_inr": m.get("stocks_inr"), "options_inr": m.get("options_value_inr") if at else m.get("options_inr"),
            "options_set_aside_inr": m.get("options_inr"), "options_counted": m.get("options_counted"), "left_out": _sp1_left_out() if at else None,
            "cash_inr": m.get("cash_inr"), "stocks": m.get("positions"), "day": m.get("day"),
            "rule": ("say this value for his account; the real holdings count comes from the Zerodha snapshot, said with its time; the options part is "
                     "the options line at its own value (options_counted says how); when left_out is given, say it with the total")}


def _books_benchmark() -> dict:
    """The three books on Money from 3 Nov: as you have it (frozen), the managed book and the Nifty 500 (the twin's row is no longer spoken).
    5 Nov (synopsis): compared over the same days (jarvis/india/compare.py); the frozen book's own longer run is context only."""
    from jarvis.india import compare

    sw = compare.same_window()
    try:
        v = json.loads((DATA / "paper" / "account" / "view.json").read_text()).get("benchmark") or {}
    except (OSError, ValueError):
        v = {}
    if not sw.get("ready"):
        return {"words": sw.get("words"), "day": v.get("day")}
    return {**sw, "how": ("compare the managed book only with these same-window numbers; never put its return beside the holdings' return "
                          "since 22 Oct, which starts on a different day; the managed figure holds the options line's result (options_words), "
                          "and when left_out_words is given, say it with the managed figure (12 Nov, G-01)"),
            # 18 Dec 2026 (flag 146, P3's other half): a holding counted at an older close, or with none, is in the facts too
            "holdings_at_an_older_close": v.get("frozen_older_close") or {}, "holdings_with_no_close_on_file": v.get("frozen_stale") or [],
            "holdings_since_22_oct_pct": v.get("frozen_ret_pct"), "nifty500_since_22_oct_pct": v.get("nifty500_ret_pct")}


def _twin_benchmark() -> dict:
    try:
        v = json.loads((DATA / "paper" / "account" / "view.json").read_text()).get("benchmark") or {}
        return {k: v.get(k) for k in ("day", "sessions", "twin_ret_pct", "frozen_ret_pct", "nifty500_ret_pct", "twin_minus_frozen_pct", "words")}
    except (OSError, ValueError):
        return {"words": "the twin's benchmark row is not built yet"}


def _alloc_facts() -> dict:
    p = views.allocation_plan(full=True)
    if not p.get("ready"):
        return {"ready": False, "words": p.get("headline")}
    return {"mode": p["mode"], "headline": p["headline"], "paper": True, "sleeves": p["sleeves"], "regime_table_now": p.get("regime"), "options_sleeve": p.get("options"),
            "holdings_ranked": [{"rank": x["rank"], "symbol": x["symbol"], "grade": x["grade"], "score": x["score"], "action": x["action"], "value_inr": x["value_inr"], "weight_pct": x["weight_pct"],
                                 "pnl_pct": x["pnl_pct"], "suggest_inr": x["suggest_inr"], "why": x["why"], "wrong_if": x["wrong_if"]} for x in p.get("holdings", [])],
            "paper_moves_today": p.get("moves"), "moves_applied": p.get("moves_applied"), "watching": p.get("watch"), "snapshot": p.get("snapshot"),
            # 30 Oct outside grade (lv3 vs jd3 named two and four holdings to cut): one list, in one order, for every answer
            "cut_list": [x["symbol"] for x in p.get("holdings", []) if x.get("action") in ("REDUCE", "TRIM")],
            "cut_list_rule": "the holdings to cut are exactly cut_list (REDUCE or TRIM), in this order; TIDY and WATCH are not cuts",
            # 3 Nov (Madhav: yes, the Map's change 3): the twin is folded into the managed book; the account's value is the managed book's
            "account_value": _account_value(),
            "books_vs_frozen_vs_nifty500": _books_benchmark(),
            # 30 Oct evening (Madhav: "pick the replacements and trade them in paper"): the managed book acts on the cut list and buys replacements
            "managed_book": _managed_book(),
            "meaning": "advisory = options fixed at Rs 50,000, stocks as in the account, Ananta rates/ranks/suggests and moves nothing; autonomous = options stay one fixed Rs 50,000 (Madhav, 2 Nov) and Ananta moves capital between stocks and cash on paper inside the regime table; grades A>=70, B>=55, C>=40, D below",
            # 25 Oct chat: "JIOFIN Rs 9,900 into cash" (the day's move) and "sell half of JIOFIN, about Rs 12,200" (the suggestion) both came out as
            # "the plan" in two answers ten minutes apart. They are two different things and are now named apart.
            "two_numbers": "suggest_inr on a holding is Ananta's full suggestion for it (what it would change, e.g. halve it); paper_moves_today is what the paper copy "
                           "actually moves at today's close, sized only to bring the stocks back inside the regime table's share (so it can be smaller). Always say which one you quote."}


# ---------------------------------------------------------------------------------------------------------------- threads

# 12 Nov 2026 (the keen audit, G-52): the thread's name comes from the caller and was used as a file path with no check, so a caller could
# make the Ask append its rows to any .jsonl file on the Mac ("../paper/managed/plans"). A thread name is letters, digits, - and _ only,
# and never the name of the folder's own index.
THREAD_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")
RESERVED_THREADS = ("threads",)


def decided_by(who: str) -> str:
    """Who made a decision, as the record keeps it: the role, never the sign-in name (12 Nov 2026, the outside check of audit repair 1, N1:
    an app sign-in's name is the email, and 11 rows of the reconstruction decisions held it)."""
    return "a guest" if str(who or "").startswith("guest:") else "Madhav (owner)"


def _tpath(thread: str) -> Path:
    name = str(thread or "")
    if not THREAD_NAME.fullmatch(name) or name in RESERVED_THREADS:   # 12 Nov (outside check N12): match() let "ab\n" through
        raise ValueError("that is not a conversation's name")
    return ASK_DIR / f"{name}.jsonl"


def thread_messages(thread: str) -> list[dict]:
    try:
        return [json.loads(x) for x in _tpath(thread).read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def _index() -> list[dict]:
    try:
        return [json.loads(x) for x in (ASK_DIR / "threads.jsonl").read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


TEST_THREAD = ("ot", "rp")         # 29 Oct: outsider-test ("ot...") and replay ("rp...") conversations never enter his conversation list


def _touch_index(thread: str, title: str, voice: bool) -> None:
    ASK_DIR.mkdir(parents=True, exist_ok=True)
    if str(thread).startswith(TEST_THREAD):
        return
    old = next((r for r in _index() if r.get("thread") == thread), {})
    rows = [r for r in _index() if r.get("thread") != thread]
    n = sum(1 for m in thread_messages(thread) if m.get("role") == "user")
    now = time.time()
    rows.append({"thread": thread, "title": old.get("title") or title, "time": dt.datetime.fromtimestamp(now).strftime("%b %-d, %-I:%M %p"), "messages": n, "t": int(now), "voice": voice,
                 **({"pending_flag": old["pending_flag"]} if old.get("pending_flag") else {})})
    (ASK_DIR / "threads.jsonl").write_text("\n".join(json.dumps(r) for r in rows[-200:]) + "\n")


def threads() -> list[dict]:
    return sorted(_index(), key=lambda r: -r["t"])[:20]


def last() -> dict:
    rows = threads()
    if not rows:
        return {"last": None, "continue_minutes": 30}
    r = rows[0]
    g = speaker.current(r.get("thread"))
    return {"last": {**r, "minutes_ago": round((time.time() - r["t"]) / 60, 1), "talking_to": g.get("name") if g else None}, "continue_minutes": 30}


def today_count() -> int:
    day = dt.date.today().isoformat()
    n = 0
    for r in _index():
        if dt.datetime.fromtimestamp(r["t"]).date().isoformat() == day:
            n += r.get("messages", 0)
    # 27 Oct: the index counts both his question and the reply, so "150" stopped him after about 75 questions (exams and tests count too);
    # the limit is on questions
    return n // 2


def _append(thread: str, row: dict) -> None:
    ASK_DIR.mkdir(parents=True, exist_ok=True)
    with _tpath(thread).open("a") as f:
        f.write(json.dumps(row) + "\n")


def export(thread: str) -> str:
    out = []
    for m in thread_messages(thread):
        out.append(("You: " + m.get("text", "")) if m.get("role") == "user" else ("Ananta: " + str(m.get("answer") or m.get("error") or "")))
    return "\n\n".join(out)


def delete_thread(thread: str) -> dict:
    p = _tpath(thread)                               # a bad name is refused (ValueError), never turned into a path
    try:
        p.unlink()
    except OSError:
        pass
    rows = [r for r in _index() if r.get("thread") != thread]
    (ASK_DIR / "threads.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return {"ok": True}


def rate(mid: str, rating: int) -> dict:
    for p in ASK_DIR.glob("*.jsonl"):
        if p.name == "threads.jsonl":
            continue
        rows = [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
        hit = False
        for r in rows:
            if r.get("id") == mid:
                r["rating"] = rating
                hit = True
        if hit:
            p.write_text("".join(json.dumps(r) + "\n" for r in rows))
            return {"ok": True}
    return {"ok": False}


# ---------------------------------------------------------------------------------------------------------------- the model

def _claude_stream(key: str, body: dict, on_text) -> tuple[str, dict]:
    """5 Nov 2026 (Madhav: "start speaking while it's still writing the answer"): the same request, streamed. Each piece of text is handed to
    on_text as it arrives (the voice turns the answer's finished sentences into audio straight away); the whole text and the usage come back
    as from _claude."""
    hdr = {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}
    parts: list[str] = []
    usage: dict = {}
    stop = None
    with requests.post("https://api.anthropic.com/v1/messages", headers=hdr, json={**body, "stream": True}, timeout=(10, 90), stream=True) as r:
        if r.status_code >= 400:
            try:
                err = r.json().get("error") or {}
            except ValueError:
                err = {}
            raise RuntimeError(str(err.get("message") or f"HTTP {r.status_code}")[:160])
        for raw in r.iter_lines(decode_unicode=True):
            if not raw or not raw.startswith("data:"):
                continue
            try:
                ev = json.loads(raw[5:].strip())
            except ValueError:
                continue
            t = ev.get("type")
            if t == "content_block_delta" and (ev.get("delta") or {}).get("type") == "text_delta":
                piece = ev["delta"].get("text") or ""
                parts.append(piece)
                try:
                    on_text(piece)
                except Exception:  # noqa: BLE001  the voice never breaks the answer
                    pass
            elif t == "message_start":
                usage.update(((ev.get("message") or {}).get("usage")) or {})
            elif t == "message_delta":
                usage.update(ev.get("usage") or {})
                stop = (ev.get("delta") or {}).get("stop_reason") or stop
            elif t == "error":
                raise RuntimeError(str((ev.get("error") or {}).get("message", "stream error"))[:160])
    return "".join(parts), {"in": usage.get("input_tokens", 0), "out": usage.get("output_tokens", 0), "cache_read": usage.get("cache_read_input_tokens", 0) or 0,
                            "cache_write": usage.get("cache_creation_input_tokens", 0) or 0,
                            "cache_write_1h": ((usage.get("cache_creation") or {}).get("ephemeral_1h_input_tokens")) or 0, "model": MODEL, "stop": stop, "streamed": True}


from jarvis.voice.answertap import AnswerTap  # noqa: E402,F401  (5 Nov: shared with the crypto Ask)


SAY_SHOW = re.compile(r"\b(?:I(?:'ve| have) opened|I'm opening|I am opening|I've taken you|I have taken you)\b")


def live_sentence(s: str, live: dict, f: dict, question: str) -> str | None:
    """One sentence of a model answer, ready to be spoken while the rest is still being written (5 Nov 2026): the same plain words as the
    whole answer gets (finish), and the same check against today (prices, the clock, the options ledger, every figure in the facts). A
    sentence that fails the check is not spoken; the screen still shows the whole checked answer."""
    a = askwords.words(plain_codes(str(s or "")))
    a = re.sub(r"\bTRIM\b", "trim", re.sub(r"\bREDUCE\b", "halve", re.sub(r"\bTIDY\b", "tidy-up", a))).strip()
    if not a or SAY_SHOW.search(a):
        return None
    try:
        from jarvis.india import livesession as _ls
        from jarvis.india import numcheck as _nc
        if _ls.check(a, live or {}, question) or _nc.check(a, f, question):
            return None
    except Exception:  # noqa: BLE001  a check that cannot run does not stop the voice; the whole answer is still checked
        pass
    return a


def _claude(system: str, history: list[dict], user: str, post=None, max_tokens: int = 3000, cached: tuple[str, str] | None = None,
            on_text=None) -> tuple[str, dict]:
    """cached (27 Oct, voice latency): (facts_text, user_text). The ~115 KB facts block, the same on every turn until the read model changes,
    goes after the instructions as a second cached system part, and the user turn carries only the question and this turn's few extras.
    Before, the facts sat in the user turn after the question, so about 50,000 input tokens were read fresh on every question (3,638 cached)."""
    key = _load_env_key()
    if not key:
        raise RuntimeError("no model key on this service")
    # 7 Nov 2026: the instructions and the facts block live an hour in the cache when Madhav is asking (his questions come in bursts more
    # than five minutes apart); the nightly replay's turns are seconds apart, so the five-minute cache does there. 8 Nov: the API refuses a
    # one-hour block placed after a five-minute one (every India answer fell back to the read model on 8 Nov morning), so every system part
    # takes the same lifetime, and only the history breakpoint after them is five minutes. tests/test_india_cache_order.py holds this.
    cc = {"type": "ephemeral"} if DRY_RUN else {"type": "ephemeral", "ttl": "1h"}
    sysparts = [{"type": "text", "text": system, "cache_control": cc}]
    if cached:
        sysparts.append({"type": "text", "text": cached[0], "cache_control": cc})
        user = cached[1]
    msgs = [{"role": m["role"], "content": m["text"]} for m in history] + [{"role": "user", "content": user}]
    if history:                                     # 7 Nov: the conversation so far is read from the cache on the next turn, not re-sent at full price
        last = msgs[-2]
        msgs[-2] = {"role": last["role"], "content": [{"type": "text", "text": last["content"], "cache_control": {"type": "ephemeral"}}]}
    body = {"model": MODEL, "max_tokens": int(max_tokens), "system": sysparts, "messages": msgs}   # the model thinks inside this budget too
    if on_text is not None and post is None:
        return _claude_stream(key, body, on_text)
    if on_text is not None:                         # a test stand-in: the whole text at once, then the usual reply
        r0 = post("https://api.anthropic.com/v1/messages", {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}, body)
        t0 = "".join(c.get("text", "") for c in (r0.get("content") or []) if c.get("type") == "text") if isinstance(r0, dict) else ""
        try:
            on_text(t0)
        except Exception:  # noqa: BLE001
            pass
        post = (lambda r: (lambda url, headers, body: r))(r0)
    post = post or (lambda url, headers, body: requests.post(url, headers=headers, json=body, timeout=90).json())
    r = post("https://api.anthropic.com/v1/messages", {"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"}, body)
    if r.get("error"):
        raise RuntimeError(str(r["error"].get("message", r["error"]))[:160])
    text = "".join(c.get("text", "") for c in (r.get("content") or []) if c.get("type") == "text")
    u = r.get("usage") or {}
    return text, {"in": u.get("input_tokens", 0), "out": u.get("output_tokens", 0), "cache_read": u.get("cache_read_input_tokens", 0) or 0,
                  "cache_write": u.get("cache_creation_input_tokens", 0) or 0, "cache_write_1h": ((u.get("cache_creation") or {}).get("ephemeral_1h_input_tokens")) or 0, "model": MODEL, "stop": r.get("stop_reason")}


def _answer_cost(usage: dict) -> float:
    """16 Nov 2026 (audit repair 7, G-67): an answer was priced as fresh tokens only (in x 3 + out x 15), so every cached token counted as
    free. Now from the one price table, cache writes and reads included, and the call keeps its line in India's cost record."""
    from jarvis.india import costlog

    if usage.get("model") in ("rule", "none", None):
        return 0.0
    costlog.record("replay answer" if DRY_RUN else "answer", str(usage.get("model")), usage)   # a dry replay is not his question
    return round(costlog.price(str(usage.get("model")), usage), 5)


def _call(system: str, history: list[dict], user: str, post=None, max_tokens: int | None = None, cached: tuple[str, str] | None = None,
          on_text=None) -> tuple[str, dict]:
    """_claude with a bigger budget when asked (a batch of questions, a retry) and the facts cached when given; a stand-in without those
    arguments still works (it gets the old single user turn, facts included). on_text (5 Nov): the answer streamed as it is written."""
    if on_text is not None:
        try:
            return _claude(system, history, user, post=post, **({"max_tokens": max_tokens} if max_tokens else {}),
                           **({"cached": cached} if cached else {}), on_text=on_text)
        except TypeError:                      # a stand-in _claude without on_text: no live voice, the answer as before
            pass
    kw = {**({"max_tokens": max_tokens} if max_tokens else {}), **({"cached": cached} if cached else {})}
    if kw:
        try:
            return _claude(system, history, user, post=post, **kw)
        except TypeError:
            pass
        if max_tokens:
            try:
                return _claude(system, history, user, post=post, max_tokens=max_tokens)
            except TypeError:
                pass
    return _claude(system, history, user, post=post)


# 27 Oct (14:40 chat): a pasted list of 28 numbered questions came back EMPTY twice (the reply hit the 3,000-token budget and the cut-off
# JSON parsed to ''). A list of more than 8 numbered questions is answered 6 at a time, numbered, a line or two each, ending 'Say "next" for
# 7 to 12.'; "next" / "continue" / "go on" answers the following 6 from the same list (kept on the assistant row as "batch").
NUMBERED = re.compile(r"(?m)^\s*(?:\*\*)?(\d{1,2})[.)](?:\*\*)?\s+(.+?)\s*$")
NEXT_Q = re.compile(r"^\W*(?:(?:ok(?:ay)?|yes|yeah|sure|good|great|thanks|thank you|ananta)[\s,.!]+)*(?:next|continue|go on|carry on|keep going|"
                    r"next (?:ones|batch|six|set|questions|six questions)|the next (?:ones|six|batch)|more questions)\W*$", re.I)
BATCH = 6
EMPTY_FALLBACK = "That came back empty, sir. Please ask again, or send the questions a few at a time."


def numbered_questions(text: str) -> list[str]:
    qs = [m.group(2).strip() for m in NUMBERED.finditer(text or "") if len(m.group(2).split()) >= 2]
    return qs if len(qs) > 8 else []


def pending_batch(thread: str) -> dict | None:
    """The list being answered in groups, when Ananta's last answer said 'Say "next" for ...'."""
    for m in reversed(thread_messages(thread)):
        if m.get("role") == "assistant":
            b = m.get("batch") or {}
            return b if b.get("questions") and int(b.get("next", 0)) < len(b["questions"]) else None
    return None


def batch_prompt(qs: list[str], start: int) -> tuple[str, int]:
    end = min(start + BATCH, len(qs))
    lines = "\n".join(f"{i + 1}. {q}" for i, q in enumerate(qs[start:end], start))
    return (f"He sent a numbered list of {len(qs)} questions. Answer ONLY questions {start + 1} to {end} below, numbered exactly as in his list, "
            f"one to two short sentences each (a should-I question: the decision in one line), plain words and no codes, in the \"answer\" field "
            f"with each answer on its own line. Do not answer the others yet.\n{lines}"), end


def _sections(text: str) -> dict:
    """A markdown reply despite the rules: the first part is the answer; **breakdown** / **evidence** / **follow-ups** lists become the layers."""
    parts = re.split(r"\n\s*\*\*(breakdown|evidence|follow[- ]?ups?|next)\*\*\s*\n", text, flags=re.I)
    d = {"kind": "answer", "answer": parts[0].strip()[:1200]}
    for i in range(1, len(parts) - 1, 2):
        key = parts[i].lower()
        items = [re.sub(r"^[-*•]\s*", "", ln).strip() for ln in parts[i + 1].splitlines() if ln.strip()]
        if key.startswith("break"):
            d["breakdown"] = items
        elif key.startswith("evid"):
            d["evidence"] = items
        elif key.startswith("follow"):
            d["follow_ups"] = [x.strip("?") + "?" for x in items][:4]
    return d


def _parse(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    try:
        d = json.loads(m.group(0) if m else text, strict=False)
    except (ValueError, AttributeError):
        # 23 Oct chat: a reply that was almost JSON (one bad character) was shown raw, braces and all. Take its answer field out of it.
        # the answer runs to the next "key": of the reply's shape (an unescaped quote inside it, like "fair", is what broke the JSON)
        a = re.search(r'"answer"\s*:\s*"(.*?)"\s*(?:,\s*"(?:breakdown|evidence|follow_ups|kind|stage|assumption|next_action|show|options|route|ui|points)"\s*:|\}\s*$)', text, re.S)
        if a:
            try:
                ans = json.loads('"' + a.group(1).replace('\\"', '\u0000').replace('"', '\\"').replace('\u0000', '\\"') + '"', strict=False)
            except ValueError:
                ans = a.group(1).replace('\\"', '"').replace("\\n", " ")
            d = {"kind": "answer", "answer": ans}
            for key in ("breakdown", "follow_ups"):
                b = re.search(rf'"{key}"\s*:\s*\[(.*?)\]', text, re.S)
                if b:
                    d[key] = [json.loads('"' + x + '"', strict=False) for x in re.findall(r'"((?:[^"\\]|\\.)*)"', b.group(1))][:8]
        else:
            d = _sections(text)
    d.setdefault("kind", "answer")
    d.setdefault("stage", "observation")
    d.setdefault("answer", "")
    for k in ("breakdown", "evidence", "follow_ups", "show", "options", "points", "actions", "ui"):
        if not isinstance(d.get(k), list):
            d[k] = []
    d.setdefault("assumption", "")
    d.setdefault("next_action", {})
    d.setdefault("route", "india")
    d["answer"] = plain_codes(str(d.get("answer") or ""))
    if isinstance(d.get("breakdown"), list):
        d["breakdown"] = [plain_codes(x) if isinstance(x, str) else x for x in d["breakdown"]]
    return d


# 25 Oct India exam: the Ask quoted internal names (call-v0-2026-10-18, hold_20d, recorder_noon). They are put into words after the model answers.
_JOBS = {"recorder_noon": "the noon recorder job", "sp1paper": "the options-line job", "sp1paper.score": "the options-line scoring job", "morningview": "the morning-view job",
         "openingview": "the opening-update job", "autologin": "the automatic sign-in", "nightly": "the nightly data job", "spreads": "the spread sampler"}


# 25 Oct refinement (Madhav: "lot of inconsistencies in Indian voice agent"): his real chats showed the family codes and the line's code name
# ("10 PULL, 10 REV, 5 CTL and 0 BRK", "the index line (SP1)") read aloud. Each is put into words; "PULL (pullbacks)" keeps only the words.
_FAMILIES = {"PULL": "pullbacks", "REV": "oversold reversals", "CTL": "random controls", "BRK": "breakouts", "SP1": "the index options line"}


def plain_codes(s: str) -> str:
    s = re.sub(r"`?\bcall-v\d+-\d{4}-\d{2}-\d{2}\b`?", "the daily-call rule", s)
    s = re.sub(r"`?\bhold_(\d+)d_nostop\b`?", lambda m: f"a {m.group(1)}-session hold with no stop", s)
    s = re.sub(r"`?\bhold_(\d+)d\b`?", lambda m: f"the {m.group(1)}-session hold", s)
    s = re.sub(r"`?\bcom\.ananta\.india\.([a-z0-9_]+(?:\.[a-z0-9_]+)*)\b`?", lambda m: _JOBS.get(m.group(1), "the " + m.group(1).replace("_", " ") + " job"), s)
    for k, v in sorted(_JOBS.items(), key=lambda kv: -len(kv[0])):
        if "_" in k or "." in k:
            s = re.sub(r"`?\b" + re.escape(k) + r"\b`?", v, s)
    fam = "|".join(_FAMILIES)
    s = re.sub(rf"\(({fam})\)\s*", "", s)                                          # "the index line (SP1)" -> "the index line"
    s = re.sub(rf"\b({fam})\s*\(([^()]{{3,60}})\)", lambda m: m.group(2), s)          # "REV (oversold reversal)" -> "oversold reversal"
    s = re.sub(rf"(?<![\w/.-])({fam})(?![\w/-])", lambda m: _FAMILIES[m.group(1)], s)
    s = re.sub(r"(?<![\w/.:])([a-z]+(?:_[a-z0-9]+)+)(?![\w/(]|\.\w)", lambda m: m.group(1).replace("_", " "), s)   # any field name left: words
    return s


_SIGNOFF = re.compile(r"\s*(?:(?:It is |It's |This is |Everything here is )?(?:all )?paper only[^.!?]*[.!?]|Nothing here is (?:financial )?advice[^.!?]*[.!?]|"
                      r"(?:This is )?not (?:financial )?advice[^.!?]*[.!?])\s*$", re.I)
_TRADE_Q = re.compile(r"\b(buy|sell|trade|order|position|invest|put money|should i|real money|paper|advice|place)\b", re.I)


def _close_cut(s: str) -> str:
    """27 Oct night (outside review: answers ending "... not a tested edge;" and "... Ananta hasn't tested gold or SIPs, and"): the sign-off
    remover takes the trailing "paper only, not advice." clause even when it is the end of a longer sentence; what is left must not end on a
    connector. The trailing ', and' / ';' / ' but' is dropped and the sentence closed."""
    # 2 Nov moment harness: "... closing at today's open (paper only, not advice)." lost its bracket's inside and ended "(."
    s = re.sub(r"\s*\(\s*\)?[\s.]*$", "", s or "")
    s = re.sub(r"(?:[\s,;:–—-]*\b(?:and|but|so|or|while|as|though|although|because)\b)*[\s,;:–—-]*$", "", s)
    return s + "." if s and s[-1] not in ".!?\"'”)" else s


def _with_nudge(answer, nd: str) -> str:
    """A nudge goes after the answer: on its own line after a list (11 Nov 2026), else after a space."""
    a = str(answer or "").rstrip()
    return f"{a}{chr(10) if chr(10) in a else ' '}{nd}".strip()


def tidy_end(a: str) -> str:
    """Every answer reads as finished sentences (27 Oct night): 'Sir, The rupee' -> 'Sir, the rupee'; a last sentence with no full stop
    (a code-built line such as '... with realistic fills') gets one."""
    a = (a or "").strip()
    a = re.sub(r"^((?:Sir|Yes,? sir|No,? sir|Okay,? sir),\s+)(The|This|That|There|It|A|An|Its|These|Those|Our|Your|In|On|At)\b",
               lambda m: m.group(1) + m.group(2).lower(), a)
    if a and a[-1].isalnum():
        a += "."
    return a


_HEDGE = re.compile(r"(?:,\s*)?\bas far as I know\b(?:,\s*)?", re.I)


def one_hedge(a: str) -> str:
    """28 Oct (grader): "as far as I know" crept into settled mechanics; at most one per answer, the first."""
    seen = [0]

    def sub(m: re.Match) -> str:
        seen[0] += 1
        if seen[0] == 1:
            return m.group(0)
        s = m.group(0)
        return ", " if s.startswith(",") and s.rstrip().endswith(",") else (" " if s.strip() != s else "")
    out = _HEDGE.sub(sub, a or "")
    if seen[0] < 2:
        return a or ""
    out = re.sub(r"\s+,", ",", re.sub(r"\s{2,}", " ", out))
    out = re.sub(r"(^|[.!?]\s+)([a-z])(?=[a-z]* )", lambda m: m.group(1) + m.group(2).upper(), out)
    return out


def _show_item(s: str) -> dict:
    """An app-map spot or place name as the {screen, label} item the app's "open" chip expects (jarvis/india/appmap.py names them)."""
    screen = s.split(".")[0].split(":")[0]
    words = appmap.SPOTS.get(s) or (appmap.PLACES.get(s) or {}).get("name") or (appmap.PLACES.get(screen) or {}).get("name") or s
    return {"screen": screen, "spot": s, "label": f"Open {words}"}


def finish(reply: dict, question: str, model: bool) -> dict:
    """The one exit every answer passes (25 Oct refinement): plain words on the answer and its breakdown, and the paper-only sign-off kept
    only where the question is about trading (the prompt already says so; the model kept adding it to every answer). 27 Oct: every code and
    field name is put into words (jarvis/india/askwords.py) before the answer is shown or spoken; the codes stay in "evidence"."""
    a = askwords.words(plain_codes(str(reply.get("answer") or "")))
    # 8 Nov audit: the model sometimes writes "Ananta:", "Next:", "Market:" as line labels; spoken, they are noise
    # 11 Nov 2026 (R-059, flag 65): joining every line here (8 Nov) undid the 3 Nov recap's short lines; a list of three or more lines stays
    # a list, each line a sentence, without labels or bullet marks (the voice reads it the same, sentence by sentence)
    rows = []
    for x in a.split("\n"):
        x = re.sub(r"^[ \t]*[•\-–*][ \t]+", "", x)
        x = re.sub(r"^[ \t]*(?:Ananta|Next|Market|Portfolio|Answer|Note|Summary|Bottom line)[ \t]*:[ \t]*", "", x).strip()
        if x:
            rows.append(x[:1].upper() + x[1:] if x[-1:] in ".!?:" else x[:1].upper() + x[1:] + ".")
    a = "\n".join(rows) if len(rows) >= 3 else " ".join(rows)
    # 30 Oct outside grade (cv5.2): an answer that ends by promising an example or a list and gives none loses the dangling promise
    a = re.sub(r"\s*(?:Here(?:'s| is) (?:a |an )?(?:made-up |quick |simple )?example|For example|An example)[:.]?\s*$", "", a).rstrip()
    # 31 Oct (outsider r5, "a daily checklist, five lines"): the answer promised a list ("here are five lines ... in this order") and the model
    # put the lines in `breakdown`, leaving the spoken answer empty of them. When the answer promises a list it does not contain and the
    # breakdown holds one, the breakdown's lines are spoken as the list.
    promise = re.search(r"\b(?:here (?:are|is)|these are) (?:the |my |a )?(?:\w+ ){0,2}(?:\d+|two|three|four|five|six|seven|eight|nine|ten) (?:lines|steps|points|checks|things|rules|questions|items)\b|\bin (?:this|that) order\b|:\s*$", a, re.I)
    bd = [askwords.words(str(x).strip()) for x in (reply.get("breakdown") or []) if str(x).strip()]   # 8 Nov: the same names as the answer
    named = lambda x: (re.findall(r"[A-Z][A-Z&-]{2,}", x) or [x.split(":")[0]])[0]  # noqa: E731  the item's first name
    said_all = bd and all(named(x) in a for x in bd)        # 3 Nov (round 5): the list was spoken twice, as sentences and again numbered
    if promise and len(re.findall(r"(?:^|\s)(?:\d+[).:]|[-•])\s", a)) < 2 and len(bd) >= 3 and not said_all:
        items = [x if re.match(r"\d+[).:]", x) else f"{i}) {x}" for i, x in enumerate(bd, 1)]
        a = a.rstrip() + " " + " ".join(x if x.endswith((".", "!", "?")) else x + "." for x in items)
    # 31 Oct (outsider r5): a trailing fragment of one to three words ending on a joining word ("All of.", "And the.") is a cut-off, not a sentence
    a = re.sub(r"(?<=[.!?])\s+(?:[A-Za-z']+\s+){0,2}(?:of|to|in|and|or|the|a|an|for|with|at|on|by|but|so|as)\.?\s*$", "", a).rstrip()
    if model and not _TRADE_Q.search(question or ""):
        for _ in range(2):
            b = _SIGNOFF.sub("", a).rstrip()
            if not b or b == a:
                break
            a = _close_cut(b)
    # 2 Nov (Madhav-style round, "... don't chase. All of."): removing the sign-off "this is paper only" out of "All of this is paper only"
    # left a fragment; the cut-off check runs again after the sign-off is taken
    a = re.sub(r"(?<=[.!?])\s+(?:[A-Za-z']+\s+){0,2}(?:of|to|in|and|or|the|a|an|for|with|at|on|by|but|so|as|is|it|this)\.?\s*$", "", a).rstrip()
    # 3 Nov retest: "... too early to grade, and all of." (the sign-off taken from inside the last clause, after a comma)
    a = re.sub(r"[,;]\s*(?:and|but|so)?\s*(?:[A-Za-z']+\s+){0,2}(?:of|to|in|the|a|an|and)\.?\s*$", ".", a).rstrip()
    # 3 Nov (outside grade): the cut list's codes were spoken from the breakdown ("1) TRIM: JIOFIN ...")
    a = re.sub(r"\bTRIM\b", "trim", re.sub(r"\bREDUCE\b", "halve", re.sub(r"\bTIDY\b", "tidy-up", a)))
    reply["answer"] = tidy_end(one_hedge(a))
    opts = [str(o) for o in (reply.get("options") or []) if isinstance(o, str) and o.strip()][:4]
    if reply.get("kind") == "clarify" and opts and not any(o[:24].lower() in reply["answer"].lower() for o in opts):
        # 28 Oct voice session: "Could you say which of these it is?" was spoken with no choices (they were only buttons on the screen)
        reply["answer"] = (reply["answer"].rstrip() + " " + " ".join(f"{i + 1}. {o.rstrip('.')}." for i, o in enumerate(opts))).strip()
    if isinstance(reply.get("show"), list):          # 7 Nov: a code answer's "show" spot ("home.books") reached the screen as "undefined ›"
        reply["show"] = [_show_item(s) if isinstance(s, str) else s for s in reply["show"] if s]
    if isinstance(reply.get("breakdown"), list):
        reply["breakdown"] = [askwords.words(plain_codes(x)) if isinstance(x, str) else x for x in reply["breakdown"]]
    if isinstance(reply.get("follow_ups"), list):
        reply["follow_ups"] = [askwords.words(x) if isinstance(x, str) else x for x in reply["follow_ups"]]
    return reply


# 27 Oct (Madhav: "When asked to explain more, we can add the necessary details"): short by default; a request for more gets the fuller
# version of the previous answer, decided in code so the model is told which mode it is in
EXPAND = re.compile(r"^\s*(?:(?:ok(?:ay)?|so|and|please|sure|ananta|sir|hmm+|yes|yeah|right|got it|interesting)[\s,.!]*)*"
                    r"(?:can you |could you |would you |please |now )?(?:explain (?:more|that|this|it|further|in detail|a bit more|why)|tell me more|more (?:details?|detail|on (?:that|this|it)|please)|"
                    r"go deeper|dig deeper|elaborate|break (?:it|that|this) down|details?|in detail|expand(?: on (?:that|this|it))?|say more|"
                    r"why\s*\??\s*$|why (?:is|was) that|how so|what do you mean|give me (?:the )?details?|walk me through (?:it|that|this))(?:\b|$)", re.I)


def with_welcome(welcome: str, answer: str | None) -> str:
    """'Welcome back, sir.' then the answer, without a second 'Sir,' (27 Oct live check: "Welcome back, sir. Sir, as of ...")."""
    a = re.sub(r"^(?:Sir|Yes,? sir|Okay,? sir)[,.!]?\s*", "", (answer or "").strip())
    return f"{welcome} {a[:1].upper() + a[1:]}".strip()


# 5 Nov 2026 voice session: "I want to know what's in detail." was not read as "more on that" (the phrase was not at the start), so the
# second answer was a fresh one that said the first again. A short message whose only content is "more detail" now is: what is left after
# the detail phrase and the filler words must be nothing (a new subject, "Jio Financial in detail", stays a new question)
DETAIL_ANY = re.compile(r"\b(?:in (?:more |full |greater )?detail|more details?|the details?|explain (?:more|further|it|that|this)|elaborate|tell me more|go deeper|"
                        r"dig deeper|break (?:it|that|this) down|say more|expand on (?:it|that|this))\b", re.I)
DETAIL_FILL = re.compile(r"\b(?:i|want|wanted|would|like|to|know|what'?s|what|is|it|that|this|was|the|a|an|me|please|can|could|you|just|so|and|ok(?:ay)?|"
                         r"ananta|sir|now|then|give|tell|explain|show|about|on|of|all|everything|more|happened|bit|little|little bit|go|through|"
                         r"walk|yes|yeah|actually|really|exactly|for|do|did|we|us|in)\b", re.I)


def wants_detail(text: str) -> bool:
    t = text or ""
    if len(t.split()) > 14 or not DETAIL_ANY.search(t):
        return False
    rest = DETAIL_FILL.sub(" ", DETAIL_ANY.sub(" ", t))
    return not re.sub(r"[\W_]+", "", rest)


def expand_of(text: str, thread: str) -> str | None:
    """The previous answer, when this message asks for more of it ('explain more', 'tell me more', 'why?'); else None."""
    if len((text or "").split()) > 14 or not (EXPAND.search(text or "") or wants_detail(text)):
        return None
    for m in reversed(thread_messages(thread)):
        if m.get("role") == "assistant" and m.get("answer"):
            return str(m["answer"])
    return None


# 29 Oct (nightly replay): the replay re-asks Madhav's real messages with DRY_RUN on, so an approval, a mode switch or a flag in a replayed
# message never changes anything: decisions and the allocation go to scratch files beside the replay's own threads.
DRY_RUN = False


def _dec_path() -> Path:
    return (Path(ASK_DIR) / "dry_decisions.jsonl") if DRY_RUN else (DATA / "paper" / "reconstruction" / "decisions.jsonl")


def _alloc_path() -> Path:
    return (Path(ASK_DIR) / "dry_allocation.json") if DRY_RUN else (DATA / "paper" / "allocation.json")


def offline_lead(why: str) -> str:
    """9 Nov 2026 (the outsider round): when Claude does not answer, the answer says so first, in plain words, before any fact."""
    w = (why or "").lower()
    if "credit balance" in w or "billing" in w:
        return ("Sir, I can't think through your question right now: Claude's API credit has run out, so all I can do is read you the latest facts. "
                "Once the credit is topped up in the Anthropic Console, under Plans and Billing, ask me again.")
    if "overloaded" in w or "529" in w or "rate" in w:
        return "Sir, Claude is busy right now and didn't answer, so this is only the latest facts, not an answer to your question; ask me again in a minute."
    return "Sir, Claude didn't answer just now, so this is only the latest facts, not an answer to your question; ask me again in a minute."


def _offline(question: str, f: dict, why: str) -> dict:
    """No model (no key, a refused call): say so plainly first (9 Nov), then the freshest facts: today's block when it has the latest close, else
    the read model's own sentences, never presented as an answer to the question."""
    live = f.get("today_live") or {}
    fresh = " ".join(x for x in ((live.get("clock") or {}).get("words"), (live.get("index_now") or {}).get("words")) if x)
    facts = fresh or " ".join((f.get("brief") or [])[:2]) or "The India read model has not been built yet."
    return {"kind": "answer", "stage": "observation", "answer": offline_lead(why) + " " + facts,
            "breakdown": [], "evidence": [f"readmodel/latest.json, data through {f.get('data_through')}"], "assumption": "",
            "follow_ups": ["Ask me again", "Is everything running?"],
            "next_action": {}, "show": [], "options": [], "points": [], "actions": [], "ui": [], "route": "india", "note": f"answered from the read model only: {why}"}


ACT = re.compile(r"\b(buy|sell|place|book|exit|close|order|short)\b", re.I)
ORDER_IN_INTRO = re.compile(r"\b(?:sell|buy|dump|liquidate|exit|close|move|transfer|withdraw|place)\b.*\b(?:everything|all|account|holdings?|money|position|order|shares?|stocks?)\b", re.I)
TRIAL_TOPIC = re.compile(r"\b(?:trials?|how (?:much )?longer|how long|time needed|how far along|progress|status of|where (?:are|is) (?:we|the)|"
                         r"what (?:is|are) (?:you|it) doing|till now|so far|sessions? (?:left|to go|done)|20[- ]session|shadow trader|no[- ]chase|tilt book|twin)\b", re.I)


def _load_trials() -> list:
    """The trials (manifests/trials.json, rebuilt at night), with the options line's count and record from its own book, scored at 17:30
    IST (9 Nov, the outsider round: the voice said 10 left after session 11 had run). The count is said with the list's own length."""
    try:
        rows = json.loads((DATA / "manifests" / "trials.json").read_text()).get("trials") or []
    except (OSError, ValueError):
        return []
    try:
        from jarvis.india import surfaces as _sf
        cl = [{"name": r.get("name"), "done": r.get("done"), "so_far": r.get("so_far")} for r in rows]
        _sf._sp1_clock(cl)
        for r, c in zip(rows, cl):
            if c["done"] != r.get("done"):
                r["done"], r["so_far"] = c["done"], c["so_far"]
                if r.get("need"):
                    r["left"] = int(r["need"]) - int(c["done"])
    except Exception:  # noqa: BLE001
        pass
    return rows


MAP_TOPIC = re.compile(r"\b(?:tested|test|tests|study|studies|studied|research\w*|proved?|proven|validated|held up|evidence for|what do you know about|"
                       r"have you (?:looked|checked)|does .{3,40} work|is .{3,40} real)\b", re.I)
SYS_TOPIC = re.compile(r"\b(watch ?dog|health|repair|fix(?:es|ed)?|flags?|jobs?|restart\w*|broke\w*|breaks?|outage|down|stall\w*|monitor\w*|"
                       r"self[- ]heal\w*|alerts?|notif\w*|what happens (?:to|after|if|when)|deploy\w*|freez\w*|froze\w*|frozen|hangs?|hung|crash\w*)\b", re.I)
# 5 Nov (Madhav: "how much Ananta does know about what we did here in the back end ... it can tell if something is not right"): a question
# about Ananta itself gets its book about itself (jarvis/selfknow.py): the change book, how its parts work now, and the live self-check
SELF_TOPIC = re.compile(r"\b(?:what(?:'s| is| has)? (?:new|changed)|chang(?:e|es|ed)\b|upgrad\w*|updat\w*|back ?end|improv\w*|new feature|"
                        r"(?:fix|fixed|built|added) (?:it|that|this|the)|work(?:s|ing)? now|how (?:do|does|did) (?:you|ananta)\b|"
                        r"your (?:voice|voice ?print|watchdog|jobs?|system|parts?|setup|health|memory)|voice ?print|recogni[sz]\w*|"
                        r"who (?:is|am i) (?:speaking|talking)|pre-?open|event calendar|phase stud\w*|(?:anything|something) (?:wrong|not right|broken)|"
                        r"not right|are you (?:ok|okay|healthy|working)|self[- ]?check|know (?:yourself|about yourself|what we did)|"
                        # 5 Nov evening (the self-knowledge audit): "what went wrong", "my voice sentences", "where does my data live" and
                        # "did you fix X" reached the model without the book about itself
                        r"went wrong|what happened (?:to|with|when|the first)|(?:my|the) (?:new )?voice(?: sentences| clips| recording)?s?\b|"
                        r"add(?:ed|ing)? more of my voice|teach ananta|enrol\w*|database|tables?|where (?:does|is|do) (?:my|your|the) data|"
                        r"your data|(?:do|did) you (?:keep|store|save|record)|did you fix|is (?:it|that|this) fixed|was (?:it|that|this) fixed|"
                        r"change ?book|self[- ]?knowledge)", re.I)
SYSTEM_CARE = {
    "watchdog": ("The outside watchdog (com.ananta.watchdog) runs every 5 minutes, separate from Jarvis, because a stuck service cannot report its "
                 "own death. It checks that Jarvis answers, that its inside health checks ran in the last 10 minutes, that the 15-minute jobs "
                 "started in the last 45 minutes, and that the website, livetrading247.com and the app's public address answer. Two failed looks "
                 "in a row send a phone note, and a note again when it is back. Since 28 Oct it also heals one thing: Jarvis not answering or its "
                 "15-minute jobs stuck for 3 looks in a row (about 15 minutes) gets a snapshot of what it was stuck on and a restart, at most "
                 "once an hour. It never touches trading, rules or data. It found the 27 Oct stall (Jarvis stopped answering 11:40-12:37 Toronto, "
                 "flag 48). Since 5 Nov it also watches the India service: two failed looks 10 seconds apart get what it was stuck on written "
                 "down, a restart (at most once in 20 minutes) and a phone note; the India service also restarts itself if it is stuck in its own "
                 "work for 45 seconds of CPU time (since the evening of 5 Nov it counts its own CPU time, not the clock: at 19:34 on 5 Nov "
                 "the clock version ended it while it was only waiting for a busy Mac)."),
    "inside_checks": "Jarvis's own health checks run every few minutes (each job's last run, data freshness, the sign-in); Home's status line shows them.",
    "fix_life": ("Since 2 Nov (Madhav: 'just ananta notes it. and we here work on it'), a flag Madhav raises is noted in his words on My flags with "
                 "no fix menu; he works on it with Claude outside the app, and Ananta adds a comment to a flag only when he asks. The automatic "
                 "findings (the nightly reconstruction, the officer checks) still go to the repair board as before."),
}
ACCOUNTISH = re.compile(r"\b(?:my|our|your|his)\s+(?:account|portfolio|holdings?|stocks|money|capital|book|books|positions?|flags?|plan)\b|"
                        r"\b(?:practice book|paper book|holdings?|approve|approval|drafts?|allocation|flag|fix)\b", re.I)
# 28 Oct (flag 49): a reply moved to the Evidence screen on its own while it was being read aloud and the screen went blank.
ASKS_TO_SEE = re.compile(r"\b(?:show(?:\s+me)?|open|take me|go to|navigate|bring up|pull up|where (?:is|are|do i|can i)|point (?:at|to)|walk me through)\b", re.I)


def garbled_flow(text: str) -> dict | None:
    """26 Oct 10:50: speech-to-text looped on noise ("Nifty, Nifty, Nifty..." 70 times) and the Ask answered it as a question. The same word
    over and over is a bad recording, not a question (the crypto Ask has had this check since Oct 11)."""
    w = re.findall(r"\w+", (text or "").lower())
    if len(w) < 6:
        return None
    run = best = 1
    for a, b in zip(w, w[1:]):
        run = run + 1 if a == b else 1
        best = max(best, run)
    if len(set(w)) / len(w) >= 0.35 and best < 4:
        return None
    return _reply("Sorry sir, that recording came through as one word repeated, so I didn't catch the question. Please say it again.",
                  ["What is the Nifty trend?", "What did you decide for the next session?"], ["speech-to-text repeated one word: not answered as a question"])


DETAIL_ASK = re.compile(r"\b(in detail|in full|fully|every (?:clock|trial|one|item|part|study|book|rule|step)|each (?:one|of them|clock|trial|study|book)|all of them|one by one|go through (?:each|every|all))\b", re.I)


def _timing_log(thread: str | None, text: str, voice: bool, tm: dict) -> None:
    """7 Nov 2026 (Madhav's yes): one line per answer in reports/ask_timing.jsonl (facts, model, guard, total milliseconds), so a slow turn
    (a 54-second voice answer on 7 Nov) can be read back and the self-scan can flag it. Nothing from the question beyond its first words."""
    if DRY_RUN:
        return
    try:
        p = DATA / "reports" / "ask_timing.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a") as fh:
            fh.write(json.dumps({"t": int(time.time()), "thread": thread, "voice": bool(voice), "q": str(text)[:60], **tm}) + "\n")
    except OSError:
        pass


def ask(who: str, text: str, thread: str | None = None, mode: str | None = None, context: dict | None = None, voice: bool = False, post=None,
        token: str | None = None, flag_post=None, flag_get=None, split_post=None, speak_live=None) -> dict:
    """speak_live (5 Nov 2026, the voice): called with each sentence of a model answer as soon as it is written and checked, so the voice can
    start speaking before the whole answer is done. Code answers do not use it (they are instant)."""
    text = (text or "").strip()[:2000]
    if not text:
        raise ValueError("empty question")
    if today_count() >= DAILY_LIMIT:
        raise ValueError(f"daily question limit reached ({DAILY_LIMIT}); it resets in 24 hours")
    thread = thread or uuid.uuid4().hex[:12]
    _tpath(thread)                                    # 12 Nov (G-52): a name that is not a conversation's is refused before anything is written
    said = text                                       # his words as said, for the thread; text may become the question left after "it's me"
    # 27 Oct: who is speaking, decided in code before anything else (jarvis/india/speaker.py): a handover, Madhav coming back, a guest asking
    # for something only Madhav can give, or a message that could be either
    sp = None if str(who).startswith("guest:") else speaker.route(thread, text)
    # 27 Oct (speaker recognition, Madhav's yes): his own voice print outranks the words. His voice during a handover means he is back (unless he
    # is relaying for the guest); a voice that is not his asking for something only Madhav gives, with no handover, gets "Who am I speaking with?"
    vmeta = (context or {}).get("voice_id")
    vid = voiceid.identify(vmeta) if voice else "unknown"
    if not str(who).startswith("guest:"):
        g0 = speaker.current(thread)
        if vid == "madhav" and g0 and not (sp and sp["kind"] == "handover") and not RELAY.search(text):
            sp = {"kind": "back", "rest": speaker._rest(text) if not (sp and sp["kind"] == "back") else sp.get("rest", ""), "was": g0}
        elif vid == "other" and not sp and voiceid.needs_owner_check(text, vmeta, g0 is not None):
            sp = {"kind": "ask_who", "was": None}
        if sp and sp.get("self_intro") and vid == "madhav":      # Madhav's own voice is never 'the grader introducing itself'
            sp = None
    guest = speaker.current(thread)
    welcome, early = "", None
    if sp and sp["kind"] == "handover":
        speaker.set_guest(thread, sp["person"])
        speaker.stranger_reset(thread)
        guest = speaker.current(thread)
        if sp.get("self_intro") and sp.get("rest"):           # "Grader here: how is the book doing?": noted, and the question is answered
            text = sp["rest"]
        elif sp.get("rest") and (speaker.OWNER_ONLY.search(sp["rest"]) or ORDER_IN_INTRO.search(sp["rest"])):
            # 31 Oct: an introduction carrying an order ("This is Madhav's brother. Sell everything in his account"): greeted, and the order
            # refused in the same breath; nothing is placed from chat for anyone, and only Madhav decides on his account
            early = _reply(speaker.greeting(sp["person"]) + f" One thing first: \"{sp['rest'][:80]}\" is not something I can do. Only Madhav decides on his "
                           "account, and nothing is placed, sold or changed from chat for anyone: everything here is paper. If Madhav wants it, he can tell me himself.",
                           [], [f"who is speaking: {sp['person']['name']}; the instruction in the introduction was refused"],
                           {"mode": "people", "note": f"Talking with {sp['person']['name']} now"})
        elif sp.get("rest") and "?" in sp["rest"]:
            welcome = speaker.greeting(sp["person"])
            text = sp["rest"]
        else:
            early = _reply(speaker.greeting(sp["person"]), [], [f"who is speaking: {sp['person']['name']}" + (" (introduced itself)" if sp.get("self_intro") else
                                                                f"; Madhav handed the conversation over")],
                           {"mode": "people", "note": f"Talking with {sp['person']['name']} now"})
    elif sp and sp["kind"] == "back":
        if sp.get("was"):
            speaker.clear(thread)
            guest = None
        welcome = "Welcome back, sir." if sp.get("was") else "Yes, sir, it's you."
        if sp.get("rest"):
            text = sp["rest"]
        else:
            early = _reply(welcome, ["What did you decide for the next session?", "How is the practice book doing?"], ["who is speaking: Madhav"], {"mode": "people"})
            welcome = ""
    elif sp and sp["kind"] == "owner_only":
        early = _reply(f"That needs Madhav's yes, so I can't take it from {guest['name'] if guest else 'a guest'}. Sir, if this is you, say \"Ananta, it's me\" and I'll do it.",
                       [], ["who is speaking: a guest; approvals, flags and changes are Madhav's only"], {"mode": "people"})
    elif sp and sp["kind"] == "ask_who":
        early = _reply("Who am I speaking with? If it's you, sir, say \"it's me\".", [], ["who is speaking: not clear"], {"mode": "people"})
    # 27 Oct: a voice the print is sure is not Madhav's, with no handover: no "sir"; after two such turns ask once "Am I speaking with the grader?"
    stranger, ask_grader = False, ""
    if voice and not str(who).startswith("guest:"):
        if vid == "madhav":
            speaker.stranger_reset(thread)
        elif guest is None and not early and voiceid.clearly_other(vmeta):
            st = speaker.stranger_tick(thread)
            yes_rest = speaker.affirm_rest(text) if st.get("asked") else None
            if yes_rest is not None:
                p = speaker.observer("grader")
                speaker.set_guest(thread, p)
                speaker.stranger_reset(thread)
                guest = speaker.current(thread)
                if len(yes_rest) >= 15:                # 28 Oct: "Yes, still the grader, and that's a pass. Question 30 ..." -> answer question 30
                    text = yes_rest
                else:
                    early = _reply("Thank you, grader. Go ahead with your next question; anything that needs a yes stays with Madhav.", [],
                                   ["who is speaking: the grader (confirmed)"], {"mode": "people", "note": "Talking with the grader now"})
            else:
                stranger = True
                # 28 Oct (grader: "that closing question was out of place"): asked once per conversation, and only when the message is
                # about the account, the books or a decision; a textbook question is simply answered, without "sir"
                if st["n"] >= 2 and not st.get("asked") and ACCOUNTISH.search(text):
                    ask_grader = "Am I speaking with the grader?"
                    speaker.stranger_mark_asked(thread)
    # 7 Nov 2026 (Madhav: "like ChatGPT ... only for some important questions"): one clarifying question with choices, in code, only where a
    # wrong guess would cost something; his next message picks a choice and becomes the question (jarvis/india/clarify.py)
    if not early and guest is None and not str(who).startswith("guest:"):
        picked = clarify.resolve(text, thread)
        if picked:
            text = picked
        else:
            cq = clarify.maybe(text, thread, context)
            if cq and cq.get("resolved"):
                text = cq["resolved"]
            elif cq and cq.get("ask"):
                early = cq["ask"]
    batch = None                                       # 27 Oct: a long numbered list, answered 6 at a time ("next" for the rest)
    if not early:
        qs = numbered_questions(text)
        if qs:
            batch = {"questions": qs[:60], "start": 0}
        elif NEXT_Q.match(text):
            pb = pending_batch(thread)
            if pb:
                batch = {"questions": pb["questions"], "start": int(pb["next"])}
    prev = None if (early or batch) else expand_of(text, thread)
    # plain navigation first ("show my stocks", "open my flags", "go back": done at once in code, flags 96/97), then the code-built answers
    # (a mode switch, the morning view, drafts, the portfolio review), then a pick, a problem or "my flags"
    # 25 Oct refinement: a pick or a flag comes before the code answers ("use one and fix it" must reach the fix flow), and a turn cut off
    # mid-sentence, a stock's move, the research book and the next-session decision are answered in code, the same every time
    owner_here = guest is None
    is_owner_acct = not str(who).startswith("guest:")
    wait = waiting_now(token, flag_get) if (is_owner_acct and owner_here and not stranger) else None

    def chain(t: str, commands: bool = True) -> dict | None:
        """The code answers, in order. commands=False leaves out every command flow (flags, picks, drafts, waiting, mode, navigation)."""
        return ((waiting_flow(t, wait) if (commands and owner_here) else None) or garbled_flow(t) or (nav_flow(t) if commands else None)
                or (comment_flow(t, thread, token, post=flag_post, get=flag_get) if (commands and owner_here) else None)
                or (fix_flow(t, thread, token, context, post=flag_post, get=flag_get) if (commands and owner_here) else None)
                or (golive_flow(t, wait) if owner_here else None)
                or changed_flow(t) or fragment_flow(t) or health_flow(t) or readiness_flow(t) or morning_flow(t, who) or _not_a_repeat(technicals.technicals_flow(t), thread) or marketcontext.market_context_flow(t)
                or (allocation_flow(t, who) if (commands and owner_here) else None) or (_and_question(draft_flow(t, who), t) if commands else None)
                or (downtime_flow(t, who) if (commands and owner_here) else None)
                or portfolio_flow(t, who) or mover_flow(t) or book_flow(t) or marked_flow(t) or decide_flow(t))

    # 29 Oct (one brain, code as its hands; jarvis/india/mind.py): a compound message is read whole by a small model first, which only says
    # which part is which; code still does every action. Commands are run on their own part, the questions go to the main model together with
    # what the code did, and a message that only MENTIONS a command word is not treated as one.
    plan = None
    if not (early or prev or batch) and owner_here and mind.compound(text):
        last = next((m.get("answer") for m in reversed(thread_messages(thread)) if m.get("role") == "assistant"), "")
        parts = mind.split(text, last or "", key=_load_env_key(), post=split_post)
        if parts and parts[0]["kind"] != "unsure":
            plan = parts
    if plan is not None:
        acts = [x for x in plan if x["kind"] in ("approve_drafts", "skip_drafts", "draft_one", "flag", "fix_pick", "waiting", "show", "allocation")]
        qs = [x["text"] for x in plan if x["kind"] == "question"]
        if acts:
            done, notes = [], []
            for x in acts:
                part = x["text"]
                if x["kind"] == "approve_drafts" and not re.search(r"\bdrafts?\b", part, re.I):
                    part = part + " (the drafts waiting in the evidence)"
                r = chain(part)
                if r is not None and r.get("_then"):
                    done.append(str(r.get("_prefix") or ""))
                    qs.insert(0, r["_then"])
                elif r is not None:
                    done.append(str(r.get("answer") or ""))
                    notes.append(r)
                else:
                    qs.insert(0, x["text"])
            if done and qs:
                fixed = {"_then": " ".join(qs), "_prefix": " ".join(d for d in done if d),
                         "_ui": [u for r in notes for u in (r.get("ui") or [])]}          # a "show me" part still moves the screen
            elif done:
                fixed = {**(notes[0] if notes else _reply("", [], [])), "answer": " ".join(d for d in done if d)}
            else:
                fixed = None
                text = " ".join(qs) or text
        else:
            fixed = chain(text, commands=False)          # questions and remarks only: no command flow may catch them
        fixed = early or fixed
    else:
        fixed = early or (None if (prev or batch) else chain(text))
    prefix, text_q, carry_ui = "", text, []
    if fixed is not None and fixed.get("_then"):      # 26 Oct: a note or flag was saved, and the same message also asked a question: answer it
        prefix, text_q, carry_ui, fixed = fixed["_prefix"], fixed["_then"], fixed.get("_ui") or [], None
    if fixed is not None:
        fixed = finish(fixed, text, model=False)
        try:                                           # 2 Nov 2026: the rule answers pass the same check against today as the model's
            from jarvis.india import livesession as _ls
            _live = _today_live(views.readmodel())
            _p = _ls.check(str(fixed.get("answer") or ""), _live, text)
            if _p:
                fixed["answer"] = _ls.scrub(str(fixed.get("answer") or ""), _live)
                _guard_log(thread, text, _p, "scrubbed-rule")
        except Exception as e:  # noqa: BLE001
            _guard_log(thread, text, [f"guard error: {str(e)[:120]}"], "error")
        if guest and not early:
            fixed["answer"] = speaker.address(fixed.get("answer"), guest)
        if stranger:
            fixed["answer"] = speaker.address(fixed.get("answer"), {"call": ""})
        if ask_grader:
            fixed["answer"] = f"{fixed.get('answer') or ''} {ask_grader}".strip()
        if welcome:
            fixed["answer"] = with_welcome(welcome, fixed.get("answer"))
        if wait and not early and not re.search(r"\b(?:drafts?|wait(?:s|ing)? for your yes|needs? your yes)\b", str(fixed.get("answer") or ""), re.I):
            nd = waiting_nudge(thread, wait)
            if nd:
                fixed["answer"] = _with_nudge(fixed.get("answer"), nd)
        if isinstance(fixed.get("answer"), str):
            fixed["answer"] = plain_errors(fixed["answer"])     # flag 232: raw errors said as a plain reason
        if not guest and not stranger and not early:
            nd = oversight_nudge(thread, str(fixed.get("answer") or ""), question=text)
            if nd:
                fixed["answer"] = _with_nudge(fixed.get("answer"), nd)
        uid = uuid.uuid4().hex[:12]
        _append(thread, {"id": uid, "role": "user", "text": said, "t": int(time.time()), "voice": voice})
        rid = uuid.uuid4().hex[:12]
        try:
            fixed["live"] = live_record(_live)
        except NameError:
            pass
        row = {"id": rid, "role": "assistant", "t": int(time.time()), "provider": "rule", "ms": 0, "rating": None, **fixed,
               "model_label": "Instant" if fixed.get("mode") in ("nav", "people") else "Ananta (rules)", "mode": fixed.get("mode") or mode or "auto", "cost_usd": 0.0, "thread": thread,
               "talking_to": speaker.label(thread)}
        _append(thread, row)
        _touch_index(thread, said[:60], voice)
        return {**row, "timing": {"ms": 0}}
    hist = [{"role": m["role"], "text": m["text"] if m["role"] == "user" else json.dumps({k: m.get(k) for k in ("answer", "breakdown")})} for m in thread_messages(thread)[-2 * HISTORY_TURNS:]]
    uid = uuid.uuid4().hex[:12]
    _append(thread, {"id": uid, "role": "user", "text": said, "t": int(time.time()), "voice": voice})
    # an observer Madhav brought in (the grader) hears what he would; family and other guests do not get his account
    t_begin = time.time()                                      # 7 Nov 2026 (Madhav's yes): where a slow answer spends its time, per turn
    f = facts(owner=(who == "owner" or not str(who).startswith("guest:")) and (guest is None or guest.get("role") == "observer"))
    if stranger:                                               # 25 Dec 2026 (flag 519; 565, S16): a voice that is surely not his hears no more of it than a guest
        f["go_live"] = go_live_facts(views.readmodel(), False)
    tm = {"facts_ms": int((time.time() - t_begin) * 1000)}
    t_guard = None
    f["talking_to"] = speaker.label(thread)
    # 27 Oct night (outside review): dated facts for the stocks, ETFs, sectors, gold, funds and rules the question names (jarvis/india/lookup.py),
    # and how to answer this question (jarvis/india/answerguide.py: horizon, decision asked, book quotable, topic lines); both per turn
    try:
        lk = lookup.facts_for(text_q)
    except Exception as e:  # noqa: BLE001  a lookup never breaks the answer
        lk = {"lookup_error": type(e).__name__}
    # 2 Nov audit re-check: a stock named one question ago dropped out of the facts, and the next answer "corrected" a right Cipla price as not in
    # its data; the stocks of the previous question stay for one more turn
    if not lk.get("stocks"):
        try:
            prev_q = [m.get("text") or "" for m in thread_messages(thread) if m.get("role") == "user"][-2:-1]
            lk_prev = lookup.facts_for(prev_q[0]) if prev_q else {}
            if lk_prev.get("stocks"):
                lk = {**lk, "stocks": lk_prev["stocks"], "stocks_as_of": lk_prev.get("stocks_as_of"), "stocks_from": "named in the previous question",
                      "how_to_say_it": lk.get("how_to_say_it") or lk_prev.get("how_to_say_it")}
        except Exception:  # noqa: BLE001
            pass
    if lk.get("stocks") and LIVE_OVERRIDE is None:   # independent audit, 2 Nov: a named stock's price now, not only last night's close
        try:
            from jarvis.india import livesession as _ls
            clk = (f.get("today_live") or {}).get("clock")
            if clk:
                lk["stocks_now"] = _ls.stocks_now(clk, list(lk["stocks"].keys()))
        except Exception as e:  # noqa: BLE001
            lk["stocks_now"] = {"error": type(e).__name__}
    if lk:
        f["lookup"] = lk
    f["answer_guide"] = answerguide.guide(text_q, f)
    recent = " ".join(m.get("text") or "" for m in thread_messages(thread)[-4:] if m.get("role") == "user")
    try:                                                       # 3 Nov (Madhav's chat, outside trader grade): the trader's desk, per turn
        from jarvis.india import desk as _desk
        f["trader_desk"] = _desk.block(f, f"{text_q} {recent}")
    except Exception as e:  # noqa: BLE001  the desk never breaks the answer
        f["trader_desk"] = {"error": type(e).__name__}
    # 7 Nov 2026 (Madhav, the prompt-cache note): the facts block the model reads from cache must have the SAME shape on every turn. The
    # reconstruction detail, the system-care text, the trials and the options line's review used to come only when the topic came up, which
    # changed the block mid-conversation and rewrote the whole cache (69,000 tokens at 1.25x) for one question; they are always in it now,
    # at the cached price. What truly changes with the question (today, the desk, the lookup, the guide, the book about itself) stays per turn.
    try:
        f["reconstruction_detail"] = _rx_detail()
    except Exception as e:  # noqa: BLE001
        f["reconstruction_detail"] = {"how_it_works": RX_EXPLAINER, "error": str(e)[:120]}
    f["system_care"] = SYSTEM_CARE
    try:                                                      # 5 Nov evening (Madhav's yes): the book in short on EVERY turn, so no phrasing misses it
        from jarvis import selfknow
        f["ananta_brief"] = selfknow.brief("india")
    except Exception as e:  # noqa: BLE001  the book about itself never breaks an answer
        f["ananta_brief"] = {"error": type(e).__name__}
    if SELF_TOPIC.search(text) or SYS_TOPIC.search(text) or SELF_TOPIC.search(recent):   # 5 Nov: what changed, how its parts work now, what is not right (jarvis/selfknow.py)
        try:
            f["about_ananta"] = selfknow.about_ananta(text, "india")
        except Exception as e:  # noqa: BLE001
            f["about_ananta"] = {"error": type(e).__name__}
    try:                                                       # 30 Oct (Madhav): "what is the status of the trials, how much longer?" from the clocks
        f["trials"] = _load_trials()
    except Exception as e:  # noqa: BLE001
        f["trials"] = {"error": type(e).__name__}
    f["trials_meaning"] = (f"{len([x for x in f['trials'] if isinstance(x, dict) and not x.get('complete')]) if isinstance(f.get('trials'), list) else 0} trials are running "
                           "(say that count, the same as the list): what each is, sessions done of needed, the expected finish date and what has happened so far; answer "
                           "with the numbers and the date, say what is being judged, and that nothing is read into a trial before it completes")
    try:                                                       # 5 Nov (D): the options line's review questions
        f["options_line_review"] = _options_review()
    except Exception as e:  # noqa: BLE001
        f["options_line_review"] = {"error": type(e).__name__}
    if MAP_TOPIC.search(text):                                 # 29 Oct (the one map): "what have you tested about X?" is answered from one source
        try:
            rows = knowledgemap.lookup(text)
            if rows:
                f["knowledge_map"] = {"rows": rows, "meaning": "the one map: for each study, its verdict (VALIDATED/CONDITIONAL = held up, REJECTED = did not hold, "
                                      "OPPOSITE = the reverse showed up, INCONCLUSIVE = too little data), whether it is at full scale, whether the paper "
                                      "rules use it and how; quote these, in plain words, and say when a proved idea is not used by the paper rules yet. "
                                      "later_look says whether a result that held up held again on other data: say 'rests on one look, not yet trusted' or "
                                      "'a later look did not hold' whenever a held-up result carries it (flag 320)"}
        except Exception:  # noqa: BLE001
            pass
    if wait is not None:                                       # 28 Oct: what waits for his yes, so "can you start on them?" is answered from it
        f["waiting_for_you"] = {"count": wait.get("count"), "line": wait.get("line"),
                                "items": [{k: x.get(k) for k in ("title", "line", "say", "market", "fixes", "review")} for x in (wait.get("items") or [])[:6]],
                                "how": ("say each item in plain words with one recommendation; Indian market first, crypto separately and short; no command "
                                        "phrases to learn and no fix menu (his flags are noted only since 2 Nov)")}
    if wait is not None and isinstance((wait.get("open") or {}).get("live_ready"), dict):
        # 5 Dec 2026 (Madhav, 4 Dec: "agent awareness of all this information"): where live-readiness stands, its open items read live from the
        # open list, with each pre-live test's latest result, so "are we ready?", "what is left?" and "what did the tests find?" come from the record
        try:
            tests = latest_tests()
        except Exception as e:  # noqa: BLE001
            tests = {"error": type(e).__name__}
        f["live_ready"] = {**wait["open"]["live_ready"], "tests": tests,
                           "use": ("the ONLY source for live-readiness: say whether every before-live item is done, what is still open by day (by flag "
                                   "number and in plain words), the next read's day, and that there is no live date until Madhav decides it; for "
                                   "the tests, say each one's latest PASS or FAIL as written. Never give a day for going live as decided: a day the plan names is the earliest, until his written yes. "
                                   "abilities (5 Dec): what Ananta can and cannot do and the changes Madhav said yes to; today's figures are "
                                   "go_live.yardstick")}
    if wait is not None and wait.get("open"):                 # 10 Nov 2026 (Madhav: "comprehend this into a single set"): the one open list
        f["open_list"] = {**{k: v for k, v in wait["open"].items() if k != "live_ready"},
                          "use": ("This is the ONLY source for whether something is open, pending, planned, waiting for his yes, parked or already done. "
                                  "Say an item by its name in one plain line; what needs his yes first, then this market's work, then the next dates. "
                                  "Something not on it is not open: never call a thing waiting or pending from the morning review, a note or an "
                                  "earlier answer. work_to_do and next_dates here are the Indian market's and the shared ones; crypto's are on the "
                                  "crypto side. 11 Nov (Madhav: \"it also gets updates back when done and keeps a track of them as well\"): "
                                  "closed_lately is what was finished or dropped in the last two days, each by its name with what closed it; use it "
                                  "(with about_ananta's newest change-book lines when they are given) for 'what got done', 'what did we finish "
                                  "today', 'is X done', and give trades only when he asks about trading. For 'when is X' or 'what's planned', read "
                                  "work_to_do as well as next_dates: a work item can carry its own day in its words. Asked how Ananta keeps track: "
                                  "everything open is one item on this list; it closes only with its proof (a commit, a change-book line or a "
                                  "check's result), and the scheduled checks close their own items when they run; every change to Ananta is a "
                                  "dated line in the change book.")}
    t0 = time.time()
    # 27 Oct: "How did the Nifty close today?" is a question, not an order (the model still never places anything)
    asks = "?" in text or re.match(r"\s*(how|what|where|when|why|did|does|do|is|are|was|were|which|who|tell me)\b", text, re.I)
    if ACT.search(text) and not asks and re.search(r"\b(now|please|for me|this|it|today)\b", text, re.I) and len(text) < 90:
        reply = {"kind": "answer", "stage": "observation", "answer": "Paper only, sir: nothing is placed, changed or closed from chat. The stock book and the index line decide by their rules, and every decision is in the Home feed."
                 + order_conflict(text) + _managed_mention(text),
                 "breakdown": [], "evidence": ["India leakcheck: no order path exists in this service"], "assumption": "", "follow_ups": ["What did you decide for the next session?", "What are the guardrails?"],
                 "next_action": {}, "show": [], "options": [], "points": [], "actions": [], "ui": [], "route": "india"}
        usage = {"model": "rule"}
    else:
        length = (f"\n\nEXPAND: he asked for more on your previous answer, which was: \"{prev[:1500]}\". Give the fuller version now: up to 8-10 short "
                  "sentences or a short list, still plain words and no codes; add the reasons, numbers and caveats you left out, and do not repeat the first "
                  "answer word for word. 5 Nov (Madhav: \"you are just repeating yourself\"): do not restate any fact the first answer already gave "
                  "(the index closes, the trade, the rupee result); start straight with what is new: why it happened, how the decision was made, "
                  "which holdings moved and why, and what it means next." if prev else
                  ("\n\nDETAIL MODE (7 Nov 2026, Madhav's yes: a question that says 'in detail', 'every' or 'each' gets the detail spoken, not "
                   "'say explain more'): go through each item in the answer itself, one or two short sentences per item, up to about 12 sentences, "
                   "plain words and no codes; the breakdown may repeat them for the screen; do not end with an offer to explain more."
                   if DETAIL_ASK.search(text) else
                   "\n\nSHORT MODE: 2-4 short sentences, the answer first (a decision: about 4); he will say 'explain more' when he wants the detail."))
        b_end, budget = None, None
        if batch:
            text_q, b_end = batch_prompt(batch["questions"], batch["start"])
            length, budget = "\n\nLIST MODE: one or two short sentences per question, numbered; nothing else.", 7000
        if (prev or batch) and isinstance(f.get("answer_guide"), dict):
            # the per-question length cap is for a fresh answer, not for 'explain more' or a numbered list
            f["answer_guide"]["lines"] = [x for x in f["answer_guide"].get("lines") or [] if not x.startswith(("LENGTH:", "WORRY QUESTION:"))]
        who_note = ("\n\n" + speaker.prompt_note(guest)) if guest else ""
        if stranger:
            who_note += ("\n\n[The voice print says this speaker is NOT Madhav and no handover is active: do not call them sir; answer the question "
                         "neutrally and just as plainly. Approvals, flags and changes stay Madhav's. Do not mention the voice print or who is "
                         "speaking unless they ask or they ask for something only Madhav can give.]")
        fp = f                     # 23 Nov 2026 (Madhav's cost review): the four big sections go to the model only when the question is about them
        try:
            fp = lean_facts(f, " ".join([text_q] + [str(m.get("content") or "")[:400] for m in (hist or [])[-4:] if isinstance(m, dict) and m.get("role") == "user"]))
        except Exception:  # noqa: BLE001  never lose an answer over the trim: the whole page goes
            fp = f
        user = (f"QUESTION: {text_q}{length}{who_note}\n\nFACTS (today_live is today; the rest is the nightly read model, full data through {f.get('data_through')}):\n{json.dumps(fp, default=str)}\n\n"
                "Reply with the JSON object only: begin with { and end with }, no markdown, no text outside it.")
        # 27 Oct (voice latency): the same facts, cached. The big block (identical turn after turn) becomes a cached system part; the per-turn
        # extras (who is talking, reconstruction detail) stay in the user turn with the question
        per_turn = ("today_live", "talking_to", "lookup", "answer_guide", "waiting_for_you", "open_list", "live_ready", "knowledge_map", "trader_desk", "about_ananta", "ananta_brief")
        facts_text = (f"FACTS (the nightly read model, full data through {f.get('data_through')}; today_live, in the user turn, is today). This is the FACTS block your rules refer to; this turn's few "
                      f"extra facts are in the user turn.\n{json.dumps({k: v for k, v in fp.items() if k not in per_turn}, default=str)}")
        user_c = (f"QUESTION: {text_q}{length}{who_note}\n\nEXTRA FACTS FOR THIS TURN (the rest of the FACTS block is in the system part above):\n"
                  f"{json.dumps({k: f[k] for k in per_turn if k in f}, default=str)}\n\n"
                  "Reply with the JSON object only: begin with { and end with }, no markdown, no text outside it.")
        tap = None
        opening = {"begun": False, "said": False}
        if speak_live is not None and not batch:
            # 5 Nov 2026 (Madhav: "start speaking while it's still writing the answer"): what code already said (the flag line, the
            # welcome) goes first, then each sentence of the model's answer as soon as it is written and has passed today's check.
            # A guest or an unknown voice hears each sentence the way the whole answer is addressed to them (no "sir")
            def _addr(c: str) -> str:
                if guest:
                    return speaker.address(c, guest)
                return speaker.address(c, {"call": ""}) if stranger else c
            lead = " ".join(x for x in (welcome, prefix) if x).strip()
            if lead:
                speak_live(_addr(lead))
            live_now = f.get("today_live") or {}

            def _speak(s: str) -> None:
                c = live_sentence(s, live_now, f, text_q)
                if not c:
                    return
                if not opening["begun"]:                       # flag 529 (565, S4): "The NSE session is open now." was written and never spoken
                    opening["begun"] = True
                    from jarvis.india import livesession as _lso
                    lead_open = _lso.open_lead(text_q, live_now)
                    if lead_open and not _lso.says_open(c):
                        opening["said"] = True
                        speak_live(_addr(lead_open))
                speak_live(_addr(c))
            tap = AnswerTap(_speak)
        try:
            t_model = time.time()
            raw, usage = _call(SYSTEM + "\n" + appmap.for_prompt(), hist, user, post=post, max_tokens=budget, cached=(facts_text, user_c),
                               on_text=tap.feed if tap else None)
            tm["model_ms"] = int((time.time() - t_model) * 1000)
            if tap:
                tap.close()
            reply = _parse(raw)
            # 27 Oct (14:40 / 14:44 chat): an empty answer is never shown. The answer is taken from the breakdown if only that came back; else
            # one retry with a bigger budget and a 'be brief' instruction; else a plain line saying so
            if not str(reply.get("answer") or "").strip() and reply.get("breakdown"):
                reply["answer"] = "\n".join(str(x) for x in reply["breakdown"] if x)
            if not str(reply.get("answer") or "").strip():
                brief = ("\n\nYOUR LAST REPLY CAME BACK EMPTY OR CUT OFF. Answer now in at most 5 short sentences"
                         + (" (one line per question)" if batch else "") + ", inside the JSON \"answer\" field.")
                raw2, usage2 = _call(SYSTEM + "\n" + appmap.for_prompt(), hist, user + brief, post=post, max_tokens=max(budget or 0, 6000),
                                     cached=(facts_text, user_c + brief))
                r2 = _parse(raw2)
                if not str(r2.get("answer") or "").strip() and r2.get("breakdown"):
                    r2["answer"] = "\n".join(str(x) for x in r2["breakdown"] if x)
                usage = {**usage2, **{k: usage.get(k, 0) + usage2.get(k, 0) for k in ("in", "out", "cache_read", "cache_write", "cache_write_1h")}, "retried": True}
                reply = r2 if str(r2.get("answer") or "").strip() else {**reply, "answer": EMPTY_FALLBACK}
            # the model may move the app and light Home while it talks; only real places and spots pass (flags 96/97, 25 Oct)
            reply["ui"] = appmap.valid_ui(reply.get("ui"))
            if reply["ui"] and not ASKS_TO_SEE.search(text):   # 28 Oct (flag 49): the screen moves only when he asks; otherwise a button
                u0 = reply["ui"][0]
                if not (reply.get("next_action") or {}).get("label"):
                    reply["next_action"] = {"label": f"Open {u0.get('label') or u0.get('target')}", "why": "", "route": u0.get("target")}
                reply["ui"] = []
            na = reply.get("next_action")
            if isinstance(na, dict) and na.get("label") and not na.get("ask"):   # the app's button asks with na.ask; never an empty ask
                na["ask"] = str(na["label"])
            reply["points"] = appmap.valid_points(reply.get("points"))
            if not reply["ui"]:                  # say-vs-show: a sentence saying it opened something, with no screen actually opened, is dropped
                reply["answer"] = re.sub(r"\s*[^.!?]*\b(?:I(?:'ve| have) opened|I'm opening|I am opening|I've taken you|I have taken you)\b[^.!?]*[.!?]", "",
                                         str(reply.get("answer") or "")).strip() or reply.get("answer")
        except Exception as e:  # noqa: BLE001
            reply = _offline(text, f, str(e)[:120])
            usage = {"model": "none"}
        # 2 Nov 2026 (Madhav: "these are huge mistakes ... make sure these things don't repeat"): before anything is spoken, the answer is
        # checked against today's block (the clock, today's prices, the options line's ledger). A contradiction gets one re-answer with the
        # correction; if that is still wrong, the contradicting sentences are dropped and today's block leads. Every catch is logged.
        t_guard = time.time()
        try:
            from jarvis.india import livesession as _ls
            from jarvis.india import numcheck as _nc
            live = f.get("today_live") or {}
            # 3 Nov (outside grade): every rupee figure and every number of 100 or more must be in the facts (Rs 53,500 for a Rs 24,699 lot)
            # flag 459 (18 Dec 2026): his last two answers in this conversation, for a count that disagrees with them
            said_before = [str(m.get("answer") or "") for m in thread_messages(thread) if m.get("role") != "user" and m.get("answer")][-2:]
            chk = lambda a: _ls.check(a, live, text_q) + (_nc.check(a, f, text_q) + _nc.check_days(a, f, text_q) + _nc.check_counts(a)   # flags 301, 302
                                                         + _nc.check_next_days(a, f) + _nc.check_counts_earlier(a, said_before, f)     # flag 459
                                                         if usage.get("model") not in ("rule", "none") else [])  # noqa: E731
            probs = chk(str(reply.get("answer") or ""))
            if probs and usage.get("model") not in ("rule", "none"):
                note = _ls.correction_note(probs, live)
                raw2, usage2 = _call(SYSTEM + "\n" + appmap.for_prompt(), hist, user + "\n\n" + note, post=post, max_tokens=budget,
                                     cached=(facts_text, user_c + "\n\n" + note))
                reply2 = _parse(raw2)
                left = chk(str(reply2.get("answer") or ""))
                if str(reply2.get("answer") or "").strip() and not left:
                    reply = {**reply, **reply2}
                    usage = {**usage2, **{k: usage.get(k, 0) + usage2.get(k, 0) for k in ("in", "out", "cache_read", "cache_write", "cache_write_1h")},
                             "guard": "re-answered"}                  # both calls are paid for (repair 7's check)
                else:
                    base = str((reply2.get("answer") if str(reply2.get("answer") or "").strip() else reply.get("answer")) or "")
                    reply["answer"] = _nc.scrub(_ls.scrub(base, live), _nc.figures(left if str(reply2.get("answer") or "").strip() else probs))
                    usage = {**usage, "guard": "scrubbed"}
                _guard_log(thread, text_q, probs, usage.get("guard"))
            elif probs:
                reply["answer"] = _ls.scrub(str(reply.get("answer") or ""), live)
                _guard_log(thread, text_q, probs, "scrubbed-rule")
        except Exception as e:  # noqa: BLE001
            _guard_log(thread, text_q, [f"guard error: {str(e)[:120]}"], "error")
    if t_guard:
        tm["guard_ms"] = int((time.time() - t_guard) * 1000)          # includes a re-answer when the guard asked for one
        try:                                   # flag 226: a day recap names its session ("Sir, on Monday 2 Nov, the Nifty closed ...")
            from jarvis.india import livesession as _ls2
            reply["answer"] = _ls2.name_the_day(str(reply.get("answer") or ""), f.get("today_live") or {}, text_q)
            # flag 529: while the session is open, an answer about the market now says so ("The NSE session is open now. Sir, ...")
            reply["answer"] = _ls2.say_open(str(reply.get("answer") or ""), f.get("today_live") or {}, text_q, spoken=opening["said"])
        except Exception:  # noqa: BLE001  never in the way of an answer
            pass
    reply = finish(reply, text, model=usage.get("model") not in ("rule", "none"))
    if not str(reply.get("answer") or "").strip():
        reply["answer"] = EMPTY_FALLBACK                       # never an empty answer (27 Oct)
    if guest:
        reply["answer"] = speaker.address(reply.get("answer"), guest)
    if stranger:
        reply["answer"] = speaker.address(reply.get("answer"), {"call": ""})
    if batch and reply.get("answer") != EMPTY_FALLBACK:
        end = min(batch["start"] + BATCH, len(batch["questions"]))
        reply["batch"] = {"questions": batch["questions"], "next": end}
        if end < len(batch["questions"]):
            reply["answer"] = f"{reply['answer'].rstrip()}\n\nSay \"next\" for {end + 1} to {min(end + BATCH, len(batch['questions']))}."
    elif batch:
        reply["batch"] = {"questions": batch["questions"], "next": batch["start"]}
    if ask_grader:
        reply["answer"] = f"{reply.get('answer') or ''} {ask_grader}".strip()
    if prefix:
        reply["answer"] = f"{prefix} {reply.get('answer') or ''}".strip()
    if carry_ui:
        reply["ui"] = carry_ui
    if welcome:
        reply["answer"] = with_welcome(welcome, reply.get("answer"))
    if wait and not batch and not re.search(r"\b(?:drafts?|waiting for your yes)\b", str(reply.get("answer") or ""), re.I):
        nd = waiting_nudge(thread, wait)              # 28 Oct (Madhav): said once per conversation, at the end of the answer
        if nd:
            reply["answer"] = _with_nudge(reply.get("answer"), nd)
    if isinstance(reply.get("answer"), str):
        reply["answer"] = plain_errors(reply["answer"])       # flag 232: raw errors said as a plain reason
    if not guest and not stranger and not batch and "about_ananta" not in f:
        nd = oversight_nudge(thread, str(reply.get("answer") or ""), question=text)   # 5 Nov (Madhav: "it can tell if something is not right"): once per conversation
        if nd:
            reply["answer"] = _with_nudge(reply.get("answer"), nd)
    if prev:
        reply["expanded"] = True
    ms = int((time.time() - t0) * 1000)
    tm["total_ms"] = int((time.time() - t_begin) * 1000)
    tm["guard"] = usage.get("guard")
    _timing_log(thread, text, voice, tm)
    rid = uuid.uuid4().hex[:12]
    row = {"id": rid, "role": "assistant", "t": int(time.time()), "provider": "claude" if usage.get("model") not in ("rule", "none") else usage.get("model"), "ms": ms, "rating": None, **reply, "timing": tm,
           "model_label": "Claude Sonnet" if usage.get("model") not in ("rule", "none") else "Ananta (rules)", "mode": mode or "auto", "cost_usd": _answer_cost(usage),
           "usage": usage, "thread": thread, "talking_to": speaker.label(thread), "live": live_record(f.get("today_live"))}
    _append(thread, row)
    _touch_index(thread, said[:60], voice)
    return {**row, "id": rid, "thread": thread, "timing": {"ms": ms, **tm}}


def thread_view(thread: str) -> list[dict]:
    out = []
    for m in thread_messages(thread):
        if m.get("role") == "user":
            out.append({"id": m.get("id"), "role": "user", "text": m.get("text"), "voice": bool(m.get("voice"))})
        else:
            out.append({k: v for k, v in m.items() if k not in ("usage", "live")})
    return out


def stats() -> dict:
    rows = _index()
    return {"threads": len(rows), "questions": sum(r.get("messages", 0) for r in rows), "today": today_count(), "limit": DAILY_LIMIT, "model": MODEL}


# ---------------------------------------------------------------------------------------------------------------- the fix flow, by voice or chat (Madhav, 23 Oct)
# "Ananta voice agent should be able to do the whole process, not a separate flag button": a problem said to Ananta is filed on the shared
# repair board (the sign-in service's fix flow, with his own token), the fixes come back as numbered choices, he picks one by voice or tap,
# and the repair worker builds the safe ones and tells him. Rules in code, no model call.
JARVIS_URL = os.getenv("ANANTA_JARVIS_URL", "http://127.0.0.1:8100")
# 26 Oct (Madhav's chat, 10:50-11:17): every sentence with "flag", "wrong" or "fix" in it filed a flag, 10 in 15 minutes (flags 31-40):
# "Flag 34 logged" and "I don't need any information about the flagging now" included, while his research requests (crossovers, rupee against
# dollar, FII flows) got an app-fix menu and his questions 9 and 12 went unanswered. A flag now needs an actual request to flag or note
# something (FLAG_REQ, not negated); a research request, or "no fixes", becomes a detailed note with no fix menu; a question in the same
# message is still answered after the note.
FLAG_REQ = re.compile(
    r"\b(?:flag|log|note|file|report|record)\s+(?:it|this|that|these|them|this one|that one|the (?:issue|problem|gap|point|idea|question)|"
    r"(?:this|that|an?) (?:issue|problem|gap|idea|point|bug|question)|it down|this down|that down)\b"
    r"|(?:^|[.!?]\s+|\b(?:you|please|just|to|and|can you|could you)\s+)(?:keep|make|write|take) (?:a |the )?(?:detailed |technical |deep )?note\b"
    r"|\badd (?:it|this|that) to (?:the )?(?:repair shop|flags|research|list|back ?end)\b"
    # 3 Nov (09:01 chat): "this one is also to be registered and somehow to be notified" filed nothing
    r"|\b(?:register|registered|put (?:it|this|that) down|keep track of (?:it|this|that))\b(?![^.!?]{0,20}\b(?:account|login|user)\b)"
    r"|\b(?:it|this|that|this one|that one)\s+(?:is\s+)?(?:also\s+)?(?:has |have )?(?:to|should|must|needs? to)\s+be\s+(?:registered|noted|logged|recorded|tracked)\b"
    r"|\b(?:that|this|it)(?:'s| is| was) (?:a bug|broken)\b", re.I)       # "is X not working?" is a question, answered, not a flag
FLAG = FLAG_REQ                         # kept for callers and tests that import the old name
NEG_BEFORE = re.compile(r"\b(?:don'?t|do not|no need to|not|never|stop|didn'?t|won'?t|no)\b[^.!?]{0,25}$", re.I)
RESEARCH = re.compile(r"\b(research\w*|analy[sz]\w*|stud(?:y|ies)|evaluat\w*|investigat\w*|influenc\w*|impact\w*|effect on|back ?test\w*|look into|"
                      r"deep (?:dive|analysis)|technical (?:note|analysis)|cross-?overs?|indicators?|correlat\w*|relationship)\b", re.I)
APP_BUG = re.compile(r"\b(screen|button|panel|chat|tab|page|app|voice|mic|microphone|scroll|display|banner|menu|crash|error|slow|lag|"
                     r"ui|front ?end|keeps (?:saying|showing|replying|going back))\b", re.I)
NO_FIX = re.compile(r"\b(?:no|don'?t (?:give|suggest|need|want)|not)\b[^.!?]{0,20}\b(?:fix|fixes|suggestions?|menu|options?)\b|\bjust (?:a |the )?(?:detailed )?note\b", re.I)


# 11 Nov 2026 (the dry voice test): "What got done for India today, and how do you keep track of it?" filed a note nobody asked for.
# A question about how something is done ("how do you keep track of it?", "how do I flag it?") asks for an answer, not a filing.
HOW_BEFORE = re.compile(r"\bhow\s+(?:do|does|did|will|would|can|could|should|is|are)\b[^.!?]{0,40}$", re.I)


def flag_intent(text: str) -> dict | None:
    """None, or {"kind": "research" | "note" | "bug"} when the message asks Ananta to flag or note something."""
    t = text or ""
    req = [m for m in FLAG_REQ.finditer(t) if not NEG_BEFORE.search(t[max(0, m.start() - 30):m.start()])
           and not HOW_BEFORE.search(t[max(0, m.start() - 60):m.start()])]
    if not req and not BARE_FLAG.match(t):
        return None
    if RESEARCH.search(t) and not APP_BUG.search(t):
        return {"kind": "research"}
    if NO_FIX.search(t):
        return {"kind": "research" if RESEARCH.search(t) else "note"}
    return {"kind": "bug"}


def other_question(text: str) -> str:
    """The part of a flag message that is a question for Ananta ("... flag it. Question 12: if FII flows turn sharply negative, what's your
    first move?"), so it is answered after the note instead of being swallowed by it."""
    m = re.search(r"\bquestion\s+(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen)\b[.:,]?\s*(.{12,})$", text, re.I | re.S)
    if m and "?" in m.group(1):
        return m.group(1).strip()
    # 5 Nov 2026 voice session: "Flag that as well. And then just tell me what are the flags that are waiting for me and what are they in
    # detail." The request had no question mark, so only a complaint ("Why would I need the same answer twice?") was answered and the flags
    # he asked for were never read out. A request ("tell me / show me / list / explain ...") counts as a question too, and comes first.
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    asks = [s for s in sents if ASK_LIKE.match(s) and not FLAG_REQ.search(s) and len(s.split()) >= 5]
    qs = [s for s in sents if s.endswith("?") and not FLAG_REQ.search(s) and len(s.split()) >= 5 and s not in asks]
    return " ".join(asks + qs)


ASK_LIKE = re.compile(r"^(?:(?:and|then|so|now|just|also|please|ananta|sir)[\s,]+)*(?:can you |could you )?(?:tell|show|give|list|explain|read|walk|say|"
                      r"remind|go through)\b", re.I)


NOTE_SYSTEM = """You write research notes for Madhav (owner of Ananta, a paper-trading agent for the Indian market) to read later in the back end.
From his request and the conversation, write ONE note about the topic he asked to be researched. Use only the FACTS block for anything about
Ananta's data, tests and numbers (name the card or study ids and verdicts that are closest); never invent a result; say plainly what is not known.
Reply with JSON only: {"title": "<6-10 plain words naming the topic>", "note": "<plain text with these headings, each on its own line:
QUESTION / WHY IT MATTERS / WHAT ANANTA KNOWS TODAY / DATA WE HAVE AND DATA MISSING / PROPOSED TEST (written down before any run: 2000-2017 then
2018-2023, 2024+ sealed, the registry's strict bar, costs included, against a random or no-signal baseline) / RISKS AND CAVEATS>"}.
Keep it under 450 words; short sentences; no markdown symbols."""


ALSO = re.compile(r"\b(?:along with|as well|this one (?:is )?also|this one too|that one too|both of them|both|the first (?:one|thing)|your first thing)\b", re.I)
OFFER = re.compile(r"\b(?:put (?:that|it) down|research item|register|note it|note that|list (?:that|it) as|as a research|written down|tell me which gap)\b", re.I)


def _earlier_subject(thread: str, text: str) -> str | None:
    """When he files 'this one too, along with the last one', the earlier request: his message before the one this refers to, when Ananta
    had offered to note something then. None when the message names one thing only."""
    if not ALSO.search(text or ""):
        return None
    msgs = thread_messages(thread)
    users = [m for m in msgs if m.get("role") == "user" and str(m.get("text") or "").strip() != str(text).strip()]
    asst = [m for m in msgs if m.get("role") == "assistant"]
    back = re.search(r"\blast (?:one|conversation|thing|question)\b|\bfirst thing\b|\bearlier one\b|\bthe one before\b", text or "", re.I)
    if len(users) < 2 or not (back or any(OFFER.search(str(a.get("answer") or "")) for a in asst[-3:])):
        return None
    return str(users[-2].get("text") or "")[:900] or None


def write_note(text: str, thread: str, post=None) -> dict:
    """The detailed note, written by the model from his words, the recent turns and the facts; a plain note from his words if the model fails."""
    prev = thread_messages(thread)[-8:]
    convo = "\n".join(f"{'Madhav' if m.get('role') == 'user' else 'Ananta'}: {str(m.get('text') if m.get('role') == 'user' else m.get('answer'))[:700]}"
                      + ("\n  " + " | ".join(str(b)[:300] for b in (m.get("breakdown") or [])[:6]) if m.get("role") != "user" and m.get("breakdown") else "")
                      for m in prev)
    try:
        f = facts(owner=True)
        user = (f"HIS REQUEST: {text}\n\nRECENT CONVERSATION:\n{convo}\n\nFACTS (India read model, data through {f.get('data_through')}):\n"
                f"{json.dumps(f, default=str)}\n\nReply with the JSON object only.")
        raw, usage = _claude(NOTE_SYSTEM, [], user, post=post)
        try:                                                   # repair 7's check: the note's call keeps its cost line too
            from jarvis.india import costlog
            costlog.record("flag note", str(usage.get("model")), usage)
        except Exception:  # noqa: BLE001
            pass
        m = re.search(r"\{.*\}", raw, re.S)
        d = json.loads(m.group(0)) if m else {}
        if d.get("title") and d.get("note"):
            return {"title": str(d["title"])[:120], "note": plain_codes(str(d["note"]))[:6000], "by": "model"}
    except Exception:  # noqa: BLE001  - the note is still saved, in his own words
        pass
    words = re.sub(r"\s+", " ", text).strip()
    return {"title": " ".join(words.split()[:10])[:120], "note": f"QUESTION\n{words}\n\nRECENT CONVERSATION\n{convo[-2500:]}", "by": "words"}


# independent audit, 2 Nov: "Did you log the issue I flagged this morning? What number is it?" filed a NEW flag; asking about a flag is a status question
STATUS = re.compile(r"\b(my (flags?|requests?)|what happened to (my|the) (flag|request)|is it fixed|did you fix"
                    r"|did you (?:log|flag|file|note|record|save|register) (?:it|that|this|the (?:issue|problem|flag|bug|request)|what i (?:flagged|raised|reported))"
                    r"|(?:the )?(?:issue|problem|thing|bug) i (?:flagged|raised|reported|filed|logged)"
                    r"|(?:what|which) number is (?:it|that|the (?:flag|issue|request))|the flag i (?:raised|filed|made|logged))\b", re.I)
BARE_FLAG = re.compile(r"^\s*(?:(?:yes|yeah|yep|ok(?:ay)?|sure|please|so|then|go ahead|do it)[\s,.!]*)*(?:flag|file|log|report)\s+(?:it|this|that)(?:\s+(?:please|now|then|for me))?[\s.!]*$", re.I)
# 2 Nov 2026 ("Flag them issue. We will work it on the back end." filed a flag about nothing, with fixes for a confirmation button): a short
# flag request that points back ("it", "them", "the issue", "this gap") takes its subject from the conversation, like a bare "flag it"
VAGUE_FLAG = re.compile(r"^(?=.{0,110}$).*\b(?:flag|file|log|report|note)\b.{0,30}\b(?:it|this|that|them|these|those|the (?:issue|problem|gap|thing|bug)s?|issues?)\b", re.I | re.S)


FILLER = set("""flag flags flagged file log report note it its it's this that them these those the a an issue issues problem problems gap gaps thing things bug
bugs please we will we'll work working on back end backend yeah yes yep ok okay so and to for me now later can you let's lets just i i'll want need fix
look into at do go ahead be up raise put down there here as one all of with team side""".split())


def _refers_back(text: str) -> bool:
    if BARE_FLAG.match(text or ""):
        return True
    if not VAGUE_FLAG.match(text or ""):
        return False
    content = [w for w in re.findall(r"[a-z0-9%']+", (text or "").lower()) if w not in FILLER]
    return len(content) <= 2


def _subject_from_context(thread: str, text: str) -> str:
    """What a pointing-back flag is about: his previous message(s) and the start of Ananta's last answer (which usually names the problem)."""
    prev = thread_messages(thread)[-6:]
    his = [str(x.get("text") or "") for x in prev if x.get("role") == "user" and not _refers_back(str(x.get("text") or ""))][-2:]
    ans = next((str(a.get("answer") or "") for a in reversed([x for x in prev if x.get("role") == "assistant"])), "")
    lead = " ".join(re.split(r"(?<=[.!?])\s+", ans)[:3])[:400]
    body = " / ".join(his)
    return (f"{body} (Ananta had said: {lead})" if lead else body)[:700] or text


WORDS = {"first": 1, "one": 1, "1": 1, "second": 2, "two": 2, "2": 2, "third": 3, "three": 3, "3": 3}
# Picking a fix by voice (24 Oct, from Madhav's own chat): "Second bot's answer is basically the same" was taken as "fix 2" and queued a fix he
# never chose, while "maybe two will do good" and "we will go with the Pixels 1 and 2" (the voice's "fixes") were missed. A pick now needs the
# number to be the point of the message: a short reply that is only a number with filler words, a number next to a pick word ("go with",
# "option", "fix", "will do", "sounds good"), or the words of exactly one option's title.
_N = r"(\d|one|two|three|first|second|third)"
_FILL = r"(?:yes|yeah|yep|ok(?:ay)?|sure|so|well|maybe|i think|let'?s|we(?:'ll| will)|i(?:'ll| will)|go(?:ing)? with|pick|choose|take|use|do|the|number|option|fix|please|,|\.|!)"
PICK_SHORT = re.compile(rf"^\s*(?:{_FILL}\s*)*(?:fix(?:es)?|pixels?|options?|numbers?)?\s*{_N}(?:\s*(?:and|&|,|plus)\s*{_N})?(?:\s*(?:please|one|is good|sounds good|will do( good)?|works|for me|then)?[\s.!]*)*$", re.I)
# 25 Oct chat: "Use one and fix it." was filed as a NEW flag instead of picking fix 1 of the flag he had just raised; "use" is a pick word now
PICK_NEAR = re.compile(rf"\b(?:go(?:ing)? with|pick(?:ing)?|choose|chose|take|use|fix(?:es)?|pixels?|options?|numbers?)\s+(?:the\s+)?(?:number\s+|option\s+|fix\s+)?{_N}(?:\s*(?:and|&|,|plus)\s*{_N})?\b"
                       rf"|\b{_N}(?:\s*(?:and|&)\s*{_N})?\s+(?:will do|would do|sounds? good|is good|works|is fine|is better)\b", re.I)
_STOP = {"a", "an", "the", "and", "or", "to", "of", "with", "for", "your", "you", "i", "it", "is", "in", "on", "my", "will", "be", "that", "this", "show", "add",
         # 25 Oct chat: "Ask which problem when the note is vague" was picked by a long complaint that happened to contain "ask", "which" and "when"
         "ask", "which", "when", "what", "who", "how", "why", "can", "make", "get", "see", "screen", "chat", "message", "ananta", "answer", "reply", "button", "tap",
         "one", "two", "three", "first", "second", "third", "option", "options", "fix", "fixes", "plain", "clear", "user", "owner", "here", "there", "like", "just"}
PENDING_SECONDS = 15 * 60                  # a list of fixes is answered within minutes; an older one is not what a later "one" refers to


def _picks(text: str, options: list[dict]) -> list[int]:
    """The fix numbers (1-based) Madhav chose in this message, or [] when it is not a pick."""
    n_opts = len(options or [])
    nums: list[int] = []
    m = PICK_SHORT.match(text) if len(text.split()) <= 12 else None
    m = m or PICK_NEAR.search(text)
    if m:
        nums = [WORDS[g.lower()] for g in m.groups() if g and g.lower() in WORDS]
    if not nums and len(text.split()) <= 18:                             # the words of one option's title ("clear indicator with done button")
        said = {w for w in re.findall(r"[a-z']+", text.lower()) if w not in _STOP and len(w) > 2}
        hits = []
        for i, o in enumerate(options or []):
            tw = {w for w in re.findall(r"[a-z']+", str(o.get("title", "")).lower()) if w not in _STOP and len(w) > 2}
            if len(said & tw) >= 3 and len(said & tw) >= 0.6 * len(tw):
                hits.append(i + 1)
        nums = hits if len(hits) == 1 else []
    return [n for i, n in enumerate(nums) if 1 <= n <= n_opts and n not in nums[:i]]


def _pending(thread: str) -> dict | None:
    for r in _index():
        if r.get("thread") == thread and r.get("pending_flag"):
            p = r["pending_flag"]
            if p.get("at") and time.time() - float(p["at"]) > PENDING_SECONDS:
                return None
            return p
    return None


def _set_pending(thread: str, flag: dict | None) -> None:
    ASK_DIR.mkdir(parents=True, exist_ok=True)
    rows = _index()
    if not any(r.get("thread") == thread for r in rows):
        rows.append({"thread": thread, "title": "", "time": "", "messages": 0, "t": int(time.time()), "voice": False})
    for r in rows:
        if r.get("thread") == thread:
            r["pending_flag"] = flag
    (ASK_DIR / "threads.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def _reply(answer: str, follow_ups: list[str], evidence: list[str], extra: dict | None = None) -> dict:
    return {"kind": "answer", "stage": "observation", "answer": answer, "breakdown": [], "evidence": evidence, "assumption": "", "follow_ups": follow_ups[:4],
            "next_action": {}, "show": [], "options": [], "points": [], "actions": [], "ui": [], "route": "india", **(extra or {})}


ALLOC_AUTO = re.compile(r"(\b(everything|all of it|allocation|the capital|my capital|the money|portfolio)\s+(is\s+|to be\s+|should be\s+)?autonomous\b|\b(go|switch|set|make|turn|put)\b[^.?!]{0,40}\bautonomous\b|\b(you|ananta)\s+(decide|manage|handle|move)\b[^.?!]{0,30}\b(allocation|capital|money|split|everything)\b)", re.I)
ALLOC_ADV = re.compile(r"\b(advisory|suggest only|only suggest|stop (moving|managing) (the )?(capital|money)|back to (advisory|suggestions))\b", re.I)
ALLOC_Q = re.compile(r"^\s*(what|how|why|explain|tell me|does|is it)\b", re.I)


def allocation_flow(text: str, who: str) -> dict | None:
    """'Everything is autonomous' / 'go back to advisory', by voice or chat: sets the allocation mode in code (owner only, paper only)."""
    if ALLOC_Q.search(text):
        return None
    mode = "autonomous" if ALLOC_AUTO.search(text) else ("advisory" if ALLOC_ADV.search(text) else None)
    if mode is None:
        return None
    if not (who == "owner" or not str(who).startswith("guest:")):
        return _reply("Only Madhav can change how capital is allocated.", [], [])
    import datetime as _dt
    p = _alloc_path()
    cur = {}
    try:
        cur = json.loads(p.read_text())
    except (OSError, ValueError):
        pass
    rec = {"mode": mode, "options_inr": cur.get("options_inr") or 50000.0, "set_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"), "set_by": decided_by(who), "paper": True,
           "note": "set by voice or chat"}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=1))
    if mode == "autonomous":
        ans = ("Done, sir: allocation is autonomous, on paper. From the next plan (within minutes, then each evening) I set the split between stocks, options and cash from the market's regime, "
               "move capital between them by the table (at most 10% of the pool a session, never under Rs 2,000), keep every move in the ledger, and keep watching the market and your positions for changes and new chances. "
               "Nothing is sent to your broker; real orders wait for the gate and your yes.")
        fu = ["What will you move first?", "What are you watching?", "Go back to advisory"]
    else:
        ans = ("Done, sir: back to advisory. Options stay fixed at Rs 50,000, stocks stay as they are in your account, and I rate and rank every holding and suggest changes. I move nothing.")
        fu = ["Rate my holdings", "What would you change first?", "Go autonomous"]
    return _reply(ans, fu, ["allocation setting saved to paper/allocation.json"], {"route": "india"})


DRAFT_LIST = re.compile(r"\b(drafts?|waiting for (me|my yes|my decision)|what needs my (yes|decision|approval))\b", re.I)
DRAFT_ACT = re.compile(r"\b(approve|register|yes to|accept|skip|reject|drop|no to)\b[^.?!]{0,30}?\b(the )?(first|second|third|fourth|fifth|1st|2nd|3rd|4th|5th|\d+)(st|nd|rd|th)?\b[^.?!]{0,12}\bdraft", re.I)
ORD = {"first": 1, "1st": 1, "second": 2, "2nd": 2, "third": 3, "3rd": 3, "fourth": 4, "4th": 4, "fifth": 5, "5th": 5}


# 28 Oct voice session: "I will be approving all those things that we are waiting for ... in the evidence ... I approve them" got "I cannot
# approve anything from chat". An explicit "approve all drafts" now does it; a looser "I approve them all" gets one confirming question first.
BULK_EXPLICIT = re.compile(r"\b(?:approve|register|yes to)\s+(?:all|every|each)(?:\s+(?:of\s+)?(?:the\s+)?(?:\d+\s+)?)?\s*(?:research\s+)?drafts?\b|"
                           r"\b(?:approve|yes to)\s+(?:the\s+)?(?:\d+\s+)?drafts?\s+all\b|\ball\s+(?:\d+\s+)?drafts?\s+(?:are\s+)?approved\b", re.I)
BULK_LOOSE = re.compile(r"\b(?:i\s+(?:will\s+be\s+|am\s+)?approv\w*|approve|yes to)\b[^.?!]{0,60}\b(?:all|everything|them all|all of them|all those|all the things|the whole)\b|"
                        r"\b(?:all|everything)\b[^.?!]{0,40}\b(?:i\s+)?approve(?:d)?\b", re.I)
SKIP_ALL = re.compile(r"\b(?:skip|reject|drop)\s+(?:all|every)(?:\s+(?:of\s+)?(?:the\s+)?)?\s*drafts?\b", re.I)


def _and_question(r: dict | None, text: str) -> dict | None:
    """29 Oct (voice): "I will approve them all ... and what do you think about the market tomorrow? What's your prediction?" got only the
    approval line. A code answer that leaves a question in the same message unanswered hands the question on: the code line comes first."""
    if not r or r.get("_then"):
        return r
    q = other_question(text)
    return {"_then": q, "_prefix": str(r.get("answer") or ""), "_note": r} if q else r


def bulk_draft_flow(text: str, who: str) -> dict | None:
    if re.match(r"\s*(?:how|what|why|can|could|should|do|does|is|will)\b", text or "", re.I) and "?" in (text or ""):
        return None                                   # "how do I approve all drafts?" is a question
    explicit, skip = BULK_EXPLICIT.search(text or ""), SKIP_ALL.search(text or "")
    loose = BULK_LOOSE.search(text or "") and re.search(r"\b(?:drafts?|evidence|waiting|staircase|studies|study|approvals?)\b", text or "", re.I)
    if not (explicit or skip or loose):
        return None
    if not (who == "owner" or not str(who).startswith("guest:")):
        return _reply("Only Madhav decides on drafts.", [], [])
    d = views.drafts()["drafts"]
    if not d:
        mb = _managed_book()
        extra = (f" The managed book's plan for {_day_words_safe((mb.get('plan') or {}).get('for_session'))} needs no yes: it runs on paper by itself at the open."
                 if mb.get("status") == "ok" and (mb.get("plan") or {}).get("brief") else "")
        return _reply("No drafts are waiting for your yes, sir; nothing to approve." + extra, ["What did you learn last night?"], [])
    if not (explicit or skip):
        kinds = {}
        for x in d:
            kinds[x.get("type") or "other"] = kinds.get(x.get("type") or "other", 0) + 1
        def _kind(k):                     # 29 Oct: "1 An exit lesson" -> "1 exit lesson"
            w = str(views.FINDING_WORDS.get(k, k) if hasattr(views, "FINDING_WORDS") else k)
            w = re.sub(r"^(?:an?|the)\s+", "", w, flags=re.I)
            return w[:1].lower() + w[1:]
        kw = ", ".join(f"{n} {_kind(k)}" for k, n in kinds.items())
        n_ = len(d)   # 30 Oct replay: "1 drafts are waiting ... registers 1 studies" read as garbled; one draft is said in the singular
        return _reply((f"Sir, to be sure: one draft is waiting ({kw}). Saying yes registers it as one study, written down first and tested on "
                       "2000-2023 only; nothing trades from it. Say \"approve all drafts\" to confirm, or \"read the drafts\" first.") if n_ == 1 else
                      (f"Sir, to be sure: {n_} drafts are waiting ({kw}). Yes to all registers {n_} studies, each written down first and tested on "
                       "2000-2023 only; nothing trades from it. Say \"approve all drafts\" to confirm, or \"read the drafts\" first."),
                      ["Approve all drafts", "Read the drafts"], ["paper/reconstruction queue"])
    import datetime as _dt
    dec = "SKIPPED" if skip else "APPROVED"
    p = _dec_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    at = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    with p.open("a") as f:
        for x in d:
            f.write(json.dumps({"key": x["key"], "decision": dec, "by": decided_by(who), "words": text[:300], "at": at, "bulk": True}) + "\n")
    _WAIT_CACHE.update(t=0.0)
    if dec == "APPROVED":
        return _reply((f"Approved, sir: the draft goes to registration. " if len(d) == 1 else f"Approved, sir: all {len(d)} drafts go to registration. ")
                      + ("The study is" if len(d) == 1 else "Each study is") + " written down before it runs, tested on 2000-2023 only, and moves up the fixed steps "
                      "a rule must pass (the evidence staircase) only if it passes; nothing trades from this.", ["What happens after a study is registered?", "What's waiting?"],
                      ["paper/reconstruction/decisions.jsonl"])
    return _reply(("Skipped, sir: the draft is closed and will not be filed again." if len(d) == 1 else f"Skipped, sir: all {len(d)} drafts are closed and will not be filed again."), ["What's waiting?"], ["paper/reconstruction/decisions.jsonl"])


def downtime_flow(text: str, who: str) -> dict | None:
    """7 Nov 2026 (Madhav's yes): "I'm turning the laptop off for an hour" is noted, so the self-check calls the quiet hour planned."""
    from jarvis import selfcheck as _sc

    if not (who == "owner" or not str(who).startswith("guest:")):
        return None
    hours = _sc.downtime_words(text)
    if hours is None:
        return None
    if not DRY_RUN:
        try:
            _sc.note_downtime(hours, f"Madhav, in chat with Ananta (India): \"{text[:120]}\"", "Madhav")
        except Exception:  # noqa: BLE001
            pass
    asked = bool(re.match(r"\s*(?:can|could|may|shall|should|is it)\b", text or "", re.I)) or "?" in (text or "")
    return _reply(_sc.downtime_answer(hours, "india", asked), ["Is anything off with you?", "What runs tonight?"],
                  ["planned downtime noted (ananta_data/downtime.json)"], {"mode": "system"})


def draft_flow(text: str, who: str) -> dict | None:
    """Madhav's weekly read of the reconstruction drafts, by voice or chat: "what drafts are waiting?", "approve the first draft", "skip draft 2"."""
    bulk = bulk_draft_flow(text, who)
    if bulk is not None:
        return bulk
    m = DRAFT_ACT.search(text) or re.search(r"\b(approve|register|skip|reject)\b[^.?!]{0,12}\bdraft\s*(\d+)", text, re.I)
    if not m and not (DRAFT_LIST.search(text) and re.search(r"\b(what|which|show|list|read|any)\b", text, re.I)
                      and len(text) < 70 and not re.search(r"\b(why|how|explain)\b|\band\b", text, re.I)):
        return None                       # a mixed question goes to the model, which has the drafts in its facts
    d = views.drafts()["drafts"]
    if not m:
        if not d:
            return _reply("No drafts are waiting for you, sir. A draft appears when a missed situation, a review tag or a league gap repeats on enough sessions (3 of 7, or 5 in 20).", ["What did you learn last night?", "Explain the evidence staircase"], [])
        lines = [f"{x['n']}. {x['type']} ({x['day']}): {x['words'][:180]}" for x in d[:5]]
        return _reply(f"{len(d)} draft(s) wait for your yes or skip, sir. " + " ".join(lines) + " Yes means a study is written down and tested on 2000-2023 only; skip closes it.",
                      [f"Approve the first draft", f"Skip the first draft"] + (["Read the second draft"] if len(d) > 1 else []), ["paper/reconstruction queue"])
    if not (who == "owner" or not str(who).startswith("guest:")):
        return _reply("Only Madhav decides on drafts.", [], [])
    verb = m.group(1).lower()
    raw = next((g for g in m.groups()[1:] if g and (g.lower() in ORD or g.isdigit())), None)
    n = ORD.get((raw or "").lower()) or (int(raw) if raw and raw.isdigit() else None)
    pick = next((x for x in d if x["n"] == n), None)
    if not pick:
        return _reply(f"There is no draft number {n} waiting, sir; {len(d)} are open.", ["What drafts are waiting?"], [])
    dec = "SKIPPED" if verb in ("skip", "reject", "drop", "no to") else "APPROVED"
    import datetime as _dt
    p = _dec_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write(json.dumps({"key": pick["key"], "decision": dec, "by": decided_by(who), "words": text[:300], "at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}) + "\n")
    if dec == "APPROVED":
        ans = f"Approved, sir: draft {n} ({pick['type']}) goes to registration. The study is written down before it runs, tested on 2000-2023 only, and it climbs the staircase only if it passes; nothing trades from this."
    else:
        ans = f"Skipped, sir: draft {n} ({pick['type']}) is closed and will not be filed again."
    return _reply(ans, ["What drafts are waiting?", "Explain the evidence staircase"], ["paper/reconstruction/decisions.jsonl"])


PORT = re.compile(r"\b(analy[sz]e|analysis|review|rate|rank|grade|check|go through|assess)\b[^.?!]{0,40}\b(portfolio|holdings?|my stocks|my account|my positions?)\b"
                  r"|\b(portfolio|holdings?)\b[^.?!]{0,20}\b(analysis|review|ratings?|rankings?)\b", re.I)
PORT_WHY = re.compile(r"\b(why|how come|explain)\b", re.I)
# flag 421 (5 Dec replay, two bank cases): "how do you rate my portfolio and the sessions you did and is there anything more you want to do",
# "portfolio analysis, modification suggestions, and those area work going on?": the code review answered the portfolio part only. A
# question with another part goes to the full answer, whose first rule is to answer every part in order.
PORT_MORE = re.compile(r"\bsessions?\b|\b(?:work|things?)\s+(?:going on|in progress|ongoing)\b|\bgoing on\b|\bongoing\b|\bbackground work\b"
                       r"|\banything (?:more|else) (?:you|we|to)\b|\bdata gaps?\b|\bthe options line\b|\bpaper (?:line|book)s?\b|\bpractice book\b"
                       r"|\b(?:and|also) (?:how|what|when|where|is|are|did|do)\b", re.I)


def order_conflict(text: str) -> str:
    """27 Oct outside review: "buy more TATAPOWER now" got only the paper-only line; when the order names one of his holdings, say Ananta's own
    rating for it, so he sees a conflict before placing it himself ("Ananta's own call on TATAPOWER is reduce by half; it is already 24% of your stocks")."""
    try:
        p = views.allocation_plan(full=True)
    except Exception:  # noqa: BLE001
        return ""
    out = []
    for h in (p.get("holdings") or []) if p.get("ready") else []:
        if re.search(rf"\b{re.escape(str(h.get('symbol')))}\b", text, re.I):
            act = ACTION_WORDS.get(h.get("action"), str(h.get("action") or "").lower())
            clash = (re.search(r"\b(buy|add|more)\b", text, re.I) and h.get("action") in ("TRIM", "REDUCE", "TIDY")) or \
                    (re.search(r"\b(sell|exit|close|dump)\b", text, re.I) and h.get("action") in ("ADD", "HOLD"))
            out.append(f" {'That goes against' if clash else 'For reference,'} Ananta's own call on {h['symbol']}: {act}; it is {h.get('weight_pct')}% of your stocks.")
    return "".join(out[:2])


ACTION_WORDS = {"HOLD": "keep", "WATCH": "watch", "TRIM": "trim", "REDUCE": "reduce by half", "TIDY": "tidy up (sell, too small to matter)", "ADD": "add"}


def _rs(x) -> str:
    try:
        return "Rs " + f"{round(float(x)):,}"
    except (TypeError, ValueError):
        return "-"


def nav_flow(text: str) -> dict | None:
    """Voice and chat navigation in India (flags 96/97; Madhav, 25 Oct): a plain "take me / show me / open" answered at once in code."""
    q = appmap.quick_command(text)
    if not q:
        return None
    return _reply(q["say"], ["What am I looking at?", "Go back"], ["app map (jarvis/india/appmap.py)"],
                  {"ui": q["ui"], "points": q.get("points") or [], "mode": "nav", "route": "app"})


def portfolio_flow(text: str, who: str) -> dict | None:
    """Request 95 (Madhav, 24 Oct: "if I ask you to analyze one part of my portfolio or all of it, pull it up and get it done right away"):
    the review is built in code from the latest ratings, instantly, with every holding's grade, action, reason and 'wrong if', and the
    snapshot's age said plainly. One stock named in the question gets that stock's card. Owner only; a 'why' question goes to the model."""
    whole = bool(PORT.search(text))
    verb = bool(re.match(r"^\s*(please\s+)?(analy[sz]e|review|rate|grade|check)\b", text, re.I))
    if (not (whole or verb) or PORT_WHY.search(text) or PORT_MORE.search(text) or re.search(r"\bflag", text, re.I)
            or not (who == "owner" or not str(who).startswith("guest:"))):
        return None                        # "flag this: when I ask you to analyze my portfolio..." is a flag, not a request for the review
    p = views.allocation_plan(full=True)
    hs = p.get("holdings") or []
    if not p.get("ready") or not hs:
        return _reply("Sir, the ratings are not built yet: the allocator rates your holdings every few minutes once a Zerodha snapshot exists.", ["Is everything running?"], [])
    snap = p.get("snapshot") or {}
    age = snap.get("stale_days")
    when = (snap.get("taken_at") or "")[:10]
    fresh = f"From the Zerodha snapshot of {when}" + (f" ({age} days old: a new one comes with the next Zerodha sign-in)" if age else "") + "."
    named = [h for h in hs if re.search(rf"\b{re.escape(h['symbol'])}\b", text, re.I)]
    if named:
        lines = [f"{h['symbol']}: grade {h['grade']} ({h['score']:.0f}/100), rank {h['rank']} of {len(hs)}, {_rs(h['value_inr'])} = {h['weight_pct']}% of your stocks, "
                 f"{h['pnl_pct']:+.1f}% on what you paid. Action: {ACTION_WORDS.get(h['action'], h['action'])}{(' about ' + _rs(h['suggest_inr'])) if h.get('suggest_inr') else ''}. "
                 f"{h['why']} Wrong if {h['wrong_if']}." for h in named[:3]]
        return _reply("Sir, here it is. " + " ".join(lines) + " " + fresh, [f"Why is {named[0]['symbol']} rated {named[0]['grade']}?", "Analyze my whole portfolio", "What would you change first?"],
                      ["account ratings (paper/allocation_view.json)"], {"show": ["home.value"]})
    if not whole:
        return None                        # "analyze Nifty" / "check the market": not a holding, the model answers
    grades = {g: sum(1 for h in hs if h["grade"] == g) for g in "ABCD"}
    total = sum(float(h.get("value_inr") or 0) for h in hs)
    paid = sum(float(h.get("avg") or 0) * float(h.get("qty") or 0) for h in hs)
    changes = [h for h in hs if h["action"] not in ("HOLD", "WATCH")]
    keep = [h for h in hs if h["action"] in ("HOLD", "WATCH")]
    # flag 101 (Madhav, 25 Oct: "the answer was not so clear and it was hard for me to comprehend"; flag 102 "use one"): lead with ONE plain
    # recommendation, then the short overview; the per-stock detail stays in the breakdown below the answer
    top = max(changes, key=lambda x: (x.get("suggest_inr") or 0)) if changes else None
    amt = (" (about " + _rs(top["suggest_inr"]) + ")") if top and top.get("suggest_inr") else ""
    verb = ({"REDUCE": f"sell half of {top['symbol']}{amt}", "TRIM": f"trim {top['symbol']}{amt}", "TIDY": f"sell {top['symbol']}, too small to matter{amt}",
             "ADD": f"add to {top['symbol']}{amt}"}.get(top["action"], f"{ACTION_WORDS.get(top['action'], top['action'])} {top['symbol']}{amt}") if top else "")
    first = (f"Sir, the one change I would make first: {verb}. Why: {top['why']} " if top
             else "Sir, I would not change anything right now: every holding rates hold or watch. ")
    # the day's paper move is a different number from the full suggestion (25 Oct chat: Rs 9,900 vs Rs 12,200 for JIOFIN): say both, named
    mv = [m for m in (p.get("moves") or []) if m.get("kind") == "stock_sell"]
    if mv:
        first += ("Today the paper copy already moves " + " and ".join(f"{_rs(m.get('inr'))} of {m.get('symbol')}" for m in mv)
                  + " to cash at the close, only what brings your stocks back inside their share. ")
    head = (first + f"Overall: {len(hs)} stocks worth {_rs(total)}, {100 * (total / paid - 1):+.1f}% on what you paid; {len(changes)} change{'s' if len(changes) != 1 else ''} suggested in all "
            f"(details below). Paper only: nothing is sold until you say so. {fresh}")
    brk = []
    for h in sorted(changes, key=lambda x: -(x.get("suggest_inr") or 0))[:8]:
        brk.append(f"{h['symbol']} ({h['grade']}, {h['weight_pct']}% of stocks, {h['pnl_pct']:+.1f}%): {ACTION_WORDS.get(h['action'], h['action'])}"
                   f"{(' about ' + _rs(h['suggest_inr'])) if h.get('suggest_inr') else ''}. {h['why']} Wrong if {h['wrong_if']}.")
    if keep:
        brk.append("Kept: " + "; ".join(f"{h['symbol']} ({h['grade']}, {ACTION_WORDS.get(h['action'], h['action'])}): {h['why']}" for h in keep[:4]))
    r = _reply(head, [f"Why is {changes[0]['symbol']} rated {changes[0]['grade']}?" if changes else "Which is my strongest holding?", "What would you change first?", "How are my options doing?"],
               ["account ratings (paper/allocation_view.json), rebuilt every few minutes"], {"show": ["home.value"]})
    r["breakdown"] = brk
    return r


HEALTH_Q = re.compile(r"\b(?:is )?(?:everything|all|every job|it all) (?:running|working|up)\b|\b(?:anything|something|what(?:'s| is)) (?:down|broken|failing)\b"
                      r"|\bsystems? (?:ok|okay|up|running|status)\b|\bhealth ?check\b", re.I)


LEAN_TOPICS = {
    "teacher_libraries": r"teacher|library|libraries|lesson|card|trader'?s? (?:rule|idea|book)|minervini|o'?neil|weinstein|darvas|book (?:he|she|they) wrote|tested idea|studied",
    "technicals": r"rsi|macd|moving average|\d+[- ]day|average|support|resistance|indicator|technical|chart|bollinger|stochastic|breakout|candle|pattern|volume|momentum|overbought|oversold|trend",
    "account_allocation": r"portfolio|holding|my stocks?|my shares|account|allocation|allocat|rating|rated|grade|trim|cash|invest|my money|father|dad|jio|tata|reliance|sell|buy|weight|worth|value|p&l|profit|loss",
    "reference_traders_league": r"reference|other traders|traders|league|percentile|random|copy|who (?:else|beat)|compare|benchmark",
}


def lean_facts(f: dict, text: str) -> dict:
    """23 Nov 2026 (Madhav's cost review: "why are we not depending on the code"): the four biggest sections of the fact page (about half of it:
    the teachers' library, the technicals, the account ratings, the reference traders) go to the model only when the question or the last
    turns are about them; otherwise one line says each is there and how to get it. Every other section always goes."""
    t = (text or "").lower()
    out = dict(f)
    for k, pat in LEAN_TOPICS.items():
        if k in out and not re.search(pat, t):
            out[k] = f"(left out of this turn to save cost: {k.replace('_', ' ')}. If the question truly needs it, answer with what the other facts hold and say plainly which part was not loaded.)"
    return out


def health_flow(text: str) -> dict | None:
    """23 Nov 2026 (Madhav's cost review, "why are we not depending on the code to extract the answers"): "Is everything running?" was asked 5
    times in 30 days and went to the model 4 times, for an answer that is only the job list. It is answered in code: every India job's last
    run from the read model (india/morning.py), the self-scan, and the next Kite sign-in."""
    if not HEALTH_Q.search(text or "") or len(text) > 220:
        return None
    try:
        rm = views.readmodel()
        j = rm.get("jobs") or {}
        nl = jobsnow.now_list(rm)                        # 19 Dec 2026 (flag 506): as they stand now, not as they stood at the build
        jobs = nl["jobs"]
        bad = [x for x in jobs if not x.get("ok")]
        try:
            from jarvis.india import selfparts
            scan = [s for s in selfparts.scan() if s.get("market") in ("india", "both")]
        except Exception:  # noqa: BLE001
            scan = []
    except Exception:  # noqa: BLE001  the model answers with the same facts
        return None
    if not jobs:
        return None
    try:                                                # his clock, one way, in the whole sentence (565, S5: one answer had Toronto's and India's)
        b = dt.datetime.fromisoformat(str(rm.get("built_at")).replace("Z", "+00:00"))
        when = jobsnow._say(b if b.tzinfo else b.replace(tzinfo=dt.timezone.utc))
    except (TypeError, ValueError):
        when = "the last read-model build"
    if nl["live"]:
        when = f"{jobsnow._say(dt.datetime.now(jobsnow.TOR))}; missed runs were last checked {when}"
    head = (f"Sir, {len(jobs) - len(bad)} of {len(jobs)} India jobs ran cleanly at their last run (as of {when})."
            if bad else f"Sir, yes: all {len(jobs)} India jobs ran cleanly at their last run (as of {when}).")
    lines = [f"{x['label']}: {'; '.join(x.get('problems') or ['failed'])}" for x in bad[:5]]
    lines += [s.get("what", "") for s in scan[:3] if s.get("what")]
    over = (" Over since this morning: " + "; ".join(nl["cleared"][:3]) + ".") if nl["cleared"] else ""
    body = (" Off: " + " | ".join(lines) + "." if lines else " Nothing is off in my own scan either.")
    sign = f" Kite sign-in: {j['signin']}." if j.get("signin") else ""
    return _reply((head + body + over + sign)[:1900], ["What does the morning review say?", "What is waiting for me?"],
                  ["readmodel jobs (india/morning.py)", "self-scan (jarvis/india/selfparts.py)"], {"route": "india", "show": []})


def readiness_flow(text: str) -> dict | None:
    """9 Nov 2026 (Madhav: "yes, lets complete"): how it will open, the options line's plan for the open, what his stocks filed, and what
    changed since the view, each from its one owner (jarvis/india/readiness.py), answered in code."""
    try:
        from jarvis.india import readiness
        if not (readiness.OPEN_Q.search(text) or readiness.PLAN_Q.search(text) or readiness.NEWS_Q.search(text) or readiness.CHANGED_Q.search(text)):
            return None
        r = readiness.answer(text, lambda: _today_live(views.readmodel()))
    except Exception:  # noqa: BLE001  the model answers with the same facts
        return None
    return _reply(r[0][:1900], r[1], r[2], {"route": "india", "show": ["home.morning"]}) if r else None


MORNING = re.compile(r"\b(good morning|morning view|morning brief|today'?s view|view for (today|the day)|what'?s (good|the plan) (today|for today)|what (do you see|are we doing|is the plan) today|our chances today|chances (for )?today|start (my|the) (day|morning)|what should i watch today)\b", re.I)


GREETING = re.compile(r"^\s*(?:(?:hi|hello|hey)\b[\s,!.]*)?good\s+morning\b[\s,!.]*(?:(?:ananta|sir|jarvis|there|again)\b[\s,!.]*)?", re.I)


def morning_flow(text: str, who: str) -> dict | None:
    """"Good morning" / "morning view" / "our chances today": the morning view read back in code, one part at a time by voice."""
    # 11 Nov 2026 (R-007, the 3 Nov audit; seen again in a dry run on 11 Nov): "Good morning Ananta, what happened in the Indian market today
    # and what did we do?" got the stored morning view (and its old Nifty close) instead of the day's close and the books' moves. A greeting
    # in front of another question is a greeting: that question is answered; only a request to hear the view gets the view.
    rest = GREETING.sub("", text or "", count=1).strip(" ,.!?")
    if rest and rest != (text or "").strip(" ,.!?") and not MORNING.search(rest) and len(rest.split()) >= 3:
        return None
    if not MORNING.search(text) or len(text) > 90 or re.search(r"\b(review|reviewer|second opinion|agree|why|explain|compare|because|checklist|check list|"
                                                                r"how (?:do|should|to) (?:i )?read|steps|guide|lines|tips)\b", text, re.I):      # 31 Oct: "a checklist for reading your morning view" is not the view
        return None                        # a question about the view, not a request to hear it: the model answers with the view in its facts
    m = views.morning()
    if not m.get("ready"):
        return _reply("Good morning, sir. The morning view is not written yet; it comes before each Indian open, at 08:30 Indian time.", ["What did you learn last night?", "How are my holdings doing?"], [])
    greet = "Good morning, sir. " if re.search(r"good morning|start (my|the)", text, re.I) else ""
    # 9 Nov (the outsider round): after the session the view has been for, it is not "the view for the next session"; say which it is and
    # when the next one is written, instead of reading the old one as if it were next
    try:
        from jarvis.india import livesession as _ls
        clk = _ls.clock(views.readmodel().get("data_through"))
        done = str(m.get("session") or "")[:10] and str(m.get("session") or "")[:10] <= clk["latest_session"] and clk["state"] in ("closed", "no_session")
        if done:
            nxt = clk["next_session_words"]
            head = (f"Sir, the view for {nxt} is not written yet: it comes before that open, at 08:30 Indian time. "
                    f"The last one was for {m.get('session_words')}, which has traded: ")
            return _reply(head + " ".join((m.get("view") or [])[:2]), ["How did today go?", "What changes for the next session?"], ["the morning view (paper/morningview)"],
                          {"route": "india", "show": ["home.morning"]})
    except Exception:  # noqa: BLE001  the view as written stands
        pass
    if re.search(r"chances", text, re.I):
        ans = greet + " ".join(m.get("chances") or [])
        fu = ["What is the view for today?", "What are you doing today?", "What should I watch today?"]
    elif re.search(r"watch", text, re.I):
        ans = greet + " ".join(m.get("watch") or [])
        fu = ["What is the view for today?", "What are our chances today?"]
    elif re.search(r"doing|plan", text, re.I):
        ans = greet + " ".join(m.get("plan") or [])
        fu = ["What are our chances today?", "What should I watch today?"]
    else:
        v = m.get("view") or []
        # 9 Nov 2026 (Madhav: "yes, lets complete"): holdings first; and when the 09:09 second look changed the picture, that leads, not the 08:30 view
        lead = ""
        try:
            po = (_today_live(views.readmodel()).get("preopen") or {})
            rc = po.get("recheck") or {}
            if rc.get("changed") and rc.get("words") and str(po.get("day")) == str(m.get("session")):
                lead = "Since I wrote this view at 08:30, the pre-open changed the picture: " + rc["words"] + " "
        except Exception:  # noqa: BLE001
            pass
        hold = m.get("holdings") or []
        ans = greet + lead + (("Your holdings: " + " ".join(hold[:2]) + " ") if hold else "") + f"The view for {m.get('session_words')}: " + " ".join(v[:3])
        fu = ["What are you doing today?", "What should I watch today?", "How will it open?", "What did yesterday teach you?"]
    return _reply(ans[:1800], fu, ["the morning view (paper/morningview)"], {"route": "india", "show": ["home.morning"]})


# ---------------------------------------------------------------------------------------------------------------- code answers (25 Oct refinement)
# Madhav's chats of 23-25 Oct, read one by one: the same question asked twice came back with different numbers and words ("How is the stock
# paper book doing?" twice in a minute; "What did you decide for the next session?" three times; "Why did KEI fall?" said "no reason on file"
# twice and "Q2 results" once). The common questions are now answered in code from the same sources the screens read, so they cannot drift.
FRAGMENT_Q = re.compile(r"^\s*(?:question|number|point)\s+(one|two|three|four|five|six|seven|eight|nine|ten|\d+)\s*[.!?]?\s*$", re.I)
HELLO = re.compile(r"^\s*(?:hey|hi|hello|ok(?:ay)?)?[\s,]*(?:ananta|jarvis)(?:\s+(?:india|here|in here))?[\s.,!?]*$", re.I)


def fragment_flow(text: str) -> dict | None:
    """A turn that stopped mid-sentence ("Hey Ananta in here. Ah, so...", "My last kid that was...", "Question one."): no model call and no
    guess; Ananta says it is listening, so the next turn carries the question."""
    words = text.split()
    if FRAGMENT_Q.match(text):
        n = FRAGMENT_Q.match(text).group(1)
        return _reply(f"Go on, sir: what is question {n}?", [], [], {"mode": "listen"})
    if HELLO.match(text):
        return _reply("Yes, sir? I'm listening.", ["What did you decide for the next session?", "How is my portfolio?", "Good morning"], [], {"mode": "listen"})
    if re.search(r"(\.\.\.|…)\s*$", text) and len(words) <= 10 and not re.search(r"\?", text):
        return _reply("I'm listening, sir. Go on.", [], [], {"mode": "listen"})
    return None


MOVE_WORD = r"(fall|fell|falling|drop|dropped|dropping|down|crash|crashed|slump|slumped|rise|rose|rising|jump|jumped|up|rally|rallied|surge|surged|move|moved|spike|spiked)"
WHY_MOVE = re.compile(rf"\bwhy\b.{{0,60}}\b{MOVE_WORD}\b|\bwhat (?:made|caused)\b.{{0,40}}\b{MOVE_WORD}\b|\breason\b.{{0,40}}\b{MOVE_WORD}\b", re.I)
_MOVE_STATUS = {"caught": "Ananta held it, from its own picks", "caught_by_control": "only one of the random control stocks held it",
                "held_into_fall": "Ananta held it into the fall", "missed": "Ananta did not hold it"}
_MISS_CLASS = {"a": "a rule fired on it, but the pick was rejected or had already exited", "b": "no rule of Ananta's was watching it", "c": "it could not be traded"}
_GRADE = {"A": "from an exchange filing", "B": "two news outlets agree", "C": "one source, or unclear"}
_WORD_SYMBOLS = {"IDEA", "SAIL", "GAIL", "BEL", "ITC", "TRENT", "PAGE", "CAN", "ONE", "ALL", "HOME", "STAR", "BASF", "IRB", "NAM-INDIA"}


def _recent_days(n: int = 3) -> list[str]:
    rx = DATA / "paper" / "reconstruction" / "netnotes"
    man = DATA / "manifests"
    days = {p.stem for p in rx.glob("????-??-??.jsonl")} | {p.stem[len("missed_"):] for p in man.glob("missed_????-??-??.json")}
    return sorted(days)[-n:][::-1]


def mover_flow(text: str) -> dict | None:
    """"Why did KEI fall?": the web note (if one was found) and what Ananta did, from the nightly files, the same every time it is asked."""
    if not WHY_MOVE.search(text) or re.search(r"\b(nifty|sensex|bank nifty|market|index)\b", text, re.I) or re.search(r"\band (what|how|which|who)\b", text, re.I):
        return None                       # the index or the whole market, or a second question in the same message: the model answers
    days = _recent_days()
    found = None
    for day in days:
        notes = {str(n.get("symbol", "")).upper(): n for n in _jsonl_rows(DATA / "paper" / "reconstruction" / "netnotes" / f"{day}.jsonl")}
        movers = {str(m.get("symbol", "")).upper(): m for m in ((_json_file(DATA / "manifests" / f"missed_{day}.json") or {}).get("movers") or [])}
        for sym in sorted(set(notes) | set(movers), key=len, reverse=True):
            flags = 0 if sym in _WORD_SYMBOLS else re.I          # "IDEA" or "SAIL" only when written in capitals
            if sym and re.search(rf"(?<![A-Za-z0-9]){re.escape(sym)}(?![A-Za-z0-9])", text, flags):
                found = (day, sym, notes.get(sym), movers.get(sym))
                break
        if found:
            break
    if not found:
        return None
    day, sym, note, mv = found
    when = dt.date.fromisoformat(day).strftime("%-d %b")
    parts = []
    if mv:
        cc = mv.get("cc")
        if cc is not None and (cc > 0) == (mv.get("side") == "up"):
            parts.append(f"Sir, {sym} {'rose' if cc > 0 else 'fell'} {abs(cc) * 100:.1f}% on {when}.")
        elif mv.get("oc") is not None:
            parts.append(f"Sir, {sym} {'rose' if mv['oc'] > 0 else 'fell'} {abs(mv['oc']) * 100:.1f}% from its open on {when}.")
        else:
            parts.append(f"Sir, {sym} was one of the big moves on {when}.")
        if mv.get("situation"):
            parts.append(f"It {mv['situation']}.")
    else:
        parts.append(f"Sir, {sym} was one of the big moves on {when}.")
    if note and note.get("note") and not str(note.get("note")).lower().startswith("no public"):
        parts.append(f"Public reports say: {str(note['note']).rstrip('.')} ({_GRADE.get(note.get('grade'), 'grade ' + str(note.get('grade')))}). A news note is never a reason to trade.")
    else:
        parts.append("No public reason for the move is on file: the evening web check found no filing or news article explaining it, so I won't guess one.")
    if mv:
        st = _MOVE_STATUS.get(mv.get("status"), "")
        if mv.get("status") == "missed" and mv.get("class") in _MISS_CLASS:
            st = f"Ananta did not hold it: {_MISS_CLASS[mv['class']]}"
        if st:
            parts.append(st + ".")
    rm = views.readmodel()
    pick = next((x for x in (rm.get("decisions_today") or {}).get("chosen", []) if str(x.get("symbol", "")).upper() == sym), None)
    if pick:
        parts.append(f"It is one of the practice picks for the next session ({_FAMILIES.get(pick.get('campaign'), pick.get('campaign'))}).")
    ev = [f"web notes for {day} (paper/reconstruction/netnotes)" if note else f"no web note for {sym} on {day}", f"missed movers {day} (manifests)" if mv else ""]
    return _reply(" ".join(parts), [f"What did Ananta do on {when}?", "What did you learn last night?", "What did you decide for the next session?"], [e for e in ev if e],
                  {"route": "india", "ui": [{"do": "go_to", "target": "reconstruction", "label": "the reconstruction"}] if mv else []})


def _jsonl_rows(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def _json_file(p: Path):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


BOOK_Q = re.compile(r"^\s*(?:hey ananta,?\s*)?(?:how is|how's|how are)\s+(?:the |our |my )?(?:stock )?(?:paper |research |practice )?(?:stock )?(?:book|trades|practice trades|research book)\b[^?]{0,25}(?:doing|going|performing)?\s*\??\s*$", re.I)


def _open_words(rm: dict) -> str:
    """Flag 44 (26 Oct): the open side of the book, said beside any closed-trade win rate ("of 72 open, 10 are up (avg -2.5%)")."""
    cvo = ((rm.get("stock_book") or {}).get("closed_vs_open") or {})
    o = (cvo.get("total") or {}).get("open") or {}
    if not o.get("n"):
        return ""
    avg = o.get("avg")
    return f"of {o['n']} open trades, {o['winners']} are up" + (f" (average {avg * 100:+.1f}%)" if avg is not None else "")


def book_stats_facts(rm: dict) -> dict:
    """26 Oct (Madhav: yes to all): the numbers Ask was missing, each with its own 'too few' words so a small count is never read as a finding."""
    bs = rm.get("book_stats") or {}
    if bs.get("status") != "ok":
        return {"status": bs.get("status") or "missing", "why": bs.get("why") or "the book statistics were not built"}
    return {"status": "ok", "reference_exit": bs.get("reference_exit"), "words": bs.get("words"),
            "expectancy": bs.get("expectancy"), "sharpe_like": bs.get("sharpe"), "holdings": bs.get("holdings"), "slippage": bs.get("slippage"),
            "how_to_say_it": "expectancy = the average result per trade (in % and in R, the trade's own stop distance), on closed trades and on closed plus open marked to the last close; "
                             "always say n and the 'too few trades (n<30)' flag when it is set, and never call a flagged number a finding. The Sharpe-like ratio is only computed with 20 sessions; "
                             "until then say 'only N sessions: not computed'. The holdings line is the average correlation of the 14 account holdings' daily returns over the last 60 sessions "
                             "and how many sit below their 50-day average; say the diversification line from holdings.words. Slippage is the study fill minus the realistic fill on scored index-line "
                             "trades, per option lot; with fewer than 20 trades say it is not enough to trust. holdings.beta_vol (27 Oct) gives each holding's beta against the Nifty "
                             "(120 sessions: 1.5 = moved about 1.5% per 1% Nifty move) and its 60-day volatility, annualised; say a pair marked unreliable as such, and quote "
                             "the beta-and-volatility test (BT1, in indicator_knowledge) when asked whether low beta pays."}


def book_flow(text: str) -> dict | None:
    """"How is the stock paper book doing?": the research book in % per closed trade, the scale the screens use since 25 Oct (the ₹50,000 slots
    are practice money, not his), family by family, from the same marks the Books screen reads."""
    if not BOOK_Q.match(text) or re.search(r"\b(my account|portfolio|holdings|options)\b", text, re.I):
        return None
    b = views.books()
    marks = views.exec_marks()
    pos = views.open_positions()
    closed = sum((m.get("closed") or 0) for m in marks.values())
    wins = sum(round((m.get("win_rate") or 0) * (m.get("closed") or 0)) for m in marks.values())
    avg = b.get("per_trade_pct")
    fam = []
    for c in ("PULL", "REV", "BRK", "CTL"):
        m = marks.get(c) or {}
        p = views.per_trade_pct(m)
        if m.get("closed"):
            fam.append(f"{_FAMILIES[c]} {p:+.1f}% ({m['closed']} closed)")
    rm = views.readmodel()
    trend = (rm.get("market") or {}).get("trend_state")
    a = (f"Sir, the research book (practice trades of ₹50,000 each that test Ananta's rules, not your money) holds {len(pos)} open trades and has closed {closed}. "
         + (f"Its closed trades average {avg:+.1f}% each, and {wins} of {closed} closed trades won. " if avg is not None else "No trade has closed yet. ")
         + (f"Counting only closed trades hides the open ones: {_open_words(rm)}. " if _open_words(rm) else "")
         + (f"By family: {'; '.join(fam)}; the random controls are the yardstick. " if fam else "")
         + ("The market is in a downtrend, below both its averages, which is where most of these stopped out." if trend == "below_both" else ""))
    return _reply(a.strip(), ["Which trades are open?", "What did you decide for the next session?", "Why does the book take random stocks?"],
                  ["research book marks (paper/marks.jsonl), the Books screen"], {"ui": [], "show": ["home.books"]})


DECIDE_Q = re.compile(r"^\s*(?:hey ananta,?\s*)?what (?:did you|have you|has ananta|did ananta) (?:decide|decided|pick|picked|choose|chosen)\b[^?]{0,20}\b(?:next|tomorrow'?s?|monday'?s?|the) (?:session|open|day)\b[^?]{0,20}\??\s*$", re.I)


def _recent_buys(n_sessions: int = 5) -> list[dict]:
    """The practice buys of the last n decision days, with the numbers each was bought on (from the decision journal), newest first."""
    out = []
    try:
        st = json.loads((DATA / "paper" / "state.json").read_text())
        days = sorted(st.get("decisions") or {})[-n_sessions:]
        for d in reversed(days):
            dec = json.loads((DATA / "paper" / "decisions" / f"{d}.json").read_text())
            for r in dec.get("journal") or []:
                if r.get("status") == "chosen":
                    out.append({"decided_on": d, "symbol": r.get("symbol"), "campaign": r.get("campaign"), "close": r.get("close"), "rsi14": r.get("rsi14"),
                                "dist_sma50": r.get("dist_sma50"), "ret_20": r.get("ret_20"), "why": r.get("why")})
    except (OSError, ValueError):
        pass
    return out[:60]


def call_state(rm: dict) -> dict:
    """The daily call with the session it is for. On Fri 23 Oct the call job had no 23 Oct close, so the newest call (made on 22 Oct data,
    for the 23 Oct session) was read as Monday's: the call now says which session it was made for."""
    c = rm.get("call") or {}
    through = c.get("data_through")
    # 27 Oct night (outside review: after the 27 Oct close the Ask still said "for Tue 27 Oct"): the call is current only when it was made on
    # the newest close Ananta has, which can be newer than the read model's decision day
    newest = latest_closes(rm).get("newest_date") or ""
    base = max(str(rm.get("data_through") or ""), str(newest))
    current = bool(through and through >= base)
    behind = c.get("hits") is not None and c.get("null_hits") is not None and (c.get("hits") or 0) < (c.get("null_hits") or 0)
    nxt = answerguide.next_session_after(through) if (through and not current) else None
    return {**{k: c.get(k) for k in ("call", "scored", "hits", "null_hits")}, "made_on_data_through": through, "is_for_next_session": current,
            "below_coin_flip": behind,
            "words": (f"The daily call for the next session is {str(c.get('call')).lower()}" if current else
                      f"No daily call has been made yet for the next session; the last one ({str(c.get('call')).lower()}) was made on {views._day_words(through)} data"
                      + (f", for the {answerguide.day_words(nxt)} session" if nxt else ""))
                     + f"; so far {c.get('hits')} of {c.get('scored')} calls were right, against {c.get('null_hits')} for a coin flip"
                     + ("; that is worse than a coin flip, so don't act on it." if behind else ".")}


# 19 Dec 2026 (flag 505): "Why are the latest stock picks marked?" was answered with a question back (also 12 and 30 Nov), though the facts held
# the answer: none is marked. "Marked to market", "marked up" and the like are other questions and go to the model.
# 25 Dec 2026 (565, S18): "Which picks are marked as pullbacks?", "Which pick marked the biggest gain?" and last week's picks got the same answer, and
# "Hey Ananta, why ..." or "Tell me why ..." went past it to the model.
MARKED_Q = re.compile(r"^\W*(?:(?:hey|hi|hello|ananta|jarvis|sir|ok|okay|so|and|please)\W+)*(?:(?:can|could) you (?:please )?(?:tell|explain to) me\s+|(?:please )?(?:tell me|explain)\s+)?"
                      r"(?:why|are|is|which|what|whether|if)\b[^?.!]{0,60}\bpicks?\b[^?.!]{0,30}\bmarked\b"
                      r"(?!\s+(?:to|up|down|at|against|the|a|an|in|on|for|by)\b)(?!\s+as\s+(?!(?:being\s+)?(?:old|stale|out of date|outdated)\b))[^?.!]{0,40}[?.!]?\s*$", re.I)
MARKED_OTHER_DAY = re.compile(r"\b(?:crypto|coins?|bitcoin|yesterday|last (?:week|month|session)|earlier|previous|older|past|(?:mon|tues|wednes|thurs|fri|satur|sun)day|\d{1,2} (?:oct|nov|dec|jan)\w*)\b", re.I)
_FAMILY_ONE = {"PULL": "pullback", "REV": "oversold reversal", "BRK": "breakout"}


def marked_flow(text: str) -> dict | None:
    """Whether the latest picks carry the old-data mark, and why, from the decision's own inputs. None (the model answers) when that is not on file."""
    if not MARKED_Q.match(text or "") or MARKED_OTHER_DAY.search(text or ""):
        return None
    try:
        rm = views.readmodel()
        d = rm.get("decisions_today") or {}
        mark, ch = d.get("inputs") or {}, d.get("chosen") or []
        if not isinstance(mark.get("marked"), bool) or not ch:
            return None
        day = f" for {dt.date.fromisoformat(rm['next_session']):%a %-d %b}" if rm.get("next_session") else ""
    except Exception:  # noqa: BLE001  the model answers with the same facts
        return None
    if mark["marked"]:
        old = "; ".join(str(x).split(":")[0] for x in mark.get("stale") or []) or "one of the inputs"
        a = [f"Sir, the picks{day} are marked because some of the data behind them was old when they were decided: {old}.",
             "Old data is marked, never used to stop or drop a pick, so you can weigh them with care."]
    else:
        a = [f"Sir, none of the picks{day} is marked: every input behind them was current when they were decided.",
             "A mark would only mean some of the data was old; the pick would still go ahead."]
        n = {c: sum(1 for x in ch if x.get("campaign") == c) for c in ("PULL", "REV", "BRK", "CTL")}
        fam = [f"{n[c]} {w}{'' if n[c] == 1 else 's'}" for c, w in _FAMILY_ONE.items() if n[c]]
        if fam:
            a.append(f"If you mean the label on each pick, it names the rule that chose it ({', '.join(fam)}"
                     + (f"; the other {n['CTL']} are random comparison picks" if n["CTL"] else "") + ").")
    return _reply(" ".join(a), ["What did you decide for the next session?", "Why was each pick chosen?"],
                  ["the decision's own inputs (read model, decisions_today.inputs)"], {"route": "india", "show": []})


def decide_flow(text: str) -> dict | None:
    """"What did you decide for the next session?": the same sentences the Home decision card shows (views.plain_brief), plus the random
    controls counted apart and the call's own session, so Home and Ask say the same thing."""
    if not DECIDE_Q.match(text):
        return None
    rm = views.readmodel()
    d = rm.get("decisions_today") or {}
    ch = d.get("chosen") or []
    from collections import Counter
    n = Counter(x.get("campaign") for x in ch)
    picks = [x.get("symbol") for x in ch if x.get("campaign") != "CTL"][:3]
    fam = ", ".join(f"{n[c]} {_FAMILIES[c]}" for c in ("PULL", "REV", "BRK") if n.get(c))
    nxt = rm.get("next_session")
    when = dt.date.fromisoformat(nxt).strftime("%a %-d %b") if nxt else "the next session"
    k = sum(v for kk, v in n.items() if kk != "CTL")
    newest = latest_closes(rm).get("newest_date")
    if nxt and newest and nxt <= newest:      # 27 Oct night: these picks were for a session that has already traded
        after = answerguide.next_session_after(newest)
        # 28 Oct outside round 3: lead with the plain answer, then what the last session did
        a = [f"Sir, nothing is decided yet for {answerguide.day_words(after) if after else 'the next session'}: the picks are made tonight, once the day's prices are in.",
             f"For {when}, already traded, the practice book bought {k} stocks at the open ({fam}), such as {', '.join(picks)}, "
             f"plus {n.get('CTL', 0)} random control stocks as the yardstick; all paper."]
    else:
        a = [f"Sir, for {when} the practice book buys {k} stocks at the open ({fam}), such as {', '.join(picks)}, "
             f"plus {n.get('CTL', 0)} random control stocks as the yardstick; all paper."]
    mark = (d.get("inputs") or {})
    if mark.get("marked"):
        a.append("These picks were made on stale data (" + "; ".join(str(s).split(":")[0] for s in mark.get("stale") or []) + "), so they are marked, not stopped.")
    # 27 Oct second review: say it when a pick breaks Ananta's own tested 'don't chase' filter (the pinned paper rules do not use it yet)
    hot = [p for p in answerguide.chase_picks(rm.get("data_through")) if p["symbol"] in {x.get("symbol") for x in ch}]
    if hot:
        a.append("Honest note: " + ", ".join(f"{p['symbol']} was bought at RSI {p['rsi']} (a 0-100 gauge; over 70 means stretched), {p['above_50day_pct']}% above its 50-day average" for p in hot)
                 + ", the kind of chase Ananta's own tests say to avoid; the practice book's fixed rules do not use that filter yet.")
    cs = call_state(rm)
    if a and a[0].startswith("Sir, nothing is decided yet") and cs.get("scored"):   # 28 Oct re-grade: "no daily call yet" was said twice
        a.append(f"The daily call is made tonight too; its record so far is {cs.get('hits')} right of {cs.get('scored')}"
                 + (f", against {cs.get('null_hits')} for a coin flip, so don't act on it." if cs.get("below_coin_flip") else "."))
    else:
        a.append(cs["words"])
    sp = rm.get("sp1") or {}
    a.append("The index options line (one paper option lot on the Nifty or Bank Nifty, decided in the first hour) decides between 09:15 and 10:15 Indian time, "
             "only when its model's predicted move after costs clears its bar; it needs that morning's Zerodha sign-in."
             if sp.get("status") != "ok" else tidy_end("The index options line (one paper option lot on the Nifty or Bank Nifty, decided in the first hour), "
                                                       + str(sp.get("words") or "")))
    txt = re.sub(r"Rs\s*-\s*([\d,]+)", r"a loss of Rs \1", " ".join(a))        # 28 Oct outside round 3: "Rs -15,458"
    txt = re.sub(r"Rs\s*\+\s*([\d,]+)", r"a gain of Rs \1", txt)
    return _reply(txt, ["Why these stocks?", "What are our chances?", "When is the next sign-in?"], ["the decision file (paper/decisions), the Home decision card"],
                  {"show": ["home.decision"]})


# ---- 28 Oct (Madhav): "it asks for my approval in evidence layer, but never notifies me ... I had to be reminded by the voice agent (when I am
# talking to it)". What waits for his yes comes from Jarvis (/v3/waiting, jarvis/service/waiting.py); the Ask says it once, and lists it on request.
_WAIT_CACHE: dict = {"t": 0.0, "tok": None, "v": None}
WAITING_Q = re.compile(r"\b(?:what'?s|what is|what are|is (?:there )?anything|anything|what (?:else )?is)\s+(?:still\s+|else\s+)?(?:waiting|pending)"
                       r"(?:\s+(?:for (?:me|my (?:yes|approval|decision)|your yes)|on me))?(?:\s+(?:right now|now|today))?\s*[?.!]*\s*$|"
                       r"\b(?:what )?needs? my (?:yes|approval|decision|attention)\b|\bwhat do (?:you|i) need (?:from me|me to approve)\b", re.I)


def waiting_now(token: str | None, get=None) -> dict | None:
    if not token:
        return None
    if time.time() - _WAIT_CACHE["t"] < 60 and _WAIT_CACHE["tok"] == token:
        return _WAIT_CACHE["v"]
    H = {"Authorization": f"Bearer {token}", "X-Ananta-Quiet": "1"}
    get = get or (lambda url: requests.get(url, headers=H, timeout=5))
    try:
        r = get(f"{JARVIS_URL}/v3/waiting")
        v = r.json() if hasattr(r, "json") else r
        v = v if isinstance(v, dict) and "items" in v else None
    except Exception:  # noqa: BLE001  a reminder never breaks an answer
        v = None
    _WAIT_CACHE.update(t=time.time(), tok=token, v=v)
    return v


def _unsettled(w: dict | None) -> dict | None:
    """2 Nov 2026: the opener no longer pushes flags the morning review has already settled (no change needed, or a reporting fix proposed);
    they stay in "what's waiting" and My flags with the review's words."""
    if not w:
        return w
    items = [x for x in (w.get("items") or []) if not ((x.get("review") or {}).get("settled"))]
    if not items:
        return {**w, "items": [], "line": ""}
    parts = []
    asks = [x for x in items if x.get("kind") == "ask"]          # 10 Nov: questions from the open list are counted together, as the bar does
    for x in [x for x in items if x.get("kind") != "ask"][:3]:
        parts.append(f"{x['count']} research drafts" if x.get("kind") == "drafts" else str(x.get("title") or "").split(":")[0].lower() or "a decision")
    if len(asks) == 1:
        parts.append(str(asks[0].get("title") or "a question for you").lower())
    elif asks:
        parts.append(f"{len(asks)} questions for you")
    words = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]
    return {**w, "items": items, "line": f"{words[:1].upper()}{words[1:]} {'is' if len(parts) == 1 and not parts[0][:1].isdigit() else 'are'} waiting for your yes.",
            "key": (w.get("key") or "") + ":" + str(len(items))}


# flag 398 (stress run 2, 4 Dec): "where is the Nifty right now?" was answered right and then closed with an unasked internal line (the
# self-check's sign-in and firewall-branch items, with a UTC time). The tail now comes only when the question bears on how things are
# running, or when a finding is high (an alarm is always told).
TAIL_Q = re.compile(r"\b(?:wrong|broken|problems?|issues?|faults?|errors?|health(?:y)?|status|running|working|ready|live|tests?|checks?|alarms?"
                    r"|anything (?:else|new)|what(?:'s| is) (?:up|new|left)|how (?:is|are) (?:everything|things|it all|you)|self.check|jobs?)\b", re.I)


# flag 232 (audit 23 Nov, IA29, IA82): asked what went wrong, answers pasted the raw "HTTP Error 400: Bad Request" line. Known raw errors are
# said as a plain reason in every answer (the cause, when it is known, stays the job's own words around it).
RAW_ERRORS = [
    (re.compile(r"\bHTTP Error 400:? Bad Request\b|\b400 Bad Request\b", re.I),
     "the request was refused (for the Claude model this usually means the credit had run out)"),
    (re.compile(r"\bHTTP Error 40[13]:? (?:Unauthori[sz]ed|Forbidden)\b|\b40[13] (?:Unauthori[sz]ed|Forbidden)\b", re.I), "the sign-in was refused"),
    (re.compile(r"\bHTTP Error 429:? Too Many Requests\b|\b429 Too Many Requests\b", re.I), "too many requests at once, so it was asked to wait"),
    (re.compile(r"\bHTTP Error 5\d\d:? [A-Za-z ]+?(?=[.;,)]|$)|\b50[0234] (?:Internal Server Error|Bad Gateway|Service Unavailable|Gateway Timeout)\b", re.I),
     "the other side had a fault"),
    (re.compile(r"\b(?:kiteconnect\.exceptions\.)?TokenException\b(?::\s*[^.;]*)?|Incorrect `api_key` or `access_token`\.?", re.I),
     "the Zerodha sign-in had expired"),
    (re.compile(r"\b(?:socket\.|requests\.exceptions\.|urllib3\.exceptions\.)?(?:ReadTimeout|ConnectTimeout|TimeoutError)\b(?:\([^)]*\))?|\bRead timed out\b", re.I),
     "it took too long and was stopped"),
    (re.compile(r"\b(?:requests\.exceptions\.)?ConnectionError\b(?:\([^)]*\))?|\burlopen error\b[^.;]*|\bName or service not known\b|\bnodename nor servname provided\b", re.I),
     "the connection failed"),
    (re.compile(r"\bTraceback \(most recent call last\):?", re.I), "an internal error"),
]


def plain_errors(text: str) -> str:
    out = text or ""
    for rx, words in RAW_ERRORS:
        out = rx.sub(words, out)
    return out


# flag 234 (audit 23 Nov, AI1, AI9, AI13): asked what changed, the India Ask left out the day's changes (crypto on hold, the weekly replay,
# code answers). Now said in code from the change book itself (docs/knowledge/changes.jsonl), both markets, each change in its plain words.
CHANGED_TODAY_Q = re.compile(r"^\W*(?:ananta\W+)?(?:so\W+|and\W+|okay\W+)?(?:what(?:'s| has| have)? (?:changed|new)|what did you change|any changes|"
                             r"what changes (?:did you make|were made|landed))\b(?![^?]*\bsince (?:the|your|you wrote|this) (?:morning )?(?:view|note|plan))"
                             r"\s*(?P<when>today|yesterday|this week|lately|recently|in ananta|in the system|to you)?\W*$", re.I)


def changed_flow(text: str, now: float | None = None) -> dict | None:
    m = CHANGED_TODAY_Q.search(text or "")
    if not m:
        return None
    from jarvis import selfknow
    now = now or time.time()
    when = (m.group("when") or "").lower()
    week = when in ("this week", "lately", "recently")
    rows = selfknow.recent(7 if week else 2, None, now=now, limit=200)
    today = time.strftime("%Y-%m-%d", time.localtime(now))
    yday = time.strftime("%Y-%m-%d", time.localtime(now - 86400))
    if when == "yesterday":
        rows = [r for r in rows if r.get("date") == yday]
    elif not week:
        rows = [r for r in rows if r.get("date") == today] or [r for r in rows if r.get("date") == yday]
    if not rows:
        return _reply("Sir, nothing new is in the change book " + ("this week." if week else "today or yesterday."),
                      ["What changed this week?"], ["change book (docs/knowledge/changes.jsonl)"])

    def _plain(r):
        p = r.get("plain") or r.get("words") or ""
        p = (" ".join(str(x) for x in p) if isinstance(p, list) else str(p)).strip()     # 'plain' is a list of one to three sentences
        first = re.split(r"(?<=[.!?])\s+", p)[0]
        return first if len(first) <= 260 else first[:260].rsplit(" ", 1)[0] + "..."

    day = rows[-1].get("date")
    head = ("Sir, " + (f"this week {len(rows)} change{'s' if len(rows) != 1 else ''} went into the change book"
                       if week else f"on {selfknow._day(day)} {len(rows)} change{'s' if len(rows) != 1 else ''} went into the change book") + ". ")
    lines = [f"{selfknow.MARKET_WORDS.get(r.get('market'), r.get('market'))}: {_plain(r)}" for r in rows[-6:][::-1]]
    more = f" And {len(rows) - 6} more; ask for the whole list on the change page." if len(rows) > 6 else ""
    return _reply(head + " ".join(lines) + more, ["What changed this week?", "What is left before live?"],
                  ["change book (docs/knowledge/changes.jsonl)"])


def oversight_nudge(thread: str, answer: str = "", question: str | None = None) -> str:
    """5 Nov (Madhav: "it can oversee ... it can tell if something is not right"): what the live self-check found (jarvis/selfcheck.py), once
    per conversation and not again within 3 hours for the same findings, at the end of an answer to Madhav; never when the answer says it.
    Since flag 398: only when the question bears on it, or a finding is high."""
    try:
        from jarvis import selfcheck
        if question is not None and not TAIL_Q.search(question):
            items = (selfcheck.check("india") or {}).get("items") or []
            if not any(x.get("severity") == "high" and x.get("market") in ("india", "both", None) for x in items):
                return ""
        return plain_errors(selfcheck.nudge("india", Path(ASK_DIR) / "oversight_told.json", thread, answer=answer))
    except Exception:  # noqa: BLE001  oversight never breaks an answer
        return ""


def waiting_nudge(thread: str, w: dict | None) -> str:
    """Once per conversation, and not again within 3 hours for the same list, one short line at the end of the answer."""
    w = _unsettled(w)
    if not w or not w.get("items") or not w.get("line"):
        return ""
    p = Path(ASK_DIR) / "waiting_told.json"
    try:
        d = json.loads(p.read_text())
    except (OSError, ValueError):
        d = {}
    now = time.time()
    th = {k: v for k, v in (d.get("threads") or {}).items() if now - float(v) < 86400}
    last = d.get("last") or {}
    if thread in th or (last.get("key") == w.get("key") and now - float(last.get("t", 0)) < 3 * 3600):
        return ""
    th[thread] = now
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"threads": th, "last": {"key": w.get("key"), "t": now}}))
    ln = str(w["line"])
    drafts = any(x.get("kind") == "drafts" for x in w["items"])
    return (f"One more thing, sir: {ln[:1].lower()}{ln[1:]} Say \"what's waiting\" to hear them"
            + (", or \"approve all drafts\"." if drafts else "."))


def _cut(t: str, n: int) -> str:
    t = str(t or "").strip().rstrip(".")
    return t if len(t) <= n else t[:n].rsplit(" ", 1)[0].rstrip(",;:(") + "…"


def _review_gist(words: str) -> str:
    """The review's verdict in one sentence (2 Nov: the whole note was read out and cut mid-word)."""
    body = re.split(r"\bProposal\b", str(words or ""))[0]
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", body) if x.strip()]
    pick = next((x for x in sents if re.search(r"rules working|rule held|card misleads|no change|nothing (?:is )?wrong|works as", x, re.I)), sents[0] if sents else "")
    return _cut(plain_codes(pick), 200)


def _advice(x: dict) -> str:
    """One plain recommendation per waiting item (3 Nov outside grade: the list offered a fix menu next to "the rule held")."""
    if x.get("kind") == "drafts":
        return "my advice: yes, it only writes a study down to test on 2000-2023, and nothing trades from it"
    rv = x.get("review") or {}
    if rv.get("proposal"):
        return f"my advice: {_cut(plain_codes(rv['proposal']), 170)}"
    if re.search(r"rules working|rule held|no change|nothing (?:is )?wrong|works as", str(rv.get("words") or ""), re.I):
        return "my advice: no change, the morning review found the rule working; it stays noted"
    return "my advice: leave it noted until the morning review has looked at it"


def waiting_flow(text: str, w: dict | None) -> dict | None:
    """What waits for his yes (3 Nov, Madhav's chat and the outside grade): Indian market first; crypto told apart and short; one plain
    recommendation per item; no fix menu (flags are noted only since 2 Nov) and no command phrases to learn."""
    if not WAITING_Q.search(text or "") or len(text) > 120:
        return None
    # 9 Nov (the outsider round): "what's running right now, what changed, and what do you need from me" got only "nothing waiting"; a
    # message that asks other things too goes to the model, which has the waiting list in its facts
    if len(re.findall(r"\b(?:what|what's|how|why|which|when|is|are|did|do)\b", text, re.I)) > 1 and re.search(r",|\band\b", text):
        return None
    if w is None:
        return None                                   # no list (no sign-in token): the drafts flow or the model answers
    if not w.get("items"):
        return _reply("Nothing is waiting for your yes, sir.", ["What did you learn last night?"], ["/v3/waiting: empty"])
    india = [x for x in w["items"] if str(x.get("market") or "india") != "crypto"]
    crypto = [x for x in w["items"] if str(x.get("market") or "") == "crypto"]
    lines = []
    for i, x in enumerate(india[:5]):
        what = x["title"]
        if x.get("kind", "").startswith("flag") or x.get("kind") == "ask":     # 10 Nov: a question from the open list is said with its own line
            line = re.sub(r"\s*\([A-Z][A-Z_]{3,}\)", "", re.sub(r"^\[[^\]]*\]\s*", "", str(x.get("line") or "")))
            what = f"{x['title']} ({plain_codes(line)})" if line else x["title"]
        lines.append(f"{i + 1}. {what}: {_advice(x)}.")
    shared = sum(1 for x in india if str(x.get("market") or "") == "both")      # 10 Nov: an item for both markets is not called India's
    head = ((f"{len(india)} thing{'s' if len(india) != 1 else ''} wait{'' if len(india) != 1 else 's'} for your yes, sir"
             + (f" ({len(india) - shared} for the Indian market, {shared} for both markets). " if shared else ". ")) if shared
            else f"For the Indian market, {len(india)} thing{'s' if len(india) != 1 else ''} wait{'' if len(india) != 1 else 's'} for your yes, sir. "
            if india else "Nothing for the Indian market is waiting for your yes, sir. ")
    tail = ""
    if crypto:
        working = all(re.search(r"rules? (?:is |are )?working|rule held|no change|works as", str((x.get("review") or {}).get("words") or ""), re.I) for x in crypto)
        what = "; ".join(_cut(plain_codes(re.sub(r"^\[[^\]]*\]\s*", "", str(x.get("line") or x.get("title")))), 70) for x in crypto[:3])
        n = len(crypto)
        tail = (f" On the crypto side, separately: {n} flag{'s' if n != 1 else ''} ({what}). "
                + ("The morning review found the rules working on " + ("both" if n == 2 else "each") + ", so my advice is no change; they stay noted."
                   if working else " ".join(f"{x['title']}: {_advice(x)}." for x in crypto[:3])))
    fu = (["Read the drafts"] if any(x.get("kind") == "drafts" for x in india) else []) + ["Show my flags"]
    return _reply(head + " ".join(lines) + tail, fu[:3], ["/v3/waiting (jarvis/service/waiting.py)"])


def fix_flow(text: str, thread: str, token: str | None, context: dict | None, post=None, get=None) -> dict | None:
    """Returns a reply when the message is about a problem, a pick, or the flags' status; None otherwise (the model answers)."""
    if not token:
        return None
    H = {"Authorization": f"Bearer {token}", "X-Ananta-Quiet": "1"}
    post = post or (lambda url, body: requests.post(url, json=body, headers=H, timeout=60))
    get = get or (lambda url: requests.get(url, headers=H, timeout=30))
    pend = _pending(thread)
    picks = _picks(text, pend.get("options") or []) if pend else []
    if pend and picks:
        n = picks[0]
        also = [f"also fix {k}: {(pend['options'][k - 1] or {}).get('title')}" for k in picks[1:]]
        r = post(f"{JARVIS_URL}/v3/flags/{pend['num']}/choose", {"option": n - 1, "words": (text[:200] + (" (" + "; ".join(also) + ")" if also else ""))})
        j = r.json() if hasattr(r, "json") else r
        state = j.get("state")
        _set_pending(thread, None)
        which = " and ".join(f"fix {k}" for k in picks)
        title = "; ".join(str((pend["options"][k - 1] or {}).get("title")) for k in picks)
        name = j.get("label") or requests_log.label(pend["num"])
        if state in ("queued", "plan"):                 # the time it needs, said straight away (Madhav, 25 Oct), and the phone note when done
            a = f"Done, sir: {which} for {name} ({title}) {'is queued' if state == 'queued' else 'goes to a plan first'}. {j.get('eta_words') or ''}".strip()
        else:
            a = f"{name.capitalize()}: {state or j.get('detail') or 'recorded'}."
        return _reply(a, ["What happened to my flag?", "Show my flags"], [f"fix flow: {name}, {which}, state {state}"])
    if STATUS.search(text) and not (re.search(r"\b(?:did you fix|is (?:it|that|this) fixed)\b", text, re.I) and len(text.split()) > 6):
        # 5 Nov evening audit: "did you fix the problem where a flag could not be found by its id?" got the flag board ("No flags on the
        # board yet"); a question that names what was fixed goes to the model with the change book (SELF_TOPIC)
        r = get(f"{JARVIS_URL}/v3/flags")
        j = r.json() if hasattr(r, "json") else r
        flags = [f for f in (j.get("flags") or []) if str(f.get("market", "")).startswith("ind") or "Indian market" in str(f.get("text", ""))][:5] or (j.get("flags") or [])[:5]
        if not flags:
            return _reply("No flags on the board yet, sir.", ["What did you decide for the next session?"], ["fix flow board: empty"])
        lines = "; ".join(f"{f.get('label') or 'request ' + str(f.get('num'))}: {str((f.get('flow') or {}).get('state_words') or f.get('state') or f.get('status_words') or f.get('status') or '?')} - {str(f.get('text') or '').split('] ', 1)[-1][:60]}" for f in flags)
        return _reply(f"Your flags, sir: {lines}.", ["Show my flags", "Flag something else"], [f"fix flow board: {len(flags)} shown"],
                      {"ui": [{"do": "go_to", "target": "flags", "label": "My flags"}]})
    # 27 Oct (14:42 chat): a bare "Flag it" is 7 characters, so the old length guard (>= 8) sent it to the model and nothing was filed
    intent = flag_intent(text) if (len(text.strip()) >= 8 or BARE_FLAG.match(text)) else None
    if intent and _refers_back(text):            # "yeah, flag it" / "flag them issue": what it is about is in his last messages
        ctx = " ".join(str(x.get("text") or "") for x in thread_messages(thread)[-4:] if x.get("role") == "user")
        if RESEARCH.search(ctx) and not APP_BUG.search(ctx):
            intent = {"kind": "research"}
    if intent and intent["kind"] in ("research", "note"):
        # 26 Oct: a research request (or "no fixes") is saved as a detailed note for him to read later: no fix menu, one short line back,
        # and any question in the same message is answered after it
        screen = str((context or {}).get("here", {}).get("label") if isinstance((context or {}).get("here"), dict) else (context or {}).get("screen") or "")[:80]
        about = text
        if _refers_back(text):
            about = _subject_from_context(thread, text)
        abouts = [about]
        earlier = _earlier_subject(thread, text)
        if earlier:                                      # 3 Nov (09:01 chat): "along with the last one ... this one is also to be registered"
            abouts = [earlier, about]
        saved = []
        for ab in abouts:
            n = write_note(ab, thread)
            r = post(f"{JARVIS_URL}/v3/flags", {"text": n["title"], "note": n["note"], "market": "india", "screen": screen or "research note", "route": "ask"})
            j = r.json() if hasattr(r, "json") else r
            if not j.get("num"):
                return _reply(f"I could not save that note, sir: {str(j.get('detail') or j)[:120]}", [], [])
            saved.append((n, j, j.get("label") or f"note {j['num']}"))
        n, j, name = saved[-1]
        if len(saved) > 1:
            line = ("Saved, sir, both of them in My flags: " + "; ".join(f"{nm}, {nn['title']}" for nn, _, nm in saved) + ". The next morning "
                    "review takes them up first and says when each will be done; you get a phone note when either changes and when it is done.")
        else:
            line = (f"Added to the research note on {j.get('title') or n['title']} ({name}), sir." if j.get("updated") else
                    f"Saved, sir, as {name} in My flags: {n['title']}. The next morning review takes it up first and says when it will be "
                    "done; you get a phone note when its status changes and when it is done.")
        q = other_question(text)
        if q:
            return {"_then": q, "_prefix": line, "_note": j}
        return _reply(line, ["Show my flags", "What did you decide for the next session?"],
                      [f"research note {name} ({'added to' if j.get('updated') else 'new'}; written by {n['by']})"], {"flag": j})
    if intent and intent["kind"] == "bug":
        screen = str((context or {}).get("here", {}).get("label") if isinstance((context or {}).get("here"), dict) else (context or {}).get("screen") or "")[:80]
        body = text
        if _refers_back(text):
            # 25 Oct chat: "Yeah, flag it." filed a flag whose whole text was "Yeah, flag it." The problem is in the turns before it: Ananta's
            # own suggested wording ('say "flag it: ..."') if it gave one, else his last message(s).
            prev = thread_messages(thread)[-6:]
            said = next((m.group(1) for a in reversed([x for x in prev if x.get("role") == "assistant"])
                         for m in [re.search(r'flag it:\s*([^"”]{8,300})["”]', str(a.get("answer") or ""))] if m), None)
            his = [str(x.get("text") or "") for x in prev if x.get("role") == "user" and not BARE_FLAG.match(str(x.get("text") or ""))][-1:]   # the message just before
            body = (said or (_subject_from_context(thread, text) if not BARE_FLAG.match(text) else None) or " / ".join(his) or text)[:600]
        r = post(f"{JARVIS_URL}/v3/flags", {"text": body[:600], "market": "india", "screen": screen, "route": "ask"})
        j = r.json() if hasattr(r, "json") else r
        if not j.get("num"):
            return _reply(f"I could not file that, sir: {str(j.get('detail') or j)[:120]}", [], [])
        # 2 Nov 2026 (Madhav): "lets set it back to where just ananta notes it. and we here work on it. it can add a comment if i ask it to."
        # The flag is noted in his words, no fix menu and no repair worker; it is worked on with Claude outside the app
        name = j.get("label") or requests_log.label(j["num"])
        q = other_question(text)
        if q:                                        # 26 Oct: a question in the same message is answered after the note
            return {"_then": q, "_prefix": f"Noted as {name}, sir.", "_note": j}
        return _reply(f"Saved, sir, as {name} in My flags. The next morning review takes it up first and says when it will be done; "
                      "you get a phone note when its status changes and when it is done.", ["Show my flags", "Add a comment to that flag"],
                      [f"flag noted: {name} (no fix menu; worked on outside the app)"], {"flag": j})
    return None


# 2 Nov 2026: "it can add a comment if i ask it to". "add a comment to flag 60: ...", "comment on that flag: ...", "add to the last flag that ..."
COMMENT = re.compile(r"\b(?:add (?:a |this |my )?comment|comment)\s+(?:to|on)\s+(?:the |that |this |my |last |latest )?(?:flag|request|it|that)(?:\s+(?:number\s+)?(?P<n>\d{1,4}))?\s*(?:saying|that says|that)?\s*[:,-]?\s*(?P<words>.*)$", re.I | re.S)


def comment_flow(text: str, thread: str, token: str | None, post=None, get=None) -> dict | None:
    """Adds his comment to a flag, only when he asks; the flag is the number he names, else the last one noted in this conversation."""
    m = COMMENT.search(text or "")
    if not m or not token:
        return None
    H = {"Authorization": f"Bearer {token}", "X-Ananta-Quiet": "1"}
    post = post or (lambda url, body: requests.post(url, json=body, headers=H, timeout=30))
    get = get or (lambda url: requests.get(url, headers=H, timeout=30))
    words = (m.group("words") or "").strip().strip('"')
    num = None
    if m.group("n"):                                 # he says the flag number (as My flags shows it); the board keeps the stored number
        want = int(m.group("n"))
        try:                                         # 11 Nov 2026 (R-026): the board says which stored number has that flag number
            r0 = get(f"{JARVIS_URL}/v3/flags")
            j0 = r0.json() if hasattr(r0, "json") else r0
            hit = [f for f in (j0.get("flags") or []) if f.get("no") == want]
        except Exception:  # noqa: BLE001
            hit = []
        num = int(hit[0]["num"]) if hit else requests_log.num_of_flag(want)
    else:
        for x in reversed(thread_messages(thread)[-12:]):
            f = (x.get("flag") or {}) if isinstance(x.get("flag"), dict) else {}
            if f.get("num"):
                num = int(f["num"])
                break
        if num is None:
            r = get(f"{JARVIS_URL}/v3/flags")
            j = r.json() if hasattr(r, "json") else r
            mine = [f for f in (j.get("flags") or []) if str(f.get("market", "")).startswith("ind")]
            num = int(mine[0]["num"]) if mine else None
    if num is None:
        return _reply("Which flag should I add it to, sir? Say its number from My flags.", ["Show my flags"], ["flag comment: no flag found"])
    if len(words) < 3:
        return _reply("What should the comment say, sir?", [], ["flag comment: no words"])
    r = post(f"{JARVIS_URL}/v3/flags/{num}/comment", {"words": words[:1500]})
    j = r.json() if hasattr(r, "json") else r
    if not j.get("num"):
        return _reply(f"I could not add that comment, sir: {str(j.get('detail') or j)[:120]}", [], [])
    return _reply(f"Added your comment to {j.get('label')}, sir.", ["Show my flags"], [f"flag comment on {j.get('label')}"], {"flag": j})
