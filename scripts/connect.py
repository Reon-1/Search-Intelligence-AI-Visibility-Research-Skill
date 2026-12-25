#!/usr/bin/env python3
"""First-run setup. Shows what is connected, offers choices A to E, and remembers the answer.

  connect.py detect [--client DIR] [--connected gsc,ubersuggest] [--run RUN]   what works, what's missing, what may cost money
  connect.py menu [--client DIR] [--connected ...]                             the five choices. Says so if one is already saved
  connect.py choose A|B|C|D|E [--client DIR]                                   remember a choice. Never holds a secret
  connect.py configure                                                         create an empty private .env file to fill in yourself
  connect.py validate [--client DIR] [--live]                                  check settings. --live makes one free request per provider
  connect.py route TASK [--client DIR] [--connected ...]                       best source for a task

--connected lists the tools Claude can see in this session. Connections are never assumed from last time."""
import argparse, os, shutil, sys
from pathlib import Path
import budget, credentials as cr, web
from providers import registry, choose, ROUTES
from silib import *

CHOICES = {"A": "Free: public research and files you upload", "B": "Accounts and tools already connected (MCP)", "C": "Your own DataForSEO account (paid, optional)", "D": "Combine everything available", "E": "Skip for now"}
SETTINGS = {"DATAFORSEO_LOGIN", "DATAFORSEO_PASSWORD", "DATAFORSEO_ENABLED", "ALLOW_PAID_REQUESTS", "MAX_RUN_COST_USD", "MAX_MONTHLY_COST_USD", "GOOGLE_APPLICATION_CREDENTIALS", "GA4_PROPERTY_ID", "BING_WEBMASTER_API_KEY"}


def _prefs(client):
    """A client's own choice wins over the general one. Both hold a letter and a date, nothing else."""
    if client and (Path(client) / "state.json").exists():
        p = load_json(Path(client) / "state.json").get("preferences")
        if p: return p
    f = budget.state_dir() / "preferences.json"
    return load_json(f) if f.exists() else {}


def preference(client=None): return _prefs(client).get("setup")


def save_choice(letter, client=None):
    x = {"setup": letter, "chosen": dt.date.today().isoformat()}
    if client:
        f = Path(client) / "state.json"; s = load_json(f); s["preferences"] = x; save_json(f, s)
    else: save_json(budget.state_dir() / "preferences.json", x)


def allowed(p, letter):
    """Which providers a saved choice includes."""
    if letter in ("A", "E"): return p.kind in ("file", "web")
    if letter == "B": return p.paid != "paid"
    if letter == "C": return p.kind in ("file", "web") or p.id == "dataforseo"
    return True


def table(client, connected):
    """One row per provider: what it is for, whether it works now, what it may cost."""
    out = []
    for p in registry().values():
        s, d = p.status(client, connected)
        c = {"free": "Free", "plan": "Uses your plan's allowance", "paid": "Paid. Needs approval each time"}[p.paid]
        if p.id == "dataforseo" and s == "ready":
            g = budget.closed_gates(client)
            d += ". Paid requests are off: " + "; ".join(g) if g else ". Paid requests are possible after approval"
        out.append({"id": p.id, "provider": p.name, "state": {"ready": "Available", "always": "Available", "needs_connection": "Not connected", "needs_credentials": "Not set up", "disabled": "Off"}[s], "evidence": "that of the source" if p.id in ("composio", "mcp") else p.evidence, "cost": c, "detail": d,
                    "used_for": ", ".join(ROUTES[k][0] if k in ROUTES else k for k, v in p.capabilities.items() if v == "working")})
    return out


def detect(client, connected, run=None):
    rows = table(client, connected)
    for r in rows: print(f"{r['state']:15}{r['provider']:28}{r['cost']}\n{'':15}{r['detail']}")
    print("\nBest source now for each task")
    letter = preference(client)
    for t, (what, _) in ROUTES.items():
        ok = [p.name for p, u, _, _ in choose(t, client, connected) if u and p.id != "manual" and (not letter or allowed(p, letter))]
        print(f"  {what}: " + (ok[0] if ok else "nothing connected. An export or upload works"))
    if run:
        ds = Dataset(Path(run) / "dataset.json"); ds.d["provider_status"] = [{**r, "checked": dt.date.today().isoformat()} for r in rows]; save_json(ds.path, ds.d); print("\nSaved in this run for the workbook.")
    return rows


def menu(client, connected):
    l = preference(client)
    if l: print(f"SAVED CHOICE: {l}. {CHOICES[l]}. Don't ask again unless the person wants to change it."); return
    rows = {r["id"]: r for r in table(client, connected)}
    on = [r["provider"] for r in rows.values() if r["state"] == "Available" and r["id"] not in ("manual", "web")]
    print("How should this research get its data? Nothing here is required, and nothing is spent without a separate yes.\n")
    notes = {"A": "Works now. Can't show search volume or backlinks unless you upload them.", "B": "Connected now: " + (", ".join(on) or "none seen yet. Connect them in your Claude settings"), "C": f"{rows['dataforseo']['detail']}. Adds volume, rankings, local, backlink and AI citation data.", "D": "Free and connected sources first. DataForSEO only fills gaps, if you set it up.", "E": "Same as A. You can choose later."}
    for k, v in CHOICES.items(): print(f"{k}. {v}\n   {notes[k]}")
    print("\nNever send a password, API key or .env file in the chat.")


def configure():
    f = Path(os.environ.get("SI_ENV_FILE") or Path.home() / ".config/search-intelligence/.env")
    if f.exists(): print(f"{f} already exists, so it was left as it is."); return
    f.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(f, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as o: o.write((cr.SKILL / ".env.example").read_text(encoding="utf-8"))
    print(f"Created {f}. Only your account can read it.\nOpen it in a text editor and fill in what you need. Don't paste its contents into a chat.\nThen run: connect.py validate")


def validate(client, live):
    bad, note = [], []
    for p in filter(None, [cr.personal_env_path(), Path(client) / ".env" if client and (Path(client) / ".env").exists() else None]):
        env = cr.parse_env(p)
        if cr.loose_permissions(p): bad.append(f"other users of this computer can read {p}. Run: chmod 600 \"{p}\"")
        for k in sorted(set(env) - SETTINGS): note.append(f"{p.name}: {k} isn't a setting this skill knows")
        if p.parent == cr.SKILL: note.append("the .env file is inside the skill folder. It is kept out of packages, but ~/.config/search-intelligence/ is safer")
    for k in ("DATAFORSEO_ENABLED", "ALLOW_PAID_REQUESTS"):
        v = str(cr.text(k, client)).strip().lower()
        if v not in ("", "true", "false", "0", "1", "yes", "no", "on", "off"): bad.append(f"{k} must be true or false")
    for k in ("MAX_RUN_COST_USD", "MAX_MONTHLY_COST_USD"):
        v = str(cr.text(k, client)).strip().lstrip("$")
        if v and not re.fullmatch(r"\d+(\.\d+)?", v): bad.append(f"{k} must be a plain number such as 0 or 2.50. It counts as 0 until then")
    if cr.money("MAX_RUN_COST_USD", client) > cr.money("MAX_MONTHLY_COST_USD", client): note.append("the limit for one run is above the monthly limit, so the monthly limit decides")
    reg = registry(); d = reg["dataforseo"]
    half = cr.missing(d.env, client)
    if cr.flag(d.enabled_flag, client) and half: bad.append("DATAFORSEO_ENABLED is true, but these are missing: " + ", ".join(half))
    elif len(half) == 1: bad.append(f"only one DataForSEO credential is set. Missing: {half[0]}")
    if cr.text("GA4_PROPERTY_ID", client) and not cr.text("GA4_PROPERTY_ID", client).replace("properties/", "").isdigit(): bad.append("GA4_PROPERTY_ID must be the property number, not the G- measurement ID")
    g = cr.text("GOOGLE_APPLICATION_CREDENTIALS", client)
    if g and not Path(g).is_file(): bad.append("GOOGLE_APPLICATION_CREDENTIALS points to a file that doesn't exist")
    if live:
        tests = {"dataforseo": lambda: (lambda u: f"signed in. Balance {budget.show((u.get('money') or {}).get('balance', 0))}")(d.user(client)), "gsc": lambda: f"signed in. {len(reg['gsc'].sites(client))} properties", "bing": None}
        for k, t in tests.items():
            if t and reg[k].status(client)[0] == "ready":
                try: print(f"OK   {reg[k].name}: {t()}")
                except web.ApiError as e: bad.append(f"{reg[k].name}: {e}")
    for g in budget.closed_gates(client): print("OFF  " + g)
    for n in note: print("NOTE " + n)
    for b in bad: print("FIX  " + cr.redact(b))
    print("Settings are valid" if not bad else f"{len(bad)} things to fix")
    return not bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    for n in ("detect", "menu", "choose", "configure", "validate", "route"):
        p = s.add_parser(n); p.add_argument("--client"); p.add_argument("--connected", default="")
        if n == "choose": p.add_argument("letter", type=str.upper, choices=list(CHOICES))
        if n == "detect": p.add_argument("--run")
        if n == "validate": p.add_argument("--live", action="store_true")
        if n == "route": p.add_argument("task", choices=list(ROUTES))
    a = ap.parse_args(); con = [x.strip() for x in a.connected.split(",") if x.strip()]
    unknown = [x for x in con if x not in registry()]
    if unknown: die("unknown provider: " + ", ".join(unknown) + ". Known: " + ", ".join(registry()))
    if a.cmd == "detect": detect(a.client, con, a.run)
    elif a.cmd == "menu": menu(a.client, con)
    elif a.cmd == "choose": save_choice(a.letter, a.client); print(f"Saved: {a.letter}. {CHOICES[a.letter]}")
    elif a.cmd == "configure": configure()
    elif a.cmd == "validate": sys.exit(0 if validate(a.client, a.live) else 1)
    else:
        l = preference(a.client)
        for p, ok, st, d in choose(a.task, a.client, con): print(f"{'USE ' if ok and (not l or allowed(p, l)) else 'no  '}{p.name} ({p.evidence}): {d}")


if __name__ == "__main__":
    cr.guard(main)
