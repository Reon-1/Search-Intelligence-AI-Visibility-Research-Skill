"""Bring your own credentials. Finds them, keeps them out of every output, and never stores them.

Where a provider's credentials may come from, first match wins. They are always taken as a complete set
from one place, so a login from one client can't be combined with a password from another:
  1. <client_dir>/.env          only for that client
  2. environment variables      including those injected by a secret manager (op run, doppler run, ...)
  3. NAME_FILE                  a path to a mounted secret file (Docker, Kubernetes)
  4. your private .env          $SI_ENV_FILE, then ~/.config/search-intelligence/.env, then <skill>/.env
  5. the system keychain        only if the optional 'keyring' package is installed
"""
import base64, os, re, stat, sys, urllib.parse
from decimal import Decimal, InvalidOperation
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
PLACEHOLDER = re.compile(r"^(?:|your[_ -].*|changeme|change_me|xxx+|<.*>|fill_in|example|none|null)$", re.I)
SECRET_NAME = re.compile(r"(PASSWORD|SECRET|TOKEN|API_?KEY|PRIVATE|CREDENTIAL|LOGIN)", re.I)
_known = set()


# ---- redaction -------------------------------------------------------------
PATTERNS = [
    re.compile(r"(?i)(authorization\s*[:=]\s*['\"]?\s*(?:basic|bearer)\s+)[A-Za-z0-9+/=._~-]{6,}"),
    re.compile(r"(?i)(\b(?:basic|bearer)\s+)[A-Za-z0-9+/=._~-]{12,}"),
    re.compile(r"(?i)((?:[?&]|\b)(?:apikey|api_key|access_token|refresh_token|client_secret|password|token|key)=)[^&\s'\"<>]{4,}"),
    re.compile(r"(?i)(\"(?:password|access_token|refresh_token|client_secret|private_key|api_key|apikey)\"\s*:\s*\")[^\"]{4,}"),
    re.compile(r"(://[^/\s:@]+:)[^@\s/]+(?=@)"),
]


def remember(*values):
    """Register secret values, and the forms they take on the wire, so redact() can remove them."""
    for v in values:
        v = str(v or "")
        if len(v) >= 4:
            _known.update({v, urllib.parse.quote(v, safe=""), urllib.parse.quote_plus(v), base64.b64encode(v.encode()).decode()})


def redact(text):
    t = str(text)
    for v in sorted(_known, key=len, reverse=True):
        t = t.replace(v, "[REDACTED]")
    for p in PATTERNS:
        t = p.sub(lambda m: m.group(1) + "[REDACTED]", t)
    return t


def guard(main):
    """Run a command line program. Errors are shown in one redacted line, never as a traceback with values in it."""
    try:
        return main()
    except SystemExit:
        raise
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as e:
        print("ERROR: " + redact(f"{type(e).__name__}: {e}")[:600], file=sys.stderr)
        sys.exit(1)


# ---- reading ---------------------------------------------------------------
def parse_env(path):
    out = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip()
        if k.startswith("export "):
            k = k[7:].strip()
        if len(v) > 1 and v[0] == v[-1] and v[0] in "'\"":
            v = v[1:-1]
        elif " #" in v:
            v = v.split(" #", 1)[0].rstrip()
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", k):
            out[k] = v
    return out


def personal_env_path():
    for p in (os.environ.get("SI_ENV_FILE"), Path.home() / ".config/search-intelligence/.env", SKILL / ".env"):
        if p and Path(p).is_file():
            return Path(p)
    return None


def loose_permissions(path):
    """True if other accounts on this computer can read the file. Windows uses other rules, so it isn't judged."""
    return os.name == "posix" and bool(Path(path).stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO))


def _present(v):
    return bool(v) and not PLACEHOLDER.match(str(v).strip())


def _places(client):
    if client and (Path(client) / ".env").is_file():
        yield "client .env", parse_env(Path(client) / ".env")
    yield "environment", dict(os.environ)
    files = {}
    for k, v in os.environ.items():
        if k.endswith("_FILE") and SECRET_NAME.search(k) and v and Path(v).is_file():
            files[k[:-5]] = Path(v).read_text(encoding="utf-8").strip()
    yield "secret file", files
    p = personal_env_path()
    if p:
        yield "private .env", parse_env(p)


class Found(dict):
    source = None
    def __repr__(self):
        return f"<credentials from {self.source}: {', '.join(self)}>"      # names only
    __str__ = __repr__


def find(names, client=None):
    """All of 'names' from one place, or None. missing() says what was absent."""
    for label, env in _places(client):
        got = {n: env[n] for n in names if _present(env.get(n))}
        if len(got) == len(names):
            f = Found(got); f.source = label
            remember(*got.values())
            return f
        if got and label == "client .env":
            return None            # a half-filled client file must not fall through to somebody else's account
    try:
        import keyring
        got = {n: keyring.get_password("search-intelligence", n) for n in names}
        if all(_present(v) for v in got.values()):
            f = Found(got); f.source = "system keychain"
            remember(*got.values())
            return f
    except Exception:
        pass
    return None


def missing(names, client=None):
    """Names that are absent from the place that has the most of them. Values are never returned."""
    best = list(names)
    for _, env in _places(client):
        m = [n for n in names if not _present(env.get(n))]
        best = min(best, m, key=len)
    return best


# ---- settings that aren't secret ---------------------------------------------
def _all(name, client):
    return [env[name] for _, env in _places(client) if str(env.get(name, "")).strip() != ""]


def flag(name, client=None):
    """On only if it is set and no place says no. A forgotten 'true' somewhere can't override a 'false'."""
    v = [str(x).strip().lower() in ("1", "true", "yes", "on") for x in _all(name, client)]
    return bool(v) and all(v)


def money(name, client=None):
    """The lowest limit set anywhere. Missing or unreadable means 0."""
    out = []
    for x in _all(name, client):
        try:
            d = Decimal(str(x).strip().lstrip("$"))
            out.append(d if d.is_finite() and d >= 0 else Decimal(0))
        except InvalidOperation:
            out.append(Decimal(0))
    return min(out) if out else Decimal(0)


def text(name, client=None, default=""):
    v = _all(name, client)
    return v[0] if v else default
