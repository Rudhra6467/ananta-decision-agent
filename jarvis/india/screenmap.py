"""The India screen map's reader (the app change checklist, point 4; written first for flag 460, 14 Dec 2026). The map itself is
docs/knowledge/screen_map.json: each screen's sections in order, where each kind of row goes when tapped, and which pages can minimise.

  load()                   the map
  markets_order(chip)      Markets' section titles in order under one chip (the overview is "all")
  taps(name, payload)      every tap on a screen and the pages under it: (where, row title, target)
  problems(name, payload)  what breaks the map: a trade row that does not open its trade page, an index row or box that does not open its
                           index page, a dead tap (a target that is empty or names no place), a page that minimises and is not a trade page

Read-only: it reads one JSON file and the payloads it is given."""
from __future__ import annotations

import json
from pathlib import Path

MAP = Path(__file__).resolve().parents[2] / "docs" / "knowledge" / "screen_map.json"
DYNAMIC = ("stock:", "watchlist:", "activity:", "trades:", "practice:")
SHARED = {"needs", "notices", "openlist"}        # served by the sign-in service for both markets (the open list)


def load() -> dict:
    return json.loads(MAP.read_text())


def markets_order(chip: str = "all") -> list:
    """The titles of Markets' row and box sections under one chip, in the map's order (None for an untitled section)."""
    return [s.get("title") for s in load()["screens"]["markets"]["sections"] if chip in s.get("chips", [])]


def _places() -> set:
    from jarvis.india import places as P
    return set(P.PLACES) | SHARED


def _target(to) -> str:
    if not isinstance(to, dict) or not to:
        return "dead"
    if "place" in to:
        return f"place:{to['place']}"
    if isinstance(to.get("page"), dict):
        return f"page:{to['page'].get('title')}"
    for k in ("tab", "ask", "route", "sheet"):
        if to.get(k):
            return k
    return "dead"


def taps(name: str, payload: dict, _depth: int = 0) -> list[tuple[str, str, str]]:
    """(where, what, target) for every row, box and section header on a screen, and on the pages one or two taps down."""
    out: list[tuple[str, str, str]] = []
    for p in payload.get("parts") or []:
        sec = f"{name} › {p.get('title') or p.get('t')}"
        if p.get("more") is not None:
            out.append((sec, "(header)", _target(p["more"])))
        items = (p.get("rows") or []) if p.get("t") == "rows" else [y for x in p.get("items") or [] for y in (x.get("pages") or [x])] if p.get("t") in ("peek", "boxes") else []
        for r in items:
            if "to" in r:
                out.append((sec, str(r.get("title") or r.get("label")), _target(r["to"])))
                if _depth < 2 and isinstance((r.get("to") or {}).get("page"), dict):
                    out += taps(f"{sec} › {r['to']['page'].get('title')}", r["to"]["page"], _depth + 1)
        if _depth < 2 and isinstance((p.get("more") or {}).get("page"), dict):
            out += taps(f"{sec} › {p['more']['page'].get('title')}", p["more"]["page"], _depth + 1)
    return out


def _lazy(place: str) -> dict | None:
    """The page an 'activity:<key>' row opens, built as the tap builds it; None when it cannot be."""
    try:
        from jarvis.india import places as P
        return P.activity_sheet(place.split(":", 1)[1], True)
    except Exception:  # noqa: BLE001
        return None


def _pages(payload: dict, _depth: int = 0):
    for p in payload.get("parts") or []:
        for r in (p.get("rows") or []) + [p.get("more") or {}]:
            to = (r.get("to") if "title" in r or "to" in r else r) or {}
            pg = to.get("page") if isinstance(to, dict) else None
            if isinstance(pg, dict):
                yield pg
                if _depth < 2:
                    yield from _pages(pg, _depth + 1)


def problems(name: str, payload: dict) -> list[str]:
    m = load()
    kinds = m["row_kinds"]
    trade_titles = set(kinds["trade"]["titles"])
    index_names = kinds["index"]["names"]
    places = _places()
    out = []
    for where, what, tgt in taps(name, payload):
        if tgt == "dead":
            out.append(f"{where}: '{what}' has a tap that goes nowhere")
        elif tgt.startswith("place:"):
            pl = tgt[6:]
            if pl not in places and not pl.startswith(DYNAMIC):
                out.append(f"{where}: '{what}' opens a place that does not exist ({pl})")
    for p in payload.get("parts") or []:
        items = (p.get("rows") or []) if p.get("t") == "rows" else [y for x in p.get("items") or [] for y in (x.get("pages") or [x])] if p.get("t") in ("peek", "boxes") else []
        for r in items:
            title = str(r.get("title") or r.get("label") or "")
            to = r.get("to") or {}
            if r.get("tag") == "trade":
                pg = to.get("page") if isinstance(to, dict) else None
                if pg is None and isinstance(to, dict) and str(to.get("place") or "").startswith("activity:"):
                    pg = _lazy(to["place"])            # an older Activity row's page is built when it is tapped (16 Nov, G-74)
                if not (isinstance(pg, dict) and pg.get("title") in trade_titles):
                    out.append(f"{name}: the trade row '{title}' does not open its trade page ({_target(to)})")
            if title in index_names and isinstance(to, dict) and "place" in to and to["place"] != index_names[title]:
                out.append(f"{name}: '{title}' opens {to['place']}, not its index page {index_names[title]}")
    for pg in _pages(payload):
        if pg.get("sheet") == "mini" and pg.get("title") not in trade_titles:
            out.append(f"{name}: the page '{pg.get('title')}' can minimise and is not a trade page")
    return out


def markets_problems(payload: dict) -> list[str]:
    """Markets against its map: the overview's sections in the map's order, each chip's sections, Coming up last on the overview."""
    out = problems("markets", payload)
    parts = payload.get("parts") or []
    chips = next((p for p in parts if p.get("t") == "chips"), {})
    want = [c["label"] for c in load()["screens"]["markets"]["chips"]]
    if [c.get("label") for c in chips.get("items") or []] != want:
        out.append(f"markets: the chips are not {want}")
    shown = [p.get("title") for p in parts if p.get("t") in ("rows", "peek") and "all" in (p.get("tags") or [])]
    order = [t for t in markets_order("all")]
    seq = [t for t in order if t in shown or (t is None and None in shown)]
    if [t for t in shown if t in order] != seq:
        out.append(f"markets: the overview's order is {shown}, the map says {order}")
    if shown and shown[-1] != "Coming up" and "Coming up" in shown:
        out.append("markets: Coming up is not last on the overview")
    if any(p.get("title") == "Morning view" and "all" in (p.get("tags") or []) for p in parts):
        out.append("markets: the morning view's cards are on the overview")
    return out
