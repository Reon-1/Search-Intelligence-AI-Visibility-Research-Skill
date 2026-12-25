#!/usr/bin/env python3
"""Makes the ZIP files. Only files on the allowlist go in, everything is scanned first, and one hit stops it.
  package.py skill  --out DIR        installable skill for Claude
  package.py source --out DIR        everything for a public repository, with tests
  package.py all    --out DIR        both, and refreshes the skill ZIP kept in the repository
  package.py client <client_dir> --out DIR     private backup of ONE client. Never publish it
Options: --private-terms FILE (names that must not appear in a public package)"""
import argparse, fnmatch, sys, zipfile
from pathlib import Path
import credentials as cr
from secretscan import NAMES, read_terms, scan, scan_bytes
from silib import *

ROOT = cr.SKILL
NAME = "search-intelligence-ai-visibility"
SKILL_FILES = ["SKILL.md", "LICENSE", "README.md", "SETUP.md", "SECURITY.md", "CHANGELOG.md", "VERSION", ".env.example", "assets/*.yaml", "assets/*.md", "assets/example/*.yaml", "assets/example/*.json", "assets/example/*.csv", "docs/USER_GUIDE.md", "references/*.md", "references/providers/*.md",
               "scripts/*.py", "scripts/requirements*.txt", "scripts/providers/*.py", "scripts/providers/pricing/*.json", "scripts/fixtures/*.json"]
SOURCE_FILES = SKILL_FILES + ["docs/images/cedar-lane-recommendations.png", "AGENTS.md", NAME + ".zip", ".gitignore", ".gitattributes", "LICENSING.md", "docs/RELEASE_CHECKLIST.md", "tests/*.py", "examples/workspace/README.md", *[f"examples/workspace/clients/Cedar_Lane_Cycles/{x}" for x in ("profile.yaml", "state.json", "runs/**", "deliverables/**")], ".github/workflows/tests.yml"]
CLIENT_FILES = ["profile.yaml", "state.json", "state.backup-*.json", "usage.jsonl", "cache/**", "runs/**", "deliverables/**", "inputs/**"]


def version(): return (ROOT / "VERSION").read_text(encoding="utf-8").strip()


def match(rel, patterns):
    """'*' stays inside one folder. '**' covers everything below."""
    for p in patterns:
        if p.endswith("/**"):
            if rel.startswith(p[:-2]): return True
        elif rel.count("/") == p.count("/") and all(fnmatch.fnmatchcase(a, b) for a, b in zip(rel.split("/"), p.split("/"))): return True
    return False


def pick(root, patterns):
    yes, no = [], []
    for f in sorted(root.rglob("*")):
        rel = f.relative_to(root).as_posix()
        if f.is_symlink(): no.append(rel); continue
        if f.is_file(): (yes if match(rel, patterns) and not NAMES.search(rel) and "__pycache__" not in rel else no).append(rel)
    return yes, no


def write(root, files, prefix, out, terms=()):
    bad = [h for f in files for h in scan_bytes(f, (root / f).read_bytes(), terms)]
    if bad:
        for w, l in bad: print(f"FOUND {w}: {l}")
        die("no package was made. Remove what was found and try again.", 1)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for f in files:
            i = zipfile.ZipInfo(f"{prefix}/{f}", (2026, 1, 1, 0, 0, 0)); i.external_attr = (0o644 << 16); i.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(i, (root / f).read_bytes())
    # Read the finished file back, because that is what gets shared.
    after = scan([tmp], terms)
    with zipfile.ZipFile(tmp) as z: same = sorted(z.namelist()) == sorted(f"{prefix}/{f}" for f in files) and z.testzip() is None
    if after or not same: tmp.unlink(); die("the finished package failed its check, so it was deleted.", 1)
    os.replace(tmp, out)
    print(f"{out}\n  {len(files)} files, scanned before and after packing. SHA-256 {sha(out)}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["skill", "source", "all", "client"]); ap.add_argument("client", nargs="?"); ap.add_argument("--out", required=True); ap.add_argument("--private-terms")
    a = ap.parse_args(); out = Path(a.out).resolve()
    if a.what == "client":
        c = Path(a.client or die("name the client folder")).resolve()
        if not (c / "state.json").exists(): die(f"{c} isn't a client folder")
        if out == c or c in out.parents: die("save the backup outside the client folder")
        files, left = pick(c, CLIENT_FILES)
        write(c, files, f"clients/{c.name}", out / f"PRIVATE_{c.name}_workspace_{dt.date.today():%Y-%m-%d}.zip")
        print("  PRIVATE: it holds this client's research. Don't publish it or send it to another client.")
    else:
        if any(cr.parse_env(ROOT / ".env.example").get(k) for k in ("DATAFORSEO_LOGIN", "DATAFORSEO_PASSWORD", "BING_WEBMASTER_API_KEY", "GOOGLE_APPLICATION_CREDENTIALS")): die(".env.example must have empty credentials", 1)
        for what in (["skill", "source"] if a.what == "all" else [a.what]):
            files, left = pick(ROOT, SKILL_FILES if what == "skill" else SOURCE_FILES)
            for need in ("SKILL.md", ".env.example", "scripts/requirements.txt"):
                if need not in files: die(f"{need} is missing")
            f = out / (f"{NAME}.zip" if what == "skill" else f"{NAME}-{version()}-source.zip")
            write(ROOT, files, NAME, f, read_terms(a.private_terms))
            if a.what == "all" and what == "skill" and f != ROOT / f.name: (ROOT / f.name).write_bytes(f.read_bytes())
    left = [x for x in left if "__pycache__" not in x and not x.startswith(".git/")]
    if left: print("  Left out: " + ", ".join(left[:12]) + (f" and {len(left) - 12} more" if len(left) > 12 else ""))


if __name__ == "__main__":
    cr.guard(main)
