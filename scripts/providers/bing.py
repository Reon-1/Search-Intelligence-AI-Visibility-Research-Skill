"""Bing Webmaster Tools with the person's own API key. Read-only and free."""
import datetime as dt, re, urllib.parse
import credentials as cr, web
from .base import Provider


class Bing(Provider):
    id, name, kind, evidence, paid = "bing", "Bing Webmaster Tools", "native", "measured", "free"
    env = ("BING_WEBMASTER_API_KEY",)
    setup = "connect a Bing Webmaster connector, set BING_WEBMASTER_API_KEY, or export the report"
    docs = "https://learn.microsoft.com/en-us/bingwebmaster/getting-access"
    capabilities = {"bing_performance": "working"}

    def queries(self, site, start, end, client=None):
        """Weekly rows added up per query. Bing gives no country split here, so the country is always 'all'."""
        f = cr.find(self.env, client)
        if not f:
            raise web.ApiError("auth", "BING_WEBMASTER_API_KEY isn't set")
        q = urllib.parse.urlencode({"siteUrl": site, "apikey": f["BING_WEBMASTER_API_KEY"]})
        code, j = web.call("GET", "https://ssl.bing.com/webmaster/api.svc/json/GetQueryStats?" + q, {"ssl.bing.com"}, timeout=60)
        if code >= 400 or "d" not in j:
            raise web.ApiError("auth" if code in (400, 401, 403) else "server", f"Bing answered with HTTP {code}. Check the key and the exact site address")
        t, days = {}, []
        for r in j["d"] or []:
            m = re.search(r"-?\d+", r["Date"])
            day = (dt.datetime(1970, 1, 1) + dt.timedelta(milliseconds=int(m[0]))).date().isoformat()
            if not start <= day <= end:
                continue
            days.append(day)
            x = t.setdefault(r["Query"], [0, 0, 0.0])
            x[0] += r["Clicks"]; x[1] += r["Impressions"]; x[2] += r["Impressions"] * r["AvgImpressionPosition"]
        return [{"query": k, "clicks": c, "impressions": i, "position": round(p / i, 1) if i else None} for k, (c, i, p) in t.items()], sorted(set(days))


PROVIDER = Bing()
