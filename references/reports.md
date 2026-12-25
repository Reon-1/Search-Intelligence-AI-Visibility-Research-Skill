# The three deliverables

| File | Reader | Holds |
|---|---|---|
| `<Client>_Research_and_Tracking.xlsx` | Analyst | Data used, keywords with topic totals, estimates, questions, AI answers, competitors and gaps, tracker, facts, baseline; then ranked opportunities, competitor gaps, backlinks, local visibility, AI citations, technical checks, data quality, provider availability, API usage and costs |
| `<Client>_Content_and_Implementation.docx` | Writer, reviewer, developer | Full copy for each page, what to change, approvals, acceptance checks, Claude Code prompt, sources |
| `<Client>_Manager_Recommendations.pdf` | Manager | Five pages at most |

Drafts are in `<run>/draft`. Released files are in `deliverables/<date>_<mode>/`, next to the exact dataset they came from.

A sheet with nothing to show says so. Don't remove it: "not researched" is information too.

For a private backup of one client, run `workspace.py export <client_dir> <out_dir>`. It leaves credentials out and is checked before it is saved. It still holds private research, so it goes to the owner only.

## Manager PDF

It stays short and free of tool names, scores and API details. Those belong in the workbook.

1. What to do: headline figures, the opportunities, the decision needed
2. Where the site stands: topics, daily trend, top searches
3. AI answers and competitors
4. Each page: now, after, expected benefit
5. Approvals, measurement, known issues

Write for someone with three minutes. Keep `why`, `now`, `change` and `benefit` to one or two sentences, and cut words before you shrink type. If it runs over five pages, shorten the text or list fewer rows. A longer report needs a reason in `meta.page_limit_reason`.

## Look at them

Render every page as an image and look: cut-off text, odd wraps, empty pages, charts without labels, missing characters. Open the workbook too. If LibreOffice is installed, `soffice --headless --convert-to pdf` works for Word and Excel, and `pdftoppm -png` makes the images.

Change layout in the `build_*.py` files, not in the finished files. Hand edits are lost at the next build, and quality control reports changed figures.

## Corrections

Fix the dataset, add a line to `changes`, rebuild and release. Only files whose content changed get a new version. Say which files changed and which stayed the same.
