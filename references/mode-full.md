# Full research

The fifteen steps, in order. Save findings to `dataset.json` as you go, so an interrupted run can continue.

1. **Understand the business.** Read the home page, main service or product pages, about, contact, sitemap and robots.txt. Note what it sells, to whom, where, and in which languages.
2. **Load or create the profile.** `start.py` does this and prints the restrictions. Write them down before you form any opinion about the site.
3. **Find data sources.** See `data-sources.md`. `start.py` saved what was available in the run. Record what is connected, what can be imported, and what isn't available.
4. **Get Search Console and Bing data.** Find the first and last date with data before choosing periods. Import with country and dates.
   Run `dataquality.py` and fix or note what it finds before you draw any conclusion.
5. **Add estimates.** Demand and difficulty go in a separate series marked `estimate`. If a gap remains that a paid source could fill, and would change the decision, make a plan and ask. See `costs.md`.
6. **Keywords and questions.** See `analysis.md`. Every question needs a stated source.
7. **AI answers and sources.** See `ai-visibility.md`.
8. **Competitors and cited pages.** Open and read the pages. Record what each does well and leaves out. Don't copy their text.
   For a local business, also compare map results and listing details. Add backlinks and technical checks when a source for them exists.
9. **Gaps and original value.** For each gap, name what this business can add from its own knowledge. If the answer is nothing, it's a weak opportunity.
10. **Compare with the live site.** Open the page before calling anything missing. Pages, headings and links may already be there. List the site's pages in `meta.site_pages`, from the sitemap, so no new page is suggested for something that exists.
11. **Choose three opportunities.** Run `prioritize.py`, then judge the top ones. See `analysis.md`. Keep known issues in `known_issues`.
12. **Write the content.** See `content-guidelines.md`.
13. **Prepare implementation.** Fill in keep, replace and add, incoming links, acceptance checks and reviewers. The Word builder writes the Claude Code prompt from these.
14. **Set the baseline.** Import a `page_date` series if you can. It makes later reviews possible.
15. **Check and release.** Go through `quality-control.md`, build, look at the rendered files, and release.

## Saving effort

- Before a repeatable call, try `workspace.py cache-get <client_dir> "<source>|<what>|<country>|<dates>"`. After a call, save the reply with `cache-put`. Keep search exports 7 days, estimates and competitor pages 30 days.
- Load a large export into the dataset with `import_data.py` instead of reading it into the conversation. Look at totals and the top rows.
- Stop collecting when more data wouldn't change which three opportunities you choose.
