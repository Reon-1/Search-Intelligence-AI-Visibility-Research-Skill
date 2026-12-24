"""Shared library. Every report and every check reads figures through this file,
so a number has one definition no matter where it is shown."""
import datetime as dt, hashlib, json, os, re, sys
from pathlib import Path

NON_PUBLIC_PRICING = {"never", "on_request"}
MODES = ("full", "refresh", "content", "verify", "review")
TOKEN = re.compile(r"\{\{([^{}]+)\}\}")
CURRENCY = re.compile(r"(?:[$€£¥₹]\s?\d|\b(?:USD|EUR|GBP|CAD|AUD|INR|MXN)\s?\d|\d\s?(?:€|USD|EUR|GBP|dollars|euros|pounds)\b)", re.I)
SECRET = re.compile(r"(?:sk-[A-Za-z0-9_-]{16,}|AIza[0-9A-Za-z_-]{30,}|gh[pousr]_[A-Za-z0-9]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:api[_-]?key|client[_-]?secret|password|access[_-]?token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-/.+]{12,})", re.I)


def die(msg, code=2):
    print("ERROR: " + msg, file=sys.stderr)
    sys.exit(code)


def load_yaml(path):
    try:
        import yaml
    except ImportError:
        die("PyYAML is missing. Install it with: pip install pyyaml")
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save_json(path, obj):
    """Write through a temporary file, so an interrupted save can't destroy the dataset."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    t = p.with_name(p.name + ".tmp")
    t.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(t, p)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def slugify(s):
    import unicodedata
    raw = str(s)
    s = re.sub(r"[^A-Za-z0-9]+", "_", unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode()).strip("_")
    return s or "Client_" + hashlib.sha256(raw.encode()).hexdigest()[:6]   # names in other scripts stay distinct


def date(s):
    return dt.date.fromisoformat(str(s)[:10])


def days(series):
    return (date(series["end"]) - date(series["start"])).days + 1


def norm(k):
    return re.sub(r"\s+", " ", str(k)).strip().lower()


def get_path(d, dotted, default=None):
    for part in dotted.split("."):
        if not isinstance(d, dict) or part not in d:
            return default
        d = d[part]
    return d


class DataError(Exception):
    pass


class Dataset:
    """Loads dataset.json and answers every question about its numbers."""

    def __init__(self, path):
        self.path = Path(path)
        self.d = load_json(path)
        for k in ("keywords", "questions", "ai_tests", "competitors", "facts", "known_issues",
                  "opportunities", "content", "approvals", "client_questions", "changes", "gaps", "limitations"):
            self.d.setdefault(k, [])
        self.d.setdefault("series", {})
        self.meta = self.d.setdefault("meta", {})
        self._ix = {}

    # ---- measured series -------------------------------------------------
    def series(self, sid):
        if sid not in self.d["series"]:
            raise DataError(f"unknown data series '{sid}'")
        return self.d["series"][sid]

    @property
    def primary(self):
        return self.meta.get("primary_series")

    @property
    def previous(self):
        return self.meta.get("previous_series")

    def row(self, sid, key):
        if sid not in self._ix:
            self._ix[sid] = {norm(r["key"]): r for r in self.series(sid)["rows"]}
        return self._ix[sid].get(norm(key))

    def total(self, sid, metric):
        rows = self.series(sid)["rows"]
        if metric == "rows":
            return len(rows)
        imp = sum(r.get("impressions") or 0 for r in rows)
        clk = sum(r.get("clicks") or 0 for r in rows)
        if metric == "impressions":
            return imp
        if metric == "clicks":
            return clk
        if metric == "ctr":
            return clk / imp if imp else 0
        if metric == "position":
            return sum((r.get("impressions") or 0) * (r.get("position") or 0) for r in rows) / imp if imp else None
        raise DataError(f"no total for metric '{metric}'")

    def value(self, sid, key, metric):
        if key == "*":
            return self.total(sid, metric)
        r = self.row(sid, key)
        if r is None:
            raise DataError(f"'{key}' is not in series '{sid}'")
        if metric == "ctr":
            return (r.get("clicks") or 0) / r["impressions"] if r.get("impressions") else 0
        if r.get(metric) is None:
            raise DataError(f"series '{sid}' has no '{metric}' for '{key}'")
        return r[metric]

    # ---- keywords --------------------------------------------------------
    def keyword_rows(self):
        """Keywords joined to the primary per-query series, largest first."""
        out = []
        for k in self.d["keywords"]:
            r = self.row(self.primary, k["query"]) if self.primary else None
            out.append({**k, "clicks": (r or {}).get("clicks"), "impressions": (r or {}).get("impressions"),
                        "position": (r or {}).get("position")})
        return sorted(out, key=lambda x: (-(x["impressions"] or 0), x["query"]))

    def topics(self):
        t = {}
        for k in self.keyword_rows():
            if k.get("impressions") and k.get("class", "non-brand") == "non-brand":
                t[k.get("topic") or "Other"] = t.get(k.get("topic") or "Other", 0) + k["impressions"]
        return sorted(t.items(), key=lambda x: -x[1])

    def newness(self, query):
        """confirmed_new | not_new | unconfirmed, checked against every comparable earlier period loaded."""
        if not self.primary:
            return "unconfirmed"
        a = self.series(self.primary)
        early = [k for k, b in self.d["series"].items() if b["dimension"] == "query" and b["kind"] == "measured" and b["country"] == a["country"]
                 and b["source"] == a["source"] and date(b["end"]) < date(a["start"])]
        if not early:
            return "unconfirmed"
        return "not_new" if any(((self.row(k, query) or {}).get("impressions") or 0) > 0 for k in early) else "confirmed_new"

    def property_total(self, metric="impressions"):
        """Sitewide total for the primary period: from a date or total series, never from queries."""
        if not self.primary:
            return None
        p = self.series(self.primary)
        for sid, s in self.d["series"].items():
            if s["dimension"] in ("date", "total") and all(s.get(k) == p.get(k) for k in ("source", "country", "start", "end")):
                return self.total(sid, metric)
        return None

    # ---- AI answers ------------------------------------------------------
    def ai(self, platform=None):
        t = [x for x in self.d["ai_tests"] if platform in (None, "*", x["platform"])]
        done = [x for x in t if x.get("status") == "tested"]
        cl = lambda x, typ: any(r.get("type") == typ and r.get("owner") == "client" for r in x.get("results", []))
        return {"planned": len(t), "tested": len(done), "not_tested": len(t) - len(done),
                "cited": sum(cl(x, "citation") for x in done),
                "listed": sum(cl(x, "search_result") for x in done),
                "mentioned": sum(bool(x.get("brand_mentioned")) for x in done),
                "recommended": sum(bool(x.get("brand_recommended")) for x in done),
                "citations": sum(r.get("type") == "citation" for x in done for r in x.get("results", [])),
                "search_results": sum(r.get("type") == "search_result" for x in done for r in x.get("results", []))}

    def ai_platforms(self):
        return list(dict.fromkeys(x["platform"] for x in self.d["ai_tests"]))

    # ---- text tokens -----------------------------------------------------
    def resolve(self, text):
        """{{series|key|metric}}, {{topic|name|impressions}}, {{ai|platform or *|count}}, {{total|impressions}}"""
        def sub(m):
            p = [x.strip() for x in m.group(1).split("|")]
            try:
                if p[0] == "ai":
                    return fmt(self.ai(p[1])[p[2]], "impressions")
                if p[0] == "topic":
                    return fmt(dict(self.topics())[p[1]], "impressions")
                if p[0] == "total":
                    v = self.property_total(p[1])
                    if v is None:
                        raise DataError("no date or total series covers the primary period")
                    return fmt(v, p[1])
                return fmt(self.value(p[0], p[1], p[2]), p[2])
            except (KeyError, IndexError):
                raise DataError(f"cannot resolve token {m.group(0)}")
        return TOKEN.sub(sub, str(text))

    def resolved(self, obj):
        if isinstance(obj, str):
            return self.resolve(obj)
        if isinstance(obj, list):
            return [self.resolved(x) for x in obj]
        if isinstance(obj, dict):
            return {k: self.resolved(v) for k, v in obj.items()}
        return obj

    def headline(self):
        """The big numbers, as (value, label). Workbook, Word and PDF all show these strings."""
        out = []
        if self.primary:
            p = self.series(self.primary)
            tot, clk = self.property_total("impressions"), self.property_total("clicks")
            q = "" if tot is not None else " (named queries only)"
            out.append((fmt(self.total(self.primary, "impressions") if tot is None else tot, "impressions"),
                        f"times shown in {source_name(p['source'])}, {country_name(p['country'])}{q}"))
            out.append((fmt(self.total(self.primary, "clicks") if clk is None else clk, "clicks"), "clicks from those searches"))
        a = self.ai()
        if a["tested"]:
            out.append((f"{a['cited']} of {a['tested']}", "tested AI answers that cited the site"))
        elif a["planned"]:
            out.append(("Not tested", "AI answers"))
        out.append((str(len(self.d["opportunities"])), "growth opportunities selected"))
        return out


def fmt(v, metric):
    if v is None:
        return "–"
    if metric == "position":
        return f"{v:.1f}"
    if metric in ("ctr", "share"):
        return f"{v * 100:.1f}%"
    if isinstance(v, (int, float)):
        return f"{v:,.0f}" if float(v).is_integer() else f"{v:,.2f}"
    return str(v)


def source_name(s):
    return {"gsc": "Google Search", "bing": "Bing", "ubersuggest": "Ubersuggest"}.get(s, s)


def country_name(c):
    return "all countries" if c in ("all", None) else str(c).upper()


def period(s):
    return f"{s['start']} to {s['end']}"


# ---- profile and restrictions -------------------------------------------
REQUIRED = ["business.name", "business.website", "business.industry", "business.model", "locations.primary_market",
            "offerings", "audience", "languages", "conversion_goals", "pricing.policy", "regulatory.regulated",
            "spending.additional_limit"]


def load_profile(path):
    p = load_yaml(path)
    missing = [k for k in REQUIRED if get_path(p, k) in (None, "", [], {}) or "FILL_IN" in str(get_path(p, k))]
    return p, missing


def client_texts(ds):
    """(place, text, is_page_copy) for each piece of prose that ends up in a deliverable."""
    def walk(o, place, copy):
        if isinstance(o, str):
            yield place, o, copy
        elif isinstance(o, list):
            for i, x in enumerate(o):
                yield from walk(x, f"{place}[{i}]", copy)
        elif isinstance(o, dict):
            for k, v in o.items():
                yield from walk(v, f"{place}.{k}", copy or k in ("blocks", "title", "meta_description", "h1") and place.startswith("content"))
    for part in ("meta", "questions", "facts", "opportunities", "content", "approvals", "client_questions", "changes", "gaps", "limitations"):
        yield from walk(ds.d.get(part), part, False)


def restriction_hits(profile, text, is_copy):
    hits = []
    if is_copy and get_path(profile, "pricing.policy") in NON_PUBLIC_PRICING and CURRENCY.search(text):
        hits.append(f"shows a price, but the pricing policy is '{get_path(profile, 'pricing.policy')}'")
    if get_path(profile, "pricing.policy") in NON_PUBLIC_PRICING and re.search(
            r"\b(?:add|show|publish|display|list|include)\b[^.]{0,30}\b(?:prices|pricing|price list|price calculator|rates)\b", text, re.I) \
            and not re.search(r"\b(?:not|no|never|don.t|without)\b", text, re.I):
        hits.append("recommends publishing prices against the pricing policy")
    for r in profile.get("restrictions") or []:
        if r.get("scope", "all") == "page_copy" and not is_copy:
            continue
        for pat in r.get("forbid") or []:
            if re.search(pat, text, re.I):
                hits.append(f"breaks the restriction “{r['rule']}” (matched “{re.search(pat, text, re.I).group(0)}”)")
    return hits
