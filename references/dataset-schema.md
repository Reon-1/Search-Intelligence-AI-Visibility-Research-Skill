# dataset.json

`import_data.py` writes `series`. You write the rest. Edit with a short script, not by hand, when lists are long. `assets/example/research.json` is a complete sample.

## Tokens for figures in prose

```
{{gsc-usa-now|blue widgets|impressions}}   one row; also clicks, position, ctr, volume, difficulty
{{gsc-usa-now|*|impressions}}              sum of a series; also clicks, ctr, position, rows
{{total|impressions}}                      site total for the primary period; also clicks
{{topic|Repairs|impressions}}              topic total
{{ai|*|cited}}                             AI count, for all platforms or one named platform; also
                                           planned, tested, not_tested, listed, mentioned, recommended
```

## Fields

- **meta:** `summary`, `decision`; when needed `opportunity_count_reason`, `page_limit_reason`
- **meta.site_pages[]:** addresses of the site's pages, so existing pages are recognised
- **keywords[]:** optional judgments `relevance`, `conversion`, `ease` from 1 to 5; `query`, `topic`, `class` (non-brand, brand, competitor), `intent`, `target_page`, `claimed_new`
- **questions[]:** `id`, `question`, `source_type`, `topic`, `evidence`, `answered`
- **ai_tests[]:** `id`, `platform`, `prompt`, `status` (tested, not_tested), `date`, `region`, `method`, `brand_mentioned`, `brand_recommended`, `results[]` with `url`, `type` (citation, search_result), `owner` (client, competitor, other)
- **ai_tests_history[]:** older test rounds, same shape, never counted
- **competitors[]:** `name`, `url`, `strength`, `weakness`
- **gaps[]:** `gap`, `evidence`, `original_value`, `checked`
- **facts[]:** `id`, `claim`, `status` (verified, assumption, conflict), `source`, `source_type` (primary, secondary, client), `checked`, `used_in`, `review_by`
- **known_issues[]:** `id`, `issue`, `where`, `status`, `urgency`, `checked`
- **opportunities[]:** `id`, `title`, `page`, `why`, `evidence[]` with `series` and `key`, `now`, `change`, `benefit`, `implementation` with `status` (proposed, approved, live, declined), `approved_by`, `publish_date`
- **content[]:** `opportunity`, `status`, `approved_by`, `language`, `url`, `page_exists`, `title`, `meta_description`, `h1`, `main_keyword`, `supporting_keywords[]`, `objective`, `keep_replace_add[]` with `section`, `action`, `change`; `blocks[]`; `incoming_links[]` with `page`, `text`, `status` (exists, missing); `acceptance[]` with `check`, `passes_when`; `review[]` with `who`, `what`
- **approvals[]:** `what`, `who`. **changes[]:** `topic`, `detail`. **client_questions[]**, **limitations[]:** text

`blocks` types: `h2`, `h3`, `p`, `note` with `text`; `bullets`, `steps` with `items`; `table` with `headers` and `rows`. Text allows `**bold**` and `[link text](/path/)`. A `note` is an instruction and never page copy.

## Added in 1.1

The scripts write these. A dataset without them still works.

- **sources[]:** `id`, `provider`, `endpoint`, `retrieved`, `geography`, `language`, `device`, `kind` (measured, estimate, observed, conclusion), `limits[]`, `cost_usd`
- **provider_status[]:** what was available in this run. **api_usage[]:** each paid request and its cost
- **keyword_opportunities[]:** from `prioritize.py`
- **research:** tables from any provider. Each row has `src`, the id of its source

| Section | Needs | Also uses |
|---|---|---|
| `rankings` | `query` | `domain`, `position`, `url`, `volume`, `difficulty`, `intent` |
| `competitor_metrics` | `domain` | `ranking_searches`, `est_visits`, `shared_searches`, `avg_position` |
| `competitor_pages` | `url` | `domain`, `est_visits`, `ranking_searches` |
| `competitor_gaps` | `query` | `competitor`, `competitor_position`, `competitor_url`, `client_position`, `volume`, `difficulty` |
| `serp_observations` | `query` | `client_position`, `client_url`, `top[]`, `features[]`, `ai_overview`, `questions[]` |
| `backlink_summary`, `referring_domains`, `spam_scores` | `domain` | `links`, `referring_domains`, `rank`, `spam_score`, `first_seen`, `lost` |
| `links` | `from` | `to`, `anchor`, `new`, `lost`, `spam_score` |
| `backlink_opportunities` | `domain` | `links_to[]`, `rank`, `spam_score` |
| `backlink_history` | `month` | `new_links`, `lost_links`, `new_domains`, `lost_domains` |
| `local_visibility` | `query` | `surface`, `client_position`, `results_read`, `top[]` with `position`, `name` |
| `listings` | `name` | `phone`, `address`, `website`, `rating` |
| `ai_citations` | `platform` | `query`, `url`, `domain`, `brand_mentioned` |
| `ai_domains` | `domain` | `platform`, `mentions` |
| `ai_volume`, `interest` | `query` | `ai_volume`, `points[]` |
| `technical` | `url` | `issue`, `severity` (high, medium, low), `detail` |
| `behaviour` | `page` | `sessions`, `engaged_sessions`, `key_events`. Measured only |
