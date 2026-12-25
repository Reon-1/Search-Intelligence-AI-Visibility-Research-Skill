# Security

## Rules

- Never paste a password, key or `.env` file into a chat, an issue or a pull request. If it happens, replace the credential at the provider straight away.
- Never commit a real client folder, export or report.
- Everyone uses their own accounts. This project has no shared credentials.

## What the code does

| Risk | Protection |
|---|---|
| Credentials in output | Values are removed from every message, log and error. Programs end with one clean line instead of a full error trace |
| Credentials in files | They are never written to a dataset, cache, plan, report or log. The login in provider replies is dropped |
| Provider API credentials sent to the wrong place | HTTPS only, to named hosts only. Redirects are refused |
| The live page checker sent somewhere else | It reads only the website in the dataset and follows redirects only within that site, with or without `www`. Check the address in the profile first |
| Mixing clients | A login and password always come from the same place. A half-filled client file is refused instead of completed from another account. Data and stored results stay in the client's folder |
| Unwanted spending | Off by default. Hard limits for a run and a month, checked together with the reservation under one lock. Approval belongs to one exact plan |
| Secrets in a package | Packages hold only listed files, are scanned before and after packing, and one hit stops them |
| Instructions hidden in web pages or data | Text from outside is treated as data. Provider replies are read field by field |

## What it can't protect

- A credential that someone types into a chat
- Spending from another computer, another program or a connector. Set a limit at the provider too
- A person or program that can already read your files. The private file isn't encrypted. Use a secret manager or the system keychain if you need that
- Secrets in a form the scanner doesn't know. Look through a package before you publish it

## Before publishing

```bash
python3 scripts/secretscan.py . --private-terms ~/my-client-names.txt
```

Follow `docs/RELEASE_CHECKLIST.md`. Keep the list of client names outside this folder.

## Report a problem

Use [GitHub private reporting](https://github.com/Reon-1/Search-Intelligence-AI-Visibility-Research-Skill/security/advisories/new) if available. Otherwise, ask the maintainer for a private contact method without sharing details publicly. Include the affected version and steps to reproduce with fictional data. Never include credentials or client files.
