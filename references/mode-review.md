# Performance review

1. `new-run <client_dir> review --from <run_id>`.
2. Confirm that each page is live and has a publish date. If not, run verification first.
3. Import a `page_date` series (page and date, one country) that starts at least 28 days before the first publish date.
4. `python3 <skill>/scripts/review.py checkpoints <run_dir>`.

| Checkpoint | What to judge |
|---|---|
| Day 14 | Live, crawled and indexed. Nothing about results yet |
| Day 30 | Early movement in impressions and position |
| Day 60 | Whether the movement holds, and which searches bring it |
| Day 90 | Whether to keep, improve or replace the approach |

## Reading the result honestly

- Compare the page with pages that didn't change. If both rose, the season or the whole site is the likelier reason.
- Under about 100 impressions in a window, say there isn't enough data.
- A falling average position can be good news: a page that starts to show for harder searches gets a lower average.
- Name other things that happened: seasons, promotions, algorithm updates, site changes, tracking changes.
- Say "after the change", not "because of the change".
- Repeat the same AI prompts and compare like with like. A few prompts are a snapshot, not a trend.
- Ask for leads or sales as totals only. Don't accept customer details.

Finish with one decision for each page: keep, improve, wait or stop.

Judge results with measured data only: Search Console, Bing or Analytics. A third-party traffic estimate can't show whether a change worked.
