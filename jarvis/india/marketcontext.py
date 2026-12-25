"""Ask's market context (Madhav, 26 Oct 2026: "rupee-dollar, FII flows, global cues aren't in its facts, so it can't read why a gap opened or why the rupee's
moving"): the records' `market_context` section (rupee same day from the Kite USDINR future, dollar index, Brent, US yields and indices, the two fear gauges,
FII/DII cash) in Ask's facts, and an instant answer for a short plain question about one of them.

Every reading is said with its as-of date; the FRED series lag by days and are never called live. The section explains, it never predicts: the studies of
26 Oct (XO1, FX1, FII1, DII1, TWT-H43) found no edge in any of it, and the tested line is said whenever he asks what to do about a reading. "Why did the
Nifty gap down?" goes to the model, which has the same section in its facts and says what it can and cannot tie to the move.
"""
from __future__ import annotations

import json
import re

from jarvis.india import views
from jarvis.india.views import DATA

WHAT = {
    "rupee": r"\brupee\b|\busd ?/? ?inr\b|\bdollar[- ]rupee\b|\brupee[- ]dollar\b|\binr\b",
    "us": r"\bs ?&? ?p ?500\b|\bnasdaq\b|\bwall street\b|\bus (?:market|markets|close|stocks|indices)\b|\bhow did (?:the )?(?:us|america)\b|\boverseas\b|\bglobal (?:cues|markets)\b",
    "crude": r"\bcrude\b|\bbrent\b|\boil price",
    "yield": r"\b(?:us )?10[- ]?year\b|\bus yields?\b|\btreasur(?:y|ies)\b|\bbond yields?\b",
    "dollar": r"\bdollar index\b|\bdxy\b|\bstrong dollar\b|\bweak dollar\b",
    "vix": r"\bvix\b|\bfear gauge\b",
    "flows": r"\bfii\b|\bdii\b|\bfpi\b|\bforeign (?:institutions?|investors?|flows?)\b|\bdomestic (?:institutions?|flows?)\b|\binstitutions?\b",
    "gift": r"\bgift nifty\b|\bsgx nifty\b|\bpre-?open (?:signal|indicator)\b",
}
ORDER = ("rupee", "gift", "crude", "yield", "dollar", "us", "vix", "flows")
# questions the flow leaves to the model, which has the facts and answers in context
NOT_FOR_US = re.compile(r"\b(research|study|studies|analy[sz]e|flag|log it|note it|should (?:we|i)|\bif\b|let'?s|plan to|later|buy|sell|why|because|reason|cause|gap(?:ped|s)?|explain|affect|impact|influence|predict|forecast|will |what if|tested|test|matter|matters|holdings?|my stocks|portfolio|mean for|for me|for us|my money)\b", re.I)
# 27 Oct outside review: "does the rupee matter for my holdings" got a reading and a rule; those now go to the model, which has
# answer_guide.rupee_sensitivity for his holdings. The tested line and the sources are said in plain words (no vendor names, no study codes).
TESTED_WORDS = "Ananta's tests found none of these readings predicts what the Nifty does next: use them to explain a move, never to trade."
LABELS = {"USD/INR, FRED": "The official daily dollar-rupee rate", "broad dollar index": "The dollar index"}
# flag 244 (night of 23 Nov): "I want to invest 1L INR after market opens tomorrow and want to generate a profit of 30k in 2weeks what stocks do I
# invest in" got the rupee's exchange rate: "INR" matched the rupee and nothing stopped it. Money to invest and a profit target go to the model.
MONEY_GOAL = re.compile(r"\b(invest\w*|profit\w*|returns?|earn\w*|suggest\w*|recommend\w*|lakhs?|crores?)\b|\b\d[\d,.]*\s*(?:k|l|cr)\b", re.I)
AMOUNT = re.compile(r"\b\d[\d,.]*\s*(?:k|l|lakhs?|cr|crores?|thousand)?\s*(?:inr|rupees?|rs\.?)(?![a-z])|\b(?:inr|rs\.?)\s*\d[\d,.]*", re.I)
READING_Q = re.compile(r"\b(what|how|where|show|tell|is|are|did|does)\b", re.I)


def _dw(d) -> str:
    import datetime as dt
    try:
        x = dt.date.fromisoformat(str(d)[:10])
        return f"{x:%a} {x.day} {x:%b}"
    except (TypeError, ValueError):
        return str(d)


def _mc(rm: dict) -> dict:
    """The market summary: the file itself when it is newer than the read model's copy. Independent audit, 2 Nov: the copy is taken when the read
    model is built, and the nightly chain refreshes the summary after that, so Ananta said "Monday's P/E isn't in yet" for six hours."""
    copy = rm.get("market_context") or {}
    try:
        f = json.loads((DATA / "manifests" / "market_context.json").read_text())
        if str(f.get("built_at") or "") > str(copy.get("built_at") or ""):
            return f
    except Exception:  # noqa: BLE001
        pass
    return copy


def _poi(p) -> dict:
    import csv
    rows = list(csv.reader(p.read_text(errors="ignore").splitlines()[1:]))
    head = [re.sub(r"\s+", " ", c).strip() for c in rows[0]]
    il, ish = head.index("Future Index Long"), head.index("Future Index Short")
    return {r[0].strip(): int(float(r[il])) - int(float(r[ish])) for r in rows[1:] if r and r[0].strip() in ("FII", "DII", "Client", "Pro")}


def futures_positions() -> dict:
    """Independent audit, 2 Nov: who holds the index futures reached the Ask only through the 08:00 IST reconstruction, though NSE's file lands at
    12:47 pm Toronto, so Ananta said "Monday's positions are not published". The newest file on disk, net index futures per participant and the
    change on the file before. Explains a move; the tests found no edge in it."""
    import datetime as _dt
    files = sorted((DATA / "bronze" / "flows" / "participant_oi").glob("*/fao_participant_oi_*.csv"),
                   key=lambda p: _dt.datetime.strptime(p.stem[-8:], "%d%m%Y"))
    if not files:
        return {"status": "missing"}
    try:
        now, prev = _poi(files[-1]), (_poi(files[-2]) if len(files) > 1 else {})
    except Exception as e:  # noqa: BLE001
        return {"status": "missing", "why": f"{type(e).__name__}"}
    day = _dt.datetime.strptime(files[-1].stem[-8:], "%d%m%Y").date()
    name = {"FII": "foreign institutions", "DII": "domestic institutions", "Client": "clients (retail and others)", "Pro": "proprietary traders"}
    bits = [f"{name[k]} net {'long' if v >= 0 else 'short'} {abs(v):,} contracts" + (f" ({v - prev[k]:+,} on the day)" if k in prev else "") for k, v in now.items()]
    return {"status": "ok", "as_of": day.isoformat(), "net_index_futures": now,
            "words": f"Index futures positions at the close of {_dw(day)} (NSE participant-wise open interest): " + "; ".join(bits) + "."}


def facts_part(rm: dict) -> dict:
    mc = _mc(rm)
    if mc.get("status") != "ok":
        return {"status": mc.get("status", "missing"), "how_to_say_it": "the market-context feed is not built: say so; never state a rupee, crude, yield or US-market reading from memory"}
    def r(x):   # one reading, trimmed
        return {k: x.get(k) for k in ("label", "status", "as_of", "lag_days", "value", "unit", "change_1", "change_5", "change_kind", "source", "contract")} if x else None
    return {"as_of": "each reading carries its own as_of and lag_days", "words": mc.get("words"), "explains": mc.get("explains"), "tested": mc.get("tested"),
            "rupee_same_day": r(mc.get("rupee_same_day")), "macro": {k: r(v) for k, v in (mc.get("macro") or {}).items()},
            "india_vix": r(mc.get("india_vix")), "flows": mc.get("flows"), "gift_nifty": mc.get("gift_nifty"),
            "opening_gaps": mc.get("opening_gaps"),     # 26 Oct: each index's open against the previous close, with the GP1 tested line
            "valuation": mc.get("valuation"),           # 27 Oct: Nifty 50 / 500 / Bank P/E, P/B, yield and their percentiles in 2024-free history
            "futures_positions": futures_positions(),   # 2 Nov audit: the newest participant file (current observation, like the reconstruction reads it)
            "how_to_say_it": mc.get("how_to_say_it")}


def _chg(x: dict) -> str:
    if x.get("change_kind") == "points":
        return f"{x['change_1']:+.2f} points on the day, {x['change_5']:+.2f} over five readings"
    c5 = f", {x['change_5'] * 100:+.1f}% over five readings" if x.get("change_5") is not None else ""
    return f"{x['change_1'] * 100:+.1f}% on the day{c5}"


def _line(x: dict, fmt: str = ",.2f") -> str:
    if not x or x.get("status") != "ok":
        return f"{(x or {}).get('label', 'that reading')} is not available right now."
    lag = f", {x['lag_days']} days behind today" if (x.get("lag_days") or 0) > 1 and "FRED" in str(x.get("source")) else ""
    return f"{LABELS.get(x['label'], x['label'])} {x['value']:{fmt}}{(' ' + x['unit']) if x.get('unit') and x['unit'] != '%' else ('%' if x.get('unit') == '%' else '')} on {_dw(x['as_of'])} ({_chg(x)}{lag})."


LIVE_VIX = True
GIFT_OVERRIDE: dict | None = None        # tests: the GIFT Nifty read to answer with, instead of reaching Zerodha        # 9 Nov: the latest session's VIX close from today's block; a test of the nightly file turns it off


def market_context_flow(text: str) -> dict | None:
    """An instant answer for a short, plain question about the rupee, the US close, crude, yields, the dollar, the fear gauges, FII/DII or GIFT Nifty."""
    from jarvis.india.ask import _reply      # here, not at the top: ask.py imports this module

    if not text or len(text) > 160 or NOT_FOR_US.search(text) or MONEY_GOAL.search(text) or not READING_Q.search(text):
        return None
    t = AMOUNT.sub(" ", text)          # "1L INR", "Rs 5,000", "50000 rupees" are amounts of money, not a question about the rupee
    kinds = [k for k in ORDER if re.search(WHAT[k], t, re.I)]
    if not kinds:
        return None
    rm = views.readmodel()
    mc = _mc(rm)
    if mc.get("status") != "ok":
        return None
    macro, parts = mc.get("macro") or {}, []
    for k in kinds[:3]:
        if k == "rupee":
            rs = mc.get("rupee_same_day") or {}
            if rs.get("status") == "ok":
                w = "weaker" if rs["change_1"] > 0 else "stronger"
                parts.append(f"The rupee on {_dw(rs['as_of'])}: about {rs['value']:.2f} to the dollar ({_chg(rs)}; the rupee is {w}). This is from the rupee futures price "
                             f"at the close, so read the move, not the exact level. " + _line(macro.get("DEXINUS", {})))
            else:
                parts.append(_line(macro.get("DEXINUS", {})))
        elif k == "us":
            parts.append(_line(macro.get("SP500", {}), ",.0f") + " " + _line(macro.get("NASDAQCOM", {}), ",.0f"))
        elif k == "crude":
            parts.append(_line(macro.get("DCOILBRENTEU", {})))
        elif k == "yield":
            parts.append(_line(macro.get("DGS10", {})))
        elif k == "dollar":
            parts.append(_line(macro.get("DTWEXBGS", {})))
        elif k == "vix":
            iv, mark = dict(mc.get("india_vix") or {}), ""
            try:                                         # 9 Nov (the outsider round): after the close the nightly file is a day behind; today's close wins
                from jarvis.india import livesession as _ls
                clk = _ls.clock(rm.get("data_through"))
                # 25 Dec 2026 (565, the second Claude's S54): the page said 12.49, "not final yet", and this answer 12.61 and no word; it is the page's figure now
                from jarvis.india import surfaces as _sf
                top = (_sf.closes_now(rm, clk).get("INDIA VIX") or {}) if LIVE_VIX else {}
                if top.get("day") and isinstance(top.get("prev"), (int, float)) and top["day"] >= str(iv.get("as_of") or "")[:10]:
                    iv, mark = {"status": "ok", "value": top["num"], "as_of": top["day"], "change_1": top["num"] / top["prev"] - 1}, _sf.final_mark(top)
                elif str(iv.get("as_of") or "")[:10] < clk["latest_session"] and LIVE_VIX:
                    r = (_ls.index_now(clk).get("rows") or {}).get("INDIA VIX") or {}
                    if r.get("last") is not None and r.get("prev_close"):
                        iv = {"status": "ok", "value": float(r["last"]), "as_of": clk["latest_session"], "change_1": float(r["last"]) / float(r["prev_close"]) - 1}
            except Exception:  # noqa: BLE001  the nightly reading stands
                pass
            us = "" if re.search(r"\bindia(?:n)?\s+vix\b", text, re.I) else _line(macro.get("VIXCLS", {}))
            meaning = ""
            if iv.get("status") == "ok":                 # 28 Oct outside round 3: the level was given, not what it means for an option buyer
                v = float(iv["value"])
                band = "calm" if v < 13 else "in its normal range" if v < 20 else "high" if v < 28 else "very high (fear)"
                meaning = (f"That level is {band}: option prices are building in a Nifty move of about {v / 15.87:.1f}% a day, or about "
                           f"{v / 3.46:.1f}% over a month, either way. An option buyer only profits if the Nifty moves more than that, and a VIX that "
                           f"falls after you buy shrinks the premium even if the Nifty does not move; a seller wins when the move turns out smaller. ")
            parts.append((f"India VIX {iv['value']:.2f} on {_dw(iv['as_of'])} ({_chg(iv)}{', ' + mark if mark else ''}). " + meaning if iv.get("status") == "ok" else "") + us)
        elif k == "flows":
            f = mc.get("flows") or {}
            if f.get("status") == "ok":
                rows = f["rows"]
                bits = [f"{n} {v['net_cr']:+,.0f} crore" for n, v in (("FII", rows.get("FII")), ("DII", rows.get("DII"))) if v]
                parts.append(f"Institutions on {_dw(f['as_of'])} (cash, net, NSE provisional): " + ", ".join(bits) + ".")
            else:
                parts.append("The institutions' flows are not available right now.")
        elif k == "gift":
            # 9 Nov 2026 (Madhav: "yes, lets complete"): GIFT Nifty is read through Zerodha, against its own level at the last NSE close
            g = None
            try:
                from jarvis.india import livesession as _ls
                from jarvis.india import views as _vw
                _clk = _ls.clock(_vw.readmodel().get("data_through"))
                _row = (_ls.index_now(_clk).get("rows") or {}).get("NIFTY 50") or {}
                g = GIFT_OVERRIDE if GIFT_OVERRIDE is not None else _ls.gift_now(_clk, _row.get("prev_close") if _clk["state"] == "pre_open" else _row.get("last"))
            except Exception:  # noqa: BLE001
                g = None
            if g and g.get("words"):
                parts.append(g["words"])
            elif g is None and GIFT_OVERRIDE is None:
                parts.append("GIFT Nifty says something about an open still to come; the market is open now, so today's own prices are the read.")
            else:
                parts.append("GIFT Nifty could not be read right now" + (f" ({g['error']})" if g and g.get("error") else "") + "; it is read through the morning sign-in to Zerodha.")
    ans = "Sir, " + " ".join(p for p in parts if p) + " " + (TESTED_WORDS if mc.get("tested") else "")
    return _reply(ans, ["What is the rupee doing?", "How did the US close?", "What did FII and DII do?"], ["market_context (manifests/market_context.json), each reading with its as-of date"],
                  {})
