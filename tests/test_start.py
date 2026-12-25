import types, venv, zipfile
import urllib.request
from helpers import *
import check_live, start
from silib import DataError

SITE = "https://www.cedarlanecycles.example"


class Start(Case):
    def begin(self, *a, ok=True): return self.cli("start.py", *a, "--root", self.tmp, ok=ok)
    def fill(self): (self.tmp / "clients/Cedar_Lane_Cycles/profile.yaml").write_text((EX / "profile.yaml").read_text())

    def test_from_nothing_to_a_run_in_two_commands(self):
        out = self.begin("Cedar Lane Cycles", "--website", "www.cedarlanecycles.example")
        self.assertIn("STILL NEEDED", out); self.assertNotIn("website address?", out); self.assertIn("\nA. ", out); self.assertIn("Recommend A", out); self.assertIn(SITE, (self.tmp / "clients/Cedar_Lane_Cycles/profile.yaml").read_text())
        self.fill(); out = self.begin("cedar lane cycles", "--sources", "b", "--connected", "gsc", "--mode", "full")
        self.assertIn("FOUND", out); self.assertIn("official dealer", out, "restrictions are shown before work starts"); self.assertIn("mode-full.md", out)
        d = load_json(next((self.tmp / "clients/Cedar_Lane_Cycles/runs").glob("*/dataset.json"))); self.assertTrue(d["provider_status"])
        out = self.begin("Cedar Lane Cycles"); self.assertNotIn("\nA. ", out, "a returning client isn't asked again"); self.assertNotIn("STILL NEEDED", out); self.assertIn("refresh, content, verify or review", out)
        self.assertEqual(len(list((self.tmp / "clients").iterdir())), 1); self.assertEqual(self.net.calls, [])

    def test_every_later_mode(self):
        self.begin("Cedar Lane Cycles"); self.fill(); self.begin("Cedar Lane Cycles", "--sources", "A", "--mode", "full")
        for m in ("refresh", "content", "verify", "review"): self.assertIn(f"mode-{m}.md", self.begin("Cedar Lane Cycles", "--mode", m))

    def test_nothing_is_overwritten(self):
        self.begin("Cedar Lane Cycles"); self.fill(); f = self.tmp / "clients/Cedar_Lane_Cycles/profile.yaml"; b = f.read_bytes()
        self.assertIn("was kept", self.begin("Cedar Lane Cycles", "--website", "https://other.example")); self.assertEqual(f.read_bytes(), b)

    def test_a_later_mode_never_creates_an_empty_client(self):
        self.assertIn("no client folder", self.begin("Cedar Lane Cycels", "--mode", "refresh", ok=False)); self.assertFalse((self.tmp / "clients").exists())

    def test_an_incomplete_profile_gets_no_run(self):
        self.begin("Cedar Lane Cycles", "--mode", "full", "--sources", "A"); self.assertFalse(list((self.tmp / "clients").glob("*/runs/*")))

    def test_bare_python_gets_one_clear_step(self):
        v = self.tmp / "v"; venv.create(v, with_pip=False, symlinks=os.name != "nt"); py = v / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        r = subprocess.run([str(py), str(S / "start.py")], capture_output=True, text=True); self.assertEqual(r.returncode, 1); self.assertIn("--install", r.stdout); self.assertNotIn("Traceback", r.stdout + r.stderr)

    def test_install_outcomes(self):
        real = start.subprocess; self.addCleanup(setattr, start, "subprocess", real)
        def pretend(*codes):
            q = list(codes); start.subprocess = types.SimpleNamespace(run=lambda *a, **k: types.SimpleNamespace(returncode=q.pop(0), stdout="", stderr="error: externally-managed-environment"))
        pretend(0); self.assertEqual(self.quiet(start.install)[0], 0)
        pretend(1, 0, 0); c, out = self.quiet(start.install); self.assertEqual(c, 3); self.assertIn("USE THIS PYTHON", out)
        pretend(1, 0, 1); c, out = self.quiet(start.install); self.assertEqual(c, 1); self.assertIn("pypi.org", out)

    def test_page_checker_stays_on_the_site(self):
        h = check_live.StayOnSite("www.a.example"); go = lambda u: h.redirect_request(urllib.request.Request("https://www.a.example/x"), None, 301, "", {}, u)
        for u in ("https://a.example/x/", "https://www.a.example/y", "http://www.a.example/y"): self.assertTrue(go(u))
        for u in ("https://evil.example/", "http://127.0.0.1/", "http://169.254.169.254/latest", "https://a.example.evil.example/", "https://www.a.example:8080/", "file:///etc/passwd"):
            with self.subTest(u), self.assertRaises(DataError): go(u)

    def test_the_download_in_the_repository_is_current(self):
        """If this fails, run: python3 scripts/package.py all --out dist"""
        import package
        same = lambda b: b.replace(b"\r\n", b"\n")
        with zipfile.ZipFile(ROOT / f"{package.NAME}.zip") as z: have = {n.split("/", 1)[1]: same(z.read(n)) for n in z.namelist()}
        want = {f: same((ROOT / f).read_bytes()) for f in package.pick(ROOT, package.SKILL_FILES)[0]}
        self.assertEqual(sorted(have), sorted(want)); self.assertEqual([f for f in want if want[f] != have[f]], [])

    def test_links_in_the_guides_work_from_the_installed_copy(self):
        import package, re
        files = set(package.pick(ROOT, package.SKILL_FILES)[0])
        for f in ("README.md", "SETUP.md", "docs/USER_GUIDE.md"):
            for l in re.findall(r"\]\((?!https?:|#)([^)#]+)", (ROOT / f).read_text(encoding="utf-8")): self.assertIn((Path(f).parent / l).as_posix(), files, f)


if __name__ == "__main__": unittest.main()
