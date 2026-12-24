# Data sources

Find out what this session really has. List connected tools, check the client's `inputs` folder, and ask for an export if a connection is missing. Never claim to have used a source you couldn't reach.

## Costs

The default limit is $0 above allowances already included.

- Check quotas before the first call if the tool offers that (Ubersuggest: `auth_status`, then `user_limits`).
- Skip calls that use credits, unless the profile allows it. In Ubersuggest, `generate_article` and `keyword_metrics` use monthly credits, and each `google_suggestions` seed runs many lookups.
- Some Composio tools run instantly without the user's own account and are billed to a wallet. Those cost money, so don't use them at $0. Use Composio only for accounts the user connected.
- If a quota runs out, stop using that source, record the limitation and continue. Never start a trial or buy credits.

## Search Console

First find the real history: ask for data by date and note the first and last day. A new site may have six weeks, not three months.

| Series | Dimension | Used for |
|---|---|---|
| Per query, one country | `query` | **All keyword figures.** Role `primary` |
| Same, earlier period | `query` | Checking what is new. Role `previous` |
| Per date, one country | `date` | The site total and the trend chart |
| Per page, one country | `page` | Page performance |
| Query with page | `query_page` | Only to see which page shows, or pages competing |
| Page with date | `page_date` | Performance reviews |

**Never add up a query-by-page export to get a keyword's total.** When one search shows two pages of the site, Google counts it once per page there but once overall in the per-query export. The sums come out too high and disagree with every other report.

Other facts to respect:
- Query rows add up to less than the site total, because Google hides rare queries. Show the difference; don't call it an error.
- Average position is weighted by impressions. Never average the rows directly.
- The last two or three days are incomplete.
- Through the API or Composio, filter by country inside the request, with the same start and end dates for each export. Page through results until none are left, because replies have a row limit.
- Unzip a downloaded export and keep `Filters.csv` beside the CSV. The importer compares it with your country label.

## Choosing periods

| History | Use |
|---|---|
| None | No primary series. Say so in `limitations`; rely on customers, competitors and estimates |
| Under 28 days | A starting point only. No trend, no "new keyword" claims |
| 28 to 55 days | One 28-day period. No equal comparison yet |
| 56 to 179 days | Two 28-day periods |
| 180 days or more | Two 90-day periods. Add the same period last year if there are 16 months |

## Bing, estimates and files

- **Bing Webmaster Tools:** its own series with source `bing`. Never add it to Google figures.
- **Ubersuggest and similar:** `--kind estimate`. Look up the location id; don't guess it. Volume is modelled demand for a whole country or area, not visits this site could get. Its estimated traffic can say zero for a site that has real clicks.
- **CSV and spreadsheets:** if country or dates aren't in the file, ask. Don't assume.
- **Earlier research files:** use them for context, and recheck facts before reusing them.
- **Browser:** read public pages at a normal pace. Respect robots.txt and site terms. Don't automate a platform that forbids it, or get around logins or blocks.

## Import

```
python3 <skill>/scripts/import_data.py <run_dir> queries.csv --id gsc-usa-now --source gsc --dimension query \
  --country usa --start 2026-02-01 --end 2026-02-28 --role primary
```

Don't store customer names, emails, phone numbers or form entries. If an export has them, remove those columns before importing.
