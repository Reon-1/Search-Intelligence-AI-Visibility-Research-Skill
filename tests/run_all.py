#!/usr/bin/env python3
"""Runs the complete original self-test and every new test, side by side. No network, no accounts, no cost.
  python3 tests/run_all.py [-v]"""
import concurrent.futures as cf, os, re, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOBS = [("original self-test", [str(HERE.parent / "scripts/selftest.py")])] + [(p.stem, [str(p)]) for p in sorted(HERE.glob("test_*.py"))]


def go(job):
    t = time.time(); env = {k: v for k, v in os.environ.items() if not re.match(r"DATAFORSEO|MAX_|ALLOW_PAID|SI_|GOOGLE_APP|GA4_|BING_", k)}
    r = subprocess.run([sys.executable, *job[1]], capture_output=True, text=True, env={**env, "PYTHONDONTWRITEBYTECODE": "1"}); o = r.stdout + r.stderr
    n = len(re.findall(r"^PASS ", o, re.M)) or int((re.search(r"Ran (\d+) test", o) or [0, 0])[1]); return job[0], r.returncode, n, time.time() - t, o


if __name__ == "__main__":
    bad = total = 0
    with cf.ThreadPoolExecutor(min(len(JOBS), os.cpu_count() or 2)) as ex:
        for name, code, n, s, o in ex.map(go, JOBS):
            print(f"{'PASS' if not code else 'FAIL'}  {name}: {n} checks in {s:.0f} s"); bad += bool(code); total += n
            if code or "-v" in sys.argv: print(o)
    print(f"\n{'ALL PASSED' if not bad else f'{bad} GROUPS FAILED'}: {total} checks"); sys.exit(1 if bad else 0)
