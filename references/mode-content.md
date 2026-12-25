# Content generation

1. Check that the opportunity is approved: `implementation.status` is `approved` with a name in `approved_by`. If not, ask whether to write a draft for review.
2. `new-run <client_dir> content --from <run_id>`.
3. Open the live page again. It may have changed since the research.
4. Read `content-guidelines.md`, then write into `content` in the dataset.
5. Check each fact against its primary source today and add it to `facts`.
6. Fill in `keep_replace_add`, `incoming_links`, `acceptance` and `review`.
7. `build_reports.py <run_dir> --only docx`, look at the result, then release.
