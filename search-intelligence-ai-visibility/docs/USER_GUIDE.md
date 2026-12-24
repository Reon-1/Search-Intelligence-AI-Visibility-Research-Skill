# User guide

Search Intelligence & AI Visibility Research helps you find out what a business should do next to grow from search and AI answers. It produces a workbook, a Word guide and a short manager PDF.

## Install

**Claude app (web or desktop)**
1. Open your Skills settings. Depending on your version they are under Customize or Settings. Skills may need code execution to be turned on, and on a work account an owner may have to allow uploads.
2. Choose to upload a skill, and select the ZIP file. Don't unzip it.
3. Make sure the skill is turned on, then start a new chat.

**Claude Code**
Unzip it into your skills folder, then start a new session:

```bash
unzip search-intelligence-ai-visibility.zip -d ~/.claude/skills/
```

To share it with one project only, unzip it into that project's `.claude/skills/` folder.

**Check that it works.** Ask: “Run the self-test of the search intelligence skill.” It uses a made-up bike shop, costs nothing extra and should end with ALL TESTS PASSED.

## Start with a new client

1. Say: “Use the search intelligence skill to start a new client: [name], [website].”
2. Answer the short list of questions. Mention any limits, such as “we don't publish prices”.
3. Connect Search Console, Bing or Ubersuggest if you have them, or attach exports. Nothing breaks if you have none.
4. Ask for full research.
5. Review the PDF, get the listed approvals, then paste the prompts from the Word guide into Claude Code.

Every client gets a separate folder with its own profile, data and versions. **Keep that folder.** It is how the skill remembers a client. If your session doesn't keep files, download the folder and attach it next time.

## Commands for the five modes

| Mode | Say |
|---|---|
| Full research | “Do full research for [client]. Our website is [address].” |
| Refresh | “Refresh the research for [client] with the latest 28 days. Don't repeat what is still valid.” |
| Content | “Write the content for opportunity O2 for [client]. [Name] approved it.” |
| Implementation check | “Check whether the recommended changes for [client] are live.” |
| Performance review | “Run the performance review for [client]. O1 went live on 10 March and O2 on 20 April.” |

## Troubleshooting

| What you see | What to do |
|---|---|
| Claude doesn't use the skill | Name it: “Use the search-intelligence-ai-visibility skill” |
| A library is missing | Ask Claude to install `scripts/requirements.txt`. If the network blocks it, allow Python packages in your settings |
| “the profile is missing …” | Answer the question, or ask Claude to fill `profile.yaml` |
| “above the site total” | The keyword export is split by page. Export queries only, for the same country and dates |
| “different country” or “overlap” | Export both periods again with the same country filter and separate dates |
| “typed by hand” | Ask Claude to replace the number with a dataset token |
| “no country filter” | The export covers all countries. Filter it in Search Console, or import it as `all` |
| The PDF font can't draw some letters | Give a font file in `reports.font_path` in the profile |
| A live page shows as not live | It may load its text with JavaScript. Ask Claude to check it in a browser |
| No search data yet | Continue. The reports say what they rest on instead |

## What it won't do

It doesn't publish, change websites, buy credits or contact anyone. It doesn't promise rankings, traffic or AI citations. A person still has to approve the content, and a qualified reviewer has to approve anything regulated.
