#!/usr/bin/env python3
"""Quality control.  qc.py dataset|deliverables|all <run_dir>
FAIL stops a release. WARN needs a human look. Exit code 1 if anything failed."""
import argparse, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path
from silib import *

FAILS, WARNS = [], []
fail, warn = FAILS.append, WARNS.append
TYPED = re.compile(r"(?<![\w{|])\d[\d,.]*\s+(?:\w+\s+)?(?:impressions|clicks|times shown)\b|\bposition(?:s)?\s+(?:of\s+)?\d+(?:\.\d+)?", re.I)
GUARANTEE = re.compile(r"\bguarantee[sd]?\b[^.]{0,40}\b(?:rank|ranking|traffic|leads|citation|approval|savings|results|first page|indexing)|\brank(?:s|ed|ing)? (?:#|number )1 guaranteed|\bwill (?:definitely )?rank (?:#|number )?1\b", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+\w")
COMPARE = ("source", "country")


def check_dataset(run):
    ds = Dataset(run / "dataset.json")
    client = run.parent.parent
    profile, missing = load_profile(client / "profile.yaml")
    for m in missing:
        fail(f"profile: '{m}' is missing. Restrictions can't be checked without a complete profile")
    today = dt.date.today()

    # Series
    for sid, s in ds.d["series"].items():
        gone = [k for k in ("source", "kind", "dimension", "country", "start", "end", "rows") if k not in s]
        if gone:
            fail(f"series {sid}: no {', '.join(gone)}"); continue
        if date(s["end"]) < date(s["start"]) or date(s["end"]) > today:
            fail(f"series {sid}: impossible dates {period(s)}")
        seen = set()
        for r in s["rows"]:
            k = (norm(r["key"]), norm(r.get("page", "")), r.get("date"))
            if k in seen: fail(f"series {sid}: '{r['key']}' appears twice")
            seen.add(k)
            if s["kind"] == "measured" and (r.get("clicks") or 0) > (r.get("impressions") or 0): fail(f"series {sid}: '{r['key']}' has more clicks than impressions")
            if r.get("impressions") and r.get("position") is not None and r["position"] < 1: fail(f"series {sid}: '{r['key']}' has a position below 1")
            if s["kind"] == "estimate" and ("impressions" in r or "clicks" in r and s["source"] in ("gsc", "bing")): fail(f"series {sid}: estimates and measured figures are mixed in '{r['key']}'")
            if s["kind"] == "measured" and "volume" in r: fail(f"series {sid}: '{r['key']}' holds an estimated volume inside measured data")
        if s["dimension"] in ("date", "page_date"):
            for r in s["rows"]:
                x = r["key"] if s["dimension"] == "date" else r["date"]
                if not s["start"] <= x <= s["end"]: fail(f"series {sid}: {x} is outside {period(s)}"); break

    # Primary and previous period
    for role in ("primary_series", "previous_series"):
        if ds.meta.get(role) and ds.meta[role] not in ds.d["series"]: fail(f"meta.{role} points to a series that doesn't exist"); return ds, profile
    if not ds.primary:
        if not ds.d["limitations"]: fail("there is no primary search data and no limitation explains why")
    else:
        p = ds.series(ds.primary)
        if p["dimension"] != "query" or p["kind"] != "measured": fail("the primary series must be a measured per-query export")
        tot, named = ds.property_total(), ds.total(ds.primary, "impressions")
        if tot is None: warn("no date or total series covers the primary period, so query totals can't be checked against the site total")
        elif named > tot: fail(f"named queries add up to {named:,}, above the site total of {tot:,}. The usual cause is adding up a query-by-page export")
        for sid, s in ds.d["series"].items():
            if s["dimension"] != "query_page" or any(s[k] != p[k] for k in ("source", "country", "start", "end")): continue
            sums, pages = {}, {}
            for r in s["rows"]:
                k = norm(r["key"]); sums[k] = sums.get(k, 0) + (r.get("impressions") or 0); pages[k] = pages.get(k, 0) + 1
            multi = [k for k in sums if pages[k] > 1 and ds.row(ds.primary, k)]
            if len(multi) >= 3 and all(sums[k] == ds.row(ds.primary, k).get("impressions") for k in multi): warn(f"every query with several pages equals the page-by-page sum in {sid}. Confirm the primary export is per query")
        if ds.previous:
            q = ds.series(ds.previous)
            for k in COMPARE:
                if p[k] != q[k]: fail(f"the current and previous periods use a different {k} ({p[k]} and {q[k]})")
            if date(q["end"]) >= date(p["start"]): fail("the current and previous periods overlap")
            if days(p) != days(q): warn(f"the periods differ in length ({days(p)} and {days(q)} days). Don't compare their totals")

    # Keywords
    seen = set()
    for k in ds.d["keywords"]:
        n = norm(k["query"])
        if n in seen: fail(f"keyword '{k['query']}' is listed twice")
        seen.add(n)
        if k.get("class", "non-brand") not in ("non-brand", "brand", "competitor"): fail(f"keyword '{k['query']}': class must be non-brand, brand or competitor")
        if not any(any(norm(r["key"]) == n for r in s["rows"]) for s in ds.d["series"].values() if s["dimension"] == "query"): fail(f"keyword '{k['query']}' is in no data series. Where did it come from?")
        if k.get("claimed_new") and ds.newness(k["query"]) != "confirmed_new": fail(f"keyword '{k['query']}' is called new, but the earlier data says: {ds.newness(k['query'])}")
        brand = [norm(b) for b in get_path(profile, "business.brand_terms", []) or []]
        if any(re.search(r"\b" + re.escape(b) + r"\b", n) for b in brand) and k.get("class", "non-brand") == "non-brand": fail(f"keyword '{k['query']}' has the brand name but is classed as non-brand")
        rivals = [norm(b) for b in get_path(profile, "business.competitor_terms", []) or []]
        if any(re.search(r"\b" + re.escape(b) + r"\b", n) for b in rivals) and k.get("class", "non-brand") == "non-brand": fail(f"keyword '{k['query']}' has a competitor's name but is classed as non-brand")

    # Opportunities and known issues
    opps, ids = ds.d["opportunities"], {o["id"] for o in ds.d["opportunities"]}
    if ds.meta["mode"] in ("full", "refresh") and len(opps) != 3 and not ds.meta.get("opportunity_count_reason"): fail(f"{len(opps)} opportunities chosen. Pick three, or explain why in meta.opportunity_count_reason")
    known = [norm(k["issue"]) for k in ds.d["known_issues"]] + [norm(x if isinstance(x, str) else x.get("issue", "")) for x in (profile.get("known_issues") or []) + (profile.get("previous_recommendations") or [])]
    for o in opps:
        gone = [k for k in ("title", "page", "why", "benefit", "now", "change", "evidence") if not o.get(k)]
        if gone: fail(f"{o['id']}: missing {', '.join(gone)}")
        for e in o.get("evidence") or []:
            try:
                if ds.row(e["series"], e["key"]) is None: fail(f"{o['id']}: evidence '{e['key']}' is not in {e['series']}")
            except DataError as x: fail(f"{o['id']}: {x}")
        w = set(re.findall(r"\w{4,}", norm(o.get("title", ""))))
        for k in known:
            kw = set(re.findall(r"\w{4,}", k))
            if w and kw and len(w & kw) / min(len(w), len(kw)) >= .75: warn(f"{o['id']} looks like something already on record: “{k[:70]}”. Keep known issues apart from new opportunities")
        im = o.get("implementation") or {}
        if im.get("status") in ("approved", "live") and not im.get("approved_by"): fail(f"{o['id']} is {im['status']} but nobody is recorded as approving it")
        if im.get("status") == "live" and not im.get("publish_date"): fail(f"{o['id']} is live but has no publish date")
        if im.get("publish_date") and date(im["publish_date"]) > today: fail(f"{o['id']}: the publish date is in the future")
    for i in ids - {c["opportunity"] for c in ds.d["content"]}:
        if ds.meta["mode"] in ("full", "content"): fail(f"{i} has no content draft")

    # AI answers
    for t in ds.d["ai_tests"]:
        if t.get("status") not in ("tested", "not_tested"): fail(f"AI test {t.get('id')}: status must be tested or not_tested")
        if t.get("status") == "tested" and not (t.get("date") and t.get("method")): fail(f"AI test {t.get('id')}: a real test needs a date and a method")
        if t.get("status") == "not_tested" and (t.get("results") or t.get("brand_mentioned") or t.get("brand_recommended")): fail(f"AI test {t.get('id')} was not tested but has results")
        for r in t.get("results", []):
            if r.get("type") not in ("citation", "search_result") or r.get("owner") not in ("client", "competitor", "other"): fail(f"AI test {t.get('id')}: label each source as citation or search_result, and its owner")

    # Facts
    regulated = bool(get_path(profile, "regulatory.regulated"))
    for x in ds.d["facts"]:
        if x.get("status") not in ("verified", "assumption", "conflict"): fail(f"fact {x['id']}: status must be verified, assumption or conflict")
        if x.get("status") == "verified" and not (str(x.get("source", "")).startswith("http") or x.get("source_type") == "client"): fail(f"fact {x['id']} is called verified without a source link")
        if x.get("status") == "verified" and x.get("source_type") not in ("primary", "client"): fail(f"fact {x['id']} is called verified, but its source isn't primary")
        if x.get("status") == "assumption" and x.get("used_in"): fail(f"fact {x['id']} is an assumption but is used in {x['used_in']}")
        if x.get("status") == "conflict" and not x.get("review_by"): fail(f"fact {x['id']}: sources conflict, so name who decides (review_by)")

    # Sources and research tables (added in 1.1)
    src = {x.get("id"): x for x in ds.d["sources"]}
    for x in ds.d["sources"]:
        gone = [k for k in ("id", "provider", "endpoint", "retrieved", "geography", "kind") if not x.get(k)]
        if gone: fail(f"source {x.get('id')}: no {', '.join(gone)}")
        if x.get("kind") not in KINDS: fail(f"source {x.get('id')}: kind must be one of {', '.join(KINDS)}")
        if x.get("sandbox") or "sandbox" in json.dumps(x).lower(): fail(f"source {x.get('id')}: sandbox data is made up and can't be used in research")
        if x.get("provider") in ("ubersuggest", "dataforseo") and x.get("kind") == "measured": fail(f"source {x.get('id')}: {source_name(x['provider'])} figures are estimates or observations, never measured results")
    for sec, rows in ds.research.items():
        if sec not in SECTIONS: warn(f"research.{sec} isn't a known table, so no report shows it"); continue
        orphan = sum(r.get("src") not in src for r in rows)
        if orphan: fail(f"research.{sec}: {orphan} rows don't say which source they came from")
        if any(not r.get(SECTIONS[sec]) for r in rows): fail(f"research.{sec}: every row needs '{SECTIONS[sec]}'")
        if sec == "behaviour" and any(src.get(r.get("src"), {}).get("kind") == "estimate" for r in rows): fail("research.behaviour mixes estimates with measured visits")
    for o in ds.d["keyword_opportunities"]:
        if not o.get("why_selected") or not o.get("action"): fail(f"keyword opportunity '{o.get('query')}' doesn't say why it was chosen or what to do")
        if o.get("blocked") and any(norm(o["query"]) == norm(e.get("key")) for z in opps for e in z.get("evidence") or []): warn(f"'{o['query']}' is behind an opportunity, but its page has a technical problem to fix first")
    from dataquality import check_all
    for x in check_all(ds):
        if x["severity"] == "high": warn(f"data quality: {x['finding']} {x['action']}")

    # Content
    for c in ds.d["content"]:
        w = f"content {c['opportunity']}"
        if c["opportunity"] not in ids: fail(f"{w}: no such opportunity")
        gone = [k for k in ("url", "title", "meta_description", "h1", "main_keyword", "blocks") if not c.get(k)]
        if gone: fail(f"{w}: missing {', '.join(gone)}"); continue
        if len(c["title"]) > 62: warn(f"{w}: title is {len(c['title'])} characters")
        if len(c["meta_description"]) > 160: warn(f"{w}: meta description is {len(c['meta_description'])} characters")
        if regulated and not c.get("review"): fail(f"{w}: regulated business, so a named reviewer is needed")
        if c.get("status") == "approved" and not c.get("approved_by"): fail(f"{w}: marked approved with no approver")
        text = json.dumps([c["blocks"], c.get("keep_replace_add")], ensure_ascii=False)
        for z in get_path(profile, "regulatory.required_disclosures", []) or []:
            if norm(z) not in norm(text): fail(f"{w}: the required disclosure is neither in the copy nor in the keep list: “{z[:60]}”")
        for l in c.get("incoming_links", []):
            if l.get("status") not in ("exists", "missing"): fail(f"{w}: check whether {l.get('page')} already links here (exists or missing)")

    # Prose: tokens, typed figures, restrictions
    for place, text, copy in client_texts(ds):
        try: ds.resolve(text)
        except DataError as e: fail(f"{place}: {e}")
        bare = TOKEN.sub("", text)
        m = TYPED.search(TOKEN.sub(" ", text))
        if m and not copy: fail(f"{place}: “{m.group(0)}” is typed by hand. Use a token such as {{{{series|search|impressions}}}}")
        g = GUARANTEE.search(bare)
        if g and not re.search(r"\b(?:no|not|never|can.t|cannot|don.t|nobody)\b[^.]{0,25}$", bare[:g.start()], re.I): fail(f"{place}: promises a result nobody can guarantee")
        if re.search(r"FILL_IN|\bTODO\b|lorem ipsum", bare, re.I): fail(f"{place}: placeholder text is still there")
        for h in restriction_hits(profile, bare, copy): fail(f"{place}: {h}")
    privacy(json.dumps(ds.d, ensure_ascii=False), "dataset", client, profile)
    return ds, profile


def privacy(text, where, client, profile):
    if SECRET.search(text): fail(f"{where}: looks like it holds a password or API key")
    ok = {e.lower() for e in get_path(profile, "business.public_emails", []) or []}
    for e in sorted({x for x in EMAIL.findall(text) if x.lower() not in ok})[:5]: fail(f"{where}: unapproved email address {e}")
    for sib in client.parent.iterdir():
        if sib.is_dir() and sib != client and (sib / "state.json").exists():
            n = load_json(sib / "state.json")["client"]
            if len(n) > 3 and re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", text, re.I): fail(f"{where}: names another client ({n})")


def pdf_text(p):
    from pypdf import PdfReader
    r = PdfReader(str(p))
    return len(r.pages), "\n".join(x.extract_text() or "" for x in r.pages)


def docx_text(p):
    from docx import Document
    d = Document(str(p))
    return "\n".join([x.text for x in d.paragraphs] + [" ".join(c.text for c in r.cells) for t in d.tables for r in t.rows])


def file_text(p):
    if p.suffix == ".pdf": return pdf_text(p)[1]
    if p.suffix == ".docx": return docx_text(p)
    from openpyxl import load_workbook
    return "\n".join(str(r) for ws in load_workbook(p, data_only=True) for r in ws.iter_rows(values_only=True))


def pairs_in(text, ds):
    """Find every 'keyword impressions position' in a finished file and compare it with the dataset."""
    t = norm(text)
    found = 0
    keys = {norm(k["query"]): k for k in ds.keyword_rows() if k["impressions"]}
    for k in sorted(keys, key=len, reverse=True):
        for m in list(re.finditer(r"(?<!\w)" + re.escape(k) + r"\s+([\d,]+)\s+(\d+\.\d)(?!\d)", t)):
            found += 1
            want = (fmt(keys[k]["impressions"], "impressions"), fmt(keys[k]["position"], "position"))
            if (m[1], m[2]) != want: yield k, (m[1], m[2]), want
        t = re.sub(r"(?<!\w)" + re.escape(k) + r"\s+([\d,]+)\s+(\d+\.\d)(?!\d)", " ¤ ", t)
    yield None, found, None


def check_deliverables(run, ds, profile):
    draft, base = run / "draft", slugify(ds.meta["client"])
    files = {e: draft / f"{base}_{n}.{e}" for e, n in (("xlsx", "Research_and_Tracking"), ("docx", "Content_and_Implementation"), ("pdf", "Manager_Recommendations"))}
    for e, p in files.items():
        if not p.exists():
            (fail if ds.meta["mode"] == "full" else warn)(f"{p.name} has not been built")
        elif p.stat().st_mtime < (run / "dataset.json").stat().st_mtime: fail(f"{p.name} is older than the dataset. Build it again")
    texts = {}
    if files["xlsx"].exists():
        from openpyxl import load_workbook
        wb = load_workbook(files["xlsx"], data_only=True)
        rows = list(wb["Keywords"].iter_rows(min_row=5, values_only=True))
        want = {norm(k["query"]): k for k in ds.keyword_rows()}
        got = {}
        for r in rows:
            if r[0] is None: break
            got[norm(r[0])] = r
        if want:
            for k in want.keys() - got.keys(): fail(f"workbook: keyword '{k}' is missing")
            for k in got.keys() - want.keys(): fail(f"workbook: keyword '{k}' is not in the dataset")
        for k in want.keys() & got.keys():
            r, w = got[k], want[k]
            exp = (w["impressions"], round(w["position"], 1) if w["position"] is not None else None, w["clicks"], w.get("topic", "") or None, w.get("class", "non-brand"))
            if (r[1], r[2], r[3], r[4], r[5]) != exp: fail(f"workbook: '{k}' shows {r[1:6]}, the dataset says {exp}")
        cells = {str(r[0]): r[1] for r in rows if r[0] is not None}
        for n, v in ds.topics():
            if cells.get(n) != v: fail(f"workbook: topic '{n}' shows {cells.get(n)}, the dataset says {v}")
        texts["workbook"] = "\n".join(" ".join(str(c) for c in r if c is not None) for ws in wb for r in ws.iter_rows(values_only=True))
        err = [f"{ws.title}!{c.coordinate}" for ws in wb for r in ws.iter_rows() for c in r if isinstance(c.value, str) and c.value.startswith("#") and c.value.rstrip("!?").isupper()]
        if err: fail("workbook: formula errors in " + ", ".join(err[:5]))
        recalc(files["xlsx"], wb)
    if files["docx"].exists(): texts["Word guide"] = docx_text(files["docx"])
    if files["pdf"].exists():
        n, texts["PDF"] = pdf_text(files["pdf"])
        if n > 5 and not ds.meta.get("page_limit_reason"): fail(f"PDF: {n} pages. Shorten it to five, or give meta.page_limit_reason")
    allowed = {fmt(r.get(m), m) for s in ds.d["series"].values() for r in s["rows"] for m in ("impressions", "clicks") if r.get(m) is not None}
    allowed |= {fmt(v, "impressions") for _, v in ds.topics()} | {fmt(ds.total(s, m), m) for s in ds.d["series"] for m in ("impressions", "clicks")}
    for name, t in texts.items():
        flat = re.sub(r"\s+", " ", t)
        if "{{" in t: fail(f"{name}: an unresolved token is showing")
        if name != "workbook":
            for k, got, want in pairs_in(t, ds):
                if k: fail(f"{name}: '{k}' shows {got}, the dataset says {want}")
                elif name == "PDF" and ds.primary and ds.d["keywords"] and not got: warn("PDF: no keyword figures were found to compare")
            for m in re.finditer(r"(?<![\d.,])(\d[\d,]*)\s+(?:US\s+)?(impressions|clicks)\b", flat):
                if m[1] not in allowed: fail(f"{name}: “{m[0]}” matches nothing in the dataset")
        if name != "Word guide":
            for v, label in ds.headline():
                if v not in flat and not (name == "workbook" and re.search(r"(?<!\d)" + re.escape(v.replace(",", "")) + r"(?!\d)", flat)): fail(f"{name}: the headline figure {v} ({label}) is missing")
        a = ds.ai()
        for m in re.finditer(r"(\d+) of (\d+) tested AI answers", flat):
            if (int(m[1]), int(m[2])) != (a["cited"], a["tested"]): fail(f"{name}: AI citation count {m[0]} is wrong")
        privacy(t, name, run.parent.parent, profile)


def recalc(path, wb):
    """Recompute the workbook with LibreOffice, when present, and compare with the stored values."""
    exe = shutil.which("soffice") or shutil.which("libreoffice")
    if not exe:
        return warn("LibreOffice isn't installed, so formulas were not recalculated independently")
    from openpyxl import load_workbook
    with tempfile.TemporaryDirectory() as t:
        try:
            # Remove the stored results first. Otherwise LibreOffice reuses them and the check proves nothing.
            bare = Path(t) / path.name
            with zipfile.ZipFile(path) as src, zipfile.ZipFile(bare, "w", zipfile.ZIP_DEFLATED) as dst:
                for n in src.namelist():
                    b = src.read(n)
                    if n.startswith("xl/worksheets/sheet"): b = re.sub(rb"(</f>)<v>[^<]*</v>", rb"\1", b)
                    dst.writestr(n, b)
            subprocess.run([exe, f"-env:UserInstallation=file://{t}/p", "--headless", "--convert-to", "xlsx:Calc MS Excel 2007 XML", "--outdir", t + "/o", str(bare)], capture_output=True, timeout=120)
            w2 = load_workbook(Path(t) / "o" / path.name, data_only=True)
        except Exception as e:
            return warn(f"LibreOffice couldn't recalculate the workbook ({type(e).__name__})")
        for ws in load_workbook(path):
            for r in ws.iter_rows():
                for c in r:
                    if isinstance(c.value, str) and c.value.startswith("="):
                        x, y = wb[ws.title][c.coordinate].value, w2[ws.title][c.coordinate].value
                        if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                            if abs(x - y) > 1e-6: fail(f"workbook: {ws.title}!{c.coordinate} stores {x}, its formula gives {y}")
                        elif (x or None) != (y or None): fail(f"workbook: {ws.title}!{c.coordinate} stores {x!r}, its formula gives {y!r}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["dataset", "deliverables", "all"]); ap.add_argument("run")
    a = ap.parse_args()
    run = Path(a.run).resolve()
    ds, profile = check_dataset(run)
    if a.what != "dataset" and not FAILS:
        check_deliverables(run, ds, profile)
    elif a.what != "dataset":
        warn("the finished files were not checked, because the dataset has failures")
    for x in dict.fromkeys(FAILS): print("FAIL " + x)
    for x in dict.fromkeys(WARNS): print("WARN " + x)
    print(f"{a.what}: {len(set(FAILS))} failures, {len(set(WARNS))} warnings")
    save_json(run / "qc_report.json", {"checked": a.what, "when": dt.datetime.now().isoformat(timespec="seconds"), "fail": FAILS, "warn": WARNS})
    sys.exit(1 if FAILS else 0)
