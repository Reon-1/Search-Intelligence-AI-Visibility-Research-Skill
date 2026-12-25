"""Finds providers and picks the best source for a task."""
import importlib, pkgutil
from .base import Provider


def registry():
    out = {}
    for m in sorted(pkgutil.iter_modules(__path__), key=lambda x: x.name):
        if m.name == "base":
            continue
        mod = importlib.import_module(f"{__name__}.{m.name}")
        for p in getattr(mod, "PROVIDERS", []) or [getattr(mod, "PROVIDER", None)]:
            if p is not None:
                out[p.id] = p
    return out


# Best source first. A measured source always comes before an estimate of the same thing.
ROUTES = {
    "google_performance": ("Google search performance of the client's own site", ["gsc", "manual"]),
    "bing_performance": ("Bing performance of the client's own site", ["bing", "manual"]),
    "behaviour": ("What visitors do on the site, and conversions", ["ga4", "manual"]),
    "business_profile": ("Google Business Profile performance", ["gbp", "manual"]),
    "implementation": ("Whether a change is live", ["web"]),
    "search_volume": ("Demand and historical trends", ["ubersuggest", "dataforseo", "manual"]),
    "keyword_difficulty": ("Difficulty and CPC", ["ubersuggest", "dataforseo", "manual"]),
    "keyword_ideas": ("Related and long-tail searches", ["gsc", "ubersuggest", "dataforseo", "web"]),
    "search_intent": ("Search intent", ["dataforseo", "web"]),
    "seasonality": ("Seasonal demand", ["gsc", "dataforseo", "web"]),
    "competitors": ("Organic and SERP competitors", ["dataforseo", "ubersuggest", "web"]),
    "content_gaps": ("Searches competitors rank for and the client doesn't", ["dataforseo", "ubersuggest", "web"]),
    "serp": ("Live results for one place, language and device", ["dataforseo", "web"]),
    "local_pack": ("Google Maps and local pack", ["dataforseo", "gbp", "web"]),
    "listings": ("Business listing details", ["gbp", "dataforseo", "web"]),
    "backlinks": ("Links and referring domains", ["ubersuggest", "dataforseo", "manual"]),
    "ai_citations": ("Sources used in AI answers", ["web", "ubersuggest", "dataforseo"]),
    "questions": ("Questions people ask", ["gsc", "web", "dataforseo"]),
    "technical": ("Indexability, metadata, links and duplicates", ["gsc", "web", "dataforseo"]),
}


def choose(task, client=None, connected=()):
    """[(provider, usable, state, detail)], best first."""
    reg = registry()
    out = []
    for pid in ROUTES[task][1]:
        p = reg[pid]
        s, d = p.status(client, connected)
        out.append((p, s in ("ready", "always"), s, d))
    return out
