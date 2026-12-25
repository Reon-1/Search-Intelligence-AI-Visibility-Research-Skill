#!/usr/bin/env python3
"""Read-only check of whether approved changes are live. It only reads public pages.
  check_live.py <run_dir> [--html-dir DIR]     DIR holds saved pages named like repairs.html, for sites that block scripts
Writes live_check.json. It never marks anything live by itself."""
import argparse, html, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from silib import *


def plain(h):
    h = re.sub(r"(?is)<(script|style|noscript)\b.*?</\1>", " ", h)
    return norm(html.unescape(re.sub(r"(?s)<[^>]+>", " ", h)).replace("’", "'"))


def strip_md(t):
    return norm(re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t).replace("**", "").replace("’", "'"))


def squash(t):
    return re.sub(r"\s+", "", t)


def tag(h, pat):
    m = re.search(pat, h, re.I | re.S)
    return norm(html.unescape(re.sub(r"<[^>]+>", " ", m.group(1))).replace("’", "'")) if m else ""


def meta_desc(h):
    for m in re.findall(r"<meta\b[^>]*>", h, re.I):
        if re.search(r"name\s*=\s*[\"']description[\"']", m, re.I):
            c = re.search(r"content\s*=\s*(\"([^\"]*)\"|'([^']*)')", m, re.I)
            return norm(html.unescape(c[2] or c[3] or "").replace("’", "'")) if c else ""
    return ""


def same_site(a, b):
    """The same address, with or without www."""
    n = lambda h: re.sub(r"^www\.", "", (h or "").lower())
    return bool(a) and n(a) == n(b)


class StayOnSite(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only within the client's own website, so a page can't send the checker anywhere else."""
    def __init__(self, host): self.host = host
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urllib.parse.urlparse(newurl)
        if u.scheme not in ("http", "https") or u.port not in (None, 80, 443) or not same_site(u.hostname, self.host): raise DataError(f"the page redirects to another site: {u.hostname}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run"); ap.add_argument("--html-dir")
    a = ap.parse_args()
    run = Path(a.run).resolve()
    ds = Dataset(run / "dataset.json")
    site = ds.meta["website"].rstrip("/") + "/"
    host = urllib.parse.urlparse(site).hostname

    def get(path):
        if a.html_dir:
            f = Path(a.html_dir) / ((path.strip("/").replace("/", "_") or "index") + ".html")
            return f.read_text(encoding="utf-8") if f.exists() else None
        u = urllib.parse.urljoin(site, path)
        if urllib.parse.urlparse(u).hostname != host or not u.startswith(("http://", "https://")):
            raise DataError(f"{u} is not on the client's website")
        time.sleep(1)
        with urllib.request.build_opener(StayOnSite(host)).open(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (compatible; read-only page check)"}), timeout=30) as r:
            return r.read(5_000_000).decode(r.headers.get_content_charset() or "utf-8", "replace")

    out = []
    for c in ds.d["content"]:
        c = ds.resolved(c)
        res = {"opportunity": c["opportunity"], "url": c["url"], "checks": []}
        add = lambda n, ok, d="": res["checks"].append({"check": n, "result": ok, "detail": d})
        try:
            h = get(c["url"])
        except (urllib.error.URLError, OSError, DataError) as e:
            h = None; add("page opens", "UNVERIFIED", str(e)[:120])
        if h:
            t = squash(plain(h))
            add("title", "LIVE" if tag(h, r"<title[^>]*>(.*?)</title>") == strip_md(c["title"]) else "NOT LIVE", tag(h, r"<title[^>]*>(.*?)</title>"))
            add("meta description", "LIVE" if meta_desc(h) == strip_md(c["meta_description"]) else "NOT LIVE", meta_desc(h))
            add("H1", "LIVE" if tag(h, r"<h1[^>]*>(.*?)</h1>") == strip_md(c["h1"]) else "NOT LIVE", tag(h, r"<h1[^>]*>(.*?)</h1>"))
            want = []
            for b in c["blocks"]:
                if b["type"] == "table": want += [x for r in b["rows"] for x in r]
                elif b["type"] != "note": want += b.get("items") or [b.get("text", "")]
            want = [x for x in map(strip_md, map(str, want)) if len(x) > 3]
            miss = [x for x in want if squash(x) not in t]
            add("page copy", "LIVE" if not miss else "PARTLY LIVE" if len(miss) < len(want) else "NOT LIVE", f"{len(want) - len(miss)} of {len(want)} passages found" + (f"; first missing: {miss[0][:80]}" if miss else ""))
            if re.search(r"<meta[^>]+name=[\"']robots[\"'][^>]+noindex", h, re.I): add("can be indexed", "NOT LIVE", "the page says noindex")
        elif not res["checks"]:
            add("page opens", "UNVERIFIED", "no saved copy was given")
        for l in c.get("incoming_links", []):
            try:
                s = get(l["page"])
                hrefs = [urllib.parse.urlparse(urllib.parse.urljoin(site, x)) for x in re.findall(r"href=[\"']([^\"'#]+)", s or "", re.I)]
                ok = any(same_site(x.hostname, host) and x.path.rstrip("/") == urllib.parse.urlparse(c["url"]).path.rstrip("/") for x in hrefs)
                add(f"link from {l['page']}", "UNVERIFIED" if s is None else "LIVE" if ok else "NOT LIVE")
            except (urllib.error.URLError, OSError, DataError) as e:
                add(f"link from {l['page']}", "UNVERIFIED", str(e)[:120])
        main = [x["result"] for x in res["checks"] if not x["check"].startswith("link from")]
        res["overall"] = "UNVERIFIED" if "UNVERIFIED" in main else "LIVE" if set(main) == {"LIVE"} else "NOT LIVE" if set(main) == {"NOT LIVE"} else "PARTLY LIVE"
        out.append(res)
        print(f"{res['opportunity']} {res['url']}: {res['overall']}")
        for x in res["checks"]: print(f"   {x['result']:12} {x['check']}  {x['detail'][:110]}")
    save_json(run / "live_check.json", {"when": dt.datetime.now().isoformat(timespec="seconds"), "method": "saved pages" if a.html_dir else "live request", "pages": out})
