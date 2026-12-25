# Providers

No provider is required. `connect.py detect` shows what works right now.

| Provider | How it connects | Evidence | Cost | Status |
|---|---|---|---|---|
| Public web pages | Claude reads them | Observed | Free | Working |
| CSV and Excel files | Upload, then `import_data.py` | As labelled | Free | Working |
| Google Search Console | Connector, own Google credentials, or export | Measured | Free | Working |
| Google Analytics 4 | Connector, own Google credentials, or export | Measured | Free | Working: organic landing pages |
| Bing Webmaster Tools | Connector, own API key, or export | Measured | Free | Working: queries. Other reports by export |
| Google Business Profile | Connector or export | Measured | Free | Working that way. Google must approve each project before direct API use, so there is no direct client |
| Ubersuggest | Connector | Estimate | Your plan's allowance | Working through the connector |
| Composio | Connector | That of the real source | Your plan, some tools are billed | Working through the connector |
| Other MCP tools | Connector | As labelled | Depends | Working through `fetch.py records` |
| DataForSEO | Own API credentials | Estimate or observed | Paid | Working after setup and approval. See `references/providers/dataforseo.md` |

**Planned, not built:** Search Console URL inspection; DataForSEO for Bing and other search engines, Lighthouse and JavaScript rendering. Don't offer these as available.

## Add a provider

1. Create `scripts/providers/<name>.py` with a class based on `Provider` in `scripts/providers/base.py`, and `PROVIDER = YourClass()`. It is found by itself.
2. Fill in `kind`, `evidence`, `env`, `paid`, `capabilities` and `docs`. List a capability as working only when it is.
3. Send requests through `web.call`, which allows only the hosts you name, refuses redirects and hides secrets in errors.
4. Add its id to `ROUTES` in `scripts/providers/__init__.py`, after the measured and free sources.
5. Return plain rows for the tables in `references/dataset-schema.md`.
6. If it costs money, it must go through `budget.reserve` before each request, with a highest cost that is known in advance. If that can't be known, don't add it.
7. Write tests with made-up replies in the documented form.
