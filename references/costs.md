# Costs

The default is $0. Nothing paid can be sent until all of these are true:

1. `DATAFORSEO_ENABLED=true` and `ALLOW_PAID_REQUESTS=true` in the person's own private settings
2. `MAX_RUN_COST_USD` and `MAX_MONTHLY_COST_USD` above 0
3. `spending.additional_limit` above 0 in this client's profile
4. The spending ledger knows what was already spent this month
5. A named person approved this exact plan in the last 24 hours
6. The price and the account balance could be checked

If one is missing, skip the request, use a free source or say what stays unknown. **Never change a setting, a limit or a profile to make a request possible.** The person does that.

## Before asking for approval

```
python3 <skill>/scripts/fetch.py plan <run_dir> requests.json --connected gsc,ubersuggest
```

Planning is free. Show the person what it prints, in plain words: what each request is for, how many there are, the highest total cost, the cheaper ways to get it, and what is left of the budget. Then ask one clear question and wait. "Go ahead with the research" isn't approval of a cost they haven't seen.

After a clear yes, with the amount and name the person gave:

```
python3 <skill>/scripts/budget.py approve <plan_id> --max-usd 0.12 --by "Name"
python3 <skill>/scripts/fetch.py run <run_dir> <plan_id>
python3 <skill>/scripts/fetch.py collect <run_dir>        # queued results, free
```

If `budget.py status` says the month is unknown, ask what was already spent this month, then `budget.py start --already-spent <amount>`.

## What the scripts do on their own

- Set the highest possible cost aside before a request leaves, also when several run at once. The limits hold for this computer and user account.
- Leave out repeats and anything still valid from earlier.
- Repeat a request only if it certainly wasn't done or charged, twice at most. After a timeout the highest cost is counted, and nothing is sent again.
- Stop everything if a request costs more than was set aside, or if the login, balance or access fails.
- Log each amount in the client's `usage.jsonl` and on the API Usage and Costs sheet.

These limits can't see spending from another computer, or from a tool that calls the provider directly. Tell the person to set a daily limit in their provider's dashboard as well.

## Connected tools

Some connected tools also use credits. The scripts can't stop those, so check yourself:

- **Ubersuggest:** `auth_status`, then `user_limits`, before the first call. `generate_article` and `keyword_metrics` use monthly credits, and each `google_suggestions` seed runs many lookups.
- **Composio:** some tools run without the person's own account and are billed to a wallet. Don't use those at $0.
- **DataForSEO through a connector (MCP):** every call costs money and skips the limits here. Prefer `fetch.py`. If the person wants the connector, show the highest cost first, get a yes, then log it with `budget.py record`.

If an allowance runs out, stop using that source, note the limit and go on. Never start a trial, buy credits, or turn on automatic top-ups.
