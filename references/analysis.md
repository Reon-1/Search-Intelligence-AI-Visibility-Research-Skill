# From data to three opportunities

## Keywords

- Class each one as `non-brand`, `brand` or `competitor`. Brand and competitor names stay out of topic totals.
- Give each non-brand query one topic. Use 5 to 8 topics in the customer's words.
- Call a query new (`claimed_new`) only if earlier data for the same country exists and holds no impressions for it. Search Console hides rare queries, so the honest wording is "not recorded in earlier data".
- Watch for false demand: search operators, tracking tools, old years, wrong countries, staff.
- One page can serve many close queries. Don't plan a page for each.

## Customer questions

Good sources: search queries phrased as questions, autocomplete and "people also ask", questions the business hears, public forums, and AI follow-up questions. Record the source type for each. Don't invent one because it sounds likely.

## Known issue or new opportunity?

| Known issue | New opportunity |
|---|---|
| Already in the profile, an earlier report or the client's list | Not raised before |
| Fixes something broken, outdated or risky | Adds something customers need and the site lacks |
| Goes in `known_issues` with status and urgency | Goes in `opportunities` |

Don't dress up maintenance as a discovery. If a known issue is urgent, such as a wrong legal claim, show it clearly as urgent, but still as known.

## The ranked list

`prioritize.py <run_dir>` ranks every search on eleven things: visibility now, demand, business relevance, intent, competition, conversion, content gap, local fit, AI citations, ease, and how sure the evidence is. For each it says why, what to do next and what isn't known.

- Give your own judgment first, from 1 to 5, on the rows in `keywords[]` that matter: `relevance`, `conversion`, `ease`. Without it those stay unknown and the confidence drops.
- **Fix first** means a technical problem blocks the page. That comes before new copy.
- **Several pages show** means the site competes with itself. Choose one main page before adding another.
- **Don't plan a new page yet** means nobody has listed the site's pages. Do that first.
- The score orders the list. Never show it to a client as a forecast.

## Choosing three

Score each candidate from 1 to 5 as a judgment, not a measurement:

- **Evidence:** measured searches, real questions, or gaps seen on competitor pages
- **Business value:** fits what the business sells and where, and leads to its conversion goal
- **Original value:** something this business can add that others can't
- **Chance to win:** who ranks now, and how near the site already is
- **Effort and risk:** including approvals

Then test the top ones:
- Does the live site already do this? Open the page and check.
- Does it break a restriction or need a price the client doesn't publish?
- Improve an existing page, or create a new one? If a page already shows for the search, improving it is usually better than adding a rival.
- Does demand depend on a season or deadline? Say what happens after it.
- Would the evidence still hold with only the primary country?

Fewer than three good ones is a valid answer. Set `meta.opportunity_count_reason`.

Explain `why` with the strongest evidence, using tokens. Give expected benefits as expectations. Don't forecast traffic you can't support.
