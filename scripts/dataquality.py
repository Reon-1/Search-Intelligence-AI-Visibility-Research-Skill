#!/usr/bin/env python3
"""Finds data problems that quietly spoil conclusions: the wrong Search Console property, gaps, short or old data.
  dataquality.py <run_dir>       Also shown in the workbook and by quality control."""
import argparse
from pathlib import Path
from silib import *


def found(check, severity, finding, action):
    return {"check": check, "severity": severity, "finding": finding, "action": action}


def split(u):
    """(scheme, host with www) of an address or property."""
    m = re.match(r"^(https?)://([^/:]+)", str(u or "").strip().lower())
    return (m[1], m[2]) if m else (None, None)


def check_property(website, prop, where="Search Console"):
    """Compare a property with the live address. A property that covers only http:// or only the other host sees little or nothing."""
    ws, wh = split(website)
    if str(prop).startswith("sc-domain:"):
        d = prop[10:].lower()
        return [] if site_host(website) == d or site_host(website).endswith("." + d) else [found("Property", "high", f"The {where} property {prop} is for another domain than {website}.", "Export from the right property.")]
    ps, ph = split(prop)
    if not ph:
        return [found("Property", "medium", f"“{prop}” isn't a full property address.", "Copy it exactly as Search Console shows it.")]
    out = []
    if site_host(prop) != site_host(website):
        return [found("Property", "high", f"The property {prop} is for another site than {website}.", "Export from the right property.")]
    if ws and ps != ws:
        out.append(found("Property", "high", f"The property is {ps}://, but the live site is {ws}://. Its figures miss almost everything.", f"Use the {ws}:// property or the domain property."))
    if wh and ph != wh:
        out.append(found("Property", "high", f"The property is for {ph}, but the live site is {wh}.", f"Use the {wh} property or the domain property."))
    path = re.sub(r"^https?://[^/]+", "", str(prop)).strip("/")
    if path:
        out.append(found("Property", "medium", f"The property covers only /{path}/, not the whole site.", "Say so in the limits, or use the domain property."))
    return out


def best_property(website, sites):
    """The best of [(property, permission)], and what is wrong with it. Owners often verify the wrong one first."""
    def rank(x):
        bad = check_property(website, x[0])
        return (sum({"high": 100, "medium": 1}[b["severity"]] for b in bad), not x[0].startswith("sc-domain:"))
    usable = sorted((s for s in sites if s[1] != "siteUnverifiedUser"), key=rank)
    return (usable[0][0], check_property(website, usable[0][0])) if usable else (None, [found("Property", "high", "This account has no verified Search Console property.", "Ask the owner for access.")])


def check_series(ds, sid):
    s, out = ds.series(sid), []
    if s["kind"] != "measured":
        return out
    site, name = ds.meta.get("website"), f"{sid}:"
    if s.get("property") and s["source"] == "gsc":
        out += check_property(site, s["property"])
    ws, wh = split(site)
    urls = [r.get("page") or r["key"] for r in s["rows"] if s["dimension"] in ("page", "query_page", "page_date")]
    urls = [u for u in urls if str(u).startswith("http")]
    if urls and wh:
        for label, wrong in (("http:// addresses, but the live site uses https://", [u for u in urls if ws == "https" and split(u)[0] == "http"]), (f"addresses on another host than {wh}", [u for u in urls if split(u)[1] != wh])):
            if len(wrong) > len(urls) / 2: out.append(found("Property", "high", f"{name} {len(wrong)} of {len(urls)} rows are {label}.", "The export probably comes from the wrong property. Check it before using these figures."))
            elif wrong: out.append(found("Property", "medium", f"{name} {len(wrong)} of {len(urls)} rows are {label}.", "Check redirects and canonicals for those pages."))
    n = days(s)
    if s["dimension"] == "date":
        have = {r["key"] for r in s["rows"]}
        gone = [str(date(s["start"]) + dt.timedelta(i)) for i in range(n) if str(date(s["start"]) + dt.timedelta(i)) not in have]
        if gone: out.append(found("Coverage", "high" if len(gone) > n / 4 else "medium", f"{name} {len(gone)} of {n} days have no data (first: {gone[0]}).", "Find out whether tracking started later, or the export was cut. Don't call it a drop."))
        v = [x.get("impressions") or 0 for x in sorted(s["rows"], key=lambda x: x["key"])]
        if len(v) >= 10:
            usual = sum(v[3:]) / len(v[3:]) * 3
            if usual >= 100 and sum(v[:3]) < usual * .1: out.append(found("Coverage", "medium", f"{name} the first days are almost empty.", "The property may have been added during this period. Start the period later."))
    if n < 28: out.append(found("Coverage", "medium", f"{name} only {n} days.", "Treat it as a starting point, not a trend."))
    made = date(ds.meta.get("created") or dt.date.today())
    if s["source"] == "gsc" and 0 <= (made - date(s["end"])).days < 3: out.append(found("Coverage", "medium", f"{name} ends {s['end']}, and Google's last two or three days are incomplete.", "End the period three days earlier."))
    if (made - date(s["end"])).days > 45 and sid == ds.primary: out.append(found("Age", "medium", f"{name} ends {s['end']}, more than 45 days before this run.", "Refresh it."))
    if len(s["rows"]) in (1000, 5000, 25000, 50000): out.append(found("Coverage", "medium", f"{name} has exactly {len(s['rows']):,} rows, which is a usual export limit.", "The export may be cut off. Page through the rest."))
    return out


def check_all(ds):
    out = [x for sid in ds.d["series"] for x in check_series(ds, sid)]
    if ds.primary:
        tot, named = ds.property_total(), ds.total(ds.primary, "impressions")
        if tot: out.append(found("Coverage", "info" if named / tot >= .5 else "medium", f"Named searches explain {named / tot * 100:.0f}% of the site total. Google hides rare searches.", "Read keyword figures as a sample."))
        else: out.append(found("Coverage", "info", "No site total covers the main period.", "Import a series by date to show how much the named searches explain."))
    made = date(ds.meta.get("created") or dt.date.today())
    for s in ds.d["sources"]:
        age = (made - date(s["retrieved"][:10])).days
        if s.get("fresh_days") and age > s["fresh_days"]: out.append(found("Age", "medium", f"{source_name(s['provider'])}, {s['endpoint']}: {age} days old.", "Refresh it if a decision rests on it."))
        for x in s.get("limits") or []: out.append(found("Provider limit", "info", f"{source_name(s['provider'])}, {s['endpoint']}: {x}", "Keep in mind when reading these rows."))
    order = {"high": 0, "medium": 1, "info": 2}
    return sorted([dict(t) for t in dict.fromkeys(tuple(x.items()) for x in out)], key=lambda x: order[x["severity"]])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run"); a = ap.parse_args()
    r = check_all(Dataset(Path(a.run) / "dataset.json"))
    for x in r: print(f"{x['severity'].upper():7}{x['check']}: {x['finding']} {x['action']}")
    print(f"{sum(x['severity'] == 'high' for x in r)} serious, {sum(x['severity'] == 'medium' for x in r)} to look at")
