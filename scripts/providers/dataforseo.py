"""DataForSEO, API version 3. Optional, paid, and off unless the person turns it on.

Every endpoint below is in the official documentation (https://docs.dataforseo.com/v3/), with its limits.
Only listed fields are accepted: an unknown field could change the price. Paid extras that would make the
highest cost uncertain are left out on purpose."""
import base64, datetime as dt, json, re
from decimal import Decimal
from pathlib import Path
import credentials as cr, web
from .base import Provider

LIVE, SANDBOX = "api.dataforseo.com", "sandbox.dataforseo.com"
PRICES = json.loads((Path(__file__).parent / "pricing/dataforseo.json").read_text(encoding="utf-8"))
OPERATOR = re.compile(r"(?:^|\s)(?:all)?(?:site|inurl|intitle|intext|inanchor|filetype|related|cache|link|define|source|ext|before|after|around)\s*:|\"|(?:^|\s)-\w|\s\|\s|\bOR\b|\*", re.I)
DOMAIN = re.compile(r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{1,62}$", re.I)
PLACE = {"location_name", "location_code", "language_name", "language_code"}

n_limit = lambda p: p.get("limit", 100)
n_words = lambda p: len(p["keywords"])
one = lambda p: 1
none = lambda p: 0


def pages(per, default):
    return lambda p: -(-int(p.get("depth", default)) // per)


# name: path, price, billed rows, required fields, optional fields, parser, task, days a result stays fresh, purpose
E = {}


def ep(name, path, price, rows, need, may, parse, task, fresh, what, evidence="estimate", caps=None, collect=None, place=True):
    E[name] = dict(name=name, path=path, price=price, rows=rows, need=set(need), may=set(may) | (PLACE if place else set()), parse=parse, task=task,
                   fresh=fresh, what=what, evidence=evidence, caps=caps or {}, collect=collect, place=place)


L = "dataforseo_labs/google/%s/live"
LIST = {"limit", "offset", "filters", "order_by"}
ep("keyword_overview", L % "keyword_overview", "labs", n_words, ["keywords"], [], "keywords", "search_volume", 30, "Volume, 12-month trend, CPC, difficulty and intent for known searches", caps={"keywords": 700})
ep("keyword_difficulty", L % "bulk_keyword_difficulty", "labs", n_words, ["keywords"], [], "keywords", "keyword_difficulty", 30, "Difficulty only", caps={"keywords": 1000})
ep("search_intent", L % "search_intent", "labs", n_words, ["keywords"], [], "intent", "search_intent", 90, "Informational, commercial, transactional or navigational", caps={"keywords": 1000}, place=False)
ep("related_keywords", L % "related_keywords", "labs", n_limit, ["keyword"], LIST | {"depth", "ignore_synonyms"}, "keywords", "keyword_ideas", 30, "Searches Google relates to one search", caps={"limit": 1000, "depth": 4})
ep("keyword_suggestions", L % "keyword_suggestions", "labs", n_limit, ["keyword"], LIST | {"exact_match", "ignore_synonyms"}, "keywords", "keyword_ideas", 30, "Longer searches that contain the phrase", caps={"limit": 1000})
ep("keyword_ideas", L % "keyword_ideas", "labs", n_limit, ["keywords"], LIST | {"closely_variants", "ignore_synonyms"}, "keywords", "keyword_ideas", 30, "Searches in the same category", caps={"keywords": 200, "limit": 1000})
ep("historical_volume", L % "historical_search_volume", "labs", n_words, ["keywords"], [], "keywords", "seasonality", 30, "Monthly volume over several years, for seasonal demand", caps={"keywords": 700})
ep("ranked_keywords", L % "ranked_keywords", "labs", n_limit, ["target"], LIST | {"ignore_synonyms"}, "ranked", "content_gaps", 30, "Searches a domain or page ranks for, with landing pages", caps={"limit": 1000})
ep("competitors", L % "competitors_domain", "labs", n_limit, ["target"], LIST | {"max_rank_group", "exclude_top_domains", "exclude_domains", "intersecting_domains", "ignore_synonyms"}, "competitors", "competitors", 30, "Domains that rank for the same searches", caps={"limit": 1000})
ep("keyword_gap", L % "domain_intersection", "labs", n_limit, ["target1", "target2"], LIST | {"intersections"}, "intersection", "content_gaps", 30, "Searches two domains share, or that only the first one ranks for", caps={"limit": 1000})
ep("serp_competitors", L % "serp_competitors", "labs", n_limit, ["keywords"], LIST | {"include_subdomains"}, "serp_competitors", "competitors", 30, "Who shows most often for a set of searches", caps={"keywords": 200, "limit": 1000})
ep("top_pages", L % "relevant_pages", "labs", n_limit, ["target"], LIST | {"ignore_synonyms"}, "pages", "competitors", 30, "A domain's pages by estimated search traffic", caps={"limit": 1000})
ep("domain_overview", L % "domain_rank_overview", "labs", n_limit, ["target"], {"limit", "offset", "ignore_synonyms"}, "domain", "competitors", 30, "Estimated traffic and ranking spread of one domain", caps={"limit": 1000})
ep("google_ads_volume", "keywords_data/google_ads/search_volume/live", "google_ads", none, ["keywords"], {"search_partners", "date_from", "date_to", "sort_by"}, "ads", "search_volume", 30, "Volume and CPC from Google Ads. Allows city-level locations", caps={"keywords": 1000})
ep("trends", "keywords_data/google_trends/explore/live", "trends", none, ["keywords"], {"type", "date_from", "date_to", "time_range", "item_types"}, "trends", "seasonality", 30, "Relative interest over time, 0 to 100", caps={"keywords": 5})
SERP = {"depth", "device", "os"}
ep("serp", "serp/google/organic/live/advanced", "serp_live", lambda p: pages(10, 10)(p) - 1 + bool(p.get("load_async_ai_overview")), ["keyword"], SERP | {"load_async_ai_overview"}, "serp", "serp", 7, "Google results now: positions, AI Overview, questions, local pack", "observed", caps={"depth": 200})
ep("serp_queued", "serp/google/organic/task_post", "serp_standard", lambda p: pages(10, 10)(p) - 1 + bool(p.get("load_async_ai_overview")), ["keyword"], SERP | {"load_async_ai_overview"}, "serp", "serp", 7, "The same results at about a third of the price. Ready in minutes", "observed", caps={"depth": 200}, collect="serp/google/organic/task_get/advanced/{id}")
ep("maps", "serp/google/maps/live/advanced", "maps", pages(100, 100), ["keyword"], SERP | {"location_coordinate"}, "maps", "local_pack", 7, "Google Maps results for one place", "observed", caps={"depth": 700})
ep("local_finder", "serp/google/local_finder/live/advanced", "local_finder", pages(10, 10), ["keyword"], SERP, "maps", "local_pack", 7, "The list behind Google's local pack", "observed", caps={"depth": 100})
ep("ai_mode", "serp/google/ai_mode/live/advanced", "ai_mode", none, ["keyword"], {"device", "os"}, "ai_mode", "ai_citations", 14, "One Google AI Mode answer and its sources", "observed")
ep("business_info", "business_data/google/my_business_info/live", "business_info", none, ["keyword"], [], "listings", "listings", 30, "One business profile as Google shows it", "observed")
ep("business_listings", "business_data/business_listings/search/live", "listings", n_limit, [], LIST | {"categories", "description", "title", "is_claimed", "location_coordinate"}, "listings", "listings", 30, "Businesses of one kind near a point", "observed", caps={"limit": 1000}, place=False)
ep("backlink_summary", "backlinks/summary/live", "backlinks", one, ["target"], {"include_subdomains", "backlinks_status_type"}, "backlink_summary", "backlinks", 30, "Totals: links, referring domains, spam score", place=False)
ep("referring_domains", "backlinks/referring_domains/live", "backlinks", n_limit, ["target"], LIST | {"include_subdomains", "backlinks_status_type"}, "referring", "backlinks", 30, "Domains that link to the site", caps={"limit": 1000}, place=False)
ep("backlink_list", "backlinks/backlinks/live", "backlinks", n_limit, ["target"], LIST | {"mode", "include_subdomains", "backlinks_status_type"}, "links", "backlinks", 30, "Single links. Set backlinks_status_type to lost for lost links", caps={"limit": 1000}, place=False)
ep("backlink_gap", "backlinks/domain_intersection/live", "backlinks", n_limit, ["targets"], LIST | {"exclude_targets", "include_subdomains", "backlinks_status_type", "intersection_mode"}, "link_gap", "backlinks", 30, "Domains that link to competitors but not to the client", caps={"limit": 1000}, place=False)
ep("backlink_history", "backlinks/timeseries_new_lost_summary/live", "backlinks", lambda p: periods(p), ["target", "date_from", "date_to"], {"group_range", "include_subdomains"}, "link_history", "backlinks", 30, "New and lost links by month", place=False)
ep("spam_score", "backlinks/bulk_spam_score/live", "backlinks", lambda p: len(p["targets"]), ["targets"], [], "spam", "backlinks", 30, "Spam score for a list of domains", caps={"targets": 1000}, place=False)
ep("ai_mentions", "ai_optimization/llm_mentions/search/live", "llm_mentions", n_limit, ["target"], LIST | {"platform"}, "mentions", "ai_citations", 30, "Stored AI answers that mention a brand or domain, with sources", "observed", caps={"limit": 1000})
ep("ai_top_domains", "ai_optimization/llm_mentions/top_domains/live", "llm_mentions", lambda p: p.get("items_list_limit", 5), ["target"], {"platform", "links_scope", "items_list_limit", "internal_list_limit"}, "top_domains", "ai_citations", 30, "Domains AI answers use most for a topic", caps={"items_list_limit": 10, "internal_list_limit": 10})
ep("ai_search_volume", "ai_optimization/ai_keyword_data/keywords_search_volume/live", "ai_volume", n_words, ["keywords"], [], "ai_volume", "search_volume", 30, "Estimated use of a phrase in AI tools", caps={"keywords": 1000})
ep("page_audit", "on_page/instant_pages", "on_page", one, ["url"], [], "audit", "technical", 14, "On-page checks for one address", "observed", place=False)
ep("site_audit", "on_page/task_post", "on_page", lambda p: p["max_crawl_pages"], ["target", "max_crawl_pages"], {"respect_sitemap", "start_url"}, "audit", "technical", 30, "Crawl with metadata, indexability, duplicates and links. Ready in minutes", "observed", caps={"max_crawl_pages": 5000}, collect="on_page/pages", place=False)

UNSUPPORTED = {
    "LLM Responses": "the AI company's own fee is added afterwards, so the highest cost can't be known before the request",
    "Bing, Yahoo and other search engines": "documented by DataForSEO, not built here yet",
    "People Also Ask click depth": "billed per click, and the number of clicks isn't known in advance",
    "Clickstream data": "doubles the price of a request, so it was left out",
    "On-page JavaScript and browser rendering": "costs up to 34 times more per page, so it was left out",
    "Lighthouse and content parsing": "documented by DataForSEO, not built here yet",
}


def periods(p):
    a, b = dt.date.fromisoformat(p["date_from"]), dt.date.fromisoformat(p["date_to"])
    d = (b - a).days
    if d < 0: raise web.ApiError("invalid", "date_from is after date_to")
    return d // {"day": 1, "week": 7, "month": 28, "year": 365}[p.get("group_range", "month")] + 2


def validate(name, p):
    """Problems with one request, in words. An empty list means it can be priced and sent."""
    if name not in E:
        return [f"unknown endpoint '{name}'"]
    e, out = E[name], []
    out += [f"unknown field '{k}'" for k in sorted(set(p) - e["need"] - e["may"])]
    out += [f"'{k}' is required" for k in sorted(e["need"]) if p.get(k) in (None, "", [], {})]
    if e["place"]:
        if not ({"location_name", "location_code", "location_coordinate"} & set(p)): out.append("give a location: location_code, location_name" + (" or location_coordinate" if "location_coordinate" in e["may"] else ""))
        if not ({"language_name", "language_code"} & set(p)): out.append("give a language: language_code or language_name")
    for k, m in e["caps"].items():
        v = p.get(k)
        if v is None: continue
        if k in ("keywords", "targets"):
            if not isinstance(v, list): out.append(f"'{k}' must be a list")
            elif len(v) > m: out.append(f"'{k}' has {len(v)} entries; the limit is {m}. Split it")
        elif not isinstance(v, int) or isinstance(v, bool) or not 1 <= v <= m: out.append(f"'{k}' must be a whole number from 1 to {m}")
    if "offset" in p and not (isinstance(p["offset"], int) and p["offset"] >= 0): out.append("'offset' must be 0 or more")
    words = ([p["keyword"]] if isinstance(p.get("keyword"), str) else []) + (p["keywords"] if isinstance(p.get("keywords"), list) else [])
    if any(not isinstance(w, str) or not w.strip() for w in words): out.append("a search is empty or isn't text")
    elif any(len(w) > 700 or (e["price"] == "labs" and (len(w) > 80 or len(w.split()) > 10)) for w in words): out.append("a search is too long")
    elif e["price"].startswith("serp") or name in ("maps", "local_finder", "ai_mode"):
        if any(OPERATOR.search(w) for w in words): out.append("search operators and quotation marks multiply the price by five, so they aren't accepted")
    if e["price"] in ("labs", "backlinks") or name == "site_audit":
        t = [p[k] for k in ("target", "target1", "target2") if isinstance(p.get(k), str)] + (p["targets"] if isinstance(p.get("targets"), list) else list(p["targets"].values()) if isinstance(p.get("targets"), dict) else [])
        for x in t:
            if "://" not in str(x) and not DOMAIN.match(str(x)): out.append(f"'{x}' isn't a domain. Leave out https:// and www")
    if name == "backlink_history" and not out:
        try: periods(p)
        except (ValueError, KeyError, web.ApiError) as x: out.append(f"dates or group_range: {x}")
    return out


def price_of(name, today=None):
    p = PRICES["prices"][E[name]["price"]]
    task, row = Decimal(p["task"]), Decimal(p["row"])
    for day, new in sorted(p.get("from", {}).items()):
        if (today or dt.date.today()).isoformat() >= day:
            task, row = Decimal(new["task"]), Decimal(new["row"])
    return task, row


def price_age(today=None):
    return ((today or dt.date.today()) - dt.date.fromisoformat(PRICES["checked"])).days


def account_price(user, path):
    """(per request, per row) from the account's own price list, or None if it doesn't list this path."""
    variants = [path, path.replace("dataforseo_labs/google/", "dataforseo_labs/"), path.replace("serp/google/organic/", "serp/")]
    for v in variants:
        o = user.get("price") or {}
        for part in v.split("/"):
            o = o.get(part) if isinstance(o, dict) else None
        if isinstance(o, dict):
            c = o.get("priority_normal") or next((x for x in o.values() if isinstance(x, list)), None)
            if isinstance(c, list):
                try:
                    d = {x["cost_type"]: Decimal(str(x["cost"])) for x in c}
                    return d.get("per_request", Decimal(0)), d.get("per_result", Decimal(0))
                except (KeyError, ArithmeticError, TypeError):
                    return None
    return None


def max_cost(name, p, user=None, today=None):
    """Highest possible cost, and where the price came from. None if it can't be verified."""
    task, row = price_of(name, today)
    live = account_price(user, E[name]["path"]) if user else None
    if live:
        lt, lr = live
        if E[name]["price"].startswith("serp"):         # listed per results page; the first page may be billed twice
            row = max(row, lt, lr); task = max(task, 2 * row)
        elif E[name]["price"] in ("maps", "local_finder"):
            row = max(row, lt, lr)
        elif E[name]["price"] == "on_page":
            row = max(row, lt, lr)
        else:
            task, row = max(task, lt), max(row, lr)
        basis = "account price list"
    elif not 0 <= price_age(today) <= PRICES["max_age_days"]:
        return None, f"public prices were last checked {price_age(today)} days ago and the account didn't confirm them"
    else:
        basis = f"public price list, checked {PRICES['checked']}"
    return task + row * Decimal(E[name]["rows"](p)), basis


# ---- talking to the API ---------------------------------------------------
class DataForSEO(Provider):
    id, name, kind, evidence, paid = "dataforseo", "DataForSEO", "native", "estimate", "paid"
    env = ("DATAFORSEO_LOGIN", "DATAFORSEO_PASSWORD")
    enabled_flag = "DATAFORSEO_ENABLED"
    setup = "add your own DataForSEO API login and password to your private .env file"
    docs = "https://docs.dataforseo.com/v3/"
    capabilities = {}
    for _e in E.values():
        capabilities[_e["task"]] = "working"
    capabilities["questions"] = "working"

    def _auth(self, client):
        if not cr.flag(self.enabled_flag, client):
            raise web.ApiError("auth", "DataForSEO is off. Set DATAFORSEO_ENABLED=true to use it")
        f = cr.find(self.env, client)
        if not f:
            raise web.ApiError("auth", "DataForSEO credentials are missing: " + ", ".join(cr.missing(self.env, client)))
        tok = base64.b64encode(f"{f['DATAFORSEO_LOGIN']}:{f['DATAFORSEO_PASSWORD']}".encode()).decode()
        cr.remember(tok)
        return f["DATAFORSEO_LOGIN"], {"Authorization": "Basic " + tok}

    def account(self, client=None):
        return self._auth(client)[0]

    def send(self, method, path, body=None, client=None, sandbox=False, timeout=120):
        """One request. Returns the single task of the reply. Raises ApiError with a plain explanation."""
        _, h = self._auth(client)
        host = SANDBOX if sandbox else LIVE
        code, j = web.call(method, f"https://{host}/v3/{path}", {host}, h, body, timeout)
        return check(code, j)

    def user(self, client=None):
        """Balance, prices and access. Free. The login in the reply is thrown away."""
        t = self.send("GET", "appendix/user_data", client=client, timeout=30)
        u = (t.get("result") or [{}])[0]
        return {k: u.get(k) for k in ("money", "price", "backlinks_subscription_expiry_date", "llm_mentions_subscription_expiry_date")}


WORDS = {40100: "the login or password is wrong. Use the API password from the DataForSEO dashboard, not the one for the website",
         40104: "the DataForSEO account must be verified first, in its dashboard", 40200: "the DataForSEO balance is empty", 40210: "the DataForSEO balance is too low",
         40201: "DataForSEO paused this account. Contact their support", 40202: "too many requests in one minute", 40203: "the cost limit set in the DataForSEO dashboard was reached",
         40204: "this account has no access to that API. Nothing was activated for you", 40207: "this computer's address isn't on the account's allowed list", 40209: "too many requests at the same time"}


def check(code, j):
    j = j if isinstance(j, dict) else {}
    top, tasks = j.get("status_code"), j.get("tasks") or []
    if code in (401, 403) or top in (40100, 40104, 40201, 40207):
        raise web.ApiError("auth", WORDS.get(top, WORDS[40100]))
    if code == 402 or top in (40200, 40210):
        raise web.ApiError("payment", WORDS.get(top, WORDS[40200]))
    if code == 429 or top in (40202, 40209):
        raise web.ApiError("limit", WORDS.get(top, WORDS[40202]), retry=True)
    if code >= 500 or code >= 400:
        raise web.ApiError("server" if code >= 500 else "invalid", f"DataForSEO answered with HTTP {code}", maybe_charged=code >= 500)
    if not isinstance(top, int) or not isinstance(tasks, list):
        raise web.ApiError("parse", "the reply doesn't have the documented form", maybe_charged=True)
    if top != 20000 or not tasks:
        raise web.ApiError("server" if top >= 50000 else "invalid", f"DataForSEO error {top}: {j.get('status_message', '')}", maybe_charged=top >= 50000)
    t = tasks[0]
    s = t.get("status_code")
    if s in (20000, 20100, 40102, 40106):      # done, queued, no results, partial results
        return t
    cost = t.get("cost")
    e = web.ApiError("auth" if s == 40204 else "payment" if s in (40200, 40210) else "limit" if s in (40202, 40203, 40209) else "waiting" if s in (40601, 40602) else "server" if (s or 0) >= 50000 else "invalid",
                     WORDS.get(s) or f"DataForSEO error {s}: {t.get('status_message', '')}", maybe_charged=cost is None, retry=s in (40202, 40209) and not cost)
    e.cost = cost
    raise e


# ---- turning replies into plain rows --------------------------------------
def results(t):
    return [r for r in (t.get("result") or []) if isinstance(r, dict)]


def items(t):
    return [i for r in results(t) for i in (r.get("items") or []) if isinstance(i, dict)]


def host(u):
    u = re.sub(r"^https?://", "", str(u or "").lower()).split("/")[0].split(":")[0]
    return u[4:] if u.startswith("www.") else u


def ours(d, client):
    d, c = host(d), host(client)
    return bool(d and c) and (d == c or d.endswith("." + c))


def months(m):
    return [{"month": f"{x['year']}-{int(x['month']):02d}", "volume": x.get("search_volume")} for x in m or [] if x.get("year") and x.get("month")]


def word(k):
    """One keyword from any Labs or Google Ads reply."""
    k = k.get("keyword_data") or k
    i, pr, it = k.get("keyword_info") or k, k.get("keyword_properties") or {}, k.get("search_intent_info") or {}
    o = {"key": k.get("keyword"), "volume": i.get("search_volume"), "cpc": i.get("cpc"), "difficulty": pr.get("keyword_difficulty", k.get("keyword_difficulty")),
         "intent": it.get("main_intent"), "core": pr.get("core_keyword"), "monthly": sorted(months(i.get("monthly_searches")), key=lambda x: x["month"])}
    t = i.get("search_volume_trend") or {}
    if t.get("yearly") is not None: o["trend_yearly"] = t["yearly"]
    return {a: b for a, b in o.items() if b not in (None, [], "")}


def p_keywords(t, c):
    seeds = [r["seed_keyword_data"] for r in results(t) if isinstance(r.get("seed_keyword_data"), dict)]
    return {"keywords": [w for w in map(word, seeds + items(t)) if w.get("key")]}


def p_ads(t, c): return {"keywords": [w for w in map(word, results(t)) if w.get("key")]}
def p_intent(t, c): return {"keywords": [{"key": i["keyword"], "intent": (i.get("keyword_intent") or {}).get("label")} for i in items(t) if i.get("keyword")]}
def p_ai_volume(t, c): return {"keywords": [{"key": i["keyword"], "ai_volume": i.get("ai_search_volume")} for i in items(t) if i.get("keyword")]}


def p_trends(t, c):
    out = []
    for i in items(t):
        if i.get("type") == "google_trends_graph":
            for n, k in enumerate(i.get("keywords") or []):
                out.append({"query": k, "points": [{"date": x["date_from"], "interest": x["values"][n]} for x in i.get("data") or [] if len(x.get("values") or []) > n and x["values"][n] is not None]})
    return {"interest": out}


def p_ranked(t, c):
    tgt = next((r.get("target") for r in results(t)), "")
    out = []
    for i in items(t):
        s = (i.get("ranked_serp_element") or {}).get("serp_item") or {}
        w = word(i)
        if w.get("key") and s.get("type") in (None, "organic", "featured_snippet"):
            out.append({"query": w["key"], "domain": tgt, "position": s.get("rank_group"), "url": s.get("url"), "est_visits": s.get("etv"), **{k: w[k] for k in ("volume", "difficulty", "intent", "cpc") if k in w}})
    return {"rankings": out}


def org(m): return (m or {}).get("organic") or {}


def p_competitors(t, c):
    return {"competitor_metrics": [{"domain": i["domain"], "shared_searches": i.get("intersections"), "avg_position": i.get("avg_position"), "ranking_searches": org(i.get("full_domain_metrics")).get("count"),
                                    "est_visits": org(i.get("full_domain_metrics")).get("etv")} for i in items(t) if i.get("domain") and not ours(i["domain"], c)]}


def p_serp_competitors(t, c):
    return {"competitor_metrics": [{"domain": i["domain"], "shared_searches": i.get("keywords_count"), "avg_position": i.get("avg_position"), "visibility": i.get("visibility"), "est_visits": i.get("etv")} for i in items(t) if i.get("domain") and not ours(i["domain"], c)]}


def p_domain(t, c):
    tgt = next((r.get("target") for r in results(t)), "")
    return {"competitor_metrics": [{"domain": tgt, "ranking_searches": org(i.get("metrics")).get("count"), "est_visits": org(i.get("metrics")).get("etv"), "top10": sum(org(i.get("metrics")).get(k) or 0 for k in ("pos_1", "pos_2_3", "pos_4_10"))} for i in items(t)]}


def p_pages(t, c):
    tgt = next((r.get("target") for r in results(t)), "")
    return {"competitor_pages": [{"domain": tgt, "url": i["page_address"], "ranking_searches": org(i.get("metrics")).get("count"), "est_visits": org(i.get("metrics")).get("etv")} for i in items(t) if i.get("page_address")]}


def p_intersection(t, c):
    d = t.get("data") or {}
    out = []
    for i in items(t):
        w = word(i)
        a, b = i.get("first_domain_serp_element") or {}, i.get("second_domain_serp_element") or {}
        x, y = (d.get("target1"), a), (d.get("target2"), b)
        me, them = (x, y) if ours(x[0], c) else (y, x)
        if w.get("key") and them[1]:
            out.append({"query": w["key"], "competitor": them[0], "competitor_position": them[1].get("rank_group"), "competitor_url": them[1].get("url"), "client_position": me[1].get("rank_group") if me[1] else None,
                        **{k: w[k] for k in ("volume", "difficulty", "intent", "cpc") if k in w}})
    return {"competitor_gaps": out}


def refs(o):
    """Every reference inside an AI answer, once, whichever level it sits on."""
    out = {}
    def walk(x):
        if isinstance(x, list): [walk(y) for y in x]
        elif isinstance(x, dict):
            for r in x.get("references") or []:
                if isinstance(r, dict) and r.get("url"): out.setdefault(r["url"].split("#:~:")[0], r.get("domain") or host(r["url"]))
            walk(x.get("items"))
    walk(o)
    return out


def ai_text(o):
    return " ".join(str(x.get(k) or "") for x in [o] + [y for y in (o.get("items") or []) if isinstance(y, dict)] for k in ("markdown", "text"))


def p_serp(t, c):
    out = {"serp_observations": [], "ai_citations": [], "local_visibility": []}
    for r in results(t):
        q, its = r.get("keyword"), [i for i in (r.get("items") or []) if isinstance(i, dict)]
        o = [i for i in its if i.get("type") == "organic"]
        mine = next((i for i in o if ours(i.get("domain"), c)), None)
        ai = [i for i in its if i.get("type") == "ai_overview"]
        out["serp_observations"].append({
            "query": q, "client_position": mine and mine.get("rank_group"), "client_url": mine and mine.get("url"), "results_read": len(o),
            "features": sorted({i.get("type") for i in its if i.get("type") not in (None, "organic")}), "ai_overview": bool(ai), "seen": r.get("datetime"),
            "top": [{"position": i.get("rank_group"), "domain": host(i.get("domain")), "url": i.get("url")} for i in o[:10]],
            "questions": [x["title"] for i in its if i.get("type") == "people_also_ask" for x in i.get("items") or [] if isinstance(x, dict) and x.get("title")],
            "related": [x for i in its if i.get("type") == "related_searches" for x in i.get("items") or [] if isinstance(x, str)]})
        for a in ai:
            out["ai_citations"] += [{"platform": "Google AI Overview", "query": q, "url": u, "domain": host(d), "type": "citation", "answer_text": ai_text(a)} for u, d in refs(a).items()] or \
                                   [{"platform": "Google AI Overview", "query": q, "url": "", "domain": "", "type": "no sources shown", "answer_text": ai_text(a)}]
        lp = [i for i in its if i.get("type") == "local_pack"]
        if lp: out["local_visibility"].append(local(q, "local pack", lp, c))
    return out


def local(q, surface, its, c):
    x = [{"position": i.get("rank_group"), "name": i.get("title"), "domain": host(i.get("domain") or i.get("url")), "rating": (i.get("rating") or {}).get("value"), "reviews": (i.get("rating") or {}).get("votes_count"),
          "address": i.get("address"), "phone": i.get("phone")} for i in its if not i.get("is_paid")]
    m = next((i for i in x if ours(i["domain"], c)), None)
    return {"query": q, "surface": surface, "client_position": m and m["position"], "results_read": len(x), "top": x[:20]}


def p_maps(t, c):
    return {"local_visibility": [local(r.get("keyword"), "Google Maps" if r.get("type") == "maps" else "local finder", [i for i in r.get("items") or [] if isinstance(i, dict) and i.get("type") in ("maps_search", "local_pack")], c) for r in results(t)]}


def p_ai_mode(t, c):
    out = []
    for r in results(t):
        for a in r.get("items") or []:
            if isinstance(a, dict):
                out += [{"platform": "Google AI Mode", "query": r.get("keyword"), "url": u, "domain": host(d), "type": "citation", "answer_text": ai_text(a)} for u, d in refs(a).items()] or \
                       [{"platform": "Google AI Mode", "query": r.get("keyword"), "url": "", "domain": "", "type": "no sources shown", "answer_text": ai_text(a)}]
    return {"ai_citations": out}


def p_mentions(t, c):
    out = []
    for i in items(t):
        P = {"google": "Google AI Overview (stored)", "chat_gpt": "ChatGPT (stored)"}.get(i.get("platform"), str(i.get("platform")))
        s = [x for x in i.get("sources") or [] if isinstance(x, dict) and x.get("url")]
        out += [{"platform": P, "query": i.get("question"), "url": x["url"], "domain": host(x.get("domain") or x["url"]), "type": "citation", "answer_text": str(i.get("answer") or ""), "ai_volume": i.get("ai_search_volume")} for x in s] or \
               [{"platform": P, "query": i.get("question"), "url": "", "domain": "", "type": "no sources shown", "answer_text": str(i.get("answer") or ""), "ai_volume": i.get("ai_search_volume")}]
    return {"ai_citations": out}


def p_top_domains(t, c):
    out = []
    for i in items(t):
        for g in i.get("platform") or []:
            out.append({"domain": host(i.get("key")), "platform": g.get("key"), "mentions": g.get("mentions"), "ai_volume": g.get("ai_search_volume")})
    return {"ai_domains": out}


def p_listings(t, c):
    return {"listings": [{"name": i.get("title"), "address": i.get("address"), "phone": i.get("phone"), "website": i.get("url"), "domain": host(i.get("domain") or i.get("url")), "category": i.get("category"), "rating": (i.get("rating") or {}).get("value"),
                          "reviews": (i.get("rating") or {}).get("votes_count"), "claimed": i.get("is_claimed")} for i in items(t) if i.get("title")]}


def p_backlink_summary(t, c):
    return {"backlink_summary": [{"domain": r.get("target"), "links": r.get("backlinks"), "referring_domains": r.get("referring_domains"), "rank": r.get("rank"), "spam_score": r.get("backlinks_spam_score"), "broken_links": r.get("broken_backlinks")} for r in results(t) if r.get("target")]}


def p_referring(t, c):
    tgt = next((r.get("target") for r in results(t)), "")
    return {"referring_domains": [{"links_to": tgt, "domain": i["domain"], "links": i.get("backlinks"), "rank": i.get("rank"), "spam_score": i.get("backlinks_spam_score"), "first_seen": str(i.get("first_seen") or "")[:10], "lost": str(i.get("lost_date") or "")[:10]} for i in items(t) if i.get("domain")]}


def p_links(t, c):
    return {"links": [{"from": i["url_from"], "domain": host(i.get("domain_from")), "to": i.get("url_to"), "anchor": i.get("anchor"), "followed": i.get("dofollow"), "spam_score": i.get("backlink_spam_score"), "new": i.get("is_new"), "lost": i.get("is_lost"),
                       "first_seen": str(i.get("first_seen") or "")[:10]} for i in items(t) if i.get("url_from")]}


def p_link_gap(t, c):
    names = (t.get("data") or {}).get("targets") or next((r.get("targets") for r in results(t)), {}) or {}
    out = []
    for i in items(t):
        g = {k: v for k, v in (i.get("domain_intersection") or {}).items() if isinstance(v, dict)}
        if g:
            f = next(iter(g.values()))
            out.append({"domain": host(f.get("target")), "links_to": [names.get(k, k) for k in g], "rank": f.get("rank"), "spam_score": f.get("backlinks_spam_score")})
    return {"backlink_opportunities": [x for x in out if not ours(x["domain"], c)]}


def p_link_history(t, c):
    return {"backlink_history": [{"month": str(i.get("date"))[:10], "new_links": i.get("new_backlinks"), "lost_links": i.get("lost_backlinks"), "new_domains": i.get("new_referring_domains"), "lost_domains": i.get("lost_referring_domains")} for i in items(t)]}


def p_spam(t, c): return {"spam_scores": [{"domain": host(i.get("target")), "spam_score": i.get("spam_score")} for i in items(t)]}


CHECKS = {"is_4xx_code": ("Page not found or refused", "high"), "is_5xx_code": ("Server error", "high"), "is_broken": ("Page is broken", "high"), "no_title": ("No title", "high"), "duplicate_title_tag": ("More than one title", "medium"),
          "duplicate_title": ("Title used on several pages", "medium"), "duplicate_description": ("Description used on several pages", "low"), "duplicate_content": ("Copy repeated on several pages", "medium"), "no_description": ("No meta description", "low"),
          "no_h1_tag": ("No H1", "medium"), "title_too_long": ("Title is long", "low"), "canonical_to_broken": ("Canonical points to a broken page", "high"), "canonical_to_redirect": ("Canonical points to a redirect", "medium"),
          "recursive_canonical": ("Canonicals point at each other", "high"), "redirect_chain": ("Chain of redirects", "medium"), "is_orphan_page": ("No internal links to this page", "medium"), "is_http": ("Not served over HTTPS", "high"),
          "https_to_http_links": ("Links to insecure pages", "medium"), "low_content_rate": ("Little text compared with code", "low")}


def p_audit(t, c):
    out = []
    for i in items(t):
        u, ch, m = i.get("url"), i.get("checks") or {}, i.get("meta") or {}
        if not u: continue
        for k, (label, sev) in CHECKS.items():
            if ch.get(k) is True: out.append({"url": u, "issue": label, "severity": sev, "detail": str(m.get("title") or "")[:90]})
        for k, label in (("duplicate_title", "Title used on several pages"), ("duplicate_description", "Description used on several pages"), ("duplicate_content", "Copy repeated on several pages")):
            if i.get(k) is True: out.append({"url": u, "issue": label, "severity": "medium" if k != "duplicate_description" else "low", "detail": str(m.get("title") or "")[:90]})
        if m.get("follow") is False: out.append({"url": u, "issue": "Page tells search engines not to follow its links", "severity": "medium", "detail": ""})
        if i.get("reason"): out.append({"url": u, "issue": "Page can't be indexed. Check that this is intended", "severity": "medium", "detail": str(i["reason"]).replace("_", " ")}); continue
        if m.get("canonical") and host(m["canonical"]) != host(u): out.append({"url": u, "issue": "Canonical points to another site", "severity": "high", "detail": m["canonical"]})
        if i.get("status_code") and 300 <= i["status_code"] < 400: out.append({"url": u, "issue": f"Redirects ({i['status_code']})", "severity": "low", "detail": str(i.get("location") or "")})
    return {"technical": [dict(s) for s in dict.fromkeys(tuple(x.items()) for x in out)]}


def parse(name, task, client_site):
    """Plain rows, grouped by dataset section. Missing fields become blanks, never guesses."""
    try:
        return globals()["p_" + E[name]["parse"]](task, client_site or "")
    except (KeyError, TypeError, AttributeError, ValueError, IndexError) as e:
        raise web.ApiError("parse", f"the {name} reply doesn't have the documented form ({type(e).__name__})") from None


PROVIDER = DataForSEO()
