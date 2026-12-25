"""Hand-made replies in the form the DataForSEO documentation describes. Every name and number is fictional."""
SITE, RIVAL = "cedarlanecycles.example", "harborbikeco.example"
MONTHS = [{"year": 2025, "month": m, "search_volume": 900 if m == 4 else 200} for m in range(1, 13)]


def word(k, v=260, kd=18, intent="commercial"):
    return {"se_type": "google", "keyword": k, "location_code": 2840, "language_code": "en", "keyword_info": {"search_volume": v, "cpc": 1.2, "monthly_searches": MONTHS, "search_volume_trend": {"yearly": 12}},
            "keyword_properties": {"keyword_difficulty": kd, "core_keyword": None}, "search_intent_info": {"main_intent": intent}}


def serp(domain, pos, path="/repairs"): return {"type": "organic", "rank_group": pos, "rank_absolute": pos + 1, "domain": "www." + domain, "url": f"https://www.{domain}{path}?utm_source=x", "title": "Repairs", "etv": 12.5}
def metrics(n=40): return {"organic": {"pos_1": 1, "pos_2_3": 2, "pos_4_10": 7, "count": n, "etv": 310.4}}


def results(path, p):
    k = p.get("keyword") or (p.get("keywords") or ["bike repair"])[0]
    lab = lambda items, **x: [{"se_type": "google", "items_count": len(items), "items": items, **x}]
    ref = lambda d, u: {"type": "ai_overview_reference", "domain": d, "url": u, "title": "Guide"}
    T = {
        "dataforseo_labs/google/keyword_overview/live": lambda: lab([word(x) for x in p["keywords"]]),
        "dataforseo_labs/google/bulk_keyword_difficulty/live": lambda: lab([{"keyword": x, "keyword_difficulty": 21} for x in p["keywords"]]),
        "dataforseo_labs/google/search_intent/live": lambda: lab([{"keyword": x, "keyword_intent": {"label": "commercial", "probability": .9}} for x in p["keywords"]]),
        "dataforseo_labs/google/related_keywords/live": lambda: lab([{"keyword_data": word(k + " cost"), "depth": 1}], seed_keyword=k, seed_keyword_data=word(k)),
        "dataforseo_labs/google/keyword_suggestions/live": lambda: lab([word(k + " same day")], seed_keyword=k, seed_keyword_data=None),
        "dataforseo_labs/google/keyword_ideas/live": lambda: lab([word("bike tune up")]),
        "dataforseo_labs/google/historical_search_volume/live": lambda: lab([word(x) for x in p["keywords"]]),
        "dataforseo_labs/google/ranked_keywords/live": lambda: lab([{"keyword_data": word("bike shop maple harbor", 90), "ranked_serp_element": {"serp_item": serp(p["target"], 14)}}], target=p["target"]),
        "dataforseo_labs/google/competitors_domain/live": lambda: lab([{"domain": RIVAL, "avg_position": 8.2, "intersections": 31, "full_domain_metrics": metrics(210)}, {"domain": SITE, "avg_position": 1, "intersections": 40, "full_domain_metrics": metrics()}], target=p["target"]),
        "dataforseo_labs/google/domain_intersection/live": lambda: lab([{"keyword_data": word("bike fitting maple harbor", 170, 12), "first_domain_serp_element": serp(p["target1"], 4, "/fitting"), "second_domain_serp_element": None}]),
        "dataforseo_labs/google/serp_competitors/live": lambda: lab([{"domain": RIVAL, "avg_position": 3, "keywords_count": 5, "visibility": .7, "etv": 88}]),
        "dataforseo_labs/google/relevant_pages/live": lambda: lab([{"page_address": f"https://www.{p['target']}/fitting", "metrics": metrics(12)}], target=p["target"]),
        "dataforseo_labs/google/domain_rank_overview/live": lambda: lab([{"location_code": 2840, "metrics": metrics()}], target=p["target"]),
        "keywords_data/google_ads/search_volume/live": lambda: [{"keyword": x, "search_volume": 140, "cpc": .9, "competition": "LOW", "monthly_searches": MONTHS} for x in p["keywords"]],
        "keywords_data/google_trends/explore/live": lambda: [{"items": [{"type": "google_trends_graph", "keywords": p["keywords"], "data": [{"date_from": "2025-04-06", "values": [71] * len(p["keywords"])}, {"date_from": "2025-04-13", "values": [None] * len(p["keywords"])}]}]}],
        "serp/google/organic/live/advanced": lambda: [{"keyword": k, "type": "organic", "datetime": "2026-02-20 10:00:00 +00:00", "items": [
            {"type": "ai_overview", "rank_group": 1, "markdown": "Cedar Lane Cycles and others repair bikes.", "items": [{"type": "ai_overview_element", "text": "Try a local shop", "references": [ref(RIVAL, f"https://{RIVAL}/fitting")]}], "references": [ref(RIVAL, f"https://{RIVAL}/fitting"), ref("bikeforum.example", "https://bikeforum.example/t/9?ref=abc")]},
            {"type": "local_pack", "rank_group": 1, "title": "Harbor Bike Co", "domain": RIVAL, "phone": "+1 555-0100", "rating": {"value": 4.4, "votes_count": 51}, "is_paid": False}, serp(RIVAL, 1), serp(SITE, 2),
            {"type": "people_also_ask", "items": [{"type": "people_also_ask_element", "title": "How long does a bike repair take?"}]}, {"type": "related_searches", "items": ["mobile bike repair"]}]}],
        "serp/google/maps/live/advanced": lambda: [{"keyword": k, "type": "maps", "items": [{"type": "maps_paid_item", "title": "Ad"}, {"type": "maps_search", "rank_group": 1, "title": "Harbor Bike Co", "domain": RIVAL, "rating": {"value": 4.4}}, {"type": "maps_search", "rank_group": 2, "title": "Cedar Lane Cycles", "domain": "www." + SITE, "phone": "+1 555-0101", "rating": None}]}],
        "serp/google/local_finder/live/advanced": lambda: [{"keyword": k, "type": "local_finder", "items": [{"type": "local_pack", "rank_group": 1, "title": "Harbor Bike Co", "url": f"https://{RIVAL}/", "domain": None, "rating": None}]}],
        "serp/google/ai_mode/live/advanced": lambda: [{"keyword": k, "items": [{"type": "ai_overview", "markdown": "Shops differ.", "items": [], "references": [ref(SITE, f"https://www.{SITE}/repairs/")]}]}],
        "business_data/google/my_business_info/live": lambda: [{"keyword": k, "items": [{"type": "google_business_info", "title": "Cedar Lane Cycles", "address": "1 Fictional Way", "phone": "+1 555-0101", "url": f"https://www.{SITE}/", "is_claimed": True, "rating": {"value": 4.8, "votes_count": 12}}]}],
        "business_data/business_listings/search/live": lambda: [{"items": [{"type": "business_listing", "title": "Cedar Lane Cycles", "address": "1 Fictional Way", "phone": "+1 555-0999", "domain": SITE, "rating": None}]}],
        "backlinks/summary/live": lambda: [{"target": p["target"], "backlinks": 120, "referring_domains": 14, "rank": 88, "backlinks_spam_score": 6, "broken_backlinks": 1}],
        "backlinks/referring_domains/live": lambda: lab([{"domain": "maplenews.example", "backlinks": 3, "rank": 120, "backlinks_spam_score": 2, "first_seen": "2025-05-01 00:00:00 +00:00", "lost_date": None}], target=p["target"]),
        "backlinks/backlinks/live": lambda: lab([{"type": "backlink", "url_from": "https://maplenews.example/shops?id=3", "domain_from": "maplenews.example", "url_to": f"https://www.{SITE}/", "anchor": "bike shop", "dofollow": True, "is_new": False, "is_lost": True, "backlink_spam_score": 2}], target=p["target"]),
        "backlinks/domain_intersection/live": lambda: lab([{"domain_intersection": {"1": {"target": "ridersguild.example", "rank": 140, "backlinks_spam_score": 1}}, "summary": {}}], targets=p["targets"]),
        "backlinks/timeseries_new_lost_summary/live": lambda: lab([{"date": "2025-12-31 00:00:00 +00:00", "new_backlinks": 4, "lost_backlinks": 2, "new_referring_domains": 1, "lost_referring_domains": 0}]),
        "backlinks/bulk_spam_score/live": lambda: lab([{"target": x, "spam_score": 40} for x in p["targets"]]),
        "ai_optimization/llm_mentions/search/live": lambda: lab([{"platform": "chat_gpt", "question": "Who fixes e-bikes in Maple Harbor?", "answer": "Cedar Lane Cycles does.", "ai_search_volume": 20, "sources": [{"domain": RIVAL, "url": f"https://{RIVAL}/e-bikes"}]}]),
        "ai_optimization/llm_mentions/top_domains/live": lambda: lab([{"key": RIVAL, "platform": [{"type": "group_element", "key": "google", "mentions": 9, "ai_search_volume": 300}]}]),
        "ai_optimization/ai_keyword_data/keywords_search_volume/live": lambda: lab([{"keyword": x, "ai_search_volume": 33, "ai_monthly_searches": []} for x in p["keywords"]]),
        "on_page/instant_pages": lambda: lab([{"url": p["url"], "status_code": 200, "meta": {"title": "Repairs", "follow": True, "canonical": p["url"]}, "checks": {"no_h1_tag": True, "no_title": False}, "duplicate_title": False}]),
        "on_page/pages": lambda: lab([{"url": f"https://www.{SITE}/repairs/", "status_code": 200, "meta": {"title": "Repairs", "canonical": "https://old.example/repairs"}, "checks": {"no_description": True}, "duplicate_content": True}]),
        "on_page/non_indexable": lambda: lab([{"reason": "robots_txt", "url": f"https://www.{SITE}/cart"}]),
    }
    return T[path]()


ROWS = {"labs": .0001, "backlinks": .00003}


def answer(path, body, balance=20):
    p = body[0] if body else {}
    t = {"id": "02201000-1535-0066-0000-000000000001", "status_code": 20000, "status_message": "Ok.", "cost": .01, "data": p}
    if path == "appendix/user_data":
        one = {"priority_normal": [{"cost_type": "per_request", "cost": .01}, {"cost_type": "per_result", "cost": .0001}]}
        t.update(cost=0, result=[{"login": "user@login.example", "money": {"total": 50, "balance": balance}, "price": {"dataforseo_labs": {"keyword_overview": {"live": one}}}, "backlinks_subscription_expiry_date": None, "llm_mentions_subscription_expiry_date": None}])
    elif path.endswith("task_post"): t.update(status_code=20100, status_message="Task Created.", cost=.0012, result=None)
    elif "/task_get/" in path: t.update(cost=0, result=results("serp/google/organic/live/advanced", {"keyword": "bike repair"}))
    elif path.startswith("on_page/summary/"): t.update(cost=0, result=[{"crawl_progress": "finished", "crawl_status": {"pages_crawled": 1}}])
    else: t.update(result=results(path, p)); t["cost"] = 0 if path in ("on_page/pages", "on_page/non_indexable") else .000125 if path.startswith("on_page") else .0054 if "my_business" in path else .002 if path.startswith("serp") else .01
    return {"version": "0.1", "status_code": 20000, "status_message": "Ok.", "cost": t["cost"], "tasks_count": 1, "tasks_error": 0, "tasks": [t]}


def error(code, message="", cost=0, http=200, top=None):
    import json
    j = {"status_code": top or 20000, "status_message": message, "tasks": [] if top else [{"id": "x", "status_code": code, "status_message": message, "cost": cost, "result": None}]}
    return http, json.dumps(j).encode()


SAMPLES = {
    "keyword_overview": {"keywords": ["bike repair"]}, "keyword_difficulty": {"keywords": ["bike repair"]}, "search_intent": {"keywords": ["bike repair"]}, "related_keywords": {"keyword": "bike repair", "limit": 5}, "keyword_suggestions": {"keyword": "bike repair", "limit": 5},
    "keyword_ideas": {"keywords": ["bike repair"], "limit": 5}, "historical_volume": {"keywords": ["bike repair"]}, "ranked_keywords": {"target": SITE, "limit": 5}, "competitors": {"target": SITE, "limit": 5}, "keyword_gap": {"target1": RIVAL, "target2": SITE, "intersections": False, "limit": 5},
    "serp_competitors": {"keywords": ["bike repair"], "limit": 5}, "top_pages": {"target": RIVAL, "limit": 5}, "domain_overview": {"target": RIVAL, "limit": 1}, "google_ads_volume": {"keywords": ["bike repair"], "location_name": "Maple Harbor,United States"}, "trends": {"keywords": ["bike repair"]}, "serp": {"keyword": "bike repair"},
    "serp_queued": {"keyword": "bike repair"}, "maps": {"keyword": "bike repair", "location_coordinate": "44.1,-69.2,14z"}, "local_finder": {"keyword": "bike repair"}, "ai_mode": {"keyword": "bike repair"}, "business_info": {"keyword": "Cedar Lane Cycles"}, "business_listings": {"title": "Cedar Lane Cycles", "limit": 5},
    "backlink_summary": {"target": SITE}, "referring_domains": {"target": SITE, "limit": 5}, "backlink_list": {"target": SITE, "limit": 5, "backlinks_status_type": "lost"}, "backlink_gap": {"targets": {"1": RIVAL}, "exclude_targets": [SITE], "limit": 5}, "backlink_history": {"target": SITE, "date_from": "2025-01-01", "date_to": "2025-12-31"},
    "spam_score": {"targets": ["maplenews.example"]}, "ai_mentions": {"target": [{"keyword": "cedar lane cycles"}], "platform": "chat_gpt", "limit": 5}, "ai_top_domains": {"target": [{"keyword": "bike repair"}]}, "ai_search_volume": {"keywords": ["bike repair"]}, "page_audit": {"url": f"https://www.{SITE}/repairs/"}, "site_audit": {"target": SITE, "max_crawl_pages": 50},
}
