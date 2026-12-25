import copy, datetime as dt
from helpers import *
import dataquality as dq, prioritize as pr
from providers import choose, registry, google
from silib import Dataset, load_profile, source_name

G = ("--source", "gsc", "--country", "usa")
NOW, BEFORE = ("--start", "2026-02-01", "--end", "2026-02-28"), ("--start", "2026-01-04", "--end", "2026-01-31")


class Work(Case):
    def example(self):
        """The fictional shop with search data, estimates and research."""
        c, r = self.client(limit=1)
        for f, i, dim, per, role in (("gsc_queries_now", "gsc-usa-now", "query", NOW, "primary"), ("gsc_queries_previous", "gsc-usa-previous", "query", BEFORE, "previous"), ("gsc_dates_now", "gsc-usa-dates", "date", NOW, None), ("gsc_query_page_now", "gsc-usa-query-page", "query_page", NOW, None)):
            self.cli("import_data.py", r, EX / f"{f}.csv", "--id", i, "--dimension", dim, *G, *per, *(["--role", role] if role else []))
        self.cli("import_data.py", r, EX / "estimates.csv", "--id", "estimates-usa", "--source", "ubersuggest", "--dimension", "query", "--country", "usa", *NOW)
        d, j = load_json(r / "dataset.json"), load_json(EX / "research.json")
        for k in ("summary", "decision"): d["meta"][k] = j.pop(k)
        d.update(j); save_json(r / "dataset.json", d); return c, r


class Quality(Work):
    def test_property_mistakes(self):
        f = lambda site, p: [x["severity"] for x in dq.check_property(site, p)]
        W = "https://www.a.example"
        self.assertEqual(f(W, "https://www.a.example/"), []); self.assertEqual(f(W, "sc-domain:a.example"), []); self.assertEqual(f(W, "http://www.a.example/"), ["high"]); self.assertEqual(f(W, "https://a.example/"), ["high"])
        self.assertEqual(f(W, "http://a.example/"), ["high", "high"]); self.assertEqual(f(W, "https://b.example/"), ["high"]); self.assertEqual(f(W, "sc-domain:b.example"), ["high"]); self.assertEqual(f(W, "https://www.a.example/blog/"), ["medium"]); self.assertEqual(f("https://shop.a.example", "sc-domain:a.example"), [])

    def test_best_property_is_chosen(self):
        s = [("http://www.a.example/", "siteOwner"), ("https://www.a.example/", "siteFullUser"), ("sc-domain:a.example", "siteUnverifiedUser")]
        self.assertEqual(dq.best_property("https://www.a.example", s), ("https://www.a.example/", [])); p, bad = dq.best_property("https://www.a.example", s[:1]); self.assertTrue(bad); self.assertIsNone(dq.best_property("https://a.example", [])[0])

    def test_wrong_protocol_is_seen_in_an_export_without_a_label(self):
        c, r = self.client(); f = self.tmp / "p.csv"; f.write_text("Page,Clicks,Impressions,Position\nhttp://www.cedarlanecycles.example/a,0,5,9\nhttp://www.cedarlanecycles.example/b,0,4,9\n")
        self.assertIn("the live site uses https://", self.cli("import_data.py", r, f, "--id", "p", "--dimension", "page", *G, *NOW))

    def test_gaps_short_fresh_and_cut_off_data(self):
        c, r = self.client(); ds = Dataset(r / "dataset.json"); ds.meta["created"] = "2026-03-01"
        row = lambda d, n=50: {"key": str(dt.date(2026, 2, 1) + dt.timedelta(d)), "impressions": n, "clicks": 0, "position": 9}
        S_ = lambda rows, **k: {"source": "gsc", "kind": "measured", "dimension": "date", "country": "usa", "start": "2026-02-01", "end": "2026-02-28", "rows": rows, **k}
        ds.d["series"] = {"gap": S_([row(i) for i in range(28) if i not in (5, 6)]), "late": S_([row(i, 0 if i < 3 else 90) for i in range(28)]), "short": S_([row(i) for i in range(7)], end="2026-02-07"), "cut": S_([{"key": f"q{i}"} for i in range(1000)], dimension="query")}
        t = lambda i: " ".join(x["finding"] for x in dq.check_series(ds, i)); self.assertIn("2 of 28 days have no data", t("gap")); self.assertIn("incomplete", t("gap")); self.assertIn("almost empty", t("late")); self.assertIn("only 7 days", t("short")); self.assertIn("exactly 1,000 rows", t("cut"))


class Priorities(Work):
    def test_ranking_explains_itself(self):
        c, r = self.example(); self.cli("prioritize.py", r); o = load_json(r / "dataset.json")["keyword_opportunities"]
        self.assertTrue(o)
        for x in o:
            self.assertTrue(x["why_selected"] and x["action"] and x["confidence"] in ("high", "medium", "low")); self.assertFalse(set(x["factors"]) & set(x["unknown"]))
            for f in x["factors"].values(): self.assertIn(f["basis"], pr.TRUST)
        q = " ".join(x["query"] for x in o); self.assertNotIn("cedar lane cycles", q); self.assertNotIn("harbor bike co", q)

    def one(self, **k):
        self.n = getattr(self, "n", 0) + 1; _, r = self.client(f"Example Shop {self.n}"); ds = Dataset(r / "dataset.json"); ds.meta.update(primary_series="s", site_pages=k.pop("pages", None)); ds.d["series"]["s"] = {"source": "gsc", "kind": "measured", "dimension": "query", "country": "usa", "start": "2026-01-01", "end": "2026-01-28", "rows": k.pop("rows")}
        ds.d["series"]["qp"] = {"source": "gsc", "kind": "measured", "dimension": "query_page", "country": "usa", "start": "2026-01-01", "end": "2026-01-28", "rows": k.pop("qp", [])}; ds.d["keywords"] = k.pop("keywords", []); ds.research.update(k); return pr.rank(ds, load_profile(r.parent.parent / "profile.yaml")[0])

    def test_existing_pages_cannibalization_and_blockers(self):
        row = lambda q, p=12, n=100: {"key": q, "impressions": n, "clicks": 1, "position": p}; page = lambda q, u, n=9: {"key": q, "page": "https://www.cedarlanecycles.example" + u, "impressions": n}
        o = {x["query"]: x for x in self.one(rows=[row("wheel truing"), row("brake bleed"), row("saddle fitting"), row("tyre studs"), row("gear indexing")], pages=["/saddle-fitting", "/"], qp=[page("wheel truing", "/a"), page("wheel truing", "/b"), page("brake bleed", "/c"), page("gear indexing", "/d")], technical=[{"url": "https://www.cedarlanecycles.example/c", "issue": "Page can't be reached", "severity": "high"}])}
        self.assertIn("Several pages show", o["wheel truing"]["action"]); self.assertTrue(o["wheel truing"]["cannibalization"]); self.assertIn("Fix first", o["brake bleed"]["action"]); self.assertIn("Open /saddle-fitting", o["saddle fitting"]["action"]); self.assertIn("No page found", o["tyre studs"]["action"]); self.assertEqual(o["gear indexing"]["action"], "Improve /d")
        self.assertEqual(next(iter(o)), "brake bleed", "a technical block comes first")

    def test_no_new_page_before_the_site_is_known(self):
        self.assertIn("Don't plan a new page yet", self.one(rows=[{"key": "tyre studs", "impressions": 9, "clicks": 0, "position": 30}])[0]["action"])

    def test_close_searches_share_one_entry_and_unknown_is_not_guessed(self):
        o = self.one(rows=[{"key": q, "impressions": 50, "clicks": 0, "position": 15} for q in ("bike repair maple harbor", "bikes repair in maple harbor", "helmet sizes")]); self.assertEqual(len(o), 2); self.assertEqual(len(o[0]["cluster"] or o[1]["cluster"]), 1); self.assertIn("relevance", o[0]["unknown"]); self.assertIn("competition", o[0]["unknown"])

    def test_different_services_stay_apart(self):
        row = lambda q: {"key": q, "impressions": 50, "clicks": 0, "position": 15}
        o = self.one(rows=[row(q) for q in ("bike repair maple harbor", "bike fitting maple harbor", "e-bike repair", "bike repair near me")])
        self.assertEqual(sorted(len(x["cluster"]) for x in o), [0, 0, 1], [(x["query"], x["cluster"]) for x in o])

    def test_a_stray_second_page_is_not_competition(self):
        page = lambda u, n: {"key": "wheel truing", "page": "https://www.cedarlanecycles.example" + u, "impressions": n}
        o = self.one(rows=[{"key": "wheel truing", "impressions": 100, "clicks": 1, "position": 9}], qp=[page("/repairs", 90), page("/", 10)]); self.assertFalse(o[0]["cannibalization"]); self.assertEqual(o[0]["action"], "Improve /repairs")

    def test_evidence_moves_the_order(self):
        rows = [{"key": q, "impressions": 80, "clicks": 0, "position": p} for q, p in (("chain wear", 11), ("pedal noise", 70))]; self.assertEqual(self.one(rows=rows)[0]["query"], "chain wear")
        o = self.one(rows=rows, keywords=[{"query": "chain wear", "relevance": 1, "conversion": 1}, {"query": "pedal noise", "relevance": 5, "conversion": 5}]); self.assertEqual(o[0]["query"], "pedal noise")

    def test_season(self):
        self.assertIn("April", pr.season([{"month": f"2025-{m:02d}", "volume": 900 if m == 4 else 200} for m in range(1, 13)])); self.assertEqual(pr.season([{"month": "2025-04", "volume": 900}]), "")


class Providers(Work):
    def test_all_providers_are_optional_and_described(self):
        r = registry(); self.assertEqual({"gsc", "bing", "ubersuggest", "composio", "ga4", "gbp", "mcp", "manual", "web", "dataforseo"}, set(r))
        for p in r.values(): self.assertTrue(p.name and p.evidence in ("measured", "estimate", "observed") and p.capabilities and p.status()[1])

    def test_a_new_provider_needs_only_one_file(self):
        f = S / "providers/zz_test_only.py"; f.write_text("from .base import Provider\nclass P(Provider):\n    id, name, kind, capabilities = 'zz', 'Test only', 'web', {'serp': 'working'}\nPROVIDER = P()\n"); self.addCleanup(f.unlink)
        self.assertIn("Test only", self.cli("connect.py", "detect"))

    def test_routing(self):
        first = lambda t, *c: next((p.id for p, ok, _, _ in choose(t, None, c) if ok), None)
        self.assertEqual(first("google_performance", "gsc", "ubersuggest"), "gsc"); self.assertEqual(first("search_volume", "ubersuggest"), "ubersuggest"); self.assertEqual(first("implementation", "gsc"), "web"); self.env(); self.assertEqual(first("search_volume"), "dataforseo"); self.assertEqual(first("search_volume", "ubersuggest"), "ubersuggest", "the paid source only fills gaps")

    def test_menu_asks_once(self):
        c, r = self.client(); out = self.cli("connect.py", "menu", "--client", c)
        for l in "ABCDE": self.assertIn(f"\n{l}. ", out)
        self.cli("connect.py", "choose", "b", "--client", c); out = self.cli("connect.py", "menu", "--client", c); self.assertIn("SAVED CHOICE: B", out); self.assertNotIn("\nA. ", out)
        b, _ = self.client("Northwind Example Dental"); self.assertIn("\nA. ", self.cli("connect.py", "menu", "--client", b)); self.cli("connect.py", "choose", "A"); self.assertIn("SAVED CHOICE: A", self.cli("connect.py", "menu", "--client", b)); self.assertIn("SAVED CHOICE: B", self.cli("connect.py", "menu", "--client", c))

    def test_search_console(self):
        c, r = self.client(); old, google.token = google.token, lambda *a: "t"; self.addCleanup(setattr, google, "token", old); seen = []
        def net(q, t):
            seen.append(json.loads(q.data) if q.data else None)
            if q.full_url.endswith("/sites"): return 200, json.dumps({"siteEntry": [{"siteUrl": "http://www.cedarlanecycles.example/", "permissionLevel": "siteOwner"}, {"siteUrl": "https://www.cedarlanecycles.example/", "permissionLevel": "siteOwner"}]}).encode()
            n = 25000 if seen[-1]["startRow"] == 0 else 3; return 200, json.dumps({"rows": [{"keys": [f"q {seen[-1]['startRow'] + i}"], "clicks": 0, "impressions": 1, "position": 5} for i in range(n)]}).encode()
        web._open = net; import argparse
        a = argparse.Namespace(run=r, provider="gsc", id="gsc-usa-now", dimension="query", country="usa", start="2026-02-01", end="2026-02-28", property=None, role="primary", anyway=False)
        e, out = self.quiet(fetch.native, a); self.assertEqual(e.code, 0, out); s = load_json(r / "dataset.json")["series"]["gsc-usa-now"]; self.assertEqual((len(s["rows"]), s["property"], s["kind"]), (25003, "https://www.cedarlanecycles.example/", "measured")); self.assertEqual(seen[1]["dimensionFilterGroups"][0]["filters"][0]["expression"], "usa")
        a.property = "http://www.cedarlanecycles.example/"; e, out = self.quiet(fetch.native, a); self.assertEqual(e.code, 1); self.assertIn("miss almost everything", out)

    def test_analytics_and_bing(self):
        old, google.token = google.token, lambda *a: "t"; self.addCleanup(setattr, google, "token", old)
        web._open = lambda q, t: (200, json.dumps({"rows": [{"dimensionValues": [{"value": p}], "metricValues": [{"value": "4"}, {"value": "2"}, {"value": "1"}]} for p in ("/a?email=x", "/a")]}).encode()); self.assertEqual(registry()["ga4"].landing_pages("123", "2026-01-01", "2026-01-31"), [{"page": "/a", "sessions": 8.0, "engaged_sessions": 4.0, "key_events": 2.0}])
        with self.assertRaises(web.ApiError): registry()["ga4"].landing_pages("G-ABC", "2026-01-01", "2026-01-31")
        os.environ["BING_WEBMASTER_API_KEY"] = "0123456789abcdef0123"; day = int(dt.datetime(2026, 2, 6, tzinfo=dt.timezone.utc).timestamp() * 1000)
        web._open = lambda q, t: (200, json.dumps({"d": [{"Query": "bike", "Date": f"/Date({day - k * 7 * 86400000}-0800)/", "Clicks": 1, "Impressions": 10, "AvgImpressionPosition": 4 + k} for k in range(2)]}).encode())
        rows, days_ = registry()["bing"].queries("https://a.example", "2026-01-01", "2026-02-28"); self.assertEqual(rows, [{"query": "bike", "clicks": 2, "impressions": 20, "position": 4.5}]); self.assertEqual(days_, ["2026-01-30", "2026-02-06"])
        web._open = lambda q, t: (403, b"{}")
        with self.assertRaises(web.ApiError) as e: registry()["bing"].queries("https://a.example", "2026-01-01", "2026-02-28")
        self.assertNotIn("0123456789abcdef0123", str(e.exception))

    def test_rows_from_a_connected_tool(self):
        c, r = self.client(); f = self.tmp / "x.json"; save_json(f, [{"domain": "maplenews.example", "rank": 9}]); self.assertIn("labelled estimate, from Ubersuggest", self.cli("fetch.py", "records", r, f, "--provider", "ubersuggest", "--endpoint", "linking_domains", "--section", "referring_domains"))
        save_json(f, [{"domain": "maplenews.example", "rank": 9}, {"domain": "b.example"}]); self.cli("fetch.py", "records", r, f, "--provider", "ubersuggest", "--endpoint", "linking_domains", "--section", "referring_domains"); self.assertEqual(len(load_json(r / "dataset.json")["research"]["referring_domains"]), 2, "a repeat replaces, it doesn't add")
        save_json(f, [{"rank": 9}]); self.assertIn("each with 'domain'", self.cli("fetch.py", "records", r, f, "--provider", "ubersuggest", "--endpoint", "x", "--section", "referring_domains", ok=False)); save_json(f, [{"page": "/a"}]); self.assertIn("measured visits only", self.cli("fetch.py", "records", r, f, "--provider", "ubersuggest", "--endpoint", "x", "--section", "behaviour", ok=False))


class Modes(Work):
    def test_all_five_modes_with_new_data(self):
        self.env(); c, r = self.example(); self.start(); self.cli("connect.py", "detect", "--client", c, "--run", r, "--connected", "gsc,ubersuggest")
        self.go(r, self.plan(r, KW, ("serp", {"keyword": "bike repair maple harbor"}), ("maps", {"keyword": "bike repair"}), ("backlink_gap", {"targets": {"1": replies.RIVAL}, "exclude_targets": [replies.SITE], "limit": 10}), ("keyword_gap", {"target1": replies.RIVAL, "target2": replies.SITE, "intersections": False, "limit": 10})))
        self.cli("prioritize.py", r); self.cli("build_reports.py", r); self.cli("workspace.py", "release", r)
        from openpyxl import load_workbook
        wb = load_workbook(next((c / "deliverables").rglob("*.xlsx")), data_only=True)
        for n in ("Overview", "Keywords", "Implementation Tracker", "Keyword Opportunities", "Competitor Gaps", "Backlink Opportunities", "Local Visibility", "AI Citations", "Data Quality", "Provider Availability", "API Usage and Costs"): self.assertIn(n, wb.sheetnames)
        t = lambda n: " ".join(str(x) for row in wb[n].iter_rows(values_only=True) for x in row if x is not None)
        self.assertIn("ridersguild.example", t("Backlink Opportunities")); self.assertIn("DataForSEO", t("Provider Availability")); self.assertIn("Total", t("API Usage and Costs")); self.assertIn("estimate", t("Competitor Gaps")); self.assertIn(replies.RIVAL, t("AI Citations"))
        from qc import file_text
        for x in (c / "deliverables").rglob("*.*"): self.assertNotIn(PASSWORD, x.read_text() if x.suffix == ".json" else file_text(x))
        n = len(self.net.paid())
        for m in ("refresh", "content", "verify", "review"):
            q = Path(self.cli("workspace.py", "new-run", c, m, "--from", r.name).strip()); d = load_json(q / "dataset.json"); self.assertEqual((d["meta"]["mode"], d["meta"]["based_on"], d["api_usage"]), (m, r.name, [])); self.assertTrue(d["research"] and d["sources"])
            if m == "refresh": self.assertEqual(self.plan(q, KW)["send"], [], "refresh reuses valid results"); self.assertEqual(len(self.plan(q, KW, ("serp", {"keyword": "new thing"}))["send"]), 1)
            if m == "verify": (q / "html").mkdir(); self.cli("check_live.py", q, "--html-dir", q / "html", ok=None)
            elif m == "review": self.cli("review.py", "checkpoints", q, "--today", "2026-06-20")
            else: self.cli("build_reports.py", q); self.assertIn("0 failures", self.cli("qc.py", "all", q))
        self.assertEqual(len(self.net.paid()), n, "no mode spends without a new approved plan")

    def test_provider_failure_leaves_a_usable_report(self):
        self.env(); c, r = self.example(); self.start(); self.net.queue = [replies.error(50000, "internal", http=500), replies.error(50000, "internal", http=500)]; log, _ = self.go(r, self.plan(r, KW, ("maps", {"keyword": "bike repair"}))); self.assertEqual({x["state"] for x in log}, {"failed"}); self.cli("build_reports.py", r); self.assertIn("0 failures", self.cli("qc.py", "all", r))

    def test_a_folder_from_the_first_version(self):
        c, r = self.example(); self.cli("build_reports.py", r); self.cli("workspace.py", "release", r); s = load_json(c / "state.json"); s.pop("schema"); save_json(c / "state.json", s); d = load_json(r / "dataset.json")
        for k in ("sources", "provider_status", "api_usage", "keyword_opportunities", "research"): d.pop(k, None)
        save_json(r / "dataset.json", d); before = {f: f.read_bytes() for f in c.rglob("*") if f.is_file() and f.name != "state.json"}
        self.assertIn("older version", self.cli("workspace.py", "status", c)); self.cli("build_reports.py", Path(self.cli("workspace.py", "new-run", c, "refresh").strip())); self.cli("workspace.py", "migrate", c); self.assertIn("up to date", self.cli("workspace.py", "migrate", c)); self.assertEqual(load_json(c / "state.json")["schema"], 2)
        for f, b in before.items(): self.assertEqual(f.read_bytes(), b, f)
        self.cli("workspace.py", "verify", c); self.assertEqual(len(list(c.glob("state.backup-*.json"))), 1)


if __name__ == "__main__": unittest.main()
