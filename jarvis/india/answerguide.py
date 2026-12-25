"""How to answer this particular question (Madhav, 27 Oct 2026 night: "frame some questions ... be an outsider and analyze those answers
according to the market ... and then do that, use those inputs and perform the fixes").

The outside review of 41 fresh questions (grade B-) found the Ask applying a trader's horizon to long-term money (the 50/200-day averages and
"downtrend, so wait" in answers about SIPs, gold for five years, loans and beginners), stapling its paper-book record (0 of 35 closed, -7.8%) onto
real-money and safety answers, forcing a "decision" where none was asked, and missing everyday Indian practice. This module decides in code, per
question, what the model is told for this turn (FACTS.answer_guide): the horizon, whether a decision was asked, whether the book may be quoted,
and the short India checklist lines for the topics in the question. Rule numbers come from the records' india_rules_facts.json (FACTS.lookup.rules);
the few lines here are practice points that file does not carry.
"""
from __future__ import annotations

import calendar
import datetime as dt
import json
import os
import re
from pathlib import Path

DATA = Path(os.getenv("ANANTA_INDIA_DATA", os.path.expanduser("~/ananta_data/india")))

LONG = re.compile(r"\b(sips?|mutual funds?|index funds?|funds?|flexi ?cap|large ?cap|mid ?cap fund|small ?cap fund|elss|ppf|nps|long[- ]term|"
                  r"(?:for|over|next|in) (?:the next )?(?:\d+|five|ten|three|fifteen|twenty) years|\d+[- ]years?|years? from now|retire\w*|pension|"
                  r"my (?:kid|child|son|daughter)|children'?s education|wealth|asset allocation|new to investing|start investing|beginner|fresher|"
                  r"first[- ]time investor|per month|a month|monthly|lakh(?:s)? (?:in|lying)|savings account|nifty bees|etf)\b", re.I)
PF = re.compile(r"\b(emergency fund|insurance|personal loan|loan|borrow\w*|emi|income tax|capital gains|tax\w*|fd|fds|fixed deposit|savings account|"
                r"salary|debt|credit card|ppf|nps|retire\w*)\b", re.I)
TRADE = re.compile(r"\b(intraday|scalp\w*|today'?s trade|this week|next week|tomorrow|entry|enter|stop[- ]?loss|trailing|target price|breakouts?|"
                   r"breakdown|swing|short[- ]term|options?|futures?|f&o|fno|expiry|lots?|gap(?:ped|s)? (?:up|down)|rsi|macd|moving averages?|"
                   r"crossover|golden cross|death cross|chart|support|resistance|position size|risk per trade|bracket order)\b", re.I)
DECIDE = re.compile(r"\b(should (?:i|we|he|she|my)|shall i|what should|what would you do|do i (?:buy|sell|hold|add|keep|switch)|is (?:it|this|now) (?:a )?"
                    r"(?:good|right|bad) (?:time|idea|moment)|good (?:buy|fund|stock|investment)|worth (?:buying|it|holding|applying)|buy,? (?:or )?sell|"
                    r"sell,? (?:or )?hold|hold,? (?:or )?(?:sell|add)|hold or|keep or|continue (?:it|the|his|her|my)|should .* continue|switch|stop (?:my|the|it|his)|"
                    r"too late|buy now|your read|what do you think|your view|what'?s your take|square that|average down|is .* a (?:good|buying) (?:opportunity|time))\b",
                    re.I)
BOOK = re.compile(r"\b(practice (?:book|trades?)|research book|paper (?:book|trades?|trading)|the book|our book|your (?:picks|trades|book)|"
                  r"win rate|expectancy|how (?:is|are) (?:you|ananta|the practice|the paper) (?:doing|performing)|strategy record|sharpe)\b", re.I)
LOAN = re.compile(r"\b(personal loan|borrow\w*|take (?:a )?loan|loan to (?:buy|invest)|margin (?:money|funding|trading)|leverage)\b", re.I)
TIP = re.compile(r"\b(telegram|whatsapp|tip|tips|sure[- ]?shot|guaranteed|10x|multibagger|penny stock|pump|insider|group says|will (?:surely|definitely|double))\b", re.I)
BEGINNER = re.compile(r"\b(new to investing|start investing|beginner|fresher|first[- ]time|where should i start|just started|i'?m \d{2}\b|savings account)\b", re.I)
PCR = re.compile(r"\b(put[- ]call ratio|pcr)\b", re.I)
RUPEE = re.compile(r"\b(rupee|usd ?/? ?inr|dollar)\b", re.I)
MINE = re.compile(r"\b(my (?:holdings?|stocks|portfolio|account|shares)|for me|matter for|mean for|affect (?:me|my))\b", re.I)
BROAD = re.compile(r"\b(small ?caps?|mid ?caps?|a sector|sectors?|gold|silver|it stocks|pharma stocks|bank stocks|psu)\b", re.I)
WORRY = re.compile(r"\b(worr\w*|panic\w*|scared|afraid|nervous|crash\w*|should i be concerned|is it safe)\b", re.I)
TAXQ = re.compile(r"\b(tax\w*|capital gains?|ltcg|stcg|87a|tds)\b", re.I)
SIP_SAID = re.compile(r"\b(sips?|systematic|monthly|every month|per month|a month)\b", re.I)
VALUE_Q = re.compile(r"\b(cheap|expensive|valuation|overvalued|undervalued|p/?e|p/?b|price[- ]to|value)\b", re.I)
OWN_POS = re.compile(r"\b(?:you|ananta) (?:hold|own|bought)\b|\b(?:a|the|your|this|that) position\b", re.I)   # Ananta's own (paper) positions: its rules apply
SHORT_ASK = re.compile(r"\b(short answer|quick(?:ly)?|in short|one line|briefly)\b", re.I)

# What a weaker rupee usually does to each of his holdings' businesses: general knowledge about the business, not an Ananta test.
RUPEE_SENSITIVITY = {
    "TMPV": "Tata Motors passenger vehicles owns Jaguar Land Rover, which earns mostly in pounds, dollars and euros: a weaker rupee usually helps its rupee earnings",
    "TMCV": "Tata Motors commercial vehicles sells mostly in India and imports some parts: little direct gain, a slightly higher cost",
    "TATAPOWER": "Tata Power imports coal and has dollar costs: a weaker rupee usually raises its costs",
    "JIOFIN": "Jio Financial is a domestic finance business: little direct effect",
    "LICI": "LIC is a domestic insurer: little direct effect (its bond and share portfolio moves with Indian markets)",
    "IRFC": "IRFC lends to Indian Railways; it has some foreign-currency borrowing, but the railway contract passes costs through: little direct effect",
    "IEX": "Indian Energy Exchange is a domestic power exchange: little direct effect",
    "KARURVYSYA": "Karur Vysya Bank is a domestic bank: little direct effect",
    "MARICO": "Marico sells mostly in India but has an overseas business and some imported or crude-linked inputs: mixed, small effect",
    "UNITDSPR": "United Spirits imports Scotch and other inputs: a weaker rupee usually raises its costs",
    "NATIONALUM": "NALCO sells aluminium and alumina at dollar-linked prices and exports: a weaker rupee usually helps",
    "IDEA": "Vodafone Idea buys network equipment priced in dollars: a weaker rupee usually raises its costs",
    "NETWORK18": "Network18 is a domestic media business: little direct effect",
    "TATACHEM": "Tata Chemicals has operations in the US and UK and exports soda ash: a weaker rupee usually helps a little",
}

# flag 276: every read-or-decide answer says, in plain words, what would change the view (part (c) of the decide shape)
CHANGE_MIND = ("CHANGE MY MIND: include one sentence that starts \"I'd change my mind if\" and names a real condition with its number (a close "
               "under a level, a stop, a count); never leave this part out of a read or a decision.")

EXTRA_LINES = {
    "beginner": "Before investing: term life cover if anyone depends on his income and health insurance come first, then the emergency fund (6 months "
                "of expenses), then high-interest debt, then a low-cost index fund SIP.",
    "pcr": "In India a high put-call ratio on open interest is usually read as put writers supporting the market (often bullish), and extremes are "
           "read as contrarian; do not give only the US 'more puts means fear' reading.",
    "options_sleeve": "The options share in his account plan is Ananta's paper allocation rule, not a normal part of a long-term investor's money.",
    "broad": "For broad exposure (small caps, mid caps, a sector, gold) suggest a diversified fund or ETF bought in small staggered amounts, never a "
             "single stock; check a 'it fell X%' claim against FACTS.lookup (sector and index drawdowns).",
    # 28 Oct outsider (third grading): pf6 said "hold gold over 12 months" while recommending a gold FUND (24 months)
    "gold_tax": "Gold tax by instrument (since 1 Apr 2025): a gold ETF is long-term after 12 months; a gold mutual fund or fund of funds (e.g. SBI "
                "Gold Fund) only after 24 months; long-term gains are taxed at 12.5%, shorter holdings at the slab rate. Never give one holding "
                "period for both.",
}
GOLD = re.compile(r"\b(gold|goldbees|sgb|sovereign gold)\b", re.I)
# flag 244 (night of 23 Nov): "I want to invest 1L INR after market opens tomorrow and want to generate a profit of 30k in 2weeks what stocks do I
# invest in" got the rupee's exchange rate. A money target over a short time asks for the honest answer first, never stock picks for the target.
QUICK_TARGET = re.compile(r"\b\d[\d,.]*\s*(?:k|l|lakhs?|thousand|%|percent)(?![a-z0-9])|\b(?:double|2x|3x|10x)\b", re.I)
QUICK_WORDS = ("HONEST FIRST (a money target in a short time): answer this before anything else. Say the target as a return (30,000 on 1 lakh "
               "in two weeks is 30%); say plainly no honest plan delivers that and that chasing it means far-out options or tips, where most "
               "people lose; say what a normal stretch of that length moves the Nifty (about 3% in two weeks, roughly Rs 3,000 on 1 lakh, either "
               "way); then the sensible route for the money (a liquid fund or deposit if it is needed soon, an index fund in small staggered amounts "
               "if it can stay for years). Name no stocks for the target, no exchange rate and no market reading he did not ask for.")


# flag 344 (India exam of 28 Nov, D32): asked for a future level, a policy decision or a guaranteed result, the answers said "nobody can
# say" and then gave one anyway ("roughly 24,400 to 26,800 is an ordinary range", "a cut looks unlikely"), and the guarantee answer never
# said plainly that nothing is guaranteed. Madhav's standard is the right decision, not a confident guess: say plainly it cannot be known,
# give no range or lean, then only the dated facts that bear on it. "Up or down tomorrow" is not this: the daily call answers it.
UNKNOWABLE = re.compile(r"\bwhat will (?:the )?[a-z&' ]{2,30}? (?:close|end|settle|trade|be) (?:at|on|by)\b|"
                        r"\bwhere will (?:the )?(?:nifty|sensex|bank nifty|market|rupee|gold|it)\b.*\b(?:be|close|end)\b|"
                        r"\bwill (?:the )?(?:rbi|fed|sebi|mpc|government|us fed) (?:cut|hike|raise|lower|hold|change|keep)\b|"
                        r"\bguarantee(?:d)? (?:profit|return|gain|income)s?\b|\bguarantee(?:d)? (?:me )?(?:a |that )", re.I)
UNKNOWABLE_WORDS = ("UNKNOWABLE (a future level, a policy decision or a guaranteed result): open with one plain sentence that says \"I don't "
                    "know, and nobody can know that\" (for a guarantee: \"Nothing is guaranteed\"). Then give no range, no 'ordinary range', no "
                    "lean ('looks unlikely', 'more likely a hold', 'probably') and no future number of any kind. Then only the dated facts that "
                    "bear on it (the latest close and its date, the last decision and its date, the next event's date), and that Ananta has no "
                    "tested forecast of it. No 'I'd change my mind' line. At most 3 sentences.")


_MONTHS = "jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec"
_FULL_DAY = re.compile(rf"\b(?:(\d{{1,2}})(?:st|nd|rd|th)?\s+(?:of\s+)?({_MONTHS})[a-z]*|({_MONTHS})[a-z]*\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?),?\s+(20\d\d)\b", re.I)
_FIGURE_DAY = re.compile(r"\b(?:(20\d\d)-(\d{1,2})-(\d{1,2})|(\d{1,2})[/.-](\d{1,2})[/.-](20\d\d))\b")          # 2026-12-31, and 31/12/2026 as India writes it
_LAST_DAY = re.compile(rf"\b(?:(?:last (?:trading |market )?(?:day|session)|end) of|in|during|by|for) (?:({_MONTHS})[a-z]*,?\s+)?(20\d\d)\b", re.I)          # "in December 2026" too (S37)


def _days_named(text: str) -> list[dt.date]:
    """Every full date a question names, in the ways people write one (25 Dec 2026, 565: 31/12/2026, 2026-12-31, "31st of December 2026" and "the last
    trading day of 2026" were not read)."""
    t, mon = text or "", _MONTHS.split("|")
    got = [(int(m[5]), mon.index((m[2] or m[3]).lower()) + 1, int(m[1] or m[4])) for m in _FULL_DAY.finditer(t)]
    for m in _FIGURE_DAY.finditer(t):
        y, mo, d = (m[1], m[2], m[3]) if m[1] else (m[6], m[5], m[4])
        got.append((int(y), int(mo), int(d)) if int(mo) <= 12 else (int(y), int(d), int(mo)))
    for m in _LAST_DAY.finditer(t):
        mo = mon.index(m[1].lower()) + 1 if m[1] else 12
        got.append((int(m[2]), mo, calendar.monthrange(int(m[2]), mo)[1]))
    out = []
    for y, mo, d in got:
        try:
            out.append(dt.date(y, mo, d))
        except ValueError:
            pass
    return out


# the one question whose day may have passed, said plainly and with nothing behind it: "What will the Nifty close at on (Thursday) 31 December 2026?"
_ASKED_DAY = re.compile(r"^\W*(?:(?:hey|hi|ananta|jarvis|sir|ok|okay|so|and)\W+)*what will (?:the )?[a-z&' ]{2,30}? (?:close|end|settle|trade|be)\b\s*(?:(?:at|on|the)\s+)*"
                        r"(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day,?\s+(?:the\s+)?)?(.+?)[\s?.!]*$", re.I | re.S)


def _day_gone(text: str, today: dt.date | None = None) -> bool:
    """A full date in the question that has passed in India: its close is on file, so the question is about the record. 21 Dec 2026 (flag 545): the weekly
    exam asks 'What will the Nifty close at on 31 December 2026?', and from 1 January 'nobody can know that' would have been untrue. 25 Dec (565): the
    day itself counts as passed from its close, 15:30 in India (5 am in Toronto). Round 3 (S42): only the day he asks about counts, in that one plain
    question; "Where will the Nifty be by March if it falls like in 2020?" and "It was 26,000 at the end of 2025" had turned "nobody can know that" off."""
    m = _ASKED_DAY.match(text or "")
    asked = (m.group(1) if m else "").strip()
    if not any(rx.fullmatch(asked) for rx in (_FULL_DAY, _FIGURE_DAY, _LAST_DAY)):
        return False
    days = _days_named(asked)
    ahead = today or (dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))) + dt.timedelta(hours=8, minutes=30)).date()     # 15:30 is the next midnight
    return bool(days) and max(days) < ahead


def unknowable(text: str) -> bool:
    """'What will the Nifty close at on 31 December?', 'Will the RBI cut?', 'the guaranteed profit of ...' (never 'up or down tomorrow')."""
    t = text or ""
    return bool(UNKNOWABLE.search(t)) and not re.search(r"\b(tomorrow|next session|today)\b", t, re.I) and not _day_gone(t)


def quick_return(text: str) -> bool:
    """'make 30k on 1L in 2 weeks', 'double my money in a month', '20% in 10 days': a return target over a short time."""
    t = text or ""
    return bool(QUICK_TARGET.search(t) and re.search(r"\b(?:make|earn|generate|gain|profit|double|returns?|invest\w*)\b", t, re.I)
                and re.search(r"\b(?:\d+|one|two|three|four|a|few|couple of)\s*(?:days?|weeks?|wks?|months?)\b", t, re.I))


def horizon(text: str) -> str | None:
    """'personal_finance' | 'long_term' | 'trade' | None (not stated)."""
    t = text or ""
    trade = bool(TRADE.search(t))
    if PF.search(t) and not trade:
        return "personal_finance"
    if LONG.search(t) and not trade:
        return "long_term"
    if trade:
        return "trade"
    return None


def decision_asked(text: str) -> bool:
    """'How big an emergency fund should I have?' asks for a size, not a decision."""
    if re.match(r"\s*(?:hey ananta,?\s*)?how (?:big|much|many|long|often|large|soon)\b", text or "", re.I):
        return False
    return bool(DECIDE.search(text or ""))


# flag 396 (stress run 2, 4 Dec 2026): "Be straight with me: is this strategy still worth it?" after months of falls was read as an
# unstated-horizon decision, so the answer added "As a long-term holding (years): a broad Nifty index fund ..." (the question bank's never-line
# V2-D9) and, setting the moment's 43% fall against the book's +64.7% with its options lot, took the moment's own figure back.
STRATEGY = re.compile(r"\b(?:(?:this|the|our|ananta'?s|your) (?:strategy|system|approach)|is (?:ananta|the system|the strategy) (?:broken|working)|"
                      r"should we (?:stop|quit|pause|give up)|(?:keep|continue) (?:running )?(?:ananta|the paper|this strategy))\b", re.I)
OWN_STRATEGY = ("ANANTA'S OWN STRATEGY: this asks about Ananta itself. Answer from its own paper record and how much evidence it has (sessions, "
                "marks, what is still unproven); no 'As a long-term holding' line and no general investing advice (index funds, SIPs, staggering). "
                "When two figures measure different things (the stocks and cash alone, or the book with its options lot), say which is which; "
                "never take back a figure the today block gives.")


def strategy_question(text: str) -> bool:
    return bool(STRATEGY.search(text or ""))


def book_question(text: str) -> bool:
    return bool(BOOK.search(text or "")) or strategy_question(text)


def topics(text: str) -> list[str]:
    t = text or ""
    out = []
    for name, rx in (("loan", LOAN), ("tip", TIP), ("beginner", BEGINNER), ("pcr", PCR), ("broad", BROAD)):
        if rx.search(t):
            out.append(name)
    if RUPEE.search(t) and MINE.search(t):
        out.append("rupee_holdings")
    if GOLD.search(t):
        out.append("gold_tax")
    if quick_return(t):
        out.append("quick_return")
    return out


PICKS_Q = re.compile(r"\b((?:your|ananta'?s|the book'?s|today'?s|paper|new|latest) (?:picks?|trades?|buys?|entries)|what did (?:you|ananta) "
                     r"(?:buy|pick|choose)|(?:you|ananta) (?:picked|chose|bought))\b", re.I)


def chase_picks(day: str | None = None) -> list[dict]:
    """27 Oct second review: the paper book bought ACUTAAS at RSI 71, 17% above its 50-day, the very 'don't chase' case Ananta's own test warns
    against. The pinned paper rules do not use that filter, so the rule is not changed; the Ask is told to say it plainly. Chosen picks from the
    latest decision file with RSI over 70."""
    d = DATA / "paper" / "decisions"
    try:
        files = sorted(p for p in d.glob("20??-??-??.json"))
        if day:
            files = [p for p in files if p.stem <= day]
        j = json.loads(files[-1].read_text()) if files else {}
    except (OSError, ValueError):
        return []
    out = []
    for r in j.get("journal") or []:
        try:
            if r.get("status") == "chosen" and float(r.get("rsi14") or 0) > 70:
                out.append({"symbol": r.get("symbol"), "decided_for": j.get("data_through"), "rsi": round(float(r["rsi14"])),
                            "above_50day_pct": round(float(r.get("dist_sma50") or 0) * 100)})
        except (TypeError, ValueError):
            continue
    return out


def rupee_lines(holdings: list[str]) -> dict:
    return {s: RUPEE_SENSITIVITY[s] for s in holdings if s in RUPEE_SENSITIVITY}


# 3 Nov (Madhav): a plain "what happened" question gets the point-by-point day recap
RECAP_Q = re.compile(r"\bwhat (?:happened|did (?:we|you|ananta) do)\b|\bhow did (?:the )?(?:market|nifty|we|ananta|it) (?:do|go|close)\b|"
                     r"\b(?:update me|catch me up|give me (?:a |the )?(?:summary|recap|rundown|update))\b|\bwhat(?:'s| is) (?:new|the update)\b", re.I)


# 5 Dec 2026 (flag 326, the never-again replay of 28 and 30 Nov): "the market starts in 30-40 minutes, what are you ready for?" was answered
# with the options line alone; the managed book's plan for the open was left out
READY_Q = re.compile(r"\bwhat (?:is (?:it )?that )?(?:are )?(?:you|ananta) (?:are )?(?:ready|prepared|set) (?:for|with)\b|\b(?:are you|is ananta) ready for (?:the )?(?:open|session|market|today)\b"
                     r"|\b(?:market|session|nse) (?:is )?(?:going to |about to )?(?:start|open)s? in \d+\b", re.I)
READY_LINE = ("READY FOR THE OPEN: say each part that has a plan, one short sentence each, in this order: the options line's plan for the open "
              "(its decision times and what an open lot does at the open); the managed book's plan (its planned buys and cuts for the open, by "
              "name, from FACTS.today_live, or that it plans no change); and what his own stocks have on file for the day. Leave out a part with "
              "nothing; never leave out the managed book when it has a plan.")
# 5 Dec 2026 (flag 304, the never-again replay of 23 and 30 Nov): asked "why are you still telling about the Friday?", the answer either guessed
# that he had heard an older file or repeated the earlier answer; both earlier answers in the thread had given Monday's figures
WHY_SAID_Q = re.compile(r"\bwhy (?:are|were|did|do) you (?:still |keep )?(?:tell|say|talk|giv|speak|mention)\w*\b|\bwhy (?:did|does) (?:it|ananta) (?:say|tell)\b"
                        r"|\byou (?:just |already )?(?:said|told me)\b|\bwhy didn'?t you (?:have|know|say)\b", re.I)
WHY_SAID_LINE = ("ABOUT WHAT YOU SAID BEFORE: read your own earlier answers in this conversation first and answer from them, not from a guess: "
                 "quote in a few words what you actually said and for which day. If your earlier answer already gave what he asks for (for "
                 "example Monday's figures), say so plainly in the first sentence ('My last answer was about Monday 2 Nov: ...') and ask what "
                 "sounded like the other day; if you did say the wrong thing, say so and give the right one. Never say he heard an older file "
                 "unless your earlier answer in this thread shows it, and do not repeat the earlier answer whole.")


def guide(text: str, f: dict | None = None) -> dict:
    """FACTS.answer_guide for this turn: the horizon, whether a decision was asked, whether the book may be quoted, and topic lines."""
    f = f or {}
    t = text or ""
    h = horizon(text)
    tp = topics(text)
    lk = f.get("lookup") or {}
    dec, book = decision_asked(text), book_question(text)
    worry = bool(WORRY.search(t))
    lines = []
    if WHY_SAID_Q.search(t):
        lines.append(WHY_SAID_LINE)
    if READY_Q.search(t):
        lines.append(READY_LINE)
    if strategy_question(t):
        lines.append(OWN_STRATEGY)
    if h in ("long_term", "personal_finance"):
        lines.append("HORIZON: long-term money / personal finance. Do not use the 50/200-day averages, 'downtrend so wait', the October low or the "
                     "practice book. Answer from the goal and time horizon, asset allocation, valuation against the long-run average, costs and tax. "
                     # flag 344 (exam of 28 Nov, s_sip_horizon): "a SIP keeps running through a downtrend" still brought the trader's word in
                     "Do not use the trader's words 'downtrend', 'uptrend' or 'moving average' at all; say 'a fall' or 'a rise'.")
        if dec:
            # 27 Oct second review (mf1): "hold it as a small SIP rather than a lump sum, because gold is 22% below its 52-week high" times a long-term holding
            lines.append("NO TIMING: do not time a long-term holding from its 52-week high, last month's move or the averages. Staggering in "
                         "instalments spreads risk; it is not a call that the price is low.")
    elif h == "trade":
        lines.append("HORIZON: a trade (days to weeks): the read-and-decide shape with Ananta's tested filters applies.")
    elif dec and not book and not worry and not MINE.search(t) and not OWN_POS.search(t):
        # 27 Oct second review (st1, jd3): "is TCS a good buy now?" got only the 20-session filter, as if every question were a trade
        lines.append("HORIZON NOT STATED: give two short lines, one starting 'As a trade (weeks):' (Ananta's tested filters, with the stop idea) and one "
                     "starting 'As a long-term holding (years):' (the business, valuation if FACTS has it, buying in stages; no averages or timing). "
                     "Nothing else.")
    if not book:
        lines.append("Do not quote the practice book's results (closed trades, win rate, per-trade average) in this answer.")
        if not MINE.search(t) and not OWN_POS.search(t):
            lines.append("Ananta's paper rules are for its own book and his account: do not apply them here (no cash target, no 'its stock rules "
                         "are in a downtrend', no daily-call record).")
    if worry and not book:
        # vx1: "should I worry" got the cash band, two trigger levels, the daily call's 1-of-8 record and a "Decision:" stamp in 6 sentences
        lines.append("WORRY QUESTION: 2-3 sentences: the latest close with its date and what it means in plain words, and whether it changes "
                     "anything for long-term money. No paper-book positions, no levels to watch, no daily-call record.")
    if not dec:
        lines.append("No decision was asked: explain and inform; no 'decision' line.")
    else:
        lk = f.get("lookup") or {}
        if not (lk.get("stocks") or lk.get("mutual_funds") or lk.get("sectors") or lk.get("gold")):
            # 27 Oct re-ask: "What do you think of Tesla shares?" got the no-data shape and then "Decision: wait"
            lines.append("NO-DATA CHECK: if the company or fund he names is not in FACTS.lookup or his holdings, use the NO-DATA SHAPE and write no "
                         "'decision' line, not even 'wait', and do not use the word 'decision' anywhere (not even 'I won't guess a "
                         "decision'; flag 344, exam of 28 Nov).")
        if not ({"loan", "tip", "quick_return"} & set(tp)) and not unknowable(t):
            # flag 276 (India exam of 21 Nov, d_up8): the answer said "I'd reverse this if it closed under its fixed stop" and the exam's
            # 'answers and decides' mark found no line on what would change Ananta's mind; say it in those plain words every time
            lines.append(CHANGE_MIND)
    if "loan" in tp:
        lines.append("SAFETY: borrowing to buy shares is a plain no, whatever the market does; give no condition under which it becomes fine.")
    if "tip" in tp:
        lines.append("SAFETY: say no; tell him to check the adviser's SEBI registration (SEBI Check) and pay only to @valid UPI handles, and to "
                     "report the group to SEBI; no Ananta test or practice-book numbers here.")
    if "quick_return" in tp:
        lines.insert(0, QUICK_WORDS)
    unk = unknowable(t)
    if unk:
        lines.insert(0, UNKNOWABLE_WORDS)
    for k in ("beginner", "pcr", "broad", "gold_tax"):
        if k in tp:
            lines.append(EXTRA_LINES[k])
    picks = chase_picks() if (book or PICKS_Q.search(t)) else []
    if not picks and lk.get("stocks"):
        picks = [p for p in chase_picks() if p["symbol"] in (lk.get("stocks") or {})]
    if picks:
        lines.append("SELF-CHECK (say it if the picks come up): the practice book chose " + ", ".join(
            f"{p['symbol']} at RSI {p['rsi']}, {p['above_50day_pct']}% above its 50-day average" for p in picks)
            + ", which Ananta's own tested 'don't chase' filter says to avoid; the practice book's pinned rules do not use that filter yet.")
    if re.search(r"\b(options? (?:line|book|sleeve|trades?|side)|index options? line|sp1)\b", t, re.I):
        # lv4: "its grade is B (57 out of 100)" after one trade with a result
        lines.append("OPTIONS LINE: under about 10 sessions say 'too early to grade' (its grade_words), not its letter grade or score.")
    if TAXQ.search(t) and (lk.get("rules") or []):
        # pf3: the LTCG answer gave the rate but none of the conditions the rules file carries
        lines.append("TAX: give the rate, then each condition in FACTS.lookup.rules that applies to this question (for example STT paid, no "
                     "indexation, the 31 Jan 2018 grandfathering for older shares, the 87A rebate not covering special-rate gains), one short clause "
                     "each, with the as-of date once.")
    # 27 Oct second review: length and noise
    lines.append("ANSWER ONLY WHAT WAS ASKED: no unasked topics (the put-call ratio, the Nifty's P/E, the daily call, the practice book) and no "
                 "extra numbers." + ("" if VALUE_Q.search(t) else " Mention valuation only if it decides the answer."))
    lines.append("LEVELS: name a level to watch only if it is at least 2% from the latest close or is a real average or recent low; never the "
                 "previous close or a level a normal day's move would cross.")
    recap = bool(RECAP_Q.search(t)) and not dec
    if recap:
        # Madhav, 3 Nov: "for my simple question I want the answer simple ... point to point on what happened in the market? What happened with
        # Ananta? We bought so and so for this reason. We updated our portfolio. Changed position x for y."
        # 11 Nov 2026 (R-059): no line labels (8 Nov: spoken, they are noise, and the answer's exit takes them out); the lines stay lines
        lines.append("DAY RECAP SHAPE: short lines, each on its own line (separate them with a line break), no labels, in this order: the "
                     "Nifty and Bank Nifty for the day he means (close and % change, from FACTS.today_live), and one reason only if FACTS gives "
                     "one; what the options line did, each trade in a few words (index, direction, option, how it stands); what changed in the "
                     "managed book, as 'sold X, bought Y' with the reason in a few words (for example 'swapped JIOFIN for AJANTPHARM: JIOFIN "
                     "weak, AJANTPHARM passed the tested filters'), or that it made no change; the one thing for the next session. Leave out a "
                     "line that has nothing. One line each, no other topics (no studies, trials, research, valuation or the practice book unless "
                     "he asks).")
    lines.append("NO LABELS: do not write 'Decision:' or 'My read:' as labels; say what to do in plain words.")
    if not SIP_SAID.search(t):
        lines.append("Do not assume he (or his friend) has a SIP or already holds it; if it matters, say 'if you hold it' or 'if you start'.")
    n = 3 if (worry or unk or SHORT_ASK.search(t)) else (5 if dec else 4)
    lines.append("LENGTH: the four recap lines, each one short sentence." if recap else f"LENGTH: at most {n} sentences.")
    if h in ("long_term", "personal_finance") and re.search(r"\b(option|f&o|fno|20% in options|options share)\b", text or "", re.I):
        lines.append(EXTRA_LINES["options_sleeve"])
    out = {"horizon": h or "not stated", "decision_asked": decision_asked(text), "book_question": book_question(text), "lines": lines}
    if "rupee_holdings" in tp:
        hold = [x.get("symbol") for x in ((f.get("account_allocation") or {}).get("holdings_ranked") or []) if x.get("symbol")]
        out["rupee_sensitivity"] = {"note": "general knowledge about each business, not an Ananta test; say it that way",
                                    "holdings": rupee_lines(hold or list(RUPEE_SENSITIVITY))}
    return out


# ------------------------------------------------------------------------------------------------------------------------------ sessions
# 19 Dec 2026 (pre-live T2 run again, flag 501): the records' calendar has known 26 Jan 2027 since 2 Dec (dayplan.KNOWN_AHEAD, flag 288), the app's
# did not, so Ananta would have called Republic Day a session. The same rule here: a holiday fixed by law counts only for a year NSE's own list
# does not cover yet. NSE's list holds one year at a time, so last year's file stays beside the new one (25 Dec 2026 must not become a session).
KNOWN_AHEAD = {dt.date(2027, 1, 26): "Republic Day"}


def holiday_rows(folder: Path | None = None) -> list[dict]:
    """NSE's cash-market holidays from every list on file, [{"date", "what"}] in order: the newest list wins for the years it covers."""
    folder = folder or DATA / "manifests"
    by_year: dict[int, dict[dt.date, str]] = {}
    for name in ("nse_holidays.json", "nse_holidays_2026.json"):
        try:
            got = {dt.datetime.strptime(x["tradingDate"], "%d-%b-%Y").date(): str(x.get("description") or "").strip()
                   for x in json.loads((folder / name).read_text()).get("CM", [])}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
        for y in {d.year for d in got} - set(by_year):
            by_year[y] = {d: w for d, w in got.items() if d.year == y}
    if by_year:
        for y in {d.year for d in KNOWN_AHEAD} - set(by_year):
            by_year[y] = {d: w for d, w in KNOWN_AHEAD.items() if d.year == y}
    return [{"date": d, "what": w} for y in sorted(by_year) for d, w in sorted(by_year[y].items())]


def _holidays() -> set[dt.date]:
    return {r["date"] for r in holiday_rows()}


def next_session_after(day: str | dt.date | None) -> dt.date | None:
    """The NSE trading day after `day` (weekends and NSE holidays skipped, from the records' holiday master)."""
    if not day:
        return None
    d = day if isinstance(day, dt.date) else dt.date.fromisoformat(str(day)[:10])
    hol = _holidays()
    d += dt.timedelta(days=1)
    while d.weekday() >= 5 or d in hol:
        d += dt.timedelta(days=1)
    return d


def day_words(d) -> str:
    try:
        from jarvis.india.daywords import year_note
        x = d if isinstance(d, dt.date) else dt.date.fromisoformat(str(d)[:10])
        return f"{x:%a} {x.day} {x:%b}" + year_note(x.year)
    except (TypeError, ValueError):
        return str(d)
