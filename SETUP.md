# Setup

You need Python 3.10 or newer. LibreOffice is optional: it lets the skill recheck its workbook formulas.

Everything after step 1 is optional.

## 1. Install the skill

### Claude Code

Unzip `search-intelligence-ai-visibility.zip` into your skills folder:

```bash
mkdir -p ~/.claude/skills && unzip search-intelligence-ai-visibility.zip -d ~/.claude/skills/
```

```bash
pip install -r ~/.claude/skills/search-intelligence-ai-visibility/scripts/requirements.txt
```

Start a new session. If you installed an earlier version, replace its folder. Your client folders are kept somewhere else and aren't affected.

### Claude.ai (web or desktop)

1. Open your Skills settings, under Customize or Settings. Code execution may have to be on, and on a work account an owner may have to allow uploads.
2. Upload `search-intelligence-ai-visibility.zip` without unzipping it, and turn it on.
3. Connect Search Console, Ubersuggest or other tools in your connector settings, if you have them.

A Claude.ai session can't read files on your computer, and may not reach outside services. **Don't upload a `.env` file or paste a key there.** Use connectors and exports. The skill leaves out what it can't reach. Download the client folder at the end and attach it next time.

In a Claude Code cloud session, store the credentials in that environment's own settings.

### Terminal

```bash
unzip search-intelligence-ai-visibility.zip
```

```bash
cd search-intelligence-ai-visibility
```

```bash
python3 -m venv .venv && . .venv/bin/activate && pip install -r scripts/requirements.txt
```

On Windows, use `.venv\Scripts\activate`.

### Check it

```bash
python3 scripts/selftest.py
```

It should end with ALL TESTS PASSED. It uses a made-up shop and costs nothing.

## 2. Choose your sources

```bash
python3 scripts/connect.py menu
```

| | Choice | What it means |
|---|---|---|
| A | Free | Public research and files you upload |
| B | Connected accounts | Tools you connected in Claude |
| C | DataForSEO | Your own paid account |
| D | Combine | Free and connected first, paid only for gaps |
| E | Skip | Same as A for now |

Your choice is remembered. Change it with `python3 scripts/connect.py choose D`.

## 3. Add credentials, only if you need them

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

## 4. DataForSEO, optional and paid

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

## 5. Move an existing client folder

Folders from version 1.0 work as they are. This adds the new settings and changes nothing you released:

```bash
python3 scripts/workspace.py migrate path/to/clients/Your_Client
```

## Backup

```bash
python3 scripts/workspace.py export path/to/clients/Your_Client path/to/backups
```

The ZIP is private. It leaves out credentials but holds that client's research.
