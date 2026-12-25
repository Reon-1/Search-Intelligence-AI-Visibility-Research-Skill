#!/usr/bin/env python3
"""Looks for passwords, keys and private client data before anything is packaged or shared.
  secretscan.py <file, folder or zip> [...] [--private-terms FILE]
Reads inside ZIP, Word and Excel files. Shows where a problem is, never the secret itself. Exit code 1 if anything is found.
--private-terms: a text file with one name per line, such as your clients, that must not appear."""
import argparse, io, os, re, sys, zipfile
from pathlib import Path
import credentials as cr
from silib import SECRET

RULES = [("a password or API key", SECRET), ("a private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY")), ("a signed token", re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}")), ("a password in a web address", re.compile(r"://[^/\s:@{}<>$\"']+:[^@\s/{}<>$\"']{6,}@")),
         ("a login header", re.compile(r"(?i)\b(?:basic|bearer)\s+[A-Za-z0-9+/_=-]{24,}")), ("a filled-in credential setting", re.compile(r"(?m)^\s*(?:export\s+)?(?:DATAFORSEO_LOGIN|DATAFORSEO_PASSWORD|BING_WEBMASTER_API_KEY|[A-Z0-9_]*(?:SECRET|TOKEN|PASSWORD))[ \t]*=[ \t]*['\"]?(?!your|<|\$|\{|os\.|re\.|\[)[^\s'\"#]{4,}")),
         ("a Google service account", re.compile(r"\"type\"\s*:\s*\"service_account\""))]
NAMES = re.compile(r"(?:^|/)(?:\.env(?!\.example$)[^/]*|[^/]*\.(?:pem|key|p12|pfx|keystore)|id_(?:rsa|ed25519|ecdsa)[^/]*|(?:client_secret|credentials|service[-_]?account)[^/]*\.json|application_default_credentials\.json|\.netrc|\.npmrc|\.pypirc|ledger\.json)$", re.I)
FAKE = "abcd1234" + "efgh5678"          # the made-up key in scripts/selftest.py
ZIPS = (".zip", ".docx", ".xlsx", ".xlsm", ".skill")


def mine():
    """The person's real credentials, so an exact copy is found whatever it looks like."""
    out = set()
    for env in (dict(os.environ), cr.parse_env(cr.personal_env_path()) if cr.personal_env_path() else {}):
        out |= {v for k, v in env.items() if k in ("DATAFORSEO_LOGIN", "DATAFORSEO_PASSWORD", "BING_WEBMASTER_API_KEY") and len(v) >= 6}
    return out


def scan_bytes(name, data, terms=(), depth=0):
    if NAMES.search(name): yield name, "this kind of file holds secrets"
    if name.lower().endswith(ZIPS) and depth < 3:
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                for i in z.infolist():
                    if not i.is_dir(): yield from scan_bytes(f"{name}!{i.filename}", z.read(i), terms, depth + 1)
            return
        except zipfile.BadZipFile: pass
    if name.lower().endswith(".pdf"):
        try:
            from pypdf import PdfReader
            data = "\n".join(p.extract_text() or "" for p in PdfReader(io.BytesIO(data)).pages).encode()
        except Exception: pass
    t = data.decode("utf-8", "replace")
    if b"\0" in data[:2000] and t.count("\0") > len(t) / 4: t = data.decode("utf-16", "replace")
    for label, p in RULES:
        m = next((m for m in p.finditer(t) if FAKE not in m[0]), None)
        if m: yield f"{name}:{t.count(chr(10), 0, m.start()) + 1}", label
    if any(v in t for v in mine()): yield name, "one of your own credentials"
    for x in terms:
        if re.search(r"(?<!\w)" + re.escape(x) + r"(?!\w)", t + "\n" + name, re.I): yield name, "a private name from your list"


def scan(paths, terms=()):
    out = []
    for p in map(Path, paths):
        for f in sorted(x for x in p.rglob("*") if x.is_file() and ".git" not in x.relative_to(p).parts) if p.is_dir() else [p]:
            out += scan_bytes(str(f.relative_to(p)) if p.is_dir() else f.name, f.read_bytes(), terms)
    return out


def read_terms(f): return [x.strip() for x in Path(f).read_text(encoding="utf-8").splitlines() if len(x.strip()) > 2] if f else []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", nargs="+"); ap.add_argument("--private-terms"); a = ap.parse_args()
    r = scan(a.path, read_terms(a.private_terms))
    for w, l in r: print(f"FOUND {w}: {l}")
    print(f"{len(r)} problems" if r else "Clean: no secrets found"); sys.exit(1 if r else 0)


if __name__ == "__main__":
    cr.guard(main)
