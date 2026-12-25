"""One small HTTP client for every provider. No redirects (they could carry a password to another host),
no logging of headers, and errors that say whether the provider may already have received the request."""
import json, socket, ssl, urllib.error, urllib.parse, urllib.request
from credentials import redact


class ApiError(Exception):
    """kind: auth | payment | limit | invalid | server | timeout | network | parse | not_found
    maybe_charged: the request may have reached the provider, so its cost must be assumed."""
    def __init__(self, kind, message, maybe_charged=False, retry=False):
        super().__init__(redact(message))
        self.kind, self.maybe_charged, self.retry = kind, maybe_charged, retry


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


_opener = urllib.request.build_opener(_NoRedirect)
AGENT = "search-intelligence-skill/1.1"


def _open(req, timeout):
    """The only place that touches the network. Tests replace this function."""
    try:
        with _opener.open(req, timeout=timeout) as r:
            return r.status, r.read(60_000_000)
    except urllib.error.HTTPError as e:
        return e.code, e.read(2_000_000)


def call(method, url, hosts, headers=None, body=None, timeout=120):
    """Returns (http_status, parsed_json)."""
    u = urllib.parse.urlparse(url)
    if u.scheme != "https" or u.hostname not in hosts:
        raise ApiError("invalid", f"refused to send credentials to {u.scheme}://{u.hostname}")
    data = None if body is None else json.dumps(body, ensure_ascii=False).encode()
    req = urllib.request.Request(url, data=data, method=method, headers={"User-Agent": AGENT, "Accept": "application/json", **({"Content-Type": "application/json"} if data else {}), **(headers or {})})
    try:
        code, raw = _open(req, timeout)
    except (socket.timeout, TimeoutError):
        raise ApiError("timeout", f"no answer from {u.hostname} within {timeout} seconds", maybe_charged=True) from None
    except urllib.error.URLError as e:
        r = e.reason
        if isinstance(r, (socket.timeout, TimeoutError)):
            raise ApiError("timeout", f"no answer from {u.hostname} within {timeout} seconds", maybe_charged=True) from None
        early = isinstance(r, (ConnectionRefusedError, socket.gaierror, ssl.SSLCertVerificationError)) or "Tunnel connection failed" in str(r)
        raise ApiError("network", f"couldn't reach {u.hostname}: {r}", maybe_charged=not early, retry=early and not isinstance(r, ssl.SSLError)) from None
    except OSError as e:
        raise ApiError("network", f"connection to {u.hostname} was lost: {e}", maybe_charged=True) from None
    try:
        return code, json.loads(raw.decode("utf-8")) if raw else {}
    except (UnicodeDecodeError, ValueError):
        if code >= 400:
            return code, {}
        raise ApiError("parse", f"{u.hostname} sent a reply that isn't JSON", maybe_charged=True) from None
