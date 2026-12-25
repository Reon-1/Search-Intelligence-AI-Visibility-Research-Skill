"""Fake providers and throwaway folders. No test can reach the network: every request ends in Fake, or fails."""
import base64, contextlib, io, json, os, shutil, subprocess, sys, tempfile, threading, time, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "scripts"
sys.path[:0] = [str(S), str(Path(__file__).resolve().parent)]
EX = ROOT / "assets/example"
LOGIN, PASSWORD = "user" + "@login.example", "Fict10nal" + "-Passw0rd-9x"          # split, so the secret scanner can stay strict
NAMES = ("DATAFORSEO_LOGIN", "DATAFORSEO_PASSWORD", "DATAFORSEO_ENABLED", "ALLOW_PAID_REQUESTS", "MAX_RUN_COST_USD", "MAX_MONTHLY_COST_USD", "GOOGLE_APPLICATION_CREDENTIALS", "GA4_PROPERTY_ID", "BING_WEBMASTER_API_KEY", "SI_ENV_FILE", "SI_STATE_DIR", "DATAFORSEO_PASSWORD_FILE", "DATAFORSEO_LOGIN_FILE")
import budget, connect, credentials as cr, fetch, web                      # noqa: E402
from providers import dataforseo as D                                          # noqa: E402
from silib import load_json, save_json                                          # noqa: E402
import replies                                                                 # noqa: E402

READY = {"DATAFORSEO_LOGIN": LOGIN, "DATAFORSEO_PASSWORD": PASSWORD, "DATAFORSEO_ENABLED": "true", "ALLOW_PAID_REQUESTS": "true", "MAX_RUN_COST_USD": "1", "MAX_MONTHLY_COST_USD": "5"}


class Fake:
    """Stands in for web._open. Records every request and answers from replies.py, or from a queue of prepared answers."""
    def __init__(self, balance=20):
        self.calls, self.queue, self.balance, self.lock, self.live, self.peak, self.delay = [], [], balance, threading.Lock(), 0, 0, 0
        self.cost = {}

    def __call__(self, req, timeout):
        path = req.full_url.split("/v3/", 1)[-1]
        body = json.loads(req.data) if req.data else None
        with self.lock:
            self.calls.append((req.get_method(), req.full_url, body, dict(req.headers)))
            self.live += 1; self.peak = max(self.peak, self.live)
            planned = self.queue.pop(0) if self.queue and path != "appendix/user_data" else None
        try:
            if self.delay: time.sleep(self.delay)
            if isinstance(planned, BaseException): raise planned
            if planned is not None: return planned
            j = replies.answer(path, body, self.balance)
            if path in self.cost: j["tasks"][0]["cost"] = self.cost[path]
            return 200, json.dumps(j).encode()
        finally:
            with self.lock: self.live -= 1

    def paid(self): return [c for c in self.calls if c[0] == "POST" and "sandbox." not in c[1] and "/on_page/pages" not in c[1] and "/on_page/non_indexable" not in c[1]]


class Case(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.tmp, True)
        self.old = dict(os.environ); self.addCleanup(self.restore)
        for n in NAMES: os.environ.pop(n, None)
        os.environ.update(HOME=str(self.tmp / "home"), USERPROFILE=str(self.tmp / "home"), SI_STATE_DIR=str(self.tmp / "state"))
        (self.tmp / "home").mkdir(); cr._known.clear()
        self.net = Fake(); self.real = web._open; web._open = self.net; self.wait = fetch.WAIT; fetch.WAIT = 0

    def restore(self):
        os.environ.clear(); os.environ.update(self.old); web._open = self.real; fetch.WAIT = self.wait

    def env(self, **k): os.environ.update({**READY, **k})

    def client(self, name="Cedar Lane Cycles", limit=1):
        c = Path(self.cli("workspace.py", "init", self.tmp, name).strip())
        t = (EX / "profile.yaml").read_text().replace("Cedar Lane Cycles", name).replace("additional_limit: 0", f"additional_limit: {limit}")
        (c / "profile.yaml").write_text(t)
        return c, Path(self.cli("workspace.py", "new-run", c, "full").strip())

    def cli(self, *a, ok=True):
        r = subprocess.run([sys.executable, str(S / a[0]), *map(str, a[1:])], capture_output=True, text=True)
        if ok is not None: self.assertEqual(r.returncode == 0, ok, r.stdout + r.stderr)
        return r.stdout + r.stderr

    def quiet(self, f, *a, **k):
        """(result or exit code, everything printed)"""
        o = io.StringIO()
        with contextlib.redirect_stdout(o), contextlib.redirect_stderr(o):
            try: r = f(*a, **k)
            except SystemExit as e: r = e
        return r, o.getvalue()

    def plan(self, run, *reqs):
        p, _, _ = fetch.make_plan(run, [{"endpoint": e, "params": q, "why": "test"} for e, q in reqs]); return p

    def go(self, run, plan, max_usd=1, sandbox=False):
        budget.approve(plan["id"], max_usd, "Fictional Owner")
        return self.quiet(fetch.run_plan, run, plan["id"], sandbox)

    def start(self, spent=0): budget.start(spent)


KW = ("keyword_overview", {"keywords": ["bike repair near me", "e-bike battery not charging"]})
