#!/usr/bin/env python3
"""The one command to start with. Run it again after each step: it finds what is done and says what comes next.

  start.py                                     check this computer
  start.py --install                           install missing Python packages, then check again
  start.py "Client name" --website URL         find or create the client folder and list what is still needed
  start.py "Client name" --mode full           create the run when the profile is complete

Options: --root DIR (holds the 'clients' folder, default: here)   --connected gsc,ubersuggest (tools Claude can see now)
         --sources A|B|C|D|E (where data comes from, saved)       --from RUN_ID
It costs nothing, never asks for a password and never overwrites an answer."""
import argparse, contextlib, importlib.util, io, os, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGES = {"yaml": "pyyaml", "openpyxl": "openpyxl", "xlsxwriter": "xlsxwriter", "docx": "python-docx", "reportlab": "reportlab", "pypdf": "pypdf"}
ASK = {"business.website": "What is the website address?", "business.industry": "What does the business do?", "business.model": "Is it a local service, B2B, online shop, software, publisher, or a business with several locations?",
       "locations.primary_market": "Which country are the customers in?", "offerings": "What does it sell, most important first?", "audience": "Who are the best customers?", "languages": "Which languages can it serve customers in?",
       "conversion_goals": "What should a visitor do: call, book, ask for a quote or buy?", "pricing.policy": "Does it publish prices? If not, what should pages say instead?"}


def missing(): return [pip for mod, pip in PACKAGES.items() if importlib.util.find_spec(mod) is None]


def private_python():
    """A separate Python folder for this skill, used when the system Python doesn't accept packages."""
    d = Path(os.environ.get("SI_STATE_DIR") or Path.home() / ".local/share/search-intelligence") / "python"
    return d, d / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def install():
    """Exit code 0 if this Python now has everything, 3 if another Python has to be used."""
    req = ["-m", "pip", "install", "-q", "--disable-pip-version-check", "-r", str(HERE / "requirements.txt")]
    r = subprocess.run([sys.executable, *req], capture_output=True, text=True)
    importlib.invalidate_caches()
    if r.returncode == 0: print("Installed the missing packages."); return 0
    d, py = private_python()
    v = subprocess.run([sys.executable, "-m", "venv", str(d)], capture_output=True, text=True)
    if v.returncode == 0: r = subprocess.run([str(py), *req], capture_output=True, text=True)
    if v.returncode or r.returncode:
        why = ((v.stderr or v.stdout) if v.returncode else r.stderr).strip().splitlines()
        print("STOP  The packages couldn't be installed" + (f": {why[-1][:200]}" if why else "") + "\n      Allow Python package downloads (pypi.org) in your settings, then run this again."); return 1
    print(f"This Python doesn't accept packages, so the skill now has its own.\nUSE THIS PYTHON for every script:\n  \"{py}\""); return 3


def computer(do_install):
    if sys.version_info < (3, 10): print(f"STOP  Python {sys.version_info[0]}.{sys.version_info[1]} is too old. Install Python 3.10 or newer from python.org."); return 1
    gone = missing()
    if gone and do_install:
        c = install()
        if c: return c
        gone = missing()
    if gone:
        _, py = private_python()
        if py.exists() and Path(sys.prefix) != py.parent.parent: print(f"USE THIS PYTHON for every script:\n  \"{py}\""); return 3
        print(f"NEXT  Missing packages: {', '.join(gone)}. Run this again with --install."); return 1
    print(f"OK    Python {sys.version_info[0]}.{sys.version_info[1]} with every package it needs"); return 0


def find(root, name):
    """A folder path, or a name whatever its capitals."""
    from silib import load_json, slugify
    p = Path(name)
    if (p / "state.json").exists(): return p.resolve()
    for s in sorted((root / "clients").glob("*/state.json")):
        if s.parent.name.lower() == slugify(name).lower() or str(load_json(s).get("client", "")).lower() == name.lower(): return s.parent.resolve()


def client(a):
    import connect, workspace
    from silib import die, get_path, json, load_json, load_profile
    call = lambda *v: subprocess.run([sys.executable, str(HERE / "workspace.py"), *map(str, v)], capture_output=True, text=True)
    root = Path(a.root).resolve(); c = find(root, a.client)
    if not c:
        if a.mode and a.mode != "full": die(f"no client folder for {a.client} in {root / 'clients'}. Use --root, or attach the folder from last time.")
        r = call("init", root, a.client)
        if r.returncode: die((r.stderr or r.stdout).strip().replace("ERROR: ", ""))
        c = Path(r.stdout.strip()).resolve(); print(f"NEW   {c}")
    else: print(f"FOUND {c}")
    f = c / "profile.yaml"
    if a.website:
        site = a.website if "://" in a.website else "https://" + a.website; now = get_path(load_profile(f)[0], "business.website")
        if "FILL_IN" in str(now): f.write_text(f.read_text(encoding="utf-8").replace('website: "FILL_IN"', "website: " + json.dumps(site), 1), encoding="utf-8")
        elif str(now).rstrip("/") != site.rstrip("/"): print(f"NOTE  The profile says {now}, so it was kept. Change it there if {site} is right.")
    con = [x.strip() for x in a.connected.split(",") if x.strip()]
    if a.sources: connect.save_choice(a.sources, str(c))
    _, gone = load_profile(f); chosen = connect.preference(str(c))
    st = load_json(c / "state.json")
    if st["runs"]: print("RUNS  " + ", ".join(r["id"] for r in st["runs"]))
    if gone or not chosen:
        print("\nSTILL NEEDED. Read the website first, then ask only for the rest, in one message:")
        for k in gone: print(f"- {ASK.get(k, k)}  [{k}]")
        if not chosen:
            print("- Where should the data come from? Recommend " + ("B" if con else "A") + ".  [--sources]\n")
            connect.menu(str(c), con)
    if gone: print(f"\nNEXT  Fill in {f}\n      Also ask about limits and earlier work: {HERE.parent / 'assets/onboarding-questions.md'}\n      Then run this again with --mode."); return 0
    k = call("check", c); print("\n" + k.stdout.strip())
    if k.returncode: print("\nNEXT  Fix each PROBLEM in the profile, then run this again."); return 1
    if not chosen: print("\nNEXT  Run this again with --sources and the letter the person chose."); return 0
    if not a.mode: print("\nREADY Run this again with --mode " + ("refresh, content, verify or review" if st["runs"] else "full")); return 0
    r = call("new-run", c, a.mode, *(["--from", a.source] if a.source else []))
    if r.returncode: die((r.stderr or r.stdout).strip().replace("ERROR: ", ""))
    run = r.stdout.strip().splitlines()[-1]
    with contextlib.redirect_stdout(io.StringIO()): rows = connect.detect(str(c), con, run)
    print("\nDATA  Available now: " + ", ".join(x["provider"] for x in rows if x["state"] == "Available") + f"\n      Saved choice: {chosen}. {connect.CHOICES[chosen]}")
    print(f"READY {run}\nNEXT  Follow {HERE.parent / 'references' / ('mode-' + a.mode + '.md')}"); return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("client", nargs="?"); ap.add_argument("--website"); ap.add_argument("--root", default="."); ap.add_argument("--connected", default="")
    ap.add_argument("--sources", type=str.upper, choices=list("ABCDE")); ap.add_argument("--mode", choices=["full", "refresh", "content", "verify", "review"]); ap.add_argument("--from", dest="source"); ap.add_argument("--install", action="store_true")
    a = ap.parse_args(); code = computer(a.install)
    if code: return code
    if a.client: return client(a)
    print('READY In Claude, say: Research [business name] at [website]. Use free sources and spend $0.'); return 0


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    import credentials
    credentials.guard(lambda: sys.exit(main()))
