# Changelog

## 1.2.0

Easier to install and start. Client folders, reports and commands from 1.1 work without changes.

**Added**
- `scripts/start.py`: one command that checks the computer, installs what is missing, finds or creates the client, lists what is still needed in one message and creates the run
- A private Python folder for the skill, made only when the system Python refuses packages
- `package.py all`: builds the skill ZIP and the source ZIP together
- `AGENTS.md`: how coding agents should change and release this project

**Changed**
- Shorter setup and user guides. Optional accounts moved out of the way of a first start
- README links also work from an installed copy

**Fixed**
- The live page checker no longer follows a redirect to another website
- Links with and without `www` count as the same site when checking internal links

## 1.1.0

Adds optional data providers, spending limits and a public package. Everything from 1.0 still works, and its self-test passes unchanged.

**Added**
- Providers as separate modules: DataForSEO, Search Console, Analytics 4 and Bing with your own credentials; Ubersuggest, Composio, Business Profile and other tools through connectors
- 33 DataForSEO requests for keywords, competitors, local results, backlinks, AI answers and technical checks
- First-run choices A to E, provider detection and settings checks
- Private credentials from environment variables, a private file, mounted secrets or the system keychain
- Spending protection: plans with a highest cost, approval by a named person, limits for each run and month, a ledger, reuse of valid results
- Data checks: wrong Search Console property, missing days, short or cut-off exports
- A ranked list of opportunities with reasons, confidence, existing pages, competing pages and technical blockers
- Workbook sheets: Keyword Opportunities, Opportunity Factors, Competitor Gaps, Backlink Opportunities, Local Visibility, AI Citations, Technical and Behaviour, Data Quality, Provider Availability, API Usage and Costs
- `workspace.py migrate` and `workspace.py export`
- MIT licence
- Secret scanning, packages built from a list of allowed files, automated tests and an example workspace

**Changed**
- Python 3.10 or newer is recommended, because current versions of the libraries need it
- A new run starts with an empty cost list

**Compatibility**
- Client folders, datasets, profiles and commands from 1.0 work without changes. Migration is optional

## 1.0.0

First version: five modes, one dataset, checked PDF, Word and Excel reports, and separate client workspaces.
