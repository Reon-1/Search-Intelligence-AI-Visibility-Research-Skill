# Search Intelligence & AI Visibility Research

A Claude skill for choosing which pages to improve first. It uses search data, competitor pages and observed AI answers to recommend up to three changes, draft the copy and record a baseline for measuring results.

**[Download the Claude skill ZIP](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/raw/refs/heads/master/search-intelligence-ai-visibility.zip)** · [Setup](SETUP.md) · [User guide](docs/USER_GUIDE.md) · [What changed in 1.1.0](CHANGELOG.md)

## See an example

Cedar Lane Cycles already appears in local repair searches. Should the shop expand its repair page, answer battery questions or add information in Spanish? Follow the same decision through three reports built from one dataset. The shop and all its data are fictional.

| Sample report | What to look for |
| --- | --- |
| [Manager recommendations (PDF)](examples/workspace/clients/Cedar_Lane_Cycles/deliverables/2026-12-24_full/Cedar_Lane_Cycles_Manager_Recommendations.pdf) | Which changes to approve first and why |
| [Content and implementation (Word)](examples/workspace/clients/Cedar_Lane_Cycles/deliverables/2026-12-24_full/Cedar_Lane_Cycles_Content_and_Implementation.docx) | Draft copy and instructions for the site editor |
| [Research and tracking (Excel)](examples/workspace/clients/Cedar_Lane_Cycles/deliverables/2026-12-24_full/Cedar_Lane_Cycles_Research_and_Tracking.xlsx) | Queries, competing pages, AI citations, data gaps and costs |

The skill labels measured results, third-party estimates and individual observations separately. An untested AI answer stays **Not tested**. A single observation cannot predict future citations.

## Install

**Claude app** — Download the skill ZIP linked above. Upload it as-is in Claude’s Skills settings, enable it and start a new chat. Reports require code execution. GitHub’s **Code → Download ZIP** contains the entire source repository.

**Claude Code** — With Python 3.10 or later and a virtual environment active, run these commands from your downloads folder on macOS or Linux.

```bash
mkdir -p ~/.claude/skills
unzip search-intelligence-ai-visibility.zip -d ~/.claude/skills/
cd ~/.claude/skills/search-intelligence-ai-visibility
python3 -m pip install -r scripts/requirements.txt
python3 scripts/selftest.py
```

Look for `ALL TESTS PASSED`, then start Claude Code in the same Python environment. The test runs offline with sample data. See [setup](SETUP.md) for upgrades, Windows and optional connections.

## Run your first project

> Research [business name] at [website]. We serve [market] and want more [bookings, leads or sales]. Use public sources and the files I provide. Spend $0. Ask about any missing business constraints before you start.

You can start with public pages and exports. Search Console, Bing Webmaster Tools and GA4 can add first-party measurements. Connected tools such as Ubersuggest and optional DataForSEO requests can supply estimates. See the [provider guide](references/providers/README.md) for coverage.

| Mode | Example request |
| --- | --- |
| Full | “Which three pages should we work on first?” |
| Refresh | “Update the research with the latest 28 days of data.” |
| Content | “Draft the page for approved opportunity O2.” |
| Verify | “Check which approved changes are live.” |
| Review | “Compare performance 30 days after publication with our baseline.” |

Keep each client’s workspace for follow-up runs. The skill prepares drafts for human approval. It does not edit websites, publish content or contact customers.

## Privacy and costs

- Keep real client folders, reports, exports and backups outside this repository. Use the [profile template](assets/business-profile.template.yaml) to record business constraints.
- Leave `.env.example` blank. Follow [credential setup](SETUP.md) locally. Never paste keys into chats, issues or pull requests.
- Paid DataForSEO calls default to off. They require spending limits and approval for a specific plan. Other connectors may have their own billing. Read the [cost controls](references/costs.md) and [security notes](SECURITY.md) before connecting accounts.

## Contributing

Clone the repository and run the offline checks from its root with Python 3.10 or later. LibreOffice is optional for workbook formula checks.

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r scripts/requirements.txt
python3 tests/run_all.py
python3 scripts/package.py skill --out dist
```

Start with [SKILL.md](SKILL.md) for the workflow and [quality control](references/quality-control.md) for report checks. Include a reproducible example and a test for behavior changes. Use fictional data only. When changing packaged files, refresh the download with `cp dist/search-intelligence-ai-visibility.zip .` and include it in your pull request.

## License

[MIT](LICENSE) © 2026 [Reon-1](https://github.com/Reon-1) and [Aynavor LLC](https://aynavor.com/). See [licensing notes](LICENSING.md) for dependencies and provider data. This project is independent of the named providers.
