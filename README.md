# Search Intelligence & AI Visibility Research

A Claude skill for choosing which pages to improve first. It uses search data, competitor pages and observed AI answers to recommend up to three changes, draft the copy and record a baseline for measuring results.

**[Download the Claude skill ZIP](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/raw/refs/heads/master/search-intelligence-ai-visibility.zip)** · [Setup](SETUP.md) · [User guide](docs/USER_GUIDE.md) · [What changed](CHANGELOG.md)

## See an example

Cedar Lane Cycles already appears in local repair searches. Should the shop expand its repair page, answer battery questions or add information in Spanish? Follow the same decision through three reports built from one dataset. The shop and all its data are fictional.

| Sample report | What to look for |
| --- | --- |
| [Manager recommendations (PDF)](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/blob/master/examples/workspace/clients/Cedar_Lane_Cycles/deliverables/2026-12-24_full/Cedar_Lane_Cycles_Manager_Recommendations.pdf) | Which changes to approve first and why |
| [Content and implementation (Word)](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/blob/master/examples/workspace/clients/Cedar_Lane_Cycles/deliverables/2026-12-24_full/Cedar_Lane_Cycles_Content_and_Implementation.docx) | Draft copy and instructions for the site editor |
| [Research and tracking (Excel)](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/blob/master/examples/workspace/clients/Cedar_Lane_Cycles/deliverables/2026-12-24_full/Cedar_Lane_Cycles_Research_and_Tracking.xlsx) | Queries, competing pages, AI citations, data gaps and costs |

The skill labels measured results, third-party estimates and individual observations separately. An untested AI answer stays **Not tested**. A single observation cannot predict future citations.

## Install

**Claude app**

1. Download the skill ZIP linked above. Don't unzip it.
2. Upload it in Claude’s Skills settings and turn it on. Reports need code execution to be on.
3. Start a new chat.

GitHub’s **Code → Download ZIP** is the whole source repository, not the skill.

**Claude Code**, from your downloads folder on macOS or Linux:

```bash
mkdir -p ~/.claude/skills && unzip -o search-intelligence-ai-visibility.zip -d ~/.claude/skills/
```

Start a new session. The skill installs the Python packages it needs the first time you use it. See [setup](SETUP.md) for Windows, upgrades and optional accounts.

## Run your first project

Copy this, fill in the brackets and send it:

> Research [business name] at [website]. We want more [bookings, leads or sales]. Use free sources and spend $0.

Claude reads the site, asks for what is missing in one message, and starts. No account or key is needed.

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
python3 scripts/start.py --install
python3 tests/run_all.py
python3 scripts/package.py all --out dist
```

Start with [SKILL.md](SKILL.md) for the workflow and [quality control](references/quality-control.md) for report checks. Include a reproducible example and a test for behavior changes. Use fictional data only. `package.py all` also refreshes the skill ZIP in the repository. Include it in your pull request.

## License

[MIT](LICENSE) © 2026 [Reon-1](https://github.com/Reon-1) and [Aynavor LLC](https://aynavor.com/). See [licensing notes](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/blob/master/LICENSING.md) for dependencies and provider data. This project is independent of the named providers.
