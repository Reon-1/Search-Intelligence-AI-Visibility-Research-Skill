from helpers import *


class Api(Case):
    def test_every_endpoint_prices_parses_and_names_its_table(self):
        from silib import SECTIONS
        self.assertEqual(set(replies.SAMPLES), set(D.E))
        _, r = self.client(); _, _, prof = fetch.context(r)
        for n, p in replies.SAMPLES.items():
            with self.subTest(n):
                p = fetch.canon(n, fetch.fill(n, p, prof)); self.assertEqual(D.validate(n, p), [])
                self.assertGreater(D.max_cost(n, p)[0], 0)
                path = {"serp_queued": "serp/google/organic/live/advanced", "site_audit": "on_page/pages"}.get(n, D.E[n]["path"])
                out = D.parse(n, D.check(200, replies.answer(path, [p])), "https://www." + replies.SITE)
                self.assertTrue(any(out.values()), out)
                for sec, rows in out.items():
                    self.assertTrue(sec == "keywords" or sec in SECTIONS, sec); need = "key" if sec == "keywords" else SECTIONS[sec]
                    self.assertTrue(all(x.get(need) for x in rows), (sec, rows))

    def test_details(self):
        t = lambda n: D.parse(n, D.check(200, replies.answer(D.E[n]["path"], [replies.SAMPLES[n]])), "https://www." + replies.SITE)
        s = t("serp"); o = s["serp_observations"][0]
        self.assertEqual((o["client_position"], o["ai_overview"], o["questions"], o["related"]), (2, True, ["How long does a bike repair take?"], ["mobile bike repair"])); self.assertEqual(len(s["ai_citations"]), 2, "a source listed twice counts once")
        self.assertEqual(t("maps")["local_visibility"][0]["client_position"], 2); self.assertEqual(len(t("competitors")["competitor_metrics"]), 1, "the client isn't its own competitor")
        g = t("keyword_gap")["competitor_gaps"][0]; self.assertEqual((g["competitor"], g["competitor_position"], g["client_position"]), (replies.RIVAL, 4, None))
        self.assertEqual(t("backlink_gap")["backlink_opportunities"][0]["links_to"], [replies.RIVAL]); self.assertEqual(len(t("trends")["interest"][0]["points"]), 1, "missing weeks stay missing, not zero")

    def test_error_codes(self):
        for code, kind in ((40100, "auth"), (40204, "auth"), (40210, "payment"), (40202, "limit"), (40501, "invalid"), (50000, "server"), (40602, "waiting")):
            with self.subTest(code), self.assertRaises(web.ApiError) as e: D.check(*[json.loads(x) if isinstance(x, bytes) else x for x in replies.error(code, "x")])
            if code != 40100: self.assertEqual(e.exception.kind, kind)
        self.assertEqual(D.check(200, {"status_code": 20000, "tasks": [{"status_code": 40102, "cost": .01, "result": None}]})["cost"], .01, "no results is an answer, and it is billed")

    def test_strange_replies_do_not_become_data(self):
        for body in (b"<html>busy</html>", b"[]", b"{}", b'{"status_code": 20000, "tasks": []}'):
            with self.subTest(body):
                web._open = lambda q, t, b=body: (200, b); self.env()
                with self.assertRaises(web.ApiError): D.PROVIDER.send("POST", "x", [{}])
        with self.assertRaises(web.ApiError): D.parse("competitors", {"result": [{"items": [{"domain": "a.example", "full_domain_metrics": "?"}]}]}, "")
        self.assertEqual(D.parse("serp", {"result": None}, "")["serp_observations"], [])

    def test_validation(self):
        ok = {"location_code": 2840, "language_code": "en"}
        for n, p, t in (("serp", {"keyword": "site:x.example", **ok}, "operators"), ("serp", {"keyword": '"exact phrase"', **ok}, "operators"), ("serp", {"keyword": "a", "depth": 500, **ok}, "depth"), ("serp", {"keyword": "a", "people_also_ask_click_depth": 4, **ok}, "unknown field"), ("keyword_overview", {"keywords": ["a"] * 701, **ok}, "limit is 700"),
                        ("keyword_overview", {"keywords": ["a"]}, "location"), ("ranked_keywords", {"target": "not a domain", **ok}, "isn't a domain"), ("site_audit", {"target": "a.example"}, "max_crawl_pages"), ("related_keywords", {"keyword": "a", "limit": 0, **ok}, "whole number"), ("nope", {}, "unknown endpoint"), ("backlink_history", {"target": "a.example", "date_from": "2026-02-01", "date_to": "2026-01-01"}, "after")):
            with self.subTest(n + t): self.assertIn(t, "; ".join(D.validate(n, p)))
        for good in ("e-bike repair", "24/7 bike help", "what's an e-bike"): self.assertEqual(D.validate("serp", {"keyword": good, **ok}), [])

    def test_unsupported_features_are_refused_with_a_reason(self):
        _, r = self.client(); e, out = self.quiet(fetch.make_plan, r, [{"endpoint": "LLM Responses", "params": {}, "why": "x"}]); self.assertIn("highest cost can't be known", out)

    def test_repeats_and_cache(self):
        self.env(); c, r = self.client(); self.start()
        p = self.plan(r, KW, ("keyword_overview", {"keywords": ["Bike Repair Near Me", "new search"]}), ("serp", {"keyword": "x y"}), ("serp", {"keyword": "X  Y"})); self.assertEqual(len(p["send"]), 3); self.assertEqual(p["send"][1]["params"]["keywords"], ["new search"])
        self.go(r, p); n = len(self.net.paid()); self.assertEqual(n, 3)
        q = self.plan(r, KW, ("serp", {"keyword": "x y"})); self.assertEqual(q["send"], []); self.go(r, p); self.assertEqual(len(self.net.paid()), n, "running a finished plan again sends nothing")
        for f in (c / "cache/api").glob("*.meta.json"): m = load_json(f); m["retrieved"] = "2020-01-01T00:00:00+00:00"; save_json(f, m)
        self.assertEqual(len(self.plan(r, KW)["send"]), 1, "old results are fetched again")

    def test_cache_and_plans_belong_to_one_client(self):
        self.env(); a, ra = self.client(); b, rb = self.client("Northwind Example Dental"); self.start(); p = self.plan(ra, KW); self.go(ra, p)
        self.assertEqual(len(self.plan(rb, KW)["send"]), 1); (rb / "plans").mkdir(exist_ok=True); shutil.copy(ra / "plans" / f"{p['id']}.json", rb / "plans"); e, out = self.go(rb, p); self.assertIn("another client", out)
        t = json.dumps(load_json(rb / "dataset.json")); self.assertNotIn("bike repair near me", t)

    def test_requests_run_together_but_within_limits(self):
        self.env(); c, r = self.client(); self.start(); self.net.delay = .03; self.go(r, self.plan(r, *[("maps", {"keyword": f"bike shop {i}"}) for i in range(10)])); self.assertTrue(1 < self.net.peak <= 4, self.net.peak)

    def test_everything_lands_with_its_source(self):
        self.env(MAX_RUN_COST_USD="5"); c, r = self.client(limit=5); self.start(); names = [n for n in replies.SAMPLES if not D.E[n]["collect"]]
        log, _ = self.go(r, self.plan(r, *[(n, replies.SAMPLES[n]) for n in names]), 5); self.assertEqual({x["state"] for x in log}, {"done"}, log)
        d = load_json(r / "dataset.json"); ids = {s["id"] for s in d["sources"]}
        for s in d["sources"]:
            for k in ("provider", "endpoint", "retrieved", "geography", "kind", "limits"): self.assertTrue(s[k], (s, k))
        for sec, rows in d["research"].items(): self.assertTrue(all(x["src"] in ids for x in rows), sec)
        self.assertTrue(all(s["kind"] == "estimate" for s in d["series"].values())); self.assertEqual(d["series"]["dataforseo-usa-en"]["start"], "2025-01-01")
        ai = d["research"]["ai_citations"]; self.assertFalse(any("answer_text" in x for x in ai)); self.assertFalse(any("?" in (x["url"] or "") for x in ai)); self.assertTrue({"client", "competitor"} <= {x["owner"] for x in ai})
        self.assertFalse(d["ai_tests"], "provider observations are not counted as hand-run tests")
        d["limitations"] = ["No Search Console data."]; d["meta"]["opportunity_count_reason"] = "Test."; save_json(r / "dataset.json", d); out = self.cli("qc.py", "dataset", r); self.assertIn("0 failures", out)

    def test_queued_results(self):
        self.env(); c, r = self.client(); self.start(); p = self.plan(r, ("serp_queued", {"keyword": "bike repair"}), ("site_audit", {"target": replies.SITE, "max_crawl_pages": 20})); log, _ = self.go(r, p)
        self.assertEqual({x["state"] for x in log}, {"queued"}); n = len(self.net.paid()); self.assertEqual(self.plan(r, ("serp_queued", {"keyword": "bike repair"}))["send"], [], "a queued request isn't sent twice")
        self.net.queue = [replies.error(40602, "in queue")]; log, _ = self.quiet(fetch.collect, r); self.assertEqual(sorted(x["state"] for x in log), ["done", "waiting"]); log, _ = self.quiet(fetch.collect, r); self.assertEqual([x["state"] for x in log], ["done"])
        self.assertEqual(len(self.net.paid()), n); i = {x["issue"] for x in load_json(r / "dataset.json")["research"]["technical"]}; self.assertIn("Canonical points to another site", i); self.assertTrue(any("indexed" in x for x in i))

    def test_sandbox_is_free_and_kept_apart(self):
        self.env(ALLOW_PAID_REQUESTS="false", MAX_RUN_COST_USD="0", MAX_MONTHLY_COST_USD="0"); c, r = self.client(limit=0); p = self.plan(r, KW); before = (r / "dataset.json").read_text(); log, out = self.quiet(fetch.run_plan, r, p["id"], True)
        self.assertIn("SANDBOX", out); self.assertTrue(all("sandbox.dataforseo.com" in x[1] for x in self.net.calls)); self.assertEqual((r / "dataset.json").read_text(), before); self.assertEqual(len(self.plan(r, KW)["send"]), 1, "test data never counts as a stored result")
        self.assertEqual(budget.summary(c)["month_spent"], 0); d = load_json(r / "dataset.json"); d["limitations"] = ["x"]; d["sources"] = [{"id": "s", "provider": "dataforseo", "endpoint": "e", "retrieved": "2026-01-01", "geography": "USA", "kind": "estimate", "sandbox": True}]; save_json(r / "dataset.json", d); self.assertIn("sandbox data is made up", self.cli("qc.py", "dataset", r, ok=False))

    def test_wrong_label_is_stopped(self):
        c, r = self.client(); d = load_json(r / "dataset.json"); d["limitations"] = ["x"]; d["sources"] = [{"id": "s", "provider": "dataforseo", "endpoint": "e", "retrieved": "2026-01-01", "geography": "USA", "kind": "measured"}]; d["research"] = {"rankings": [{"query": "a", "src": "other"}]}; save_json(r / "dataset.json", d)
        out = self.cli("qc.py", "dataset", r, ok=False); self.assertIn("never measured", out); self.assertIn("which source", out)


if __name__ == "__main__": unittest.main()
