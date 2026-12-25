#!/usr/bin/env python3
"""Client workspaces: setup, runs, cache, releases and version protection.

  workspace.py init <root> "<Client name>"          create a separate folder for one client
  workspace.py check <client_dir>                   check the business profile
  workspace.py status <client_dir>                  what exists, how old it is, what is next
  workspace.py new-run <client_dir> <mode> [--from <run_id>]
  workspace.py cache-get <client_dir> <key> [--max-age-days N]     exit 0 and print path if fresh
  workspace.py cache-put <client_dir> <key> <file>
  workspace.py release <run_dir>                    run every check, then save a new version
  workspace.py verify <client_dir>                  confirm released files are unchanged
  workspace.py migrate <client_dir>                 bring a folder from an older version up to date. Safe to repeat
  workspace.py export <client_dir> <out_dir>        private ZIP of one client, without credentials
"""
import argparse, datetime as dt, shutil, subprocess, sys
from pathlib import Path
from silib import *

HERE = Path(__file__).resolve().parent
SCHEMA = 2


def now():
    return dt.datetime.now().isoformat(timespec="seconds")


def cmd_init(a):
    c = Path(a.root) / "clients" / slugify(a.name)
    if c.exists():
        die(f"{c} already exists. Use it, or choose another name.")
    for s in ("cache", "runs", "deliverables", "inputs"):
        (c / s).mkdir(parents=True)
    t = (HERE.parent / "assets/business-profile.template.yaml").read_text(encoding="utf-8")
    (c / "profile.yaml").write_text(t.replace('name: "FILL_IN"', "name: " + json.dumps(a.name, ensure_ascii=False), 1), encoding="utf-8")
    save_json(c / "state.json", {"schema": SCHEMA, "client": a.name, "created": now(), "runs": [], "releases": [], "cache": {}})
    print(c)


def cmd_check(a):
    p, missing = load_profile(Path(a.client) / "profile.yaml")
    problems = [f"missing: {m}" for m in missing]
    for i, r in enumerate(p.get("restrictions") or []):
        if not r.get("rule"):
            problems.append(f"restrictions[{i}] needs a 'rule'")
        for pat in r.get("forbid") or []:
            try:
                re.compile(pat)
            except re.error as e:
                problems.append(f"restrictions[{i}] has a bad pattern {pat!r}: {e}")
    if get_path(p, "pricing.policy") not in ("public", "ranges_only", "on_request", "never"):
        problems.append("pricing.policy must be public, ranges_only, on_request or never")
    if get_path(p, "regulatory.regulated") and not get_path(p, "regulatory.reviewers"):
        problems.append("regulated business: name at least one reviewer role in regulatory.reviewers")
    if SECRET.search((Path(a.client) / "profile.yaml").read_text(encoding="utf-8")):
        problems.append("the profile seems to hold a password or key. Remove it; use connections instead")
    print("RESTRICTIONS TO APPLY BEFORE RECOMMENDING ANYTHING")
    print(f"- Pricing: {get_path(p, 'pricing.policy')}. {get_path(p, 'pricing.notes', '')}")
    for r in p.get("restrictions") or []:
        print("- " + str(r.get("rule")))
    for r in get_path(p, "regulatory.required_disclosures", []) or []:
        print("- Keep this disclosure: " + str(r))
    if get_path(p, "regulatory.regulated"):
        print("- Regulated. Content needs approval from: " + ", ".join(get_path(p, "regulatory.reviewers") or ["nobody named yet"]))
    print(f"- Extra spending limit: {get_path(p, 'spending.additional_limit')}")
    for x in problems:
        print("PROBLEM " + x)
    sys.exit(1 if problems else 0)


def client_of(run):
    return Path(run).resolve().parent.parent


def cmd_new_run(a):
    if a.mode not in MODES:
        die("mode must be one of: " + ", ".join(MODES))
    c = Path(a.client)
    st = load_json(c / "state.json")
    if a.mode != "full" and not a.source and st["runs"]:
        a.source = st["runs"][-1]["id"]
    if a.mode != "full" and not a.source:
        die(f"'{a.mode}' needs an earlier run. Start with a full run, or pass --from.")
    base = f"{dt.date.today().isoformat()}_{a.mode}"
    rid, n = base, 2
    while (c / "runs" / rid).exists():
        rid, n = f"{base}-{n}", n + 1
    run = c / "runs" / rid
    run.mkdir(parents=True)
    if a.source:
        d = load_json(c / "runs" / a.source / "dataset.json")
        d["meta"].update(based_on=a.source, mode=a.mode, run_id=rid)
        for s in d["series"].values():
            s["carried_over"] = True
        d["changes"] = []
        d["api_usage"] = []          # costs belong to the run that caused them
    else:
        p, _ = load_profile(c / "profile.yaml")
        d = {"meta": {"client": get_path(p, "business.name"), "website": get_path(p, "business.website"), "mode": a.mode,
                      "run_id": rid, "primary_series": None, "previous_series": None, "summary": ""}, "series": {}}
    d["meta"]["created"] = dt.date.today().isoformat()
    save_json(run / "dataset.json", d)
    Dataset(run / "dataset.json")
    st["runs"].append({"id": rid, "mode": a.mode, "started": now(), "based_on": a.source})
    save_json(c / "state.json", st)
    print(run)


def cmd_cache_get(a):
    c = Path(a.client)
    e = load_json(c / "state.json")["cache"].get(a.key)
    if not e or not (c / e["file"]).exists():
        print("MISS")
        sys.exit(1)
    age = (dt.datetime.now() - dt.datetime.fromisoformat(e["saved"])).days
    if age > a.max_age_days:
        print(f"STALE {age} days: {c / e['file']}")
        sys.exit(1)
    print(c / e["file"])


def cmd_cache_put(a):
    c, f = Path(a.client), Path(a.file)
    st = load_json(c / "state.json")
    dest = c / "cache" / f"{slugify(a.key)[:80]}_{hashlib.sha256(a.key.encode()).hexdigest()[:6]}_{dt.datetime.now():%Y%m%dT%H%M%S}{f.suffix}"
    shutil.copy2(f, dest)
    st["cache"][a.key] = {"file": str(dest.relative_to(c)), "saved": now()}
    save_json(c / "state.json", st)
    print(dest)


def cmd_status(a):
    c = Path(a.client)
    st = load_json(c / "state.json")
    _, missing = load_profile(c / "profile.yaml")
    print(f"Client: {st['client']}\nProfile: {'complete' if not missing else 'missing ' + ', '.join(missing)}")
    print(f"Runs: {', '.join(r['id'] for r in st['runs']) or 'none'}")
    print(f"Releases: {', '.join(r['folder'] + ' v' + str(r['version']) for r in st['releases']) or 'none'}")
    if st.get("schema", 1) < SCHEMA:
        print("This folder comes from an older version. It works as it is; 'workspace.py migrate' brings it up to date")
    api = list((c / "cache/api").glob("*.meta.json"))
    if api:
        print(f"Stored API results: {len(api)}, reused until they are out of date")
    for k, e in st["cache"].items():
        print(f"Cached: {k} ({(dt.datetime.now() - dt.datetime.fromisoformat(e['saved'])).days} days old)")


def cmd_release(a):
    run = Path(a.run).resolve()
    c = client_of(run)
    draft = run / "draft"
    files = sorted(x for x in draft.glob("*") if x.suffix in (".xlsx", ".docx", ".pdf"))
    if not files:
        die("nothing to release. Run build_reports.py first.")
    # Quality control is part of releasing, so it can't be skipped by accident.
    if subprocess.run([sys.executable, str(HERE / "qc.py"), "all", str(run)]).returncode:
        die("release stopped: fix the failures above, rebuild, and try again.", 1)
    from qc import file_text
    st = load_json(c / "state.json")
    folder = c / "deliverables" / run.name
    # Save a new version only of the files whose content changed.
    current = {}
    for r in st["releases"]:
        if r["folder"] == run.name:
            current.update({Path(f).suffix: c / f for f in r["files"] if not f.endswith(".json")})
    same = [f for f in files if f.suffix in current and file_text(f) == file_text(current[f.suffix])]
    for f in same:
        print(f"UNCHANGED, still current: {current[f.suffix].name}")
    files = [f for f in files if f not in same]
    if not files:
        print("Nothing changed since the last release, so no new version was made.")
        return
    n = 1 + max([r["version"] for r in st["releases"] if r["folder"] == run.name] or [0])
    folder.mkdir(parents=True, exist_ok=True)
    targets = [folder / (f.name if n == 1 else f"{f.stem}_v{n}{f.suffix}") for f in files]
    if any(t.exists() for t in targets):
        die("a file with that version name already exists. Nothing was overwritten.")
    rel = {"folder": run.name, "version": n, "released": now(), "files": {}}
    ds_copy = folder / f"dataset_v{n}.json"
    for f, t in [*zip(files, targets), (run / "dataset.json", ds_copy)]:
        shutil.copy2(f, t)
        rel["files"][str(t.relative_to(c))] = sha(t)
    st["releases"].append(rel)
    save_json(c / "state.json", st)
    print("\n".join(["RELEASED version %d" % n] + [str(t) for t in targets]))


def cmd_verify(a):
    c = Path(a.client)
    bad = 0
    for r in load_json(c / "state.json")["releases"]:
        for f, h in r["files"].items():
            ok = (c / f).exists() and sha(c / f) == h
            bad += not ok
            print(("OK       " if ok else "CHANGED  ") + f)
    sys.exit(1 if bad else 0)


def cmd_migrate(a):
    """Adds what 1.1 introduced. Released files, datasets and the profile are never rewritten."""
    c = Path(a.client)
    st = load_json(c / "state.json")
    if st.get("schema", 1) >= SCHEMA:
        print("Already up to date"); return
    shutil.copy2(c / "state.json", c / f"state.backup-{dt.datetime.now():%Y%m%dT%H%M%S}.json")
    for s in ("cache", "runs", "deliverables", "inputs"):
        (c / s).mkdir(exist_ok=True)
    st["schema"] = SCHEMA
    for k, v in (("runs", []), ("releases", []), ("cache", {})):
        st.setdefault(k, v)
    save_json(c / "state.json", st)
    print(f"Updated {c.name}. A copy of the old state file was kept. Reports and research were not touched.")


def cmd_export(a):
    sys.exit(subprocess.run([sys.executable, str(HERE / "package.py"), "client", a.client, "--out", a.out]).returncode)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("init"); p.add_argument("root"); p.add_argument("name"); p.set_defaults(f=cmd_init)
    p = s.add_parser("check"); p.add_argument("client"); p.set_defaults(f=cmd_check)
    p = s.add_parser("status"); p.add_argument("client"); p.set_defaults(f=cmd_status)
    p = s.add_parser("new-run"); p.add_argument("client"); p.add_argument("mode"); p.add_argument("--from", dest="source"); p.set_defaults(f=cmd_new_run)
    p = s.add_parser("cache-get"); p.add_argument("client"); p.add_argument("key"); p.add_argument("--max-age-days", type=int, default=30); p.set_defaults(f=cmd_cache_get)
    p = s.add_parser("cache-put"); p.add_argument("client"); p.add_argument("key"); p.add_argument("file"); p.set_defaults(f=cmd_cache_put)
    p = s.add_parser("release"); p.add_argument("run"); p.set_defaults(f=cmd_release)
    p = s.add_parser("verify"); p.add_argument("client"); p.set_defaults(f=cmd_verify)
    p = s.add_parser("migrate"); p.add_argument("client"); p.set_defaults(f=cmd_migrate)
    p = s.add_parser("export"); p.add_argument("client"); p.add_argument("out"); p.set_defaults(f=cmd_export)
    a = ap.parse_args()
    a.f(a)
