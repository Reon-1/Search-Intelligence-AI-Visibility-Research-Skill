# Implementation verification

This only reads public pages. It changes nothing.

1. `new-run <client_dir> verify --from <run_id>`.
2. `python3 <skill>/scripts/check_live.py <run_dir>`. If the site blocks scripts, open the pages in a browser, save them as HTML and pass `--html-dir`. Don't try to get around a block.
3. Open each page yourself as well. The script compares text. It can't tell whether a page looks right, works on a phone or carries valid structured data.
4. Report one of these for each item: **LIVE**, **PARTLY LIVE**, **NOT LIVE** or **UNVERIFIED**. A page you couldn't open is UNVERIFIED, not missing. Copy added by JavaScript can look missing to the script, so confirm in a browser.
5. When an item is live, ask for its publish date. Save it with `status: live` and `approved_by`. Each page has its own date. If the person doesn't know it, use the first date you saw it live and say that it's approximate.
6. Recheck `known_issues` and update their status and `checked` date.
7. Save the result in the run folder and summarise it. Build new reports only if the person wants them.
