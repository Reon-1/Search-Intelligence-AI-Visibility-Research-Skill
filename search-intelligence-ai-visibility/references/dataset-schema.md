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
- **keywords[]:** `query`, `topic`, `class` (non-brand, brand, competitor), `intent`, `target_page`, `claimed_new`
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
