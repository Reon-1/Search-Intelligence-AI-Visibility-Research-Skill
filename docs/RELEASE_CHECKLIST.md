# Before a public release

**The owner decides**
- [x] Licence: MIT
- [ ] Reon-1 and Aynavor LLC, both named in `LICENSE`, agree to publish this under MIT
- [ ] Where security problems are reported privately
- [ ] Repository name and owner, and whether issues are open
- [ ] Whether to ask DataForSEO about naming them and about sharing results

**Check**
- [ ] `python3 tests/run_all.py` passes
- [ ] Prices in `scripts/providers/pricing/dataforseo.json` are less than 45 days old
- [ ] `VERSION` and `CHANGELOG.md` agree
- [ ] `python3 scripts/secretscan.py . --private-terms <your list>` is clean
- [ ] Someone has looked through the finished ZIP by hand

**Make the packages**

```bash
python3 scripts/package.py skill --out dist
```

```bash
python3 scripts/package.py source --out dist
```

Refresh the tracked skill ZIP from dist and check the staged files. Don't publish the history of a folder that ever held client work. Turn on secret scanning and push protection in the repository settings.
