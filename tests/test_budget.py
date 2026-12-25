import concurrent.futures as cf, datetime as dt, socket, urllib.error
from decimal import Decimal
from helpers import *


class Money(Case):
    def spend(self, amount, key="k", plan="p", **k):
        return budget.reserve(amount, provider="dataforseo", account="a", client="c", run_id="r", plan_id=plan, endpoint="e", key=key, **k)

    def test_default_is_zero(self):
        self.assertEqual(len(budget.closed_gates()), 3)
        with self.assertRaises(budget.BudgetError): self.spend("0.01")

    def test_every_gate_alone_stops_a_request(self):
        for k, v in (("ALLOW_PAID_REQUESTS", "false"), ("MAX_RUN_COST_USD", "0"), ("MAX_MONTHLY_COST_USD", "0"), ("DATAFORSEO_ENABLED", "false")):
            with self.subTest(k):
                self.env(**{k: v}); c, r = self.client("Client " + k.replace("_", " ").title()); p = self.plan(r, KW)
                e, out = self.go(r, p); self.assertIsInstance(e, SystemExit); self.assertIn("nothing was sent", out)
        self.env(); c, r = self.client("Zero Limit Bikes", limit=0); p = self.plan(r, KW); e, out = self.go(r, p)
        self.assertIn("additional_limit", out); self.assertEqual(self.net.calls, [])

    def test_plan_is_free_and_shows_what_is_needed(self):
        self.env(); c, r = self.client(); p = self.plan(r, KW, ("serp", {"keyword": "bike repair"}))
        _, out = self.quiet(fetch.show_plan, p, c, {"spending": {"additional_limit": 1}}, ["ubersuggest"])
        for t in ("Requests: 2", "Why: test", "At most: $", "Cheaper: Ubersuggest", "serp_queued", "Budget left", "Ask the person"): self.assertIn(t, out)
        self.assertEqual(self.net.calls, [])

    def test_no_approval_no_request(self):
        self.env(); c, r = self.client(); self.start(); p = self.plan(r, KW)
        e, out = self.quiet(fetch.run_plan, r, p["id"]); self.assertIn("no approval", out); self.assertEqual(self.net.calls, [])

    def test_approval_expires_and_needs_a_name(self):
        with self.assertRaises(budget.BudgetError): budget.approve("p", 1, " ")
        with self.assertRaises(budget.BudgetError): budget.approve("p", 0, "Owner")
        budget.approve("p", 1, "Owner"); self.assertTrue(budget.approval("p"))
        f = self.tmp / "state/ledger.json"; d = load_json(f); d["approvals"]["p"]["at"] = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=25)).isoformat(); save_json(f, d)
        self.assertIsNone(budget.approval("p"))

    def test_changed_plan_loses_its_approval(self):
        self.env(); c, r = self.client(); self.start(); p = self.plan(r, KW); f = r / "plans" / f"{p['id']}.json"
        d = load_json(f); d["send"][0]["params"]["keywords"].append("something else"); save_json(f, d)
        e, out = self.go(r, p); self.assertIn("changed after it was made", out); self.assertEqual(self.net.calls, [])

    def test_new_ledger_asks_what_was_already_spent(self):
        self.env(); c, r = self.client(); p = self.plan(r, KW); log, out = self.go(r, p)
        self.assertIn("already spent this month", log[0]["detail"]); self.assertEqual(self.net.paid(), [])

    def test_run_month_and_approval_limits(self):
        self.env(MAX_RUN_COST_USD="0.05", MAX_MONTHLY_COST_USD="0.08"); self.start(); budget.approve("p", "0.02", "O"); budget.approve("q", 1, "O")
        self.spend("0.015")
        with self.assertRaisesRegex(budget.BudgetError, "approved amount"): self.spend("0.01", "k2")
        self.spend("0.03", "k3", "q")
        with self.assertRaisesRegex(budget.BudgetError, "one run"): self.spend("0.01", "k4", "q")
        os.environ["MAX_RUN_COST_USD"] = "1"
        with self.assertRaisesRegex(budget.BudgetError, "monthly"): self.spend("0.04", "k5", "q")

    def test_exhaustion_midway_keeps_what_was_paid_for(self):
        self.env(MAX_RUN_COST_USD="0.0125"); c, r = self.client(); self.start()
        p = self.plan(r, ("keyword_overview", {"keywords": ["a one"]}), ("serp", {"keyword": "bike repair"}), ("maps", {"keyword": "bike repair"})); log, out = self.go(r, p)
        st = {x["endpoint"]: x["state"] for x in log}; self.assertEqual(st["keyword_overview"], "done"); self.assertIn("skipped", st.values())
        self.assertLessEqual(budget.summary(c, r.name)["run_spent"], Decimal("0.0125")); self.assertTrue(load_json(r / "dataset.json")["sources"])

    def test_threads_cannot_overspend(self):
        self.env(MAX_RUN_COST_USD="0.05"); self.start(); budget.approve("p", 1, "O")
        def go(i):
            try: self.spend("0.01", f"k{i}"); return 1
            except budget.BudgetError: return 0
        with cf.ThreadPoolExecutor(16) as ex: self.assertEqual(sum(ex.map(go, range(40))), 5)

    def test_separate_programs_cannot_overspend(self):
        self.env(MAX_RUN_COST_USD="0.05"); self.start(); budget.approve("p", 1, "O")
        code = f"import sys; sys.path.insert(0, {str(S)!r}); import budget\nn = 0\nfor i in range(6):\n  try: budget.reserve('0.01', provider='d', account='a', client='c', run_id='r', plan_id='p', endpoint='e', key=sys.argv[1] + str(i)); n += 1\n  except budget.BudgetError: pass\nprint(n)"
        ps = [subprocess.Popen([sys.executable, "-c", code, str(i)], stdout=subprocess.PIPE, text=True) for i in range(4)]
        self.assertEqual(sum(int(p.communicate()[0]) for p in ps), 5)

    def test_reservation_is_made_before_the_request_leaves(self):
        self.env(); c, r = self.client(); self.start(); p = self.plan(r, KW); seen = []; real = self.net.__call__
        def spy(q, t):
            if "keyword_overview" in q.full_url: seen.append([e["status"] for e in load_json(self.tmp / "state/ledger.json")["entries"]])
            return self.net(q, t)
        web._open = spy; self.go(r, p); self.assertEqual(seen, [["reserved"]])

    def test_actual_cost_replaces_the_reservation(self):
        self.env(); c, r = self.client(); self.start(); self.go(r, self.plan(r, KW)); self.assertEqual(budget.summary(c)["month_spent"], Decimal("0.01"))
        u = [json.loads(x) for x in (c / "usage.jsonl").read_text().splitlines()]; self.assertEqual((u[0]["cost"], u[0]["status"]), ("0.010000", "settled"))

    def test_cost_above_reservation_stops_the_rest(self):
        self.env(); c, r = self.client(); self.start(); fetch.WORKERS, w = 1, fetch.WORKERS
        self.net.cost = {"dataforseo_labs/google/keyword_overview/live": .5}
        log, _ = self.go(r, self.plan(r, KW, ("maps", {"keyword": "bike repair"}))); fetch.WORKERS = w
        self.assertIn("warning", [x["state"] for x in log]); self.assertEqual(len(self.net.paid()), 1); self.assertEqual(budget.summary(c)["month_spent"], Decimal("0.5"))

    def test_timeout_counts_as_spent_and_is_not_repeated(self):
        self.env(); c, r = self.client(); self.start(); self.net.queue = [socket.timeout()]; log, _ = self.go(r, self.plan(r, KW))
        self.assertEqual(log[0]["state"], "failed"); self.assertEqual(len(self.net.paid()), 1); self.assertEqual(budget.summary(c)["month_spent"], Decimal("0.01224"))

    def test_unreachable_host_is_repeated_and_free(self):
        self.env(); c, r = self.client(); self.start(); self.net.queue = [urllib.error.URLError(ConnectionRefusedError())] * 2; log, _ = self.go(r, self.plan(r, KW))
        self.assertEqual(log[0]["state"], "done"); self.assertEqual(len(self.net.paid()), 3)

    def test_rate_limit_is_repeated_at_most_twice(self):
        self.env(); c, r = self.client(); self.start(); self.net.queue = [replies.error(40202)] * 5; log, _ = self.go(r, self.plan(r, KW))
        self.assertEqual(len(self.net.paid()), 3); self.assertEqual(log[0]["state"], "failed"); self.assertEqual(budget.summary(c)["month_spent"], 0)

    def test_empty_balance_or_unreadable_balance(self):
        self.env(); c, r = self.client(); self.start(); self.net.balance = 0; log, _ = self.go(r, self.plan(r, KW)); self.assertIn("balance", log[0]["detail"])
        self.net.balance = None; e, out = self.go(r, self.plan(r, KW)); self.assertIn("balance couldn't be read", out); self.assertEqual(self.net.paid(), [])

    def test_damaged_ledger_turns_paid_requests_off(self):
        self.env(); budget.start(0); budget.approve("p", 1, "O"); (self.tmp / "state/ledger.json").write_text("{broken")
        with self.assertRaisesRegex(budget.BudgetError, "can't be read"): self.spend("0.01")

    def test_client_log_counts_when_the_ledger_is_lost(self):
        self.env(MAX_MONTHLY_COST_USD="0.015"); c, r = self.client(); self.start(); self.go(r, self.plan(r, KW)); (self.tmp / "state/ledger.json").unlink(); self.start()
        log, _ = self.go(r, self.plan(r, ("maps", {"keyword": "a b"}), ("serp", {"keyword": "a b"}))); self.assertTrue(any("monthly limit" in x["detail"] for x in log))

    def test_old_prices_are_not_trusted(self):
        old = dt.date.fromisoformat(D.PRICES["checked"]) + dt.timedelta(D.PRICES["max_age_days"] + 1); q = {"keyword": "x", "location_code": 2840, "language_code": "en"}
        self.assertIsNone(D.max_cost("serp", q, None, old)[0]); u = replies.answer("appendix/user_data", None)["tasks"][0]["result"][0]
        self.assertIsNotNone(D.max_cost("keyword_overview", {"keywords": ["a"]}, u, old)[0]); self.assertIsNone(D.max_cost("serp", q, u, old)[0])

    def test_unpriceable_request_is_skipped(self):
        self.env(); c, r = self.client(); self.start(); keep = D.PRICES["checked"]; D.PRICES["checked"] = "2020-01-01"; self.addCleanup(D.PRICES.__setitem__, "checked", keep)
        log, _ = self.go(r, self.plan(r, ("serp", {"keyword": "bike repair"}))); self.assertEqual(log[0]["state"], "skipped"); self.assertEqual(self.net.paid(), [])

    def test_highest_price_rules(self):
        d = dt.date(2027, 1, 1); q = lambda n, **p: D.max_cost(n, p, None, d)[0]
        self.assertEqual(q("keyword_overview", keywords=["a"] * 100), Decimal("0.024")); self.assertEqual(q("related_keywords", keyword="a"), Decimal("0.024"), "a missing limit is priced at the provider's default of 100 rows")
        self.assertEqual(q("serp", keyword="a", depth=30, load_async_ai_overview=True), Decimal("0.010")); self.assertEqual(q("maps", keyword="a", depth=101), Decimal("0.004")); self.assertEqual(q("site_audit", target="a.example", max_crawl_pages=1000), Decimal("0.15"))
        self.assertEqual(q("ai_search_volume", keywords=["a"]), Decimal("0.0101")); self.assertEqual(D.max_cost("ai_search_volume", {"keywords": ["a"]}, None, dt.date(2027, 1, 20))[0], Decimal("0.0202"), "announced price rise")

    def test_limits_take_the_lowest_value_and_nonsense_is_zero(self):
        self.env(MAX_RUN_COST_USD="nan"); self.assertEqual(cr.money("MAX_RUN_COST_USD"), 0); os.environ["MAX_RUN_COST_USD"] = "-4"; self.assertEqual(cr.money("MAX_RUN_COST_USD"), 0)
        os.environ["MAX_RUN_COST_USD"] = "9"; f = self.tmp / "e"; f.write_text("MAX_RUN_COST_USD=2\nALLOW_PAID_REQUESTS=false\n"); os.environ["SI_ENV_FILE"] = str(f)
        self.assertEqual(cr.money("MAX_RUN_COST_USD"), 2); self.assertFalse(cr.flag("ALLOW_PAID_REQUESTS"))

    def test_saved_choice_without_paid_providers_is_respected(self):
        self.env(); c, r = self.client(); self.start(); connect.save_choice("B", c); e, out = self.go(r, self.plan(r, KW)); self.assertIn("setup choice is B", out); self.assertEqual(self.net.calls, [])


if __name__ == "__main__": unittest.main()
