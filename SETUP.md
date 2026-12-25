# Setup

## Start in three steps

**1. Install.**

- **Claude app:** upload `search-intelligence-ai-visibility.zip` in your Skills settings, under Customize or Settings. Don't unzip it. Turn it on. Code execution has to be on, and on a work account an owner may have to allow uploads.
- **Claude Code on macOS or Linux:**

  ```bash
  mkdir -p ~/.claude/skills && unzip -o search-intelligence-ai-visibility.zip -d ~/.claude/skills/
  ```

- **Claude Code on Windows:** in PowerShell:

  ```powershell
  Expand-Archive -Force search-intelligence-ai-visibility.zip "$HOME\.claude\skills"
  ```

**2. Start a new chat.**

**3. Say what you want.**

> Research [business name] at [website]. Use free sources and spend $0.

That's all. Claude installs the Python packages it needs, reads the site and asks for the rest in one message. You need Python 3.10 or newer on your own computer; the Claude app has its own.

**Check it any time.** Ask Claude: "Run the self-test of the search intelligence skill." It uses a made-up shop, costs nothing and ends with ALL TESTS PASSED. If you work in a terminal, this checks your computer and installs what is missing:

```bash
python3 ~/.claude/skills/search-intelligence-ai-visibility/scripts/start.py --install
```

**Keep the client folder.** It is how the skill remembers a client. In the Claude app, download it at the end and attach it next time.

# Optional: better data

Everything below can wait. Claude asks once where data should come from, and remembers it:

| | Choice | What it means |
|---|---|---|
| A | Free | Public research and files you upload. Needs no setup |
| B | Connected accounts | Search Console, Ubersuggest or other tools you connect in your Claude settings. No keys |
| C | DataForSEO | Your own paid account |
| D | Combine | Free and connected first, paid only for gaps |
| E | Skip | Same as A for now |

**The easiest upgrade is a Search Console export:** open Performance, filter by country, choose Export, and attach the file. That works with choice A. To switch later, say for example "Change the data source to B".

The commands below run from the skill's folder.

## Your own keys

Only for Claude Code or a terminal. In the Claude app, use connectors and exports instead: **don't upload a `.env` file or paste a key there.** In a Claude Code cloud session, store credentials in that environment's own settings.

This makes an empty private file that only your account can read:

```bash
python3 scripts/connect.py configure
```

Open `~/.config/search-intelligence/.env` in a text editor and fill in what you use. Then check it. The second command makes one free request for each account:

```bash
python3 scripts/connect.py validate
```

```bash
python3 scripts/connect.py validate --live
```

Other ways that work:

- **Environment variables**, also from a secret manager: `op run -- python3 scripts/fetch.py ...` or `doppler run -- ...`
- **Mounted secret files:** `DATAFORSEO_PASSWORD_FILE=/run/secrets/dataforseo_password`
- **System keychain:** install `keyring`, then `keyring set search-intelligence DATAFORSEO_LOGIN`
- **One client's own account:** a `.env` in that client's folder. It is used for that client only and is left out of backups

### Google Search Console and Analytics 4

A connector or an export is easiest. To read them directly:

1. In your own Google Cloud project, turn on the Search Console API and the Google Analytics Data API.
2. Make a service account, and give its address read access in Search Console and Analytics.
3. Save its key file outside this folder and set `GOOGLE_APPLICATION_CREDENTIALS` to its path. For Analytics, set `GA4_PROPERTY_ID` to the property number.
4. Install the extra package: `pip install google-auth requests`

### Bing Webmaster Tools

Create a key under Settings, API access, and set `BING_WEBMASTER_API_KEY`.

### Google Business Profile

Use a connector or an export. Google has to approve every project that wants direct access.

## DataForSEO, paid

1. Use your own account. Copy the API login and API password from its API Access page. The API password isn't your website password.
2. In the DataForSEO dashboard, set a daily spending limit too. It protects you if anything else uses your account.
3. Fill in your private file. For example:

   ```
   DATAFORSEO_ENABLED=true
   ALLOW_PAID_REQUESTS=true
   MAX_RUN_COST_USD=0.50
   MAX_MONTHLY_COST_USD=5
   ```

4. In the client's `profile.yaml`, set `spending.additional_limit` above 0.
5. Say what you already spent this month:

   ```bash
   python3 scripts/budget.py start --already-spent 0
   ```

From then on Claude shows a plan with its highest cost, and waits. Nothing is sent before you say yes, and approval lasts 24 hours. To turn it all off again, set `ALLOW_PAID_REQUESTS=false`.

Want to try it first? With only your login and `DATAFORSEO_ENABLED=true`, a plan can run on their free test server with `--sandbox`. That data is made up and never reaches a report.

## Update from an older version

Replace the skill with the new one: upload the new ZIP in the Claude app, or run the unzip command above again. Your client folders are kept somewhere else and aren't affected.

Folders from version 1.0 work as they are. This optional step adds the new settings and changes nothing you released:

```bash
python3 scripts/workspace.py migrate path/to/clients/Your_Client
```

## Backup

```bash
python3 scripts/workspace.py export path/to/clients/Your_Client path/to/backups
```

The ZIP is private. It leaves out credentials but holds that client's research.
