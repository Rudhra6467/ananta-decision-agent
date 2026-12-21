"""Flag 533, 21 Dec 2026 (Madhav, a photo of Top movers: "stocks you watch · last 5 sessi" ran off the screen; "Some places  has these type of
issues in wordings here and there"). Read-only: every India place, the pages one and two taps down, the stock and watchlist pages, as the phone
gets them (plain.scrub). Writes every heading, row, box, tile, two-column number and page title to a file for words_fit_measure.swift. Prints counts only.
Usage: scripts/words_fit.sh runs it (it needs the service's environment)."""
import json, sys
ROOT, OUT = sys.argv[1], sys.argv[2]
sys.path.insert(0, ROOT)
from jarvis.india import places as P, plain, screenmap as SM, watch as W

out, seen = [], set()


def add(where, kind, **k):
    key = json.dumps([kind, k], sort_keys=True, default=str)
    if key not in seen:
        seen.add(key)
        out.append({"where": where, "kind": kind, **k})


def walk(where, pl, depth=0):
    if pl.get("title"):
        add(where, "pagetitle", title=pl["title"])
    for p in pl.get("parts") or []:
        t = p.get("t")
        if p.get("title") and p.get("rows") and t == "rows":
            add(where, "head", title=p["title"], sub=None if (p.get("badge") and p.get("count")) else p.get("sub"), more=bool(p.get("more")))
        if t in ("boxes", "peek"):
            its = p.get("items") or []
            for it in its:
                for b in it.get("pages") or [it]:
                    add(where, "box", w="peek" if t == "peek" else ("whole" if len(its) == 1 else "half"), paged=bool(it.get("pages")), label=b.get("label"), value=b.get("value"),
                        change=" ".join(str(x) for x in (b.get("change"), b.get("since")) if x) if b.get("change") else None, caption=b.get("caption"), slim=bool(b.get("spark") or b.get("bar")))
        if t == "tiles":
            for x in p.get("items") or []:
                add(where, "tile", label=x.get("label"), value=x.get("value"))
        if t == "kv" and p.get("cols") == 2:
            for r in p.get("rows") or []:
                add(where, "kv2", k=r.get("k"), v=r.get("v"), v_sub=r.get("v_sub"))
        for r in (p.get("rows") or []) if t == "rows" else []:
            add(f"{where} › {p.get('title') or '-'}", "card" if p.get("style") == "cards" else "row", **{k: r.get(k) for k in ("title", "sub", "right", "right_sub", "chip")},
                left=bool(r.get("icon") or r.get("letter") or r.get("grade")), spark=isinstance(r.get("spark"), list) and len(r["spark"]) > 1,
                chev=bool(r.get("to")) and not r.get("right") and not r.get("chip"))
    if depth == 0:
        for pg in SM._pages(pl):
            walk(f"{where} › {pg.get('title')}", pg, 1)


for name in sorted(P.PLACES):
    try:
        walk(name, plain.scrub(P.PLACES[name](full=True)))
    except Exception as e:  # noqa: BLE001
        print("could not build", name, type(e).__name__)
wl = W.lists()
for w in wl:
    walk(f"watchlist {w.get('name')}", plain.scrub(W.watchlist_page(w["id"])))
for s in ["TCS", "RELIANCE"] + [x for w in wl for x in w["symbols"][:2]]:
    walk(f"stock {s}", plain.scrub(W.stock_page(s, True)))
json.dump(out, open(OUT, "w"), ensure_ascii=False)
import collections
print("code from", P.__file__.split("/jarvis/")[0].split("/")[-1], dict(collections.Counter(x["kind"] for x in out)))
