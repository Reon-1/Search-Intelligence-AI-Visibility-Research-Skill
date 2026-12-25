# Quality control before every release

`qc.py` runs inside `build_reports.py` and `release`. FAIL stops the release. Look into each WARN and mention any that stay.

## What the scripts check

- Keyword impressions, positions, clicks, topics and classes match the dataset in all three files
- Topic totals add up to the query total and the site total; formulas give the stored values
- Same source and country, no overlapping periods, estimates kept out of measured data
- "New" keywords have no impressions in any earlier period loaded
- AI counts match the records, and untested platforms have no results
- Evidence exists, approvals have names, live pages have dates, known issues aren't repeated as new
- Restrictions, prices, required disclosures, guarantees, placeholders, private data, other clients' names
- Five-page limit
- Every provider row names its source; sandbox data and estimates labelled as measured stop the release
- Serious data problems, such as the wrong Search Console property, are shown as warnings

## What only you can check

**Facts**
- [ ] I opened the primary source for each verified fact, and it says this for the right place and year
- [ ] Time limits and conditions can't combine into something false
- [ ] Assumptions are labelled, and nothing is stronger than its source

**Conclusions**
- [ ] I opened the live page before calling anything missing
- [ ] Each opportunity follows from its evidence and helps the business, not only rankings
- [ ] Known issues are shown as known, and urgent ones are easy to find
- [ ] Nothing criticises a choice the client made on purpose

**Content**
- [ ] The copy is complete, true and useful, with no invented experience
- [ ] The three pages don't compete with each other or with existing pages
- [ ] Regulated points name the reviewer, and nothing is marked approved without them

**Handoff**
- [ ] The prompt doesn't contradict the guide, and each link status was checked on the live page
- [ ] Nothing in it allows deployment

**Files**
- [ ] I looked at every page as an image
- [ ] Labels say what the number is: source, country, dates, measured or estimated
- [ ] Measured, estimated, observed and concluded are never mixed in one sentence
- [ ] What was spent is stated, and matches the API Usage and Costs sheet
- [ ] Limits are stated: missing data, short history, untested platforms

## Mistakes this process exists to prevent

| Mistake | Prevention |
|---|---|
| Keyword totals taken from a query-by-page export were too high | Primary series must be per query and is checked against the site total |
| Two reports showed different numbers for one keyword | One dataset, tokens, and a comparison of the finished files |
| Worldwide and single-country figures were mixed | Country is required and compared |
| Maintenance work was presented as new growth | Separate lists and an overlap warning |
| Missing prices were called a weakness when that was the client's choice | Pricing policy is read first and checked |
| A search result was counted as an AI citation | Each source needs a type |
| Two time limits read as if one followed the other | Conflict status and a named reviewer |
| A prompt said "change no other page" and also "add links" | Two separate steps |
| Every page was reviewed on the same date | A publish date for each page |
| Everything was issued again after a small fix | Only changed files get a new version |
