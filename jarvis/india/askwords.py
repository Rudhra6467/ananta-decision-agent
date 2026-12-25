"""Plain words on every India Ask answer, written or spoken (Madhav, 27 Oct: "making it simpler and easier to understand ... converting the
database language to human language before showing and telling me").

Every answer (code-built or the model's) passes words() in ask.finish(): study and teacher-card codes become what they test ("TWT-H22" ->
the stocks teacher's "-7% stop" test, "XO1" -> Ananta's crossover test), verdict labels become what they mean (REJECTED -> did not hold),
exit and timing codes become times and words (D2 -> 09:45, ATRSTOP -> a stop at the usual daily swing), R units and basis points become
plain amounts, and field names become words. The codes stay in the answer's "evidence" list (shown on tap), never in what is read or heard.
The screens have their own pass (jarvis/india/plain.py); this one is for Ask.
"""
from __future__ import annotations

import re
import time

STUDIES = {
    "XO1": "Ananta's moving-average crossover test", "SR1": "Ananta's support-and-resistance test", "TS1": "Ananta's trailing-stop test",
    "GP1": "Ananta's opening-gap test", "HG1": "Ananta's hedging test", "FII1": "Ananta's foreign-flows test", "DII1": "Ananta's domestic-flows test",
    "FX1": "Ananta's rupee test", "CP1": "Ananta's candlestick test", "VL1": "Ananta's valuation test", "BT1": "Ananta's low-beta test",
    "OS1": "Ananta's option-spread test", "CA1": "Ananta's corporate-actions test", "F06": "the put-protection test", "E02": "the exit test",
    "E04": "the exit test", "C06": "the futures-positioning test", "P01": "the entry test", "H12F": "a follow-up test of a teacher's idea",
    "H18F": "a follow-up test of a teacher's idea", "SP1": "the options line", "SP3": "the positional playbook", "SZ2": "the sizing study",
    # 29 Oct audit (map class F): studies the voice's facts carry that had no plain name
    "F01": "the sell-a-straddle test", "F02": "the expiry-eve strangle test", "F03": "the option-chain shape test", "F04": "the futures open-interest test",
    "GK1": "the time-decay test", "I01": "the first-hour test", "I05": "the expiry-afternoon test", "IB1": "the opening-range breakout test",
    "MS1": "the intraday-patterns test", "V03": "the IPO test",
    # 30 Oct, Phase 3 of the plan
    "DR1": "the expiry-day option-selling test", "FP1": "the long-term factor test", "CL1": "the combination lab",
    "G01": "the exit book", "RX1": "Ananta's test of the 12 reconstruction drafts", "G02": "the gate", "K02": "the daily-call study", "R01": "the calibration check", "PW-HF-CHRONOS": "the Chronos forecast study",
    # 28 Nov (flag 281): the news study of 25 Nov
    "NC1": "the news study: after company news, does a confirmed move go on or fade",
}
VERDICTS = {"VALIDATED": "held up", "CONDITIONAL": "held up, weaker in one period", "REJECTED": "did not hold",
            "OPPOSITE": "the opposite showed up", "INCONCLUSIVE": "not enough data to judge"}
VERBS = {"VALIDATED": "held up", "CONDITIONAL": "held up, but weaker in one period", "REJECTED": "did not hold",
         "OPPOSITE": "came out the opposite way", "INCONCLUSIVE": "had too little data to judge"}
POINTS = {"D0": "09:15", "D1": "09:30", "D2": "09:45", "D3": "10:15"}


def window_words() -> str:
    """The options line's decision times in one phrase, from POINTS (11 Nov 2026, R-024: the window was said three ways)."""
    t = list(POINTS.values())
    return ", ".join(t[:-1]) + " and " + t[-1]
EXITS = {"ATRSTOP": "a stop at the usual daily swing", "T1515": "the 15:15 exit", "NEXTOPEN": "the next morning's open", "EOD": "the close",
         # 28 Oct outside round 3: "exit ORSTOP" reached an answer
         "ORSTOP": "a stop at the other side of the first 15 minutes' range", "T1130": "the 11:30 exit", "TRAIL": "a trailing stop"}
FIELDS = {"wrong_if": "the 'wrong if' line", "suggest_inr": "the suggested amount", "paper_moves_today": "today's paper moves",
          "moves_applied": "the moves applied", "data_through": "data up to", "by_campaign": "by family", "win_rate": "win rate",
          "stale_inputs": "stale inputs", "account_allocation": "your account plan", "indicator_knowledge": "Ananta's test results",
          "market_context": "the market background", "book_stats": "the book's numbers", "beta_vol": "beta and volatility",
          "reconstruction_detail": "last night's review", "decisions_for_next_session": "the plan for the next session"}
TEACHER = {"TWT": "the YouTube stocks teacher's", "OPT": "the YouTube options teacher's", "M": "a YouTube teacher's"}
# 27 Oct outside review: in-house words that reached his answers, said the way a person would (each replacement is idempotent)
JARGON = [
    (re.compile(r"\b(?:the )?liquid[- ]250(?: stocks| names| universe)?\b", re.I), "the 250 most traded stocks"),
    (re.compile(r"\bresearch book\b"), "practice book"),
    (re.compile(r"\b(?:[Tt]he |[Mm]y )?(?:FACTS\.)?lookup\b(?! (?:table|page))"), "Ananta's data"),
    (re.compile(r"\bfull suggestion\b"), "suggested change"),
    (re.compile(r"\bstudy fill(s?)\b"), r"ideal price\1"),
    (re.compile(r"\brealistic fill(s?)\b"), r"realistic price\1"),
    (re.compile(r"\bscored (sessions?|trades?|calls?)\b"), r"\1 with a result"),
    (re.compile(r"\b(?:the |a )?5% daily loss stop\b"), "the rule that stops trading for the day after a 5% loss"),
    (re.compile(r"\b(?:the |a )?22% pause\b"), "the rule that pauses trading after a 22% fall"),
    # 27 Oct second review: no 'flexi-cap index fund' exists; the broad-market index fund is a Nifty 500 index fund
    (re.compile(r"\bflexi[- ]?cap index funds?\b", re.I), "Nifty 500 index fund"),
    # 30 Oct replay (JARGON): "climbs the staircase", "no family was positioned", and a facts key echoed in brackets "(drafts waiting total.count)"
    (re.compile(r"\bclimbs? the (?:evidence )?staircase\b"), "moves up the fixed steps a rule must pass (the evidence staircase)"),
    (re.compile(r"\bno (?:rule )?family was positioned for\b"), "no rule was watching for"),
    (re.compile(r"\bno (?:rule )?family was positioned\b"), "no rule was watching"),
    (re.compile(r"\s*\((?:[a-z_]+ ?)+\.[a-z_]+\)"), ""),
    # 30 Oct outside grade of the v2 prompt (B+): the terms the grader called jargon
    (re.compile(r"\b(?:random )?control stocks?\b"), "random-pick stocks (the control, to tell skill from luck)"),       # not "5 random random-pick stocks" (565, S36)
    (re.compile(r"\b(?:the )?index options line\b"), "the options line (at most one option lot per index a day on paper)"),
    (re.compile(r"\brealistic prices\b"), "prices with the usual slippage"),
    (re.compile(r"\breference traders?\b"), "the comparison traders (hindsight, informed and random picks)"),
    (re.compile(r"\boversold[- ]reversal exits?\b"), "exits of the reversal buys (bought when oversold)"),
    (re.compile(r"\btrial sessions?\b"), "practice sessions of the 20 needed"),
    (re.compile(r"\bthe reviewer's second opinion\b"), "the second opinion (an independent reviewer checks the morning note)"),
    # 2 Nov: "flag 60" stays as it is, the same number My flags shows (it was spoken as "the fix request (number 60)", a second name)
    (re.compile(r"\bcount fires\b"), "count how often it fires"),
    (re.compile(r"\b(?:the |our |a )?strict bar\b"), "the strict pass mark"),   # 7 Nov: "at a strict bar" had become "at a the strict pass mark"
    (re.compile(r"\bour the strict pass mark\b"), "the strict pass mark"),
    (re.compile(r"\breference traders' best trips\b"), "the comparison traders' best trades"),
    # 2 Nov moment harness (JARGON): "for three families", "the managed book's first fills", "the 7 pm Toronto run"
    (re.compile(r"\b(two|three|four|five|six|several|\d+) (?:rule |strategy )?families\b"), r"\1 kinds of buy rule"),
    (re.compile(r"\b(?:rule |strategy )?families\b"), "kinds of buy rule"),
    (re.compile(r"\bfirst fills\b"), "first paper buys"),
    (re.compile(r"\bfills\b(?= (?:are|were|will be) (?:booked|recorded))"), "paper buys and sells"),
    (re.compile(r"\bthe (\d{1,2}(?::\d{2})? ?[ap]m) Toronto run\b"), r"the evening review at \1 Toronto time"),
    # the model's decision stamp (answer_guide: no labels), only at the start of a sentence
    (re.compile(r"(^|[.!?]\s+)(?:Decision|My read)\s*:\s*([a-z])"), lambda m: m.group(1) + m.group(2).upper()),
]


def _plural(s: str) -> str:
    """'1 call(s)' -> '1 call', '3 trade(s)' -> '3 trades', a bare 'trade(s)' -> 'trades' (records lines write '(s)')."""
    s = re.sub(r"\b(\d[\d,]*) ((?:[A-Za-z-]+ ){0,2})([A-Za-z]+)\(s\)", lambda m: f"{m.group(1)} {m.group(2)}{m.group(3)}" + ("" if m.group(1) == "1" else "s"), s)
    return re.sub(r"\b([A-Za-z]+)\(s\)", r"\1s", s)

_CARD = r"(?:TWT|OPT|M)-H\d+[A-Z]?"
_STUDY = "|".join(sorted((re.escape(k) for k in STUDIES), key=len, reverse=True))
_CODE = rf"(?:{_CARD}|(?:{_STUDY})(?:-ANY)?)"
CODE_RE = re.compile(rf"(?<![\w-]){_CODE}(?![\w-])")
SNAKE_RE = re.compile(r"(?<![\w/.:@])[a-z]+(?:_[a-z0-9]+)+(?![\w/(])")
LEFT_RE = re.compile(rf"(?<![\w-])(?:{_CARD}|{_STUDY}|ATRSTOP|T1515|NEXTOPEN|VALIDATED|CONDITIONAL|REJECTED|OPPOSITE|INCONCLUSIVE)(?![\w-])"
                     r"|(?<![\w/.:@])[a-z]+_[a-z0-9_]+")

_TITLES: dict = {"t": 0, "v": {}}


_NAMES: dict = {"t": 0.0, "v": {}}
# never a stock name, even when a symbol of that spelling exists
NOT_A_STOCK = {"RSI", "VIX", "NSE", "BSE", "IST", "CPI", "GDP", "RBI", "FII", "DII", "ETF", "SIP", "IPO", "USD", "INR", "EPS", "MACD", "ATR", "SMA", "EMA",
               "ROE", "ROCE", "NAV", "AUM", "PE", "PB", "OK", "AI", "API", "SEBI", "NIFTY", "BANKNIFTY", "SENSEX", "FAIL", "PASS", "NOTE", "LIVE", "PAPER",
               "GIFT", "US", "UK", "EU", "FED", "ECB", "WTI", "CAD", "GOLD", "SILVER", "BEES", "ALL", "NEW", "LTD", "TRIM", "TIDY", "REDUCE", "HOLD", "BUY", "SELL",
               "MIS", "NRML", "CNC", "NFO", "MCX", "YES", "NO", "AND", "THE", "FOR", "ONE", "TWO", "MAX", "MIN", "INDIA", "MARCH", "MAY", "JUNE", "JULY"}
_SMALL = {"of", "and", "the", "in", "for"}


def company_names() -> dict:
    """Ticker -> company name as Madhav wants it spoken (30 Oct: "Jio Financial, not JIOFIN"), from the quote book's name list; {} when absent."""
    if time.time() - _NAMES["t"] < 3600:
        return _NAMES["v"]
    out = {}
    try:
        import json
        import os
        from pathlib import Path
        p = Path(os.getenv("ANANTA_INDIA_DATA", os.path.expanduser("~/ananta_data/india"))) / "manifests" / "quotebook_names.json"
        for sym, r in json.loads(p.read_text()).items():
            if not re.fullmatch(r"[A-Z][A-Z0-9&-]{2,}", sym) or sym in NOT_A_STOCK or (r.get("kind") and r.get("kind") != "stock"):
                continue
            name = str(r.get("name") or "")
            norm = str(r.get("norm") or "")
            alias = str((r.get("aliases") or [""])[0] or "")
            # the first alias when it is the same company said shorter (tata power); the norm when the alias is an old name (zomato for Eternal)
            initials = "".join(w[0] for w in name.lower().split() if w not in _SMALL and w not in ("limited", "ltd", "ltd."))
            acronym = bool(alias) and " " not in alias and initials.startswith(alias.lower()) and len(alias) >= 2
            raw = alias if alias and norm and (alias.split()[0] == norm.split()[0] or acronym) else (norm or re.sub(r"\s+(limited|ltd\.?)$", "", name, flags=re.I))
            if not raw or raw.endswith(" of"):
                raw = re.sub(r"\s+(limited|ltd\.?)$", "", name, flags=re.I)
            upper_in_name = {w for w in name.split() if w.isupper() and len(w) <= 5}
            name_words = {w.lower() for w in name.split()}
            said = []
            for w in str(raw).split():
                if w in _SMALL:
                    said.append(w)
                elif w.upper() in upper_in_name or (len(w) <= 3 and w.lower() not in name_words) or (acronym and w.lower() == alias.lower()):
                    said.append(w.upper())          # 9 Nov 2026: a company known by its initials keeps them in capitals (IRFC was said "Irfc")
                else:
                    said.append(w.capitalize())
            out[sym] = " ".join(said)
    except Exception:  # noqa: BLE001
        out = {}
    _NAMES.update({"t": time.time(), "v": out})
    return out


def spoken_names(s: str, names: dict | None = None) -> str:
    """8 Nov 2026 (the outside audit: KALYANKJIL, AJANTPHARM, TMPV spoken as tickers): a ticker standing on its own becomes the company name."""
    names = company_names() if names is None else names
    if not names or not s:
        return s
    return re.sub(r"(?<![\w/.:-])([A-Z][A-Z0-9&-]{2,})(?![\w/&-]|[.:]\w)", lambda m: names.get(m.group(1), m.group(1)), s)


def titles() -> dict:
    """Teacher-card titles by id (from the tested cards the app shows), refreshed every 10 minutes; {} when not available."""
    if time.time() - _TITLES["t"] < 600:
        return _TITLES["v"]
    out = {}
    try:
        from jarvis.india import views
        for c in (views.teachers() or {}).get("cards") or []:
            if c.get("id") and c.get("title"):
                out[str(c["id"])] = str(c["title"]).strip().rstrip(".")
    except Exception:  # noqa: BLE001  the generic name is used
        pass
    _TITLES.update(t=time.time(), v=out)
    return out


def name(code: str, known: dict | None = None) -> str:
    code = code.replace("-ANY", "")
    if code in STUDIES:
        return STUDIES[code]
    m = re.match(r"(TWT|OPT|M)-H\d+", code)
    if m:
        t = (known if known is not None else titles()).get(code)
        return f"{TEACHER[m.group(1)]} “{t[0].lower() + t[1:] if t and not t[:2].isupper() else t}” test" if t else f"{TEACHER[m.group(1)]} test"
    return code


def _paren(m: re.Match, known: dict) -> str:
    """'(study XO1, 2000-2023)' -> '(2000-2023)'; '(TWT-H22)' -> ''; '(TWT-H15, TWT-H22)' -> ''."""
    inner = m.group(1)
    rest = re.sub(rf"\b(?:studies|study|card|cards|test|tests|teacher card)?\s*{_CODE}\s*(?:and|,|;|/)?\s*", "", inner).strip(" ,;/")
    return f" ({rest})" if rest and rest != inner else ("" if not rest else m.group(0))


def words(s: str, known: dict | None = None) -> str:
    """One answer in plain words (idempotent)."""
    if not s:
        return s
    known = titles() if known is None else known
    out = re.sub(rf"\s*\(([^()]*?{_CODE}[^()]*?)\)", lambda m: _paren(m, known), s)
    out = re.sub(rf"\b(?:the )?(?:teacher'?s? card|teacher card|teacher|study|card|test)\s+({_CODE})\b", lambda m: name(m.group(1), known), out)
    out = re.sub(rf"\bthe\s+({_CODE})\s+(?:test|study|card)\b", lambda m: name(m.group(1), known), out)
    out = CODE_RE.sub(lambda m: name(m.group(0), known), out)
    out = re.sub(r"\b(?:decision point|point|at)\s+(D[0-3])\b", lambda m: ("the " + POINTS[m.group(1)] + " decision") if m.group(0).lower().startswith(("decision", "point"))
                 else "at " + POINTS[m.group(1)], out)
    for k, v in EXITS.items():
        out = re.sub(rf"(?<![\w-]){k}(?![\w-])", v, out)
    out = re.sub(r"\(\s*'?(ATR|ATRSTOP)'?\s*,\s*(-?1)\s*\)", "a stop at the usual daily swing", out)
    vb = "|".join(VERDICTS)
    out = re.sub(rf"\b(?:the )?verdict (?:is|was|:)\s*(?:that )?['‘\"]?({vb})\b['’\"]?", lambda m: "it " + VERBS[m.group(1)], out, flags=re.I)
    out = re.sub(rf"\b(?:was|were|is|are|came out|came back|marked)\s+({vb})\b", lambda m: VERBS[m.group(1)], out)
    for k, v in VERDICTS.items():
        out = re.sub(rf"(?<![\w-]){k}(?![\w-])", v, out)
        out = re.sub(rf"\({k.lower()}\)", f"({v})", out)                              # the code-built lines write "(validated)"
    out = re.sub(r"\bRSI\s?\(14\)", "RSI", out)
    out = re.sub(r"([+-−]?\d+(?:\.\d+)?)\s?R\b(?!\w)", lambda m: f"{m.group(1)} times the risk taken", out)
    out = re.sub(r"([+-−]?\d+(?:\.\d+)?)\s?(?:bps?|basis points)\b", lambda m: f"{float(m.group(1).replace('−', '-')) / 100:+.2f}%", out)
    for k, v in FIELDS.items():
        out = re.sub(rf"`?(?<![\w/.]){k}(?![\w/])`?", v, out)
    out = SNAKE_RE.sub(lambda m: m.group(0).replace("_", " "), out)
    out = re.sub(r"\b(Ananta's [a-z-]+(?: [a-z-]+)? test) (?:test|study)\b", r"\1", out)
    out = re.sub(r"\b(?:on|by|in) (?:Ananta's|the) (Ananta's [^,.;]+ test)", r"in \1", out)
    out = re.sub(r"\b([Tt]he|[Aa]) (Ananta's)\b", r"\2", out)
    out = _plural(out)                                  # before the jargon: '2 scored session(s)' -> '2 scored sessions' -> '2 sessions with a result'
    for rx, v in JARGON:
        out = rx.sub(v, out)
    out = re.sub(r"\b(?:the|The) the\b", lambda m: m.group(0).split()[0], out)
    out = re.sub(r"\(\s*\)", "", out)
    out = re.sub(r"\s+([,.;:])", r"\1", out)
    out = re.sub(r"  +", " ", out).strip()
    out = re.sub(r"((?:^|[.!?]\s+))(it) (came out|did not|held|had)\b", lambda m: m.group(1) + ("It" if m.group(1).strip() or not m.group(1) else m.group(2)) + " " + m.group(3), out)
    out = spoken_names(out)
    return out


def leaks(s: str) -> list[str]:
    """Codes or field names still in an answer (the exam's plain-words check and the tests use it)."""
    return sorted({m.group(0) for m in LEFT_RE.finditer(s or "")})
