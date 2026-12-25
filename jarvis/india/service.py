"""India Ananta V1: its own service, its own look, reading only the India read model (blueprint 22 Oct, W5 -> V1).
  ~/ananta_venvs/jarvis/bin/python -m uvicorn jarvis.india.service:app --host 127.0.0.1 --port 8110   (launchd com.ananta.india.web)
What it serves
  GET  /                      the India screens (Today, Books, League, Research, Jobs, Telugu): one self-contained page
  GET  /api/readmodel         readmodel/latest.json as the records repo built it (plus served_at); nothing is computed here
  GET  /api/brief?lang=en|te  the brief sentences (Telugu through india.telugu, the father-mode layer)
  GET  /api/page/<name>       a registrations page as text: exit_policy_book, others_league, india_morning, research_tracker, telugu_glossary, india_readmodel
  POST /api/speak             {"sentences": [...], "lang": "en"|"te"} -> the voice server's mp3 (English: Kokoro, India's own voice; Telugu: the MMS server)
  GET  /health
Boundary: this process imports nothing from the crypto service and opens no crypto table; the read-model file and the registrations folder
are the only inputs. It reads no sealed data and touches no Kite path (it cannot: no key, no token). It writes only its own chat threads and the allocation setting; no trade, rule or ledger.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import faulthandler
import signal

import requests
from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request

# 5 Nov 2026 (Madhav's voice session froze at 08:38 Toronto: one pattern match spun at 100% CPU and held the whole service): "kill -USR1 <pid>"
# writes every thread's Python stack to the service log, even while it is stuck; the watchdog does that before it restarts the service
try:
    faulthandler.register(signal.SIGUSR1, file=sys.stderr, all_threads=True)
except (AttributeError, ValueError, RuntimeError):     # no SIGUSR1 on this platform, or not the main thread
    pass
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, PlainTextResponse
from pydantic import BaseModel

RECORDS = Path(os.getenv("ANANTA_RECORDS", os.path.expanduser("~/code/ananta-records")))
DATA = Path(os.getenv("ANANTA_INDIA_DATA", os.path.expanduser("~/ananta_data/india")))
READMODEL = DATA / "readmodel" / "latest.json"
REG = RECORDS / "india" / "registrations"
PAGES = {"exit_policy_book", "others_league", "india_morning", "research_tracker", "telugu_glossary", "india_readmodel", "missed_movers", "sp1_results"}
VOICE_URL = os.getenv("ANANTA_VOICE_URL", "http://127.0.0.1:8200")
TELUGU_URL = os.getenv("ANANTA_PARLER_URL", "http://127.0.0.1:8210")
INDIA_VOICE = os.getenv("ANANTA_INDIA_VOICE", "bm_lewis")      # India's own Kokoro voice; crypto speaks with another
MAX_SENTENCES = 12

if str(RECORDS) not in sys.path:                                 # india.telugu (the father-mode layer) lives in the records repo;
    sys.path.append(str(RECORDS))                                # appended, so the records repo's own top-level packages never shadow this repo's

JARVIS_URL = os.getenv("ANANTA_JARVIS_URL", "http://127.0.0.1:8100")   # the sign-in service: the same token the crypto app carries
_TOKENS: dict[str, tuple[float, str]] = {}                               # token sha -> (checked_at, who); 5-minute memory
TOKEN_TTL = 300

app = FastAPI(title="Ananta India", docs_url=None, redoc_url=None)
_OWN_ORIGINS = [o.strip().lower() for o in os.getenv("ANANTA_INDIA_ORIGINS", "https://livetrading247.com,https://www.livetrading247.com,"
                "https://app.livetrading247.com,http://localhost:8081,http://127.0.0.1:8300,http://127.0.0.1:8301").split(",") if o.strip()]
app.add_middleware(CORSMiddleware, allow_origins=_OWN_ORIGINS,
                   allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type", "X-Ananta-Quiet"])
r = APIRouter()


# 12 Nov 2026 (the keen audit, G-51): "guests cannot see the owner's numbers" was false on India. Every route took the caller's identity
# and most never used it: a signed-in guest could read the read model, the history, the options record, the account's value at every close
# and the people list, and could list, read, export and delete Madhav's conversations. India has no guest book: it is Madhav's own paper
# account. So a guest is refused everything here except the market pages, by one gate that every route passes (a new route is closed to
# guests unless it is added to GUEST_OK on purpose).
GUEST_OK = re.compile(r"^/(?:india/)?(?:health$|v3/place/|v3/candles/|v3/chart/)")
GUEST_WORDS = "India is Madhav's own paper account. A guest can open the Nifty, Bank Nifty and fear gauge pages; everything else here is his."
LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")
# Ananta's own pages on this Mac: the India and crypto services, the website server and the app's development server (12 Nov, N13)
LOCAL_ORIGINS = frozenset(f"http://{h}:{p}" for h in ("127.0.0.1", "localhost", "[::1]") for p in (8110, 8100, 8300, 8301, 8302, 8081))


def is_guest(who: str) -> bool:
    return str(who).startswith("guest:")


def _guest_gate(request: Request, who: str) -> str:
    if is_guest(who) and not GUEST_OK.match(request.url.path):
        raise HTTPException(status_code=403, detail=GUEST_WORDS)
    return who


def _from_this_mac(request: Request) -> bool:
    """A call made on this Mac itself: a loopback client with no tunnel header. 12 Nov 2026 (the keen audit, G-53): it must also name this
    Mac in its Host header and, when it carries an Origin, come from one of Ananta's own pages; a web page elsewhere that points its own
    name at 127.0.0.1, or posts across origins, is not the owner."""
    if request.headers.get("cf-connecting-ip") or request.headers.get("x-forwarded-for") or request.headers.get("forwarded"):
        return False                                 # 12 Nov (outside check N13): the standard Forwarded header too
    if not (request.client and request.client.host in ("127.0.0.1", "::1")):
        return False
    if _hostname(request.headers.get("host")) not in LOCAL_HOSTS:
        return False
    origin = (request.headers.get("origin") or "").strip().lower()
    if not origin:
        return True                                  # curl, the scheduled jobs, a page's own GET
    # 12 Nov (outside check N13): any page served on this Mac, on any port, counted as Ananta's own; now only Ananta's own local pages do
    return origin != "null" and (origin in LOCAL_ORIGINS or origin in _OWN_ORIGINS)


def _hostname(value: str | None) -> str:
    """The host of a Host or Origin header, without scheme, port or brackets: 'http://127.0.0.1:8110' and '[::1]:8110' give '127.0.0.1', '::1'."""
    s = (value or "").strip().lower().split("://", 1)[-1].split("/", 1)[0]
    if s.startswith("["):
        return s[1:s.index("]")] if "]" in s else s
    return s.rsplit(":", 1)[0] if s.count(":") == 1 else s


def signed_in(request: Request, authorization: str = Header(default="")) -> str:
    """Who is asking. A call from this Mac itself (_from_this_mac) passes as the owner, so the local page and the scheduled jobs work;
    anything else must carry the app's sign-in token, which the Jarvis service checks (/v3/me, marked quiet so it does not count as use).
    India keeps no accounts of its own: one login, one place. A guest passes only to the market pages (_guest_gate)."""
    import hashlib
    import time

    if _from_this_mac(request):
        return "owner"
    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail="not signed in")
    key = hashlib.sha256(token.encode()).hexdigest()
    hit = _TOKENS.get(key)
    if hit and time.time() - hit[0] < TOKEN_TTL:
        return _guest_gate(request, hit[1])
    try:
        resp = requests.get(f"{JARVIS_URL}/v3/me", headers={"Authorization": f"Bearer {token}", "X-Ananta-Quiet": "1"}, timeout=10)
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"the sign-in service did not answer: {str(e)[:80]}") from e
    if resp.status_code != 200:
        raise HTTPException(status_code=401, detail="not signed in")
    me = resp.json()
    who = str(me.get("who") or "someone")
    # 12 Nov 2026 (found while finishing audit repair 1; G-51 did not hold for a real guest): /v3/me gives a guest's name without its
    # "guest:" mark and says "guest": true beside it, so a real guest's token came here as a plain name and passed the guest gate as the
    # owner. The tests faked /v3/me with the mark kept. Now only an answer that says "guest": false is the owner; anything else is a guest.
    if me.get("guest") is not False and not is_guest(who):
        who = "guest:" + who
    _TOKENS[key] = (time.time(), who)
    return _guest_gate(request, who)


def readmodel() -> dict:
    try:
        rm = json.loads(READMODEL.read_text())
    except (OSError, ValueError) as e:
        raise HTTPException(status_code=503, detail=f"no India read model yet ({e.__class__.__name__}); the 22:30 paper job builds it") from e
    rm["served_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    try:
        b = dt.datetime.fromisoformat(str(rm["built_at"]).replace("Z", "+00:00"))       # 3 Dec 2026 (flag 319): a zoneless time is UTC
        rm["age_hours"] = round((dt.datetime.now(dt.timezone.utc) - (b if b.tzinfo else b.replace(tzinfo=dt.timezone.utc))).total_seconds() / 3600, 1)
    except (KeyError, ValueError, TypeError):
        rm["age_hours"] = None
    return rm


@r.get("/health")
def health() -> dict:
    """Open to anyone (the tunnel sends every /india path here): whether the read model is there and how far it runs, nothing more.
    12 Nov 2026 (the outside check of audit repair 1, N11): it also gave the read model's full path, the Mac's folders, to anyone on the web."""
    ok = READMODEL.exists()
    return {"ok": ok, "data_through": json.loads(READMODEL.read_text()).get("data_through") if ok else None, "voice": INDIA_VOICE}


@r.get("/api/readmodel")
def api_readmodel(who: str = Depends(signed_in)) -> dict:
    return readmodel()


@r.get("/api/brief")
def api_brief(lang: str = "en", who: str = Depends(signed_in)) -> dict:
    rm = readmodel()
    if lang == "te":
        from india import telugu

        return {"lang": "te", "sentences": telugu.brief_te(rm), "data_through": rm["data_through"]}
    return {"lang": "en", "sentences": rm.get("brief", []), "data_through": rm["data_through"]}


@r.get("/api/page/{name}", response_class=PlainTextResponse)
def api_page(name: str, who: str = Depends(signed_in)) -> str:
    if name not in PAGES:
        raise HTTPException(status_code=404, detail=f"no such page; pages: {sorted(PAGES)}")
    p = REG / f"{name}.md"
    if not p.exists():
        raise HTTPException(status_code=404, detail=f"{name}.md not written yet")
    return p.read_text()


class Speak(BaseModel):
    sentences: list[str]
    lang: str = "en"
    speed: float = 1.0


@r.post("/api/speak")
def api_speak(b: Speak, who: str = Depends(signed_in)) -> dict:
    sents = [str(s)[:400] for s in b.sentences if str(s).strip()][:MAX_SENTENCES]
    if not sents:
        raise HTTPException(status_code=400, detail="nothing to say")
    url = f"{TELUGU_URL}/speak" if b.lang == "te" else f"{VOICE_URL}/speak"
    body = {"sentences": sents, "speed": max(0.8, min(1.3, b.speed))}
    if b.lang != "te":
        body["voice"] = INDIA_VOICE
    try:
        r = requests.post(url, json=body, timeout=300)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        raise HTTPException(status_code=502, detail=f"the {'Telugu' if b.lang == 'te' else 'voice'} server did not answer: {str(e)[:120]}") from e


@r.get("/", response_class=HTMLResponse)
def index() -> str:
    return (Path(__file__).parent / "page.html").read_text()


# ---- the app's own /v3 contract, filled with Indian data (jarvis/india/views.py): the crypto screens render these unchanged ----
from jarvis.india import views as india_views  # noqa: E402
from jarvis.india import surfaces as _india_surfaces  # noqa: E402,F401  (31 Oct: registers today, money, proof, people in ROUTES)
from jarvis.india import places as _india_places  # noqa: E402,F401  (10 Nov: registers the redesign's places, /v3/place/<name>, in ROUTES)


# ---- Ask Ananta, Indian market (jarvis/india/ask.py): the same routes the chat screen calls on the crypto service ----
from jarvis.india import ask as india_ask  # noqa: E402


class Question(BaseModel):
    text: str
    thread: str | None = None
    mode: str | None = None
    provider: str | None = None
    context: dict | None = None
    source: str | None = None


class Rate(BaseModel):
    id: str
    rating: int


class Second(BaseModel):
    id: str


def _ask_run(fn, *a, **k):
    try:
        return fn(*a, **k)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@r.post("/v3/ask")
def ask_q(b: Question, who: str = Depends(signed_in), authorization: str = Header(default="")) -> dict:
    tok = authorization.removeprefix("Bearer ").strip() or None            # his own token: the fix flow files on the shared board as him
    out = _ask_run(india_ask.ask, who, b.text, b.thread, b.mode, b.context, token=tok)
    # 27 Oct: a question tapped while voice is on: its spoken answer's first piece starts now (only for a phone that plays pieces)
    return india_voice.attach_stream(out, b.context) if isinstance(out, dict) else out


@r.post("/v3/ask/second")
def ask_second(b: Second, who: str = Depends(signed_in)) -> dict:
    for p in india_ask.ASK_DIR.glob("*.jsonl"):
        for m in india_ask.thread_messages(p.stem):
            if m.get("id") == b.id and m.get("role") == "assistant":
                return {**{k: v for k, v in m.items() if k != "usage"}, "second_of": b.id}
    raise HTTPException(status_code=404, detail="no such answer")


@r.post("/v3/ask/rate")
def ask_rate(b: Rate, who: str = Depends(signed_in)) -> dict:
    return india_ask.rate(b.id, b.rating)


@r.post("/v3/ask/speaker")
def ask_speaker(who: str = Depends(signed_in)) -> dict:
    return {"ok": True}


@r.get("/v3/ask/threads")
def ask_threads(who: str = Depends(signed_in)) -> dict:
    return {"threads": india_ask.threads()}


@r.get("/v3/ask/last")
def ask_last(who: str = Depends(signed_in)) -> dict:
    return india_ask.last()


@r.get("/v3/ask/stats")
def ask_stats(who: str = Depends(signed_in)) -> dict:
    return india_ask.stats()


@r.get("/v3/ask/thread/{thread}/export")
def ask_export(thread: str, who: str = Depends(signed_in)) -> dict:
    return {"text": india_ask.export(thread)}


@r.post("/v3/ask/thread/{thread}/delete")
def ask_delete(thread: str, who: str = Depends(signed_in)) -> dict:
    return _ask_run(india_ask.delete_thread, thread)             # a name that is not a conversation's is a 400, never a path


@r.get("/v3/ask/thread/{thread}")
def ask_thread(thread: str, who: str = Depends(signed_in)) -> dict:
    return {"messages": india_ask.thread_view(thread)}


# ---- India voice (jarvis/india/voice.py): the app's voice loop, on the local voice server, India's own voice ----
from fastapi.responses import Response  # noqa: E402

from jarvis.india import voice as india_voice  # noqa: E402


class Audio(BaseModel):
    audio_b64: str
    mime: str = "audio/webm"


class VoiceTurn(BaseModel):
    audio_b64: str
    mime: str = "audio/webm"
    thread: str | None = None
    mode: str | None = None
    context: dict | None = None
    source: str | None = None
    prefix: str | None = None
    client_timing: dict | None = None


class AnswerVoice(BaseModel):
    sentences: list[str]
    voice: str = "Calm"
    speed: float = 1.0
    wait: bool = True
    stream: bool = False      # 27 Oct: the phone plays the answer in pieces (the first piece first); older phones get one file


class SpeakReq(BaseModel):
    sentences: list[str]
    voice: str = "Calm"


class UiResult(BaseModel):
    answer_id: str
    results: list[dict] = []
    spots: list[str] = []


def _voice_run(fn, *a, **k):
    try:
        return fn(*a, **k)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="unknown answer audio") from e
    except requests.RequestException as e:
        raise HTTPException(status_code=503, detail=f"the voice server did not answer ({str(e)[:80]})") from e
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@r.post("/v3/voice/transcribe")
def voice_transcribe(b: Audio, who: str = Depends(signed_in)) -> dict:
    text, spk = _voice_run(india_voice.transcribe_full, b.audio_b64, b.mime)
    return {"text": text, "speaker": spk}


# 'Teach Ananta my voice' (Madhav, 27 Oct): only the owner's sign-in may enrol, reset or test; the voice print never leaves the Mac
def _owner_only(who: str) -> None:
    if str(who).startswith("guest:"):
        raise HTTPException(status_code=403, detail="only Madhav can teach Ananta his voice")


@r.get("/v3/voice/speaker/status")
def speaker_status(who: str = Depends(signed_in)) -> dict:
    _owner_only(who)
    return _voice_run(india_voice.speaker_call, "status")


@r.post("/v3/voice/speaker/start")
def speaker_start(b: dict | None = None, who: str = Depends(signed_in)) -> dict:
    """{"add": true} (5 Nov 2026, "Add more of my voice"): the sentences join the print he already has. Until 16:10 on 5 Nov this India
    route dropped the body, so his six new sentences (read with the app on the Indian market) started a fresh print instead of joining it."""
    _owner_only(who)
    return _voice_run(india_voice.speaker_call, "start", {"add": bool((b or {}).get("add"))})


@r.post("/v3/voice/speaker/enrol")
def speaker_enrol(b: Audio, who: str = Depends(signed_in)) -> dict:
    _owner_only(who)
    return _voice_run(india_voice.speaker_call, "enrol", {"audio_b64": b.audio_b64, "mime": b.mime})


@r.post("/v3/voice/speaker/test")
def speaker_test(b: Audio, who: str = Depends(signed_in)) -> dict:
    _owner_only(who)
    return _voice_run(india_voice.speaker_call, "test", {"audio_b64": b.audio_b64, "mime": b.mime})


@r.post("/v3/voice/speaker/reset")
def speaker_reset(who: str = Depends(signed_in)) -> dict:
    _owner_only(who)
    return _voice_run(india_voice.speaker_call, "reset", {})


@r.post("/v3/voice/turn")
def voice_turn(b: VoiceTurn, who: str = Depends(signed_in), authorization: str = Header(default="")) -> dict:
    tok = authorization.removeprefix("Bearer ").strip() or None
    return _voice_run(india_voice.turn, who, b.audio_b64, b.mime, b.thread, b.mode, b.context, lambda *a, **k: india_ask.ask(*a, token=tok, **k))


@r.post("/v3/voice/answer")
def voice_answer(b: AnswerVoice, who: str = Depends(signed_in)) -> dict:
    return _voice_run(india_voice.prepare_answer, b.sentences, b.speed, stream=b.stream)


@r.get("/v3/voice/answer/{key}")
def voice_answer_meta(key: str, who: str = Depends(signed_in)) -> dict:
    return _voice_run(india_voice.answer_meta, key)


@r.get("/v3/voice/turn/{key}")
def voice_turn_result(key: str, who: str = Depends(signed_in)) -> dict:
    """5 Nov 2026: a live turn's whole checked answer, for the screen, while the voice is already speaking it."""
    return _voice_run(india_voice.turn_result, key)


@r.get("/v3/voice/answer/{key}/more")
def voice_answer_more(key: str, have: int = 0, who: str = Depends(signed_in)) -> dict:
    """5 Nov 2026: the next pieces of a live answer (waits up to 30 s for one); done = no more will come."""
    return _voice_run(india_voice.live_more, key, have)


@r.get("/v3/voice/answer/{key}/audio")
def voice_answer_audio(key: str, who: str = Depends(signed_in)):
    body, ctype = _voice_run(india_voice.answer_audio, key)
    return Response(content=body, media_type=ctype, headers={"Cache-Control": "private, max-age=600", "Content-Length": str(len(body))})


@r.post("/v3/voice/prepare")
def voice_prepare(b: SpeakReq, who: str = Depends(signed_in)) -> dict:
    return {"ids": _voice_run(india_voice.prepare, b.sentences), "voices": [INDIA_VOICE]}


@r.get("/v3/voice/clip/{cid}")
def voice_clip(cid: str, who: str = Depends(signed_in)):
    body, ctype = _voice_run(india_voice.clip, cid)
    return Response(content=body, media_type=ctype, headers={"Cache-Control": "private, max-age=600"})


@r.post("/v3/voice/ui_result")
def voice_ui_result(b: UiResult, who: str = Depends(signed_in)) -> dict:
    return {"ok": True}


class Allocation(BaseModel):
    mode: str = "advisory"          # "advisory": options fixed, stocks as in the account, Ananta rates and suggests; "autonomous": Ananta moves capital on paper
    options_inr: float | None = None
    note: str = ""


@r.post("/v3/allocation")
def allocation_set(b: Allocation, who: str = Depends(signed_in)) -> dict:
    """The allocation mode (Madhav, 23 Oct, 14:04): advisory (options Rs 50,000 fixed, stocks as in the account, Ananta rates, ranks and suggests) or
    autonomous (Ananta moves capital between stocks, options and cash on paper). Both are paper: no order is placed. The allocator job (records repo)
    reads this file and rebuilds the plan within minutes."""
    import datetime as _dt

    if who == "owner" or not who.startswith("guest:"):
        mode = {"autonomous": "autonomous", "ananta": "autonomous"}.get(b.mode, "advisory")
        if b.options_inr is not None and not (0 <= b.options_inr <= 1_000_000):
            raise HTTPException(status_code=400, detail="options amount out of range")
        rec = {"mode": mode, "options_inr": b.options_inr or 50000.0,
               "note": b.note or ("Ananta moves capital between stocks, options and cash on paper, inside the regime table" if mode == "autonomous" else "options fixed; Ananta rates, ranks and suggests"),
               "set_at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"), "set_by": india_ask.decided_by(who), "paper": True}
        p = india_views.DATA / "paper" / "allocation.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec, indent=1))
        return rec
    raise HTTPException(status_code=403, detail="owner only")


@r.get("/v3/allocation/plan")
def allocation_plan(who: str = Depends(signed_in)) -> dict:
    """The full plan (every holding, rating, suggestion and paper move) is the owner's; anyone else gets the totals."""
    from jarvis.india import plain

    return plain.scrub(india_views.allocation_plan(full=(who == "owner" or not who.startswith("guest:"))))



@r.get("/v3/reconstruction/queue")
def reconstruction_queue(who: str = Depends(signed_in)) -> dict:
    """The findings queue with its filing state (owner): what scripts/india_findings.py reads to file SAFE rows on the repair board."""
    if who == "owner" or not who.startswith("guest:"):
        return {"rows": india_views._queue_rows(), "safe_per_night": 3}
    raise HTTPException(status_code=403, detail="owner only")


class Filed(BaseModel):
    key: str
    num: int
    day: str = ""
    note: str = ""


@r.post("/v3/reconstruction/filed")
def reconstruction_filed(b: Filed, who: str = Depends(signed_in)) -> dict:
    """Records that a SAFE finding was filed on the repair board as request `num` (owner; the filing script calls it over loopback)."""
    import datetime as _dt

    if who == "owner" or not who.startswith("guest:"):
        p = india_views.DATA / "paper" / "reconstruction" / "forwarded.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        row = {"key": b.key, "num": b.num, "day": b.day, "note": b.note, "at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")}
        with p.open("a") as f:
            f.write(json.dumps(row) + "\n")
        return row
    raise HTTPException(status_code=403, detail="owner only")



class Decide(BaseModel):
    key: str
    decision: str          # "APPROVED" (register a study) or "SKIPPED"
    words: str = ""


def _decide(key: str, decision: str, who: str, words: str) -> dict:
    try:
        return india_views.decide_draft(key, decision, india_ask.decided_by(who), words)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"no draft {key}") from e


@r.post("/v3/reconstruction/decide")
def reconstruction_decide(b: Decide, who: str = Depends(signed_in)) -> dict:
    """Madhav's yes or skip on a DECISION draft (owner)."""
    if who == "owner" or not who.startswith("guest:"):
        return _decide(b.key, b.decision, who, b.words)
    raise HTTPException(status_code=403, detail="owner only")


class Note(BaseModel):
    day: str
    symbol: str
    note: str
    grade: str = "C"
    urls: list[str] = []
    asked: str = ""


@r.post("/v3/reconstruction/notes")
def reconstruction_note(b: Note, who: str = Depends(signed_in)) -> dict:
    """A web note for the card (scripts/india_netnotes.py, loopback): notes only, URL and grade shown, never a reason to trade."""
    import datetime as _dt

    if who == "owner" or not who.startswith("guest:"):
        p = india_views.DATA / "paper" / "reconstruction" / "netnotes" / f"{b.day}.jsonl"
        p.parent.mkdir(parents=True, exist_ok=True)
        row = {**b.model_dump(), "at": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"), "weight": "note only"}
        with p.open("a") as f:
            f.write(json.dumps(row) + "\n")
        return row
    raise HTTPException(status_code=403, detail="owner only")



UNSUPPORTED = re.compile(r"\binvent(?:ed|s)?\b|\bnot (?:supported|in the facts)\b|\bfacts (?:do|does) not (?:support|show|hold|say)\b|\bdo(?:es)? not support\b"
                         r"|\bfacts only say\b|\bsays? nothing about\b|\bno fact\b|\bunsupported\b|\bnowhere in the facts\b", re.I)
# 18 Dec 2026 (flag 471): the reviewer quotes in single quotes too, writes the reason without a colon ("..." is not in the facts), and shortens a
# long sentence with dots; on 11, 14, 16, 17 and 18 Dec the sentence it named as made up stayed in the note for one of these three reasons
QUOTED = re.compile(r"(?:[\"“]([^\"”]{12,400})[\"”]|(?<!\w)['‘]((?:[^'’]|(?<=\w)['’](?=\w)){12,400})['’](?!\w))\s*:?\s*([^;]*)")


def drop_unsupported(words: str, review: str) -> tuple[str, list[str]]:
    """Flag 364 (2 Dec, seen 8 times): the morning note said things its facts do not show; the reviewer named them and held the note back
    from the phone, but the words stayed in the note on file. A sentence the reviewer quotes as invented or unsupported by the facts is now
    taken out of the stored note and the app's copy; what was taken out is kept beside it, named. Other corrections (a nuance, a missing
    point) leave the words as written."""
    if not words or not review or "orrection" not in review:
        return words, []
    tail = review.split("orrections", 1)[1]
    sents = re.split(r"(?<=[.!?])\s+", words)
    dropped = []
    for m in QUOTED.finditer(tail.split(" Missing: ", 1)[0]):
        quote, why = (m.group(1) or m.group(2)).strip(" ."), m.group(3)
        if not UNSUPPORTED.search(why[:90]):                      # the reason's first words: a later "not in the facts" is about something else
            continue
        parts = [x.strip(" .,;") for x in re.split(r"…|\.{2,}", re.sub(r"\s+", " ", quote).lower())]
        parts = [x[:60] for x in parts if len(x) >= 12]
        for s in sents:
            low = re.sub(r"\s+", " ", s).lower()
            if s not in dropped and parts and all(x in low for x in parts):
                dropped.append(s)
    if not dropped:
        return words, []
    kept = " ".join(s for s in sents if s not in dropped).strip()
    return (kept or words), dropped


# what the seal leaves out (the words themselves and what was written after them); jarvis/service/connector.py SEALED_OUT says the same
SEALED_OUT = ("words", "review", "reviewer_scenarios", "words_at", "opening", "sealed", "words_as_written", "words_taken_out")


class MorningWords(BaseModel):
    session: str
    words: str
    review: str = ""
    reviewer_scenarios: dict | None = None      # {"bull": p, "bear": p, "neutral": p} from the reviewer: written to the forecast ledger as its own prediction
    reviewer_basis: str = ""
    opening: str | None = None                   # the opening update (10:20 Indian time), when this call carries it instead of the note


@r.post("/v3/morning/words")
def morning_words(b: MorningWords, who: str = Depends(signed_in)) -> dict:
    """The writer's note and the reviewer's second opinion for the session's morning view (owner; scripts/india_morningview.py over loopback).
    The reviewer's odds go to the forecast ledger as a 'reviewer' pre-open forecast, so they are scored like Ananta's own and compared on the record."""
    import datetime as _dt

    if not (who == "owner" or not who.startswith("guest:")):
        raise HTTPException(status_code=403, detail="owner only")
    from jarvis.india import plain

    p = india_views.DATA / "paper" / "morningview" / f"{b.session}.json"
    f = json.loads(p.read_text()) if p.exists() else None
    if not f:
        raise HTTPException(status_code=404, detail=f"no morning view for {b.session}")
    now = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    if b.opening is not None:
        f["opening"] = {"words": plain.text(b.opening)[:1500], "at": now}
    else:
        f["words"], f["review"], f["words_at"] = plain.text(b.words)[:4000], plain.text(b.review)[:2500], now
        kept, dropped = drop_unsupported(f["words"], f["review"])          # flag 364: what the facts do not show leaves the note on file
        if dropped:
            f["words_as_written"], f["words_taken_out"], f["words"] = f["words"], dropped, kept
        # 30 Oct (Phase 4.2): the note is sealed: a sha256 over the words and the facts they were written from, and whether it came before the
        # 09:15 IST open; the scorecard reads only sealed notes, so a take earns its record and cannot be rewritten after the fact
        import hashlib as _hl

        facts_only = {k: v for k, v in f.items() if k not in SEALED_OUT}
        deadline = _dt.datetime.fromisoformat(b.session).replace(hour=9, minute=15, tzinfo=_dt.timezone(_dt.timedelta(hours=5, minutes=30)))
        f["sealed"] = {"sha256": _hl.sha256((f["words"] + json.dumps(facts_only, sort_keys=True, default=str)).encode()).hexdigest(), "at": now,
                       "before_open": _dt.datetime.now(_dt.timezone.utc) < deadline, "deadline": deadline.isoformat()}
        if b.reviewer_scenarios:
            try:
                from india import forecast as _fc

                row = _fc.write("NIFTY 50", b.session, b.reviewer_scenarios, 1, "none", "reviewer: " + (b.reviewer_basis or "second opinion on the morning view")[:200])
                f["reviewer_scenarios"] = {**{k: float(v) for k, v in b.reviewer_scenarios.items()}, "forecast_id": row.get("forecast_id"), "written": True}
            except Exception as e:  # noqa: BLE001 - too late, or a bad sum: recorded as not written, never silently dropped
                f["reviewer_scenarios"] = {**{k: float(v) for k, v in b.reviewer_scenarios.items()}, "written": False, "why": str(e)[:160]}
    p.write_text(json.dumps(f, indent=1, default=str))
    (p.parent / "latest.json").write_text(json.dumps(f, indent=1, default=str))
    try:
        from india import morningview as _mv

        _mv.page(f)
    except Exception:  # noqa: BLE001
        pass
    return {"ok": True, "session": b.session, "reviewer_scenarios": f.get("reviewer_scenarios"), "opening": f.get("opening")}


@r.get("/v3/morning/facts")
def morning_facts(who: str = Depends(signed_in)) -> dict:
    if who == "owner" or not who.startswith("guest:"):
        return india_views.morning_facts()
    raise HTTPException(status_code=403, detail="owner only")


BLIND_DROP = ("plan", "words", "review", "reviewer_scenarios", "lessons_for_writer", "opening", "sources", "words_at")


@r.get("/v3/morning/facts_blind")
def morning_facts_blind(who: str = Depends(signed_in)) -> dict:
    """The facts without Ananta's own plan, words, review and lessons: what the shadow trader reads (Phase 4.3, 30 Oct 2026). The plain lines keep
    only the view (not the plan or the chances written from Ananta's side). A sha256 of what was served goes back so the seal can name it."""
    import hashlib

    if not (who == "owner" or not who.startswith("guest:")):
        raise HTTPException(status_code=403, detail="owner only")
    f = {k: v for k, v in india_views.morning_facts().items() if k not in BLIND_DROP}
    if isinstance(f.get("lines"), dict):
        f["lines"] = {"view": f["lines"].get("view")}
    f["facts_sha"] = hashlib.sha256(json.dumps(f, sort_keys=True, default=str).encode()).hexdigest()
    return f


class ShadowPlan(BaseModel):
    session: str
    plan: dict            # take {bull, bear, neutral}, stance, stance_why, watch [{symbol, direction, why}], blind_spot, silent
    facts_sha: str
    model: str = ""
    raw: str = ""


@r.post("/v3/morning/shadow")
def morning_shadow(b: ShadowPlan, who: str = Depends(signed_in)) -> dict:
    """Seals the shadow trader's plan for the session (owner; scripts/india_shadow_trader.py over loopback): the take goes to the forecast ledger
    with basis "shadow: ..." (refused after 09:15 IST by the ledger itself), the whole plan to paper/shadow/<session>.json with its sha256.
    Nothing here can trade; the plan is read only after the session and scored by india.shadow."""
    if not (who == "owner" or not who.startswith("guest:")):
        raise HTTPException(status_code=403, detail="owner only")
    from india import forecast as _fc
    from india import shadow as _sh

    if _sh.sealed(b.session):
        raise HTTPException(status_code=409, detail=f"a shadow plan for {b.session} is already sealed")
    take = b.plan.get("take") or {}
    fid, why = None, ""
    try:
        tot = sum(float(take.get(k, 0)) for k in ("bull", "bear", "neutral"))
        sc = {k: float(take.get(k, 0)) / tot for k in ("bull", "bear", "neutral")} if tot > 0 else None
        if sc:
            row = _fc.write("NIFTY 50", b.session, sc, 1, "none", "shadow: " + str(b.plan.get("stance_why") or "an independent model's plan, blind to Ananta's")[:200])
            fid = row.get("forecast_id")
    except Exception as e:  # noqa: BLE001
        why = str(e)[:160]
    try:
        rec = _sh.seal(b.session, b.plan, b.facts_sha, b.model, fid, b.raw)
    except ValueError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    return {"ok": True, "session": b.session, "sha256": rec["sha256"], "forecast_id": fid, "forecast_note": why}


CHART_ALIAS = {"NIFTY": "NIFTY 50", "NIFTY50": "NIFTY 50", "BANKNIFTY": "NIFTY BANK", "BANK": "NIFTY BANK", "VIX": "INDIA VIX", "INDIAVIX": "INDIA VIX"}


@r.get("/v3/chart/{name}")
def chart(name: str, who: str = Depends(signed_in)) -> dict:
    """The chart of one index or stock with its support and resistance zones (Phase 4.5, 30 Oct 2026): the last 120 closes, the 50- and 200-day
    averages and the swing levels, from the technicals panel (daily closes, display only; the same pivots the Ask describes). Everyone may read
    an index; the portfolio and the stocks (his picks and holdings) are Madhav's only (12 Nov 2026, the keen audit, G-51)."""
    key = name.upper().replace("%20", " ").strip()
    if is_guest(who) and CHART_ALIAS.get(key.replace(" ", ""), key) not in CHART_ALIAS.values():
        raise HTTPException(status_code=403, detail=GUEST_WORDS)
    if key == "PORTFOLIO":                                     # 7 Nov 2026 (Madhav): the portfolio box opens its performance over time
        from jarvis.india import surfaces as _sf

        return _sf.portfolio_chart()
    p = india_views.DATA / "manifests" / "technicals.json"
    try:
        j = json.loads(p.read_text())
    except (OSError, ValueError):
        raise HTTPException(status_code=404, detail="the technicals panel is not built yet")
    key = CHART_ALIAS.get(key.replace(" ", ""), key)
    panel = (j.get("indices") or {}).get(key) or (j.get("stocks") or {}).get(key)
    if not panel:
        raise HTTPException(status_code=404, detail=f"no chart for {name}: the panel covers the indices and the picks of the day")
    if panel.get("provisional") is True:                       # 25 Dec 2026 (565, S1): the day's one figure, as on the index pages
        from jarvis.india import surfaces as _sf

        panel = _sf.one_panel(key, panel)
    ch = panel.get("chart") or {}
    return {"name": panel.get("name"), "kind": panel.get("kind"), "as_of": panel.get("as_of"), "close": panel.get("close"), "chart": ch,
            "support": panel.get("support"), "resistance": panel.get("resistance"), "words": panel.get("words"),
            "note": "daily closes as of the last session; zones are swing levels plus or minus half a round step; a description, never a rule"}


@r.get("/v3/candles/{name}")
def candles(name: str, request: Request, tf: str = "", who: str = Depends(signed_in)) -> dict:
    """The charts behind a tap (Madhav, 10 Nov 2026): NIFTY, BANKNIFTY or VIX candles for ?range=1D|5D|1M|3M|6M and ?tf=5M|15M|30M|1H|4H|1D
    (Kite, read-only), and STOCKS or OPTIONS, his own history (the owner only). jarvis/india/places.py candles()."""
    from jarvis.india import places as _pl

    try:
        return _pl.candles(name, request.query_params.get("range"), tf, full=(who == "owner" or not who.startswith("guest:")))
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=str(e)) from e
    except KeyError as e:
        raise HTTPException(status_code=404, detail=f"No chart for {name}: Nifty, Bank Nifty, the fear gauge, your stocks or the options line") from e


@r.get("/v3/{name:path}")
def v3(name: str, who: str = Depends(signed_in), days: int = 30) -> dict:
    fn = india_views.ROUTES.get(name)
    if fn is None and name.startswith("place/activity:"):     # 16 Nov 2026 (G-74): an older Activity row's sheet, by its key
        from jarvis.india import places as _ip

        key = name.split(":", 1)[1]
        fn = lambda full=True: _ip.activity_sheet(key, full)   # noqa: E731
    if fn is None and name.startswith(("place/trades:", "place/practice:")):     # 5 Dec 2026 (flag 385): the next 25 trades
        from jarvis.india import places as _ip

        fn = _ip.paged_place(name.split("/", 1)[1])
    if fn is None:                                  # 19 Nov 2026: stock and watchlist pages, and the search list (jarvis/india/watch.py)
        from jarvis.india import watch as india_watch
        fn = india_watch.dynamic(name)
    if fn is None:
        raise HTTPException(status_code=404, detail=f"India has no view for /v3/{name} yet")
    try:
        import inspect

        from jarvis.india import plain

        tidy = (lambda x: x) if name.startswith("ask/") else plain.scrub   # plain words on every screen (jarvis/india/plain.py); his own typed words stay his
        if "full" in inspect.signature(fn).parameters:            # views with private detail (the account book's holdings) give it to the owner only
            return tidy(fn(full=(who == "owner" or not who.startswith("guest:"))))
        return tidy(fn())
    except Exception as e:   # noqa: BLE001 - a view that cannot build says so; the screen shows the error box, never a half page
        raise HTTPException(status_code=503, detail=f"India view {name} could not build: {e.__class__.__name__}: {str(e)[:120]}") from e


@r.post("/v3/watch")
def watch_act(b: dict, who: str = Depends(signed_in)) -> dict:
    """Madhav's watchlists (19 Nov 2026): create, rename, delete, add a stock, remove a stock. The owner only; nothing trades."""
    if str(who).startswith("guest:"):
        raise HTTPException(status_code=403, detail="Watchlists are Madhav's own.")
    from jarvis.india import watch as india_watch
    try:
        return india_watch.act(b or {})
    except KeyError as e:
        raise HTTPException(status_code=404, detail="That watchlist is gone.") from e
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@r.get("/history")
def history(days: int = 30, who: str = Depends(signed_in)) -> dict:
    return india_views.history(days)


app.include_router(r)                      # on this Mac: http://127.0.0.1:8110/...
app.include_router(r, prefix="/india")     # through the tunnel: https://api.livetrading247.com/india/... (same token as the crypto app)


# 5 Nov 2026 (Madhav's voice session froze at 08:38 Toronto and stayed frozen until restarted by hand): one pattern match held Python's
# lock at 100% CPU, so the service could not answer anything, not even /health. Every endpoint here is a plain function run on a worker
# thread, so the event loop only waits on the network; if it cannot run for STALL_S, the process is stuck. A heartbeat re-arms a timer
# every 2 s; when it fires, the stacks of every thread go to the log and the process ends, and launchd (KeepAlive) starts a fresh one
# about 10 s later. Off under pytest (the test client's loop stops between tests).
# 5 Nov evening (the self-knowledge audit): the timer counted wall-clock time, and at 19:34 it fired with every thread idle, so the service
# had not been stuck: it had been starved (the Mac swapping under the voice models and the 15-minute jobs) and the dump caught it waking.
# The timer now counts the service's OWN CPU time (ITIMER_PROF): a process that is stuck in a loop burns 45 s of CPU and is ended; a
# process that was merely waiting for the Mac burns none and is left alone (the outside watchdog still restarts it if it stops answering).
STALL_S = int(os.getenv("ANANTA_INDIA_STALL_S", "45"))


def _arm_stall_timer(seconds: float = STALL_S) -> None:
    """(Re)arm: SIGPROF fires after `seconds` of this process's CPU time unless re-armed first."""
    signal.setitimer(signal.ITIMER_PROF, seconds)


def _install_stall_guard() -> None:
    """faulthandler writes every thread's stack on SIGPROF from outside Python's lock, then re-raises it with the default action (terminate)."""
    signal.signal(signal.SIGPROF, signal.SIG_DFL)
    faulthandler.register(signal.SIGPROF, file=sys.stderr, all_threads=True, chain=True)


async def _heartbeat() -> None:
    import asyncio
    while True:
        _arm_stall_timer()
        await asyncio.sleep(2)      # 2 s, not 5: the budget is CPU time of ALL threads, so a 10-core burst of real work must never reach 45 s between re-arms


@app.on_event("startup")
async def _start_heartbeat() -> None:
    import asyncio
    if "pytest" not in sys.modules and STALL_S > 0:
        _install_stall_guard()
        app.state.heartbeat = asyncio.get_running_loop().create_task(_heartbeat())


@app.on_event("shutdown")
async def _stop_heartbeat() -> None:
    try:
        signal.setitimer(signal.ITIMER_PROF, 0)
    except (ValueError, OSError):
        pass
