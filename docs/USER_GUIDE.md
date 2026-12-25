# User guide

Search Intelligence & AI Visibility Research helps you find out what a business should do next to grow from search and AI answers. It produces a workbook, a Word guide and a short manager PDF.

Not installed yet? See `SETUP.md`. It takes three steps.

## Start with a new client

1. Say: “Research [name] at [website]. Use free sources and spend $0.”
2. Answer the questions Claude couldn't answer from the website. They come in one message. Mention any limits, such as “we don't publish prices”.
3. Read the PDF, get the listed approvals, then paste the prompts from the Word guide into Claude Code.

Every client gets a separate folder with its own profile, data and versions. **Keep that folder.** It is how the skill remembers a client. If your session doesn't keep files, download the folder and attach it next time.

## Commands for the five modes

| Mode | Say |
|---|---|
| Full research | “Do full research for [client]. Our website is [address].” |
| Refresh | “Refresh the research for [client] with the latest 28 days. Don't repeat what is still valid.” |
| Content | “Write the content for opportunity O2 for [client]. [Name] approved it.” |
| Implementation check | “Check whether the recommended changes for [client] are live.” |
| Performance review | “Run the performance review for [client]. O1 went live on 10 March and O2 on 20 April.” |

## Paid data

It is off unless you turn it on. Claude first shows what it wants to fetch, why, the highest cost, cheaper ways and what is left of your budget. Then it waits for your yes. Never paste a password or key into the chat: they go in a private file on your computer.

| You want | Say |
|---|---|
| To see the options | “Which data sources can you use here?” |
| A price first | “Plan the DataForSEO requests for [client], but don't run them.” |
| To approve | “Yes, run that plan, up to $0.20. Approved by [name].” |
| To see spending | “How much did we spend this month?” |
| A backup | “Export the workspace for [client].” |

## Troubleshooting

| What you see | What to do |
|---|---|
| Claude doesn't use the skill | Name it: “Use the search-intelligence-ai-visibility skill” |
| A package is missing | Say “Run start.py with --install”. If the network blocks it, allow Python packages in your settings |
| “the profile is missing …” | Answer the question, or ask Claude to fill `profile.yaml` |
| “above the site total” | The keyword export is split by page. Export queries only, for the same country and dates |
| “different country” or “overlap” | Export both periods again with the same country filter and separate dates |
| “typed by hand” | Ask Claude to replace the number with a dataset token |
| “no country filter” | The export covers all countries. Filter it in Search Console, or import it as `all` |
| The PDF font can't draw some letters | Give a font file in `reports.font_path` in the profile |
| A live page shows as not live | It may load its text with JavaScript. Ask Claude to check it in a browser |
| “Its figures miss almost everything” | The export comes from the wrong Search Console property. Use the one that matches your live address, or the domain property |
| “Paid requests are off” | That is the default. `SETUP.md` explains how to turn them on |
| “can't tell what was already spent” | Tell Claude what you spent with that provider this month |
| No search data yet | Continue. The reports say what they rest on instead |

## What it won't do

It doesn't publish, change websites, buy credits or contact anyone. It doesn't promise rankings, traffic or AI citations. A person still has to approve the content, and a qualified reviewer has to approve anything regulated.
