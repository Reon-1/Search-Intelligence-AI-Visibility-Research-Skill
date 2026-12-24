# Search Intelligence & AI Visibility Research

A Claude skill that helps you decide which three website changes to prioritize for search and AI visibility. It brings together search performance, competitor research and observed AI answers, then explains what to change, why it matters and how to measure the result.

**[Download the skill ZIP](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/raw/refs/heads/master/search-intelligence-ai-visibility.zip)** · [User guide and troubleshooting](USER_GUIDE.md) · [Business profile template](business-profile.template.yaml)

## Install

### Claude app

1. Download the skill ZIP above. Use that file instead of GitHub’s **Code → Download ZIP**, which includes the whole repository.
2. Open **Skills** in Claude’s settings or customization menu, upload the ZIP without extracting it and enable the skill.
3. Start a new chat. The reporting scripts need code execution enabled.

### Claude Code

From the folder containing the downloaded ZIP, run the following commands with Python 3.9 or later. Activate your preferred Python environment first.

```bash
unzip search-intelligence-ai-visibility.zip -d ~/.claude/skills/
python3 -m pip install -r ~/.claude/skills/search-intelligence-ai-visibility/scripts/requirements.txt
python3 ~/.claude/skills/search-intelligence-ai-visibility/scripts/selftest.py
```

Start a new Claude Code session. For a project-only installation, run the commands from the project root and replace `~/.claude/skills/` with `.claude/skills/` throughout.

## Try it with sample data

In either app, ask Claude to run the built-in test.

> Run the self-test of the search-intelligence-ai-visibility skill and show me the sample manager PDF.

The test uses [Cedar Lane Cycles](search-intelligence-ai-visibility/assets/example/), a fictional bike shop. It exercises all five modes offline, including checks for inconsistent data. Look for `ALL TESTS PASSED`.

## Run your first client project

> Use the search intelligence skill to run full research for [business name] at [website]. Our main market is [country] and our goal is [goal]. Ask me for any missing details before starting.

Share business constraints up front, such as a policy against publishing prices. You can attach exports or connect Google Search Console, Bing or Ubersuggest. These sources are optional. The skill marks untested AI answers as **Not tested** and explains gaps in the evidence.

| Full research output | What to use it for |
| --- | --- |
| Manager summary (PDF) | Compare the three recommendations and decide what to approve. |
| Research workbook (XLSX) | Check keywords, trends, competitors, AI answers and baseline metrics. |
| Content and implementation guide (DOCX) | Review page copy, share instructions with developers and check the finished work. |

Keep the client folder private and save it between sessions. It contains the profile, datasets and versioned reports needed for follow-up work. If your session doesn’t retain files, download the folder and attach it next time.

## Follow up

| Mode | Example request |
| --- | --- |
| Refresh | “Refresh the last 28 days for [client] and flag what changed.” |
| Content | “Draft the page for opportunity O2 for [client]. [Reviewer] approved the opportunity.” |
| Verify | “Check which recommended changes are live on [client’s website].” |
| Review | “Run a 30-day performance review for [client]. O2 went live on [date].” |

The skill prepares research and drafts for human approval. It won’t publish changes, edit a live site or contact anyone. Extra spending defaults to zero. Rankings, traffic and AI citations are never guaranteed.

See [SKILL.md](search-intelligence-ai-visibility/SKILL.md) for the workflow and [quality checks](search-intelligence-ai-visibility/references/quality-control.md) for the release criteria.
