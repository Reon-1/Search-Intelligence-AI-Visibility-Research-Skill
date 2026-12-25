# For coding agents

This repository is a Claude skill. `SKILL.md` is what Claude reads; `scripts/` does the work.

**Change it**
- Start from the latest commit. Keep edits by other people unless asked to undo them.
- Keep existing client folders and commands working. Leave `scripts/selftest.py` as it is; add new tests to `tests/`.
- Use fictional data only. Never add credentials, real client files or paid requests. Tests must not use the network.
- A new packaged file has to match the lists in `scripts/package.py`.

**Release it**
1. Update `VERSION` and `CHANGELOG.md`.
2. Run `python3 scripts/package.py all --out dist`. It also refreshes `search-intelligence-ai-visibility.zip`, which the README offers for download.
3. Run `python3 tests/run_all.py`. Commit and push only if everything passes.

**Apply a source ZIP**
1. Copy the contents of its `search-intelligence-ai-visibility` folder over the root of this repository. Keep `.git`.
2. Show the diff, and name any file here that isn't in the ZIP. Don't delete those without asking.
3. Run the tests, then commit.
