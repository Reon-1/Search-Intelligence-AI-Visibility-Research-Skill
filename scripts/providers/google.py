"""Search Console and Google Analytics 4 through Google's own sign-in. Both are read-only and free.

Google doesn't accept a plain API key for private data. This uses Application Default Credentials: a service
account file named in GOOGLE_APPLICATION_CREDENTIALS, or 'gcloud auth application-default login'.
The optional 'google-auth' package is needed. Without it, use a connector or an export."""
import os, urllib.parse
import credentials as cr, web
from .base import Provider

GSC, GA = "https://www.googleapis.com/auth/webmasters.readonly", "https://www.googleapis.com/auth/analytics.readonly"
HOSTS = {"www.googleapis.com", "analyticsdata.googleapis.com"}


def key_file(client):
    p = cr.text("GOOGLE_APPLICATION_CREDENTIALS", client)
    return p if p and os.path.isfile(p) else None


def token(scope, client=None):
    try:
        import google.auth
        from google.auth.transport.requests import Request
    except ImportError:
        raise web.ApiError("auth", "the optional package google-auth isn't installed. Run: pip install google-auth requests") from None
    try:
        f = key_file(client)
        c = google.auth.load_credentials_from_file(f, scopes=[scope])[0] if f else google.auth.default(scopes=[scope])[0]
        c.refresh(Request())
    except Exception as e:
        raise web.ApiError("auth", f"Google sign-in failed ({type(e).__name__}). Check the credentials file and its access") from None
    cr.remember(c.token)
    return c.token


def call(method, url, scope, body=None, client=None):
    code, j = web.call(method, url, HOSTS, {"Authorization": "Bearer " + token(scope, client)}, body, 60)
    if code in (401, 403):
        raise web.ApiError("auth", "Google refused access. Check that this account can see the property, and that the API is enabled")
    if code == 429:
        raise web.ApiError("limit", "Google's request limit was reached. Try again later")
    if code >= 400:
        raise web.ApiError("server" if code >= 500 else "invalid", f"Google answered with HTTP {code}: {str((j.get('error') or {}).get('message', ''))[:200]}")
    return j


class Google(Provider):
    kind, paid = "native", "free"

    def status(self, client=None, connected=()):
        if self.id in connected:
            return "ready", "connected in this session"
        import importlib.util
        home = os.path.expanduser("~/.config/gcloud/application_default_credentials.json")
        if not (key_file(client) or os.path.isfile(home)):
            return "needs_connection", self.setup
        try:
            ok = importlib.util.find_spec("google.auth") is not None
        except ModuleNotFoundError:
            ok = False
        return ("ready", "Google credentials found, not tested yet") if ok else ("needs_credentials", "install the optional package google-auth")


class SearchConsole(Google):
    id, name, evidence = "gsc", "Google Search Console", "measured"
    setup = "connect a Search Console connector, set GOOGLE_APPLICATION_CREDENTIALS, or export the report"
    docs = "https://developers.google.com/webmaster-tools/v1/searchanalytics/query"
    capabilities = {k: "working" for k in ("google_performance", "keyword_ideas", "questions", "seasonality")}
    capabilities["technical"] = "planned: URL inspection results. Use the Search Console website for now"

    def sites(self, client=None):
        return [(s["siteUrl"], s.get("permissionLevel", "")) for s in call("GET", "https://www.googleapis.com/webmasters/v3/sites", GSC, client=client).get("siteEntry", [])]

    def rows(self, prop, start, end, dims, country=None, client=None, cap=50000):
        url = f"https://www.googleapis.com/webmasters/v3/sites/{urllib.parse.quote(prop, safe='')}/searchAnalytics/query"
        out = []
        while len(out) < cap:
            body = {"startDate": start, "endDate": end, "dimensions": dims, "rowLimit": 25000, "startRow": len(out), "dataState": "final"}
            if country and country != "all":
                body["dimensionFilterGroups"] = [{"filters": [{"dimension": "country", "operator": "equals", "expression": country}]}]
            r = call("POST", url, GSC, body, client).get("rows", [])
            out += r
            if len(r) < 25000:
                break
        return out


class Analytics(Google):
    id, name, evidence = "ga4", "Google Analytics 4", "measured"
    setup = "connect an Analytics connector, set GOOGLE_APPLICATION_CREDENTIALS and GA4_PROPERTY_ID, or export the report"
    docs = "https://developers.google.com/analytics/devguides/reporting/data/v1/rest/v1beta/properties/runReport"
    capabilities = {"behaviour": "working"}

    def landing_pages(self, prop, start, end, client=None, limit=1000):
        prop = str(prop).replace("properties/", "")
        if not prop.isdigit():
            raise web.ApiError("invalid", "GA4_PROPERTY_ID is the number of the property, not the G- measurement ID")
        j = call("POST", f"https://analyticsdata.googleapis.com/v1beta/properties/{prop}:runReport", GA, {
            "dateRanges": [{"startDate": start, "endDate": end}], "dimensions": [{"name": "landingPage"}],
            "metrics": [{"name": n} for n in ("sessions", "engagedSessions", "keyEvents")], "limit": str(limit),
            "dimensionFilter": {"filter": {"fieldName": "sessionDefaultChannelGroup", "stringFilter": {"value": "Organic Search"}}}}, client)
        # Anything after ? can hold personal details, so it is dropped.
        t = {}
        for r in j.get("rows", []):
            v = [float(x["value"]) for x in r["metricValues"]]
            k = r["dimensionValues"][0]["value"].split("?")[0]
            t[k] = [a + b for a, b in zip(t.get(k, [0, 0, 0]), v)]
        return [{"page": k, "sessions": v[0], "engaged_sessions": v[1], "key_events": v[2]} for k, v in t.items()]


PROVIDERS = [SearchConsole(), Analytics()]
