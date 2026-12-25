# DataForSEO

Optional and paid. Each person uses their own account. Requests follow the [official documentation](https://docs.dataforseo.com/v3/). Read `references/costs.md` before planning one.

**Tested how:** every reply reader was checked against the sample replies in the official documentation and with made-up data. No live account was used to build this, so the first real run should be a small one.

## Endpoints

Prices are the public list prices of 2026-12-24, in US dollars. A row is one search, domain, link, page or extra page of ten results.

### Keywords

| Name | Use | Price | Required | Also accepted |
|---|---|---|---|---|
| `keyword_overview` | Volume, 12-month trend, CPC, difficulty and intent for known searches | $0.012 + $0.00012 a row | `keywords`, place, language |  |
| `keyword_difficulty` | Difficulty only | $0.012 + $0.00012 a row | `keywords`, place, language |  |
| `search_intent` | Informational, commercial, transactional or navigational | $0.012 + $0.00012 a row | `keywords` |  |
| `related_keywords` | Searches Google relates to one search | $0.012 + $0.00012 a row | `keyword`, place, language | `depth`, `filters`, `ignore_synonyms`, `limit`, `offset`, `order_by` |
| `keyword_suggestions` | Longer searches that contain the phrase | $0.012 + $0.00012 a row | `keyword`, place, language | `exact_match`, `filters`, `ignore_synonyms`, `limit`, `offset`, `order_by` |
| `keyword_ideas` | Searches in the same category | $0.012 + $0.00012 a row | `keywords`, place, language | `closely_variants`, `filters`, `ignore_synonyms`, `limit`, `offset`, `order_by` |
| `historical_volume` | Monthly volume over several years, for seasonal demand | $0.012 + $0.00012 a row | `keywords`, place, language |  |
| `google_ads_volume` | Volume and CPC from Google Ads. Allows city-level locations | $0.09 | `keywords`, place, language | `date_from`, `date_to`, `search_partners`, `sort_by` |
| `trends` | Relative interest over time, 0 to 100 | $0.011 | `keywords`, place, language | `date_from`, `date_to`, `item_types`, `time_range`, `type` |

### Competitors

| Name | Use | Price | Required | Also accepted |
|---|---|---|---|---|
| `ranked_keywords` | Searches a domain or page ranks for, with landing pages | $0.012 + $0.00012 a row | `target`, place, language | `filters`, `ignore_synonyms`, `limit`, `offset`, `order_by` |
| `competitors` | Domains that rank for the same searches | $0.012 + $0.00012 a row | `target`, place, language | `exclude_domains`, `exclude_top_domains`, `filters`, `ignore_synonyms`, `intersecting_domains`, `limit`, `max_rank_group`, `offset`, `order_by` |
| `keyword_gap` | Searches two domains share, or that only the first one ranks for | $0.012 + $0.00012 a row | `target1`, `target2`, place, language | `filters`, `intersections`, `limit`, `offset`, `order_by` |
| `serp_competitors` | Who shows most often for a set of searches | $0.012 + $0.00012 a row | `keywords`, place, language | `filters`, `include_subdomains`, `limit`, `offset`, `order_by` |
| `top_pages` | A domain's pages by estimated search traffic | $0.012 + $0.00012 a row | `target`, place, language | `filters`, `ignore_synonyms`, `limit`, `offset`, `order_by` |
| `domain_overview` | Estimated traffic and ranking spread of one domain | $0.012 + $0.00012 a row | `target`, place, language | `ignore_synonyms`, `limit`, `offset` |

### Results and local

| Name | Use | Price | Required | Also accepted |
|---|---|---|---|---|
| `serp` | Google results now: positions, AI Overview, questions, local pack | $0.004 + $0.002 a row | `keyword`, place, language | `depth`, `device`, `load_async_ai_overview`, `os` |
| `serp_queued` | The same results at about a third of the price. Ready in minutes | $0.0012 + $0.0006 a row | `keyword`, place, language | `depth`, `device`, `load_async_ai_overview`, `os` |
| `maps` | Google Maps results for one place | $0.002 a row | `keyword`, place, language | `depth`, `device`, `location_coordinate`, `os` |
| `local_finder` | The list behind Google's local pack | $0.002 a row | `keyword`, place, language | `depth`, `device`, `os` |
| `business_info` | One business profile as Google shows it | $0.0054 | `keyword`, place, language |  |
| `business_listings` | Businesses of one kind near a point | $0.012 + $0.00036 a row | one of the fields | `categories`, `description`, `filters`, `is_claimed`, `limit`, `location_coordinate`, `offset`, `order_by`, `title` |

### Backlinks

| Name | Use | Price | Required | Also accepted |
|---|---|---|---|---|
| `backlink_summary` | Totals: links, referring domains, spam score | $0.024 + $0.000036 a row | `target` | `backlinks_status_type`, `include_subdomains` |
| `referring_domains` | Domains that link to the site | $0.024 + $0.000036 a row | `target` | `backlinks_status_type`, `filters`, `include_subdomains`, `limit`, `offset`, `order_by` |
| `backlink_list` | Single links. Set backlinks_status_type to lost for lost links | $0.024 + $0.000036 a row | `target` | `backlinks_status_type`, `filters`, `include_subdomains`, `limit`, `mode`, `offset`, `order_by` |
| `backlink_gap` | Domains that link to competitors but not to the client | $0.024 + $0.000036 a row | `targets` | `backlinks_status_type`, `exclude_targets`, `filters`, `include_subdomains`, `intersection_mode`, `limit`, `offset`, `order_by` |
| `backlink_history` | New and lost links by month | $0.024 + $0.000036 a row | `date_from`, `date_to`, `target` | `group_range`, `include_subdomains` |
| `spam_score` | Spam score for a list of domains | $0.024 + $0.000036 a row | `targets` |  |

### AI answers

| Name | Use | Price | Required | Also accepted |
|---|---|---|---|---|
| `ai_mode` | One Google AI Mode answer and its sources | $0.004 | `keyword`, place, language | `device`, `os` |
| `ai_mentions` | Stored AI answers that mention a brand or domain, with sources | $0.10 + $0.001 a row | `target`, place, language | `filters`, `limit`, `offset`, `order_by`, `platform` |
| `ai_top_domains` | Domains AI answers use most for a topic | $0.10 + $0.001 a row | `target`, place, language | `internal_list_limit`, `items_list_limit`, `links_scope`, `platform` |
| `ai_search_volume` | Estimated use of a phrase in AI tools | $0.01 + $0.0001 a row | `keywords`, place, language |  |

### Technical

| Name | Use | Price | Required | Also accepted |
|---|---|---|---|---|
| `page_audit` | On-page checks for one address | $0.00015 a row | `url` |  |
| `site_audit` | Crawl with metadata, indexability, duplicates and links. Ready in minutes | $0.00015 a row | `max_crawl_pages`, `target` | `respect_sitemap`, `start_url` |

## Requests

```json
[
 {"endpoint": "keyword_overview", "params": {"keywords": ["bike repair near me", "e-bike service"]}, "why": "Demand for the two main services"},
 {"endpoint": "keyword_gap", "params": {"target1": "competitor.example", "target2": "client.example", "intersections": false, "limit": 100}, "why": "Searches the competitor ranks for and the client doesn't"},
 {"endpoint": "backlink_gap", "params": {"targets": {"1": "competitor.example"}, "exclude_targets": ["client.example"], "limit": 100}, "why": "Sites that could link to the client too"}
]
```

- **Place and language** come from the client's profile when left out. For a city, use `location_name` as DataForSEO writes it, or `location_coordinate` ("lat,lng,zoom") for maps. The keyword database covers countries only; use `google_ads_volume` for a city.
- **Compare places** with one `maps` request per place, on the same day and device.
- **Set `limit`.** Without it the provider returns, and charges for, up to 100 rows. Up to 700 searches fit in one `keyword_overview`, which is much cheaper than one request each.
- **`serp_queued`** gives the same result as `serp` for less money. Collect it after a few minutes.
- **`load_async_ai_overview`** adds an AI Overview that loads late, at a small extra cost.
- Search operators and quotation marks multiply the price by five, so they are refused.
- Results stay valid for 7 to 90 days, depending on the endpoint, and are reused until then.

## Not available here

- **LLM Responses:** the AI company's own fee is added afterwards, so the highest cost can't be known before the request.
- **Bing, Yahoo and other search engines:** documented by DataForSEO, not built here yet.
- **People Also Ask click depth:** billed per click, and the number of clicks isn't known in advance.
- **Clickstream data:** doubles the price of a request, so it was left out.
- **On-page JavaScript and browser rendering:** costs up to 34 times more per page, so it was left out.
- **Lighthouse and content parsing:** documented by DataForSEO, not built here yet.

## Reading the figures

Volume, difficulty, traffic and link counts are models, not measurements. Result pages and AI answers are what one request saw. A "traffic" figure for the client's own site never replaces Search Console.

## Prices change

Before each paid run, the account's own price list is read for free and the higher price is used. That list doesn't name every endpoint. For the others the bundled prices count, and only for 45 days after they were checked. After that those requests are skipped. To renew them, open the pages listed in `scripts/providers/pricing/dataforseo.json`, correct any price that changed, and update the `checked` date.

## Test server

`fetch.py run <run_dir> <plan_id> --sandbox` uses DataForSEO's free test server with your own login. Its replies are made up. They are kept in `cache/sandbox` and never reach the research or the reports.

## Problems

| Message | What to do |
|---|---|
| The login or password is wrong | Use the API password from the dashboard's API Access page, not your website password |
| No access to that API | Your account can't use that part. Nothing was activated |
| The balance is empty or too low | The request was not sent, or was refused. Adding money is your decision, in the dashboard |
| Costs can't be checked | The request was skipped. See "Prices change" |
| A result is still queued | Run `fetch.py collect` again in a few minutes |
