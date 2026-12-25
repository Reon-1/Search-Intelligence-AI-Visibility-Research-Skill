import json, os, socket, stat, urllib.error
from helpers import *


class Credentials(Case):
    def test_no_credentials_everything_free_still_works(self):
        c, r = self.client()
        out = self.cli("connect.py", "detect", "--client", c)
        self.assertIn("Off            DataForSEO", out); self.assertIn("Available      CSV and Excel files", out)
        self.assertIn("Settings are valid", self.cli("connect.py", "validate", "--client", c))
        self.assertEqual(self.net.calls, [])

    def test_missing_half_is_named_and_nothing_is_sent(self):
        self.env(); del os.environ["DATAFORSEO_PASSWORD"]
        out = self.cli("connect.py", "validate", ok=False)
        self.assertIn("DATAFORSEO_PASSWORD", out); self.assertNotIn(LOGIN, out)
        c, r = self.client(); self.start(); p = self.plan(r, KW)
        budget.approve(p["id"], 1, "Owner")
        with self.assertRaises(web.ApiError) as e: self.quiet(fetch.run_plan, r, p["id"])
        self.assertIn("DATAFORSEO_PASSWORD", str(e.exception)); self.assertEqual(self.net.calls, [])

    def test_placeholder_counts_as_missing(self):
        self.env(DATAFORSEO_LOGIN="your_login", DATAFORSEO_PASSWORD="<password>")
        self.assertIsNone(cr.find(D.PROVIDER.env))

    def test_invalid_credentials_stop_the_run_without_cost(self):
        self.env(); c, r = self.client(); self.start(); p = self.plan(r, KW); budget.approve(p["id"], 1, "Owner")
        real = web._open
        web._open = lambda q, t: replies.error(0, "You are not Authorized", http=401, top=40100)
        with self.assertRaises(web.ApiError) as e: self.quiet(fetch.run_plan, r, p["id"])
        web._open = real
        self.assertIn("login or password is wrong", str(e.exception)); self.assertNotIn(PASSWORD, str(e.exception))
        self.assertEqual(budget.summary(c)["month_spent"], 0)

    def test_disabled_provider_sends_nothing(self):
        self.env(DATAFORSEO_ENABLED="false"); c, r = self.client(); self.start(); p = self.plan(r, KW); budget.approve(p["id"], 1, "Owner")
        e, out = self.quiet(fetch.run_plan, r, p["id"])
        self.assertIsInstance(e, SystemExit); self.assertIn("DATAFORSEO_ENABLED", out); self.assertEqual(self.net.calls, [])
        with self.assertRaises(web.ApiError): D.PROVIDER.user()

    def test_order_of_places_and_no_mixing_between_clients(self):
        (a, _), (b, _) = self.client("Cedar Lane Cycles"), self.client("Northwind Example Dental")
        self.env()
        (a / ".env").write_text(f"DATAFORSEO_LOGIN=a-login@x.example\nDATAFORSEO_PASSWORD={PASSWORD}\n")
        self.assertEqual(cr.find(D.PROVIDER.env, a)["DATAFORSEO_LOGIN"], "a-login@x.example")
        self.assertEqual(cr.find(D.PROVIDER.env, b)["DATAFORSEO_LOGIN"], LOGIN)
        (a / ".env").write_text("DATAFORSEO_LOGIN=a-login@x.example\n")
        self.assertIsNone(cr.find(D.PROVIDER.env, a), "a half-filled client file must not be completed from another account")

    def test_private_env_file_and_mounted_secret_files(self):
        f = self.tmp / "my.env"; f.write_text(f'export DATAFORSEO_LOGIN="{LOGIN}"\nDATAFORSEO_PASSWORD=\'{PASSWORD}\' \n# note\nMAX_RUN_COST_USD=0.5 # half\n'); f.chmod(0o600)
        os.environ["SI_ENV_FILE"] = str(f)
        x = cr.find(D.PROVIDER.env); self.assertEqual((x["DATAFORSEO_PASSWORD"], x.source), (PASSWORD, "private .env")); self.assertEqual(str(cr.money("MAX_RUN_COST_USD")), "0.5")
        self.assertNotIn(PASSWORD, repr(x)); self.assertNotIn(PASSWORD, str(x)); del os.environ["SI_ENV_FILE"]
        for n, v in (("LOGIN", LOGIN), ("PASSWORD", PASSWORD)):
            q = self.tmp / n; q.write_text(v + "\n"); os.environ[f"DATAFORSEO_{n}_FILE"] = str(q)
        self.assertEqual(cr.find(D.PROVIDER.env).source, "secret file")

    def test_configure_makes_a_private_empty_file_once(self):
        out = self.cli("connect.py", "configure"); f = self.tmp / "home/.config/search-intelligence/.env"
        self.assertTrue(f.exists())
        if os.name == "posix": self.assertEqual(stat.S_IMODE(f.stat().st_mode), 0o600)
        self.assertEqual({k: v for k, v in cr.parse_env(f).items() if v}, {"DATAFORSEO_ENABLED": "false", "ALLOW_PAID_REQUESTS": "false", "MAX_RUN_COST_USD": "0", "MAX_MONTHLY_COST_USD": "0"})
        f.write_text("X=1"); self.assertIn("already exists", self.cli("connect.py", "configure")); self.assertEqual(f.read_text(), "X=1")

    @unittest.skipUnless(os.name == "posix", "file permissions differ on Windows")
    def test_open_permissions_and_bad_values_are_reported(self):
        f = self.tmp / "e"; f.write_text("MAX_RUN_COST_USD=lots\nALLOW_PAID_REQUESTS=maybe\nODD=1\n"); f.chmod(0o644); os.environ["SI_ENV_FILE"] = str(f)
        out = self.cli("connect.py", "validate", ok=False)
        for t in ("chmod 600", "plain number", "true or false", "ODD"): self.assertIn(t, out)

    def test_redaction(self):
        cr.remember(LOGIN, PASSWORD); tok = base64.b64encode(f"{LOGIN}:{PASSWORD}".encode()).decode()
        for t in (f"Authorization: Basic {tok}", f"https://{LOGIN}:{PASSWORD}@api.example/x", "https://ssl.bing.com/x?siteUrl=a&apikey=" + "0123456789abcdef", f"oops {PASSWORD}", '{"private_key": "abcdefgh"}', "Bearer ya29.abcdefghijk"):
            r = cr.redact(t)
            for s in (PASSWORD, tok, "0123456789abcdef", "abcdefgh", "ya29"): self.assertNotIn(s, r)

    def test_secrets_never_reach_any_file_or_output(self):
        self.env(); c, r = self.client(); self.start(); p = self.plan(r, KW, ("serp", {"keyword": "bike repair"}))
        self.net.queue = [urllib.error.URLError(OSError(f"proxy said {PASSWORD}"))]
        _, out = self.go(r, p); tok = base64.b64encode(f"{LOGIN}:{PASSWORD}".encode()).decode()
        self.assertTrue(any("Authorization" in x[3] for x in self.net.calls))
        text = out + "".join(f.read_text("utf-8", "replace") for f in self.tmp.rglob("*") if f.is_file())
        for s in (PASSWORD, LOGIN, tok): self.assertNotIn(s, text)

    def test_credentials_only_go_to_the_right_host_and_never_follow_redirects(self):
        with self.assertRaises(web.ApiError): web.call("GET", "https://evil.example/v3/x", {"api.dataforseo.com"}, {"Authorization": "Basic x"})
        with self.assertRaises(web.ApiError): web.call("GET", "http://api.dataforseo.com/v3/x", {"api.dataforseo.com"})
        self.assertIsNone(web._NoRedirect().redirect_request(None, None, 302, "", {}, "https://evil.example"))

    def test_crash_shows_one_clean_line(self):
        cr.remember(PASSWORD)
        def boom(): raise RuntimeError("failed with " + PASSWORD)
        e, out = self.quiet(cr.guard, boom)
        self.assertEqual(e.code, 1); self.assertNotIn(PASSWORD, out); self.assertNotIn("Traceback", out)


if __name__ == "__main__": unittest.main()
