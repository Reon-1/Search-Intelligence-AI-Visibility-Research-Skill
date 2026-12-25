import zipfile
from helpers import *
import package, secretscan


class Packages(Case):
    def copy(self):
        r = self.tmp / "skill"; shutil.copytree(ROOT, r, ignore=shutil.ignore_patterns("__pycache__", ".git", "examples")); return r

    def pack(self, root, what, *a, ok=True):
        r = subprocess.run([sys.executable, str(root / "scripts/package.py"), what, *map(str, a), "--out", str(self.tmp / "out")], capture_output=True, text=True); self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr); return r.stdout + r.stderr

    def names(self, pat):
        with zipfile.ZipFile(next((self.tmp / "out").glob(pat))) as z: return z.namelist()

    def test_only_listed_files_go_in(self):
        r = self.copy(); (r / ".env").write_text(f"DATAFORSEO_PASSWORD={PASSWORD}\n"); (r / "clients/acme").mkdir(parents=True); (r / "clients/acme/state.json").write_text("{}"); (r / "notes.txt").write_text("x"); (r / "scripts/client-data.csv").write_text("x"); (r / "references/service-account.md.json").write_text("{}")
        out = self.pack(r, "skill"); self.pack(r, "source"); self.assertIn("Left out", out)
        for pat in ("search-intelligence-ai-visibility.zip", "*-source.zip"):
            n = self.names(pat); self.assertFalse([x for x in n if x.endswith("/.env") or "clients/acme" in x or "notes" in x or x.endswith("client-data.csv") or "__pycache__" in x], n); self.assertIn("search-intelligence-ai-visibility/SKILL.md", n); self.assertIn("search-intelligence-ai-visibility/.env.example", n); self.assertIn("search-intelligence-ai-visibility/LICENSE", n)
        s = self.names("*-source.zip")
        for f in ("README.md", "SETUP.md", "SECURITY.md", "CHANGELOG.md", ".gitignore", "tests/run_all.py", ".github/workflows/tests.yml", "references/providers/dataforseo.md"): self.assertIn("search-intelligence-ai-visibility/" + f, s)
        self.assertFalse([x for x in self.names("search-intelligence-ai-visibility.zip") if "/tests/" in x])

    def test_a_secret_in_a_listed_file_stops_the_package(self):
        r = self.copy(); f = r / "references/analysis.md"; f.write_text(f.read_text() + "\nDATAFORSEO_PASSWORD=" + PASSWORD); out = self.pack(r, "skill", ok=False); self.assertIn("references/analysis.md", out); self.assertNotIn(PASSWORD, out); self.assertFalse(list((self.tmp / "out").glob("*")) if (self.tmp / "out").exists() else [])

    def test_your_own_credentials_are_found_in_any_form(self):
        self.env(); f = self.tmp / "x.md"; f.write_text(f"see {PASSWORD} here"); self.assertTrue(secretscan.scan([f])); f.write_text("nothing"); self.assertFalse(secretscan.scan([f]))

    def test_filled_example_file_is_refused(self):
        r = self.copy(); f = r / ".env.example"; f.write_text(f.read_text().replace("DATAFORSEO_LOGIN=", "DATAFORSEO_LOGIN=abcd")); self.pack(r, "source", ok=False)

    def test_private_names_are_refused(self):
        r = self.copy(); f = r / "references/reports.md"; f.write_text(f.read_text() + "\nAs we did for Fictional Secret Client Ltd."); t = self.tmp / "terms"; t.write_text("Fictional Secret Client\n"); self.assertIn("private name", self.pack(r, "skill", "--private-terms", t, ok=False))

    def test_scanner(self):
        fake = {"aws": "AKIA" + "ABCDEFGHIJKLMNOP", "key": "-----BEGIN " + "RSA PRIVATE KEY-----", "jwt": "eyJ" + "a" * 20 + ".eyJ" + "b" * 20 + "." + "c" * 20, "url": "https://me" + ":hunter22x@api.example", "google": "AIza" + "x" * 35, "sa": '{"type": "service_' + 'account"}'}
        for n, t in fake.items(): self.assertTrue(list(secretscan.scan_bytes("f.txt", t.encode())), n)
        for t in ("https://example.com/a?b=c", "DATAFORSEO_PASSWORD=\nDATAFORSEO_LOGIN=\n", "password: ask the owner"): self.assertEqual(list(secretscan.scan_bytes("f.txt", t.encode())), [], t)
        for n in (".env", "a/.env.local", "x/id_rsa", "k.pem", "client_secret_1.json"): self.assertTrue(list(secretscan.scan_bytes(n, b"")), n)
        self.assertEqual(list(secretscan.scan_bytes(".env.example", b"")), [])

    def test_client_backup_has_no_credentials_and_no_other_client(self):
        self.env(); a, ra = self.client(); b, rb = self.client("Northwind Example Dental"); (a / ".env").write_text(f"DATAFORSEO_LOGIN={LOGIN}\nDATAFORSEO_PASSWORD={PASSWORD}\n"); (a / "inputs/client_secret.json").write_text("{}"); self.start(); self.go(ra, self.plan(ra, KW)); out = self.cli("workspace.py", "export", a, self.tmp / "out"); self.assertIn("PRIVATE", out)
        with zipfile.ZipFile(next((self.tmp / "out").glob("PRIVATE_*.zip"))) as z: n, t = z.namelist(), b"".join(z.read(x) for x in z.namelist()).decode("utf-8", "replace")
        self.assertTrue(all(x.startswith("clients/Cedar_Lane_Cycles/") for x in n)); self.assertFalse([x for x in n if ".env" in x or "client_secret" in x]); self.assertTrue([x for x in n if "cache/api/" in x])
        for s in (PASSWORD, LOGIN, "Northwind"): self.assertNotIn(s, t)
        back = self.tmp / "restored"; zipfile.ZipFile(next((self.tmp / "out").glob("PRIVATE_*.zip"))).extractall(back); self.assertIn("Cedar Lane Cycles", self.cli("workspace.py", "status", back / "clients/Cedar_Lane_Cycles"))

    def test_backup_with_a_secret_inside_is_refused(self):
        a, r = self.client(); (a / "inputs/note.txt").write_text("password" + " = Sup3rSecretValue99"); self.cli("workspace.py", "export", a, self.tmp / "out", ok=False)

    def test_another_client_is_caught_in_reports(self):
        a, r = self.client(); self.client("Northwind Example Dental"); d = load_json(r / "dataset.json"); d["limitations"] = ["As for Northwind Example Dental."]; save_json(r / "dataset.json", d); self.assertIn("names another client", self.cli("qc.py", "dataset", r, ok=False))

    def test_repository_is_clean_and_consistent(self):
        import re, yaml
        self.assertEqual(secretscan.scan([ROOT]), [])
        t = (ROOT / "SKILL.md").read_text(); h = yaml.safe_load(t.split("---")[1]); self.assertEqual(h["name"], "search-intelligence-ai-visibility"); self.assertLessEqual(len(h["description"]), 1024); self.assertLess(t.count("\n"), 500)
        v = (ROOT / "VERSION").read_text().strip(); self.assertIn(f"## {v}", (ROOT / "CHANGELOG.md").read_text())
        for f in ROOT.rglob("*.md"):
            for l in re.findall(r"`((?:references|assets|scripts|docs|tests)/[\w./-]+\.\w+)`", f.read_text()): self.assertTrue((ROOT / l).exists(), f"{f.name} mentions {l}")
        g = (ROOT / ".gitignore").read_text()
        for x in (".env", "clients/", "*.pem", "!.env.example"): self.assertIn(x, g.splitlines())
        doc = (ROOT / "references/providers/dataforseo.md").read_text(); self.assertEqual([n for n in D.E if f"`{n}`" not in doc], [])


if __name__ == "__main__": unittest.main()
