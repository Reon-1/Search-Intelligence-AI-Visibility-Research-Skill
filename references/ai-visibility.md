# AI answers and citations

## Four different things

| Term | Meaning | Recorded as |
|---|---|---|
| Citation | The answer used this page as a source and shows it | `results` with type `citation` |
| Search result | The tool found the page, but the answer may not have used it | type `search_result` |
| Mention | The answer names the business | `brand_mentioned` |
| Recommendation | The answer suggests choosing the business | `brand_recommended` |

One doesn't imply another. An answer can cite a page without naming the business, or name it without a source. Keep the counts apart.

## Testing

1. Write 8 to 12 prompts that customers would really ask. Cover local or category choice, a problem, a comparison and a rule or fact. Leave the brand name out of most of them, because a prompt with the name in it proves little.
2. Use only tools you are allowed to use here. An authorised search tool in this session is one platform. It doesn't stand for other platforms.
3. Record the platform, exact prompt, date, place, and how it was run (`method`), plus every source shown.
4. For platforms you can't reach, add the prompts with `status: not_tested`. Reports then show "Not tested" and leave them out of the totals. Offer the person a short list of prompts to run by hand.
5. If a tool gives tracking data (such as an Ubersuggest project), say which tool measured it and when.

Never write an AI answer yourself and present it as a test. Never treat Google results as AI citations.

## Learning from the sources

Open the pages that were cited and look for reasons: a direct answer near the top, a table, a named source, a recent date, local detail, or facts nobody else has. Treat these as observations. Nobody can guarantee a citation, and files such as llms.txt aren't known to cause one.

## Sources from a provider

AI Overview, AI Mode and stored AI answers from a provider go in `research.ai_citations`, labelled observed. They never count in `ai_tests`, which holds only prompts you ran and looked at. Stored answers may be weeks old, so give their date.

When an answer names the brand but doesn't cite its site, read it. The facts may be old, come from a directory, or belong to another business with a similar name. The workbook lists these cases.
