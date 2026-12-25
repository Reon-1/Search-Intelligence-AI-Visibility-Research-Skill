# Search Intelligence & AI Visibility Research

**Find out what to change on your website to help customers find you through Google and AI answers.**

This free, open-source skill gives Claude a step-by-step way to review a website. It’s for business owners, marketers and agencies. Give Claude your website and a goal, such as more bookings. You’ll get up to three priorities, draft text for your pages and a way to check whether the changes helped.

**[Download the Claude skill ZIP](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/raw/refs/heads/master/search-intelligence-ai-visibility.zip)** · [Setup](SETUP.md) · [User guide](docs/USER_GUIDE.md) · [Changelog](CHANGELOG.md)

You can start with a website address alone. You’ll need Claude with code execution or Claude Code. No paid search tools or API keys are required.

> **Try asking** “Review my bike shop’s website at [your website]. We want more repair bookings. Which page should we improve first, and what should it say? Use free sources only.”

## What you get

Cedar Lane Cycles wants more repair bookings. Its website already appears for local repair searches, so the first recommendation is to explain how to book on the existing repair page. The shop and all figures below are fictional.

[![Cedar Lane Cycles sample report recommending clearer repair booking instructions, e-bike charging help and a Spanish repair page](https://raw.githubusercontent.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/master/docs/images/cedar-lane-recommendations.png)][pdf]

Open the sample files to see what a full review includes.

| Sample file | What you can do with it |
| --- | --- |
| [Manager summary · PDF][pdf] | Compare priorities and decide which drafts to approve. |
| [Implementation guide · Word][word] | Review page titles, copy and instructions for the site editor. |
| [Research workbook · Excel][excel] | See what people searched for, which AI answers mentioned the site and how results change over time. |

[pdf]: https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/blob/master/examples/workspace/clients/Cedar_Lane_Cycles/deliverables/2026-12-24_full/Cedar_Lane_Cycles_Manager_Recommendations.pdf
[word]: https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/blob/master/examples/workspace/clients/Cedar_Lane_Cycles/deliverables/2026-12-24_full/Cedar_Lane_Cycles_Content_and_Implementation.docx
[excel]: https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/blob/master/examples/workspace/clients/Cedar_Lane_Cycles/deliverables/2026-12-24_full/Cedar_Lane_Cycles_Research_and_Tracking.xlsx

## How to install it

Use the **skill ZIP** linked above. GitHub’s **Code → Download ZIP** includes the full development repository.

### Claude on the web or desktop

1. [Download the skill ZIP](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/raw/refs/heads/master/search-intelligence-ai-visibility.zip) and leave it zipped.
2. Open **Skills** in Claude’s settings, upload the ZIP and turn the skill on.
3. Enable code execution so Claude can create the reports. Start a new chat and try the prompt below.

### Claude Code

Use Python 3.10 or newer. From your downloads folder on macOS or Linux, run the following commands for a fresh install.

```bash
mkdir -p ~/.claude/skills
unzip search-intelligence-ai-visibility.zip -d ~/.claude/skills/
```

Start a new session. On first use, the skill checks for missing Python packages and attempts to install them. See [setup](SETUP.md) for Windows, upgrades and optional accounts.

## Your first website review

For a real project, replace the bracketed text and send this prompt.

```text
Research [business name] at [website] for customers in [market].
Our goal is more [bookings, leads or sales]. Use free sources and spend $0.
Show the evidence for each recommendation and flag anything you couldn't check.
```

Claude checks the site and asks for missing details together. Keep the client folder for follow-up work. In the Claude app, download it at the end of the session and attach it next time.

Want to try it without sharing your site? Ask Claude to “Run the self-test for search-intelligence-ai-visibility.” It uses the fictional bike shop and works offline.

## What to ask next

| Goal | Example prompt |
| --- | --- |
| Choose priorities | Which pages should we improve first, and why? |
| Update the research | Update the research with the latest 28 days of data. |
| Write a page | Draft the repair booking page we approved. |
| Check the live site | Check whether the approved title, copy and links are live. |
| Measure results | Compare clicks in the 30 days before and after we updated the page. |

## Data, costs and privacy

- **Evidence.** Search Console, Bing Webmaster Tools and GA4 can supply first-party measurements. The skill labels estimates and one-time AI observations separately. An untested AI answer stays **Not tested**. See [supported sources](references/providers/README.md).
- **Spending.** Paid DataForSEO calls default to off and require limits and approval for a specific plan. Other connectors may bill separately. See [cost controls](references/costs.md).
- **Client privacy.** Keep real workspaces, exports and backups outside the repository. Leave credentials blank in `.env.example`. Follow the [security guide](SECURITY.md) before connecting accounts.
- **Approval.** The skill prepares drafts and checks public pages. A person approves and publishes changes.

## Contributing

<details>
<summary>Developer setup, tests and packaging</summary>

Read [SKILL.md](SKILL.md) for the workflow and [quality control](references/quality-control.md) for report checks. Use fictional data and include a regression test for behavior changes.

From the repository root on macOS or Linux, build both archives **before** running the suite. The tests compare the tracked skill ZIP with the source files.

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 scripts/start.py --install
python3 scripts/package.py all --out dist
python3 tests/run_all.py
```

Include the refreshed root skill ZIP in your pull request when packaged files change. LibreOffice is optional for workbook formula checks.

</details>

## License

[MIT](LICENSE) © 2026 [Reon-1](https://github.com/Reon-1) and [Aynavor LLC](https://aynavor.com/). See [licensing notes](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/blob/master/LICENSING.md) for dependencies and provider data. This project is independent of the named providers.
