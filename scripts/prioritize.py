#!/usr/bin/env python3
"""Ranks search opportunities on eleven factors and says why each is there.
  prioritize.py <run_dir> [--top 40]

Every factor shows what it rests on: measured, estimate, observed, judgment or unknown. Unknown factors are left out of
the score and lower the confidence; they are never filled with a guess. You supply the judgments, 1 (low) to 5 (high),
as 'relevance', 'conversion' and 'ease' on a row in keywords[]. The score only orders the list. It forecasts nothing."""
import argparse, math
from collections import Counter
from pathlib import Path
from silib import *

WEIGHT = {"visibility": 3, "demand": 2, "relevance": 3, "intent": 2, "competition": 2, "conversion": 2, "content_gap": 2, "local": 1, "ai_citation": 1, "ease": 1}
TRUST = {"measured": 1, "observed": .8, "judgment": .7, "estimate": .6}
STOP = set("a an and are at be best by can do does for from how i in is it me my near of on or should the to top vs what when where which who why with your el la los las de en para que un una".split())
INTENT = {"transactional": 5, "commercial": 4, "informational": 3, "navigational": 1}
INTENT_WORDS = {"transactional": r"\b(?:buy|book|order|quote|hire|near me|price|cost|repair|service|services|shop|appointment)\b", "commercial": r"\b(?:best|top|vs|versus|review|reviews|compare|alternative|alternatives)\b", "informational": r"^(?:how|what|why|when|can|does|is|are|should|which|who|cómo|qué|cuándo)\b"}


def stem(w): return w[:-3] + "y" if w.endswith("ies") else w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w
def tokens(q): return frozenset(stem(w) for w in re.findall(r"\w+", re.sub(r"\b(e)[- ](?=\w{3})", r"\1", norm(q))) if w not in STOP)   # e-bike stays one word
def path(u): return "/" + re.sub(r"^https?://[^/]+/?", "", clean_url(u)).strip("/")


def season(monthly):
    """'March, about 2.4 times the average' if one month clearly stands out in a full year of data."""
    m = {}
    for x in monthly or []:
        if x.get("volume") is not None: m.setdefault(int(x["month"][5:]), []).append(x["volume"])
    if len(m) < 12: return ""
    a = {k: sum(v) / len(v) for k, v in m.items()}; mean = sum(a.values()) / 12
    k = max(a, key=a.get)
    return f"{dt.date(2000, k, 1):%B}, about {a[k] / mean:.1f} times the average" if mean and a[k] >= 1.5 * mean else ""


def places(prof): return {t for a in (get_path(prof, "locations.service_areas", []) or []) + (get_path(prof, "locations.offices", []) or []) for t in tokens(a)}


def rivals_for(pages):
    """The site's own pages that really compete for one search: at least 30% of the impressions of the strongest."""
    top = max(pages.values(), default=0)
    return [p for p, n in pages.most_common() if n >= .3 * top]


def clusters(items, tops, place=frozenset()):
    """Searches one page can serve: same words apart from the client's own place names, the same parent search, or three shared results in Google's top ten."""
    out = []
    for x in items:
        for c in out:
            h = c[0]
            a, b = tokens(x["query"]) - place, tokens(h["query"]) - place
            if (a and a == b) or (len(a & b) >= 2 and len(a & b) / len(a | b) >= .6) or (x.get("core") and norm(x["core"]) in (norm(h["query"]), norm(h.get("core")))) or len(tops.get(norm(x["query"]), set()) & tops.get(norm(h["query"]), set())) >= 3:
                c.append(x); break
        else: out.append([x])
    return out


def collect(ds, prof):
    site = site_host(get_path(prof, "business.website"))
    bad = [norm(b) for b in (get_path(prof, "business.brand_terms", []) or []) + (get_path(prof, "business.competitor_terms", []) or [])]
    K = {}
    def at(q): return K.setdefault(norm(q), {"query": q})
    for k in ds.d["keywords"]:
        if k.get("class", "non-brand") == "non-brand": at(k["query"]).update({a: k[a] for a in ("topic", "intent", "target_page", "relevance", "conversion", "ease") if k.get(a)}, listed=True)
        else: bad.append(norm(k["query"]))
    if ds.primary:
        for r in ds.series(ds.primary)["rows"]: at(r["key"]).update(impressions=r.get("impressions") or 0, clicks=r.get("clicks") or 0, position=r.get("position"))
    for s in ds.d["series"].values():
        if s["kind"] == "estimate" and s["dimension"] == "query":
            for r in s["rows"]:
                x = at(r["key"])
                for a in ("volume", "difficulty", "intent", "core", "monthly", "cpc"):
                    if r.get(a) is not None and x.get(a) is None: x[a] = r[a]
    pages = {}
    for sid, s in ds.d["series"].items():
        if s["dimension"] == "query_page" and s["kind"] == "measured" and not s.get("carried_over"):
            for r in s["rows"]: pages.setdefault(norm(r["key"]), Counter())[path(r["page"])] += r.get("impressions") or 0
    for r in ds.research.get("rankings", []):
        if site_host(r.get("domain")) == site:
            x = at(r["query"]); x.setdefault("est_position", r.get("position")); pages.setdefault(norm(r["query"]), Counter())[path(r.get("url"))] += 0
        elif r.get("position"): x = at(r["query"]); x.setdefault("rivals", {})[site_host(r["domain"])] = r["position"]
        for a in ("volume", "difficulty", "intent"):
            if r.get(a) is not None: x.setdefault(a, r[a])
    for r in ds.research.get("competitor_gaps", []):
        x = at(r["query"]); x.setdefault("rivals", {})[site_host(r.get("competitor"))] = r.get("competitor_position")
        if r.get("client_position"): x.setdefault("est_position", r["client_position"])
        for a in ("volume", "difficulty", "intent", "cpc"):
            if r.get(a) is not None: x.setdefault(a, r[a])
    tops = {}
    for r in ds.research.get("serp_observations", []):
        x = at(r["query"]); x["serp"] = r; tops[norm(r["query"])] = {clean_url(t["url"]) for t in r.get("top", []) if t.get("url")}
        if r.get("client_url"): pages.setdefault(norm(r["query"]), Counter())[path(r["client_url"])] += 0
    for r in ds.research.get("ai_citations", []):
        if r.get("query") and norm(r["query"]) in K: at(r["query"]).setdefault("ai", []).append(r.get("owner"))
    for r in ds.research.get("local_visibility", []): at(r["query"]).setdefault("local_seen", r)
    for q, x in K.items(): x["pages"] = pages.get(q, Counter())
    return [x for q, x in K.items() if not any(b and re.search(r"(?<!\w)" + re.escape(b) + r"(?!\w)", q) for b in bad)], tops


def score(x, prof, known_pages):
    F = {}
    def put(k, v, basis, why): F[k] = {"score": round(max(1, min(5, v)), 1), "basis": basis, "why": why}
    pos, imp = x.get("position"), x.get("impressions")
    if imp and pos is not None:
        v = 1.5 if pos <= 3 else 5 if pos <= 10 else 4.5 if pos <= 20 else 3 if pos <= 50 else 2
        put("visibility", v, "measured", f"already shown at average position {pos:.1f}")
    elif x.get("est_position"): put("visibility", 1.5 if x["est_position"] <= 3 else 4 if x["est_position"] <= 20 else 2.5, "estimate", f"a third party saw the site at position {x['est_position']}")
    if x.get("volume") is not None: put("demand", 1 + math.log10(x["volume"] + 1) * 1.1, "estimate", f"about {x['volume']:,} searches a month (estimate)")
    if imp and ("demand" not in F or imp >= 100): put("demand", max(F.get("demand", {}).get("score", 0), 1 + math.log10(imp + 1) * 1.4), "measured", f"shown {imp:,} times in the period")
    t = tokens(x["query"])
    if x.get("relevance"): put("relevance", x["relevance"], "judgment", "fits what the business sells" if x["relevance"] >= 4 else "only partly fits what the business sells")
    i = str(x.get("intent") or "").lower()
    if i not in INTENT:
        i = next((k for k, p in INTENT_WORDS.items() if re.search(p, norm(x["query"]))), "")
        if i: put("intent", INTENT[i], "judgment", f"reads as {i} from its words")
    else: put("intent", INTENT[i], "estimate", f"{i} intent")
    if x.get("difficulty") is not None: put("competition", 5 - x["difficulty"] / 25, "estimate", f"difficulty {x['difficulty']} of 100 (estimate)")
    if x.get("conversion"): put("conversion", x["conversion"], "judgment", "close to the conversion goal" if x["conversion"] >= 4 else "some way from the conversion goal")
    own = [p for p, _ in x["pages"].most_common()]
    guess = [] if own else [p for p in known_pages if t and len(t & tokens(re.sub(r"[/_-]+", " ", p))) / len(t) >= .6]
    if x.get("rivals"): put("content_gap", 5 if not own and not imp else 3, "estimate", f"{len(x['rivals'])} competitor{'s' if len(x['rivals']) > 1 else ''} rank{'' if len(x['rivals']) > 1 else 's'} for it" + (" and this site wasn't seen" if not own and not imp else ""))
    elif known_pages is not None and (own or known_pages): put("content_gap", 2 if own else 3 if guess else 4, "measured" if own else "observed", "a page already shows for it" if own else "a page seems to cover it" if guess else "no page on the site covers it")
    if get_path(prof, "business.model") in ("local_service", "multi_location"):
        near = bool(places(prof) & t) or "near me" in norm(x["query"])
        put("local", 5 if near else 2, "judgment", "names the service area" if near else "has no place in it")
    if x.get("ai"):
        put("ai_citation", 1.5 if "client" in x["ai"] else 5 if "competitor" in x["ai"] else 4, "observed", "an AI answer already cites the site" if "client" in x["ai"] else "an AI answer cites a competitor, not this site" if "competitor" in x["ai"] else "an AI answer cites others, not this site")
    elif x.get("serp"): put("ai_citation", 3 if x["serp"].get("ai_overview") else 1.5, "observed", "Google showed an AI Overview" if x["serp"].get("ai_overview") else "no AI Overview was seen")
    if x.get("ease"): put("ease", x["ease"], "judgment", "little work" if x["ease"] >= 4 else "a lot of work" if x["ease"] <= 2 else "moderate work")
    use = [k for k in WEIGHT if not (k == "local" and "local" not in F and get_path(prof, "business.model") not in ("local_service", "multi_location"))]
    have = sum(WEIGHT[k] for k in use if k in F)
    conf = sum(WEIGHT[k] * TRUST[F[k]["basis"]] for k in use if k in F) / sum(WEIGHT[k] for k in use)
    raw = sum(WEIGHT[k] * F[k]["score"] for k in F) / have if have else 0
    return F, [k for k in use if k not in F], round(raw / 5 * 100 * (.5 + .5 * conf)), "high" if conf >= .65 else "medium" if conf >= .4 else "low", own, guess


def rank(ds, prof, top=40):
    items, tops = collect(ds, prof)
    pages = ds.meta.get("site_pages")
    blocked = {}
    for r in ds.research.get("technical", []):
        if r.get("severity") == "high": blocked.setdefault(path(r["url"]), []).append(r["issue"])
    out = []
    for x in items:
        F, unknown, sc, conf, own, guess = score(x, prof, [path(p) for p in pages or []])
        x.update(f=F, unknown=unknown, sc=sc, conf=conf, own=own, guess=guess)
    items.sort(key=lambda x: (-x["sc"], x["query"]))
    for c in clusters(items, tops, places(prof)):
        x = c[0]
        own = list(dict.fromkeys(p for y in c for p in y["own"])); target = x.get("target_page")
        best = own[0] if own else (x["guess"] or [None])[0]
        shared = list(dict.fromkeys(p for y in c for p in rivals_for(y["pages"])))
        split = len(shared) > 1
        stop = sorted({i for p in ([best] if best else []) + ([path(target)] if target else []) for i in blocked.get(p, [])})
        if stop: act = f"Fix first: {'; '.join(stop)} on {best or target}"
        elif split: act = f"Several pages show for this: {', '.join(shared[:3])}. Choose one main page before adding anything"
        elif own: act = f"Improve {best}"
        elif x["guess"]: act = f"Open {best} and check whether it already answers this. Improve it if so"
        elif not pages and not own: act = "List the site's pages first (meta.site_pages). Don't plan a new page yet"
        else: act = "No page found. Open the site to confirm, then consider a new page"
        lead = sorted(x["f"].items(), key=lambda kv: -kv[1]["score"] * WEIGHT[kv[0]])[:3]
        why = "; ".join(v["why"] for _, v in lead) or "no evidence yet"
        out.append({"query": x["query"], "cluster": [y["query"] for y in c[1:]], "topic": x.get("topic", ""), "score": x["sc"], "confidence": x["conf"], "why_selected": why[0].upper() + why[1:] + ".", "action": act, "page": best or target or "", "blocked": bool(stop), "cannibalization": split,
                    "season": season(x.get("monthly")), "impressions": x.get("impressions"), "position": x.get("position"), "volume": x.get("volume"), "difficulty": x.get("difficulty"), "cpc": x.get("cpc"), "factors": x["f"], "unknown": x["unknown"]})
    # A page that search engines can't use comes before copy for that page.
    return sorted(out, key=lambda o: (not o["blocked"], -o["score"]))[:top]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run"); ap.add_argument("--top", type=int, default=40); a = ap.parse_args()
    run = Path(a.run).resolve(); ds = Dataset(run / "dataset.json"); prof, _ = load_profile(run.parent.parent / "profile.yaml")
    ds.d["keyword_opportunities"] = rank(ds, prof, a.top); save_json(ds.path, ds.d)
    for o in ds.d["keyword_opportunities"][:12]:
        print(f"{o['score']:3} {o['confidence']:7}{o['query']}" + (f" (+{len(o['cluster'])} close searches)" if o["cluster"] else "") + f"\n    Why: {o['why_selected']}\n    Next: {o['action']}" + (f"\n    Not known: {', '.join(o['unknown'])}" if o["unknown"] else ""))
    print(f"\n{len(ds.d['keyword_opportunities'])} saved. Judge the top ones yourself before choosing three: read references/analysis.md.")


if __name__ == "__main__":
    main()
