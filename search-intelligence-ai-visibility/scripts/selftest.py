#!/usr/bin/env python3
"""Runs all five modes on the fictional example, then breaks the data on purpose to prove each check works.
  selftest.py [output_dir]     No network, no accounts, no cost."""
import copy, html, shutil, subprocess, sys, tempfile
from pathlib import Path
from silib import *

HERE = Path(__file__).resolve().parent
EX = HERE.parent / "assets/example"
BAD = 0


def run(*a, ok=True):
    r = subprocess.run([sys.executable, str(HERE / a[0]), *map(str, a[1:])], capture_output=True, text=True)
    out = r.stdout + r.stderr
    if ok is not None and (r.returncode == 0) != ok:
        print(out); check(" ".join(map(str, a[:2])) + (" should succeed" if ok else " should stop"), False)
    return out


def check(name, good):
    global BAD
    BAD += not good
    print(("PASS " if good else "FAIL ") + name)


def merge(r):
    d = load_json(r / "dataset.json"); j = load_json(EX / "research.json")
    for k in ("summary", "decision"): d["meta"][k] = j.pop(k)
    d.update(j); save_json(r / "dataset.json", d)


def imports(r):
    n, p = ("--start", "2026-02-01", "--end", "2026-02-28"), ("--start", "2026-01-04", "--end", "2026-01-31")
    g = ("--source", "gsc", "--country", "usa")
    run("import_data.py", r, EX / "gsc_queries_now.csv", "--id", "gsc-usa-now", "--dimension", "query", *g, *n, "--role", "primary")
    run("import_data.py", r, EX / "gsc_queries_previous.csv", "--id", "gsc-usa-previous", "--dimension", "query", *g, *p, "--role", "previous")
    run("import_data.py", r, EX / "gsc_dates_now.csv", "--id", "gsc-usa-dates", "--dimension", "date", *g, *n)
    run("import_data.py", r, EX / "gsc_query_page_now.csv", "--id", "gsc-usa-query-page", "--dimension", "query_page", *g, *n)
    run("import_data.py", r, EX / "estimates.csv", "--id", "estimates-usa", "--source", "ubersuggest", "--dimension", "query", "--country", "usa", *n)


def main():
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
    if (root / "clients").exists(): die(f"{root} already holds a clients folder. Choose an empty folder.")
    c = Path(run("workspace.py", "init", root, "Cedar Lane Cycles").strip())
    check("new profile is reported as incomplete", "missing" in run("workspace.py", "check", c, ok=False))
    shutil.copy(EX / "profile.yaml", c / "profile.yaml"); run("workspace.py", "check", c)

    print("\nFull research")
    r = Path(run("workspace.py", "new-run", c, "full").strip()); imports(r); merge(r)
    out = run("import_data.py", r, EX / "gsc_query_page_now.csv", "--id", "x", "--source", "gsc", "--dimension", "query_page", "--country", "usa", "--start", "2026-02-01", "--end", "2026-02-28", "--role", "primary", ok=False)
    check("a query-by-page export can't supply query totals", "several times" in out)
    run("build_reports.py", r); out = run("workspace.py", "release", r)
    check("three files released", out.count(str(c / "deliverables")) == 3)
    check("no new version when nothing changed", "no new version" in run("workspace.py", "release", r))
    d = load_json(r / "dataset.json"); d["meta"]["decision"] = "Approve the three drafts by Friday."; save_json(r / "dataset.json", d); run("build_reports.py", r)
    f = run("workspace.py", "release", r); check("only the changed file becomes version 2", f.count("_v2") == 1 and "Recommendations_v2.pdf" in f)
    check("released versions are unchanged", "CHANGED" not in run("workspace.py", "verify", c))

    print("\nChecks that must stop a release")
    good, prof = load_json(r / "dataset.json"), (c / "profile.yaml").read_text()

    def broken(name, expect, edit, profile=None):
        d = copy.deepcopy(good); edit(d); save_json(r / "dataset.json", d)
        if profile: (c / "profile.yaml").write_text(profile(prof))
        out = run("qc.py", "dataset", r, ok=None)
        check(name, any(l.startswith("FAIL") and expect in l for l in out.splitlines()))
        save_json(r / "dataset.json", good); (c / "profile.yaml").write_text(prof)
    S = "gsc-usa-now"
    def pagesum(d):
        t = {}
        for x in d["series"]["gsc-usa-query-page"]["rows"]: t[x["key"]] = t.get(x["key"], 0) + x["impressions"]
        for x in d["series"][S]["rows"]: x["impressions"] = t[x["key"]] + 20
    broken("inflated query totals", "above the site total", pagesum)
    broken("two countries mixed", "different country", lambda d: d["series"]["gsc-usa-previous"].update(country="all"))
    broken("overlapping periods", "overlap", lambda d: d["series"]["gsc-usa-previous"].update(end="2026-02-05"))
    broken("false claim that a keyword is new", "is called new", lambda d: d["keywords"][0].update(claimed_new=True))
    def older(d):
        s = copy.deepcopy(d["series"]["gsc-usa-previous"]); s.update(start="2025-12-07", end="2026-01-03", rows=[{"key": "e-bike battery not charging", "impressions": 4, "clicks": 0, "position": 60}]); d["series"]["gsc-usa-older"] = s
    broken("keyword that was shown two periods ago called new", "is called new", older)
    broken("competitor search counted as non-brand", "competitor's name", lambda d: d["keywords"][-1].update({"class": "non-brand"}))
    broken("estimate inside measured data", "estimated volume", lambda d: d["series"][S]["rows"][0].update(volume=900))
    broken("figure typed by hand", "typed by hand", lambda d: d["opportunities"][0].update(why="It had 184 impressions."))
    broken("evidence that doesn't exist", "is not in", lambda d: d["opportunities"][0]["evidence"][0].update(key="made up search"))
    broken("results on an untested AI platform", "not tested but has results", lambda d: d["ai_tests"][2].update(brand_mentioned=True))
    broken("unlabelled AI source", "citation or search_result", lambda d: d["ai_tests"][0]["results"][0].update(type="link"))
    broken("assumption used as a fact", "is an assumption", lambda d: d["facts"][1].update(used_in="O1"))
    broken("verified fact without a source", "without a source", lambda d: d["facts"][0].update(source="", source_type="primary"))
    broken("client restriction", "official", lambda d: d["content"][0]["blocks"][0].update(text="We are an official e-bike dealer."))
    broken("price against a no-price policy", "shows a price", lambda d: d["content"][0]["blocks"][0].update(text="Tune-ups cost $80."), lambda p: p.replace('policy: "public"', 'policy: "never"'))
    broken("regulated content with no reviewer", "named reviewer", lambda d: d["content"][0].update(review=[]), lambda p: p.replace("regulated: false", "regulated: true"))
    broken("missing disclosure", "required disclosure", lambda d: None, lambda p: p.replace("required_disclosures: []", 'required_disclosures: ["Members of the Fictional Trade Board"]'))
    broken("ranking guarantee", "nobody can guarantee", lambda d: d["opportunities"][0].update(benefit="We guarantee first page rankings."))
    broken("approval with no name", "nobody is recorded", lambda d: d["opportunities"][0].update(implementation={"status": "approved"}))
    broken("API key in the data", "API key", lambda d: d["meta"].update(note="api_key=abcd1234efgh5678"))
    other = Path(run("workspace.py", "init", root, "Northwind Example Dental").strip())
    broken("another client's name", "another client", lambda d: d["meta"].update(summary="As we did for Northwind Example Dental."))
    shutil.rmtree(other)
    save_json(r / "dataset.json", {**good, "keywords": good["keywords"]}); run("build_reports.py", r)
    from docx import Document
    p = next((r / "draft").glob("*.docx")); doc = Document(str(p))
    for t in doc.tables:
        for row in t.rows:
            if row.cells[0].text == "bike repair maple harbor": row.cells[1].text = "191"
    doc.save(str(p))
    check("a finished file edited by hand", "shows ('191'" in run("qc.py", "all", r, ok=False)); run("build_reports.py", r)

    if shutil.which("soffice") or shutil.which("libreoffice"):
        import zipfile
        x = next((r / "draft").glob("*.xlsx"))
        with zipfile.ZipFile(x) as z: parts = {k: z.read(k) for k in z.namelist()}
        k = next(k for k, b in parts.items() if k.startswith("xl/worksheets/") and re.search(rb"<f>SUM\(", b))
        parts[k] = re.sub(rb"(<f>SUM\([^<]*</f><v>)\d+", rb"\g<1>99999", parts[k], count=1)
        with zipfile.ZipFile(x, "w", zipfile.ZIP_DEFLATED) as z: [z.writestr(n, b) for n, b in parts.items()]
        check("a stored total that its formula doesn't support", "its formula gives" in run("qc.py", "all", r, ok=False)); run("build_reports.py", r)
    else: print("SKIP formula recalculation: LibreOffice isn't installed")

    print("\nImporting other formats")
    t = root / "formats"; t.mkdir()
    (t / "semi.csv").write_text("Consulta;Clics;Impresiones;CTR;Posición\ntaller de bicis;3;1.200;0,25%;12,4\n", encoding="utf-8")
    (t / "bing.csv").write_text('Keyword,Impressions,Clicks,CTR,Avg. Position\nbike shop,"1,204",12,1.0%,8.1\n', encoding="utf-16")
    (t / "api.json").write_text('{"data": {"rows": [{"keys": ["bike shop", "https://x.example/"], "clicks": 1, "impressions": 9, "position": 4.5}]}}')
    n = Path(run("workspace.py", "new-run", c, "full").strip())
    d = ("--country", "usa", "--start", "2026-02-01", "--end", "2026-02-28")
    run("import_data.py", n, t / "semi.csv", "--id", "a", "--source", "gsc", "--dimension", "query", *d)
    run("import_data.py", n, t / "bing.csv", "--id", "b", "--source", "bing", "--dimension", "query", *d)
    run("import_data.py", n, t / "api.json", "--id", "c", "--source", "gsc", "--dimension", "query_page", *d)
    x = load_json(n / "dataset.json")["series"]
    check("semicolons, decimal commas and thousands points", x["a"]["rows"] == [{"key": "taller de bicis", "clicks": 3, "impressions": 1200, "position": 12.4}])
    check("Bing export in UTF-16", x["b"]["rows"][0]["impressions"] == 1204 and x["b"]["rows"][0]["position"] == 8.1)
    check("Search Console API reply", x["c"]["rows"][0]["page"] == "https://x.example/")
    (t / "Filters.csv").write_text("Filter,Value\nDate,Last 28 days\n")
    check("country label checked against Filters.csv", "no country filter" in run("import_data.py", n, t / "semi.csv", "--id", "z", "--source", "gsc", "--dimension", "query", *d, ok=False))

    print("\nRefresh")
    n = Path(run("workspace.py", "new-run", c, "refresh", "--from", r.name).strip()); check("earlier work carried over", len(load_json(n / "dataset.json")["opportunities"]) == 3)
    check("unrefreshed data is noticed", "not been refreshed" in run("review.py", "diff", r, n))
    run("build_reports.py", n); run("qc.py", "all", n)
    print("\nContent")
    n = Path(run("workspace.py", "new-run", c, "content", "--from", r.name).strip()); run("build_reports.py", n, "--only", "docx")
    from docx import Document as Dx
    t = "\n".join(x.text for x in Dx(str(next((n / "draft").glob("*.docx")))).paragraphs)
    check("prompt separates the page from the links", "Step 2. Only after I reply" in t); check("prompt forbids deployment", t.count("Do not deploy") == 3)

    print("\nImplementation check")
    n = Path(run("workspace.py", "new-run", c, "verify", "--from", r.name).strip()); h = n / "html"; h.mkdir()
    ds = Dataset(n / "dataset.json"); k = ds.d["content"][0]
    bl = lambda b: "".join(f"<p>{html.escape(x)}</p>" for x in (b.get("items") or ([b["text"]] if "text" in b else [y for z in b["rows"] for y in z])))
    body = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', "".join(map(bl, k["blocks"])))
    (h / "repairs.html").write_text(f"<title>{html.escape(k['title'])}</title><meta name='description' content=\"{html.escape(k['meta_description'])}\"><h1>{k['h1']}</h1>{body}", encoding="utf-8")
    (h / "e-bike-battery-help.html").write_text("<title>Other</title><h1>Other</h1>", encoding="utf-8")
    out = run("check_live.py", n, "--html-dir", h)
    check("live page recognised", "O1 /repairs/: LIVE" in out); check("page that isn't live recognised", "O2 /e-bike-battery-help/: NOT LIVE" in out); check("page nobody could open is not called missing", "O3 /es/reparacion/: UNVERIFIED" in out)

    print("\nPerformance review")
    n = Path(run("workspace.py", "new-run", c, "review", "--from", r.name).strip())
    run("import_data.py", n, EX / "gsc_page_dates.csv", "--id", "page-dates", "--source", "gsc", "--dimension", "page_date", "--country", "usa", "--start", "2026-02-01", "--end", "2026-06-30")
    d = load_json(n / "dataset.json")
    for o, day in ((0, "2026-03-10"), (1, "2026-04-20")): d["opportunities"][o]["implementation"] = {"status": "live", "publish_date": day, "approved_by": "Shop owner"}
    save_json(n / "dataset.json", d); out = run("review.py", "checkpoints", n, "--today", "2026-06-20")
    check("each page has its own dates", "Day 30 (2026-04-09)" in out and "Day 30 (2026-05-20)" in out); check("unpublished page skipped", "Not live yet" in out); check("future checkpoint not reported", "Not due until 2026-07-22" in out); check("unchanged pages shown", "Unchanged pages" in out)

    print("\nA site with no search data")
    c2 = Path(run("workspace.py", "init", root, "Tiny Fictional Bakery").strip())
    (c2 / "profile.yaml").write_text(prof.replace("Cedar Lane Cycles", "Tiny Fictional Bakery").replace("cedar lane cycles", "tiny fictional bakery"))
    n = Path(run("workspace.py", "new-run", c2, "full").strip())
    run("import_data.py", n, EX / "estimates.csv", "--id", "estimates-usa", "--source", "ubersuggest", "--dimension", "query", "--country", "usa", "--start", "2026-02-01", "--end", "2026-02-28")
    d = load_json(n / "dataset.json"); o = copy.deepcopy(good["opportunities"][1]); o.update(why="No local page answers this question.", evidence=[{"series": "estimates-usa", "key": "e-bike battery not charging"}])
    k = copy.deepcopy(good["content"][1]); k["title"] = "E-Bike Battery Not Charging? What to Check"
    d.update(opportunities=[o], content=[k], limitations=["The site has no Search Console data yet."]); d["meta"]["opportunity_count_reason"] = "Only one idea had enough evidence."
    save_json(n / "dataset.json", d); run("build_reports.py", n); out = run("qc.py", "all", n); check("reports build without search data", "0 failures" in out)
    print(f"\n{'ALL TESTS PASSED' if not BAD else str(BAD) + ' TESTS FAILED'}\nFiles: {root}")
    sys.exit(1 if BAD else 0)


if __name__ == "__main__":
    main()
