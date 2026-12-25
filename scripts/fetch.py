#!/usr/bin/env python3
"""Get data from a provider, with its cost agreed first, and store it with its source.

Paid provider (DataForSEO):
  fetch.py endpoints                                 what is built in, what it costs, what isn't available
  fetch.py plan <run_dir> <requests.json>            free. Checks, removes repeats, shows the highest cost
  budget.py approve <plan_id> --max-usd N --by NAME  after a person has said yes
  fetch.py run <run_dir> <plan_id>                   sends what was approved, then stores the results
  fetch.py collect <run_dir>                         free. Picks up queued results
  fetch.py run <run_dir> <plan_id> --sandbox         fake data from the provider's test server, kept apart

Free sources:
  fetch.py native <run_dir> --provider gsc|bing|ga4 --id ID --start D --end D [--dimension query] [--country usa] [--property P] [--role primary]
  fetch.py records <run_dir> <rows.json> --provider ubersuggest --endpoint NAME --section SECTION   rows from a connected tool

requests.json: [{"endpoint": "keyword_overview", "params": {"keywords": ["..."]}, "why": "Demand for 12 repair searches"}]"""
import argparse, concurrent.futures as cf, subprocess, sys, threading, time
from decimal import Decimal
from pathlib import Path
import budget, connect, credentials as cr, web
from providers import registry, choose, ROUTES
from providers import dataforseo as D
from silib import *

WAIT, WORKERS = 5, 4
BATCHED = ("keywords", "ads", "intent", "ai_volume")          # one row per search, so repeats can be left out one by one


def canon(name, p):
    p = {k: v for k, v in p.items() if v is not None}
    if isinstance(p.get("keywords"), list): p["keywords"] = sorted({norm(k) for k in p["keywords"] if isinstance(k, str)})
    if isinstance(p.get("keyword"), str): p["keyword"] = norm(p["keyword"])
    if D.E[name]["parse"] == "spam": p["targets"] = sorted({site_host(t) for t in p["targets"]})
    return p


def key_of(name, p):
    return hashlib.sha256(json.dumps([name, p], sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def now(): return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


class Cache:
    """One folder per client. Sandbox replies live in another folder and are never read as real data."""
    def __init__(self, client, sandbox=False):
        self.dir = Path(client) / "cache" / ("sandbox" if sandbox else "api")
        self.dir.mkdir(parents=True, exist_ok=True)

    def meta(self, key):
        p = self.dir / f"{key}.meta.json"
        try: return load_json(p) if p.exists() and (self.dir / f"{key}.json").exists() else None
        except ValueError: return None

    def fresh(self, key):
        m = self.meta(key)
        return m if m and self._ok(m) else None

    @staticmethod
    def _ok(m):
        return m["endpoint"] in D.E and (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(m["retrieved"])).days < D.E[m["endpoint"]]["fresh"]

    def all_fresh(self, name):
        for p in self.dir.glob("*.meta.json"):
            m = self.meta(p.name[:-10])
            if m and m["endpoint"] == name and self._ok(m): yield m

    def put(self, key, name, params, task, cost, plan):
        save_json(self.dir / f"{key}.json", {k: task.get(k) for k in ("status_code", "data", "result")})
        save_json(self.dir / f"{key}.meta.json", {"key": key, "endpoint": name, "params": params, "retrieved": now(), "cost": str(cost), "plan": plan})

    def task(self, key): return load_json(self.dir / f"{key}.json")
    def pending(self): return [load_json(p) for p in sorted(self.dir.glob("*.pending.json"))]
    def hold(self, key, x): save_json(self.dir / f"{key}.pending.json", x)
    def drop(self, key): (self.dir / f"{key}.pending.json").unlink(missing_ok=True)


def context(run):
    run = Path(run).resolve(); client = run.parent.parent
    if not (run / "dataset.json").exists(): die(f"{run} isn't a run folder")
    prof, _ = load_profile(client / "profile.yaml")
    return run, client, prof


def market_code(prof): return MARKETS.get(str(get_path(prof, "locations.primary_market", "")).lower())


def fill(name, params, prof):
    """Add the client's own market and language when a request doesn't name them."""
    p, e = dict(params), D.E.get(name)
    if e and e["place"]:
        if not {"location_code", "location_name", "location_coordinate"} & set(p) and market_code(prof): p["location_code"] = market_code(prof)
        if not {"language_code", "language_name"} & set(p) and get_path(prof, "languages"): p["language_code"] = str(get_path(prof, "languages")[0])
    return p


def limit_of(prof):
    v = get_path(prof, "spending.additional_limit")
    return 0 if v in (None, "") else v


# ---- plan ------------------------------------------------------------------
def make_plan(run, requests):
    run, client, prof = context(run)
    cache, seen, send, reuse, notes = Cache(client), set(), [], [], []
    if not isinstance(requests, list) or not requests: die("the requests file must hold a list with at least one request")
    waiting = {x["key"] for x in cache.pending()}
    for n, r in enumerate(requests, 1):
        name = r.get("endpoint")
        if name in D.UNSUPPORTED: die(f"request {n}: {name} isn't available: {D.UNSUPPORTED[name]}")
        p = fill(name, r.get("params") or {}, prof)
        bad = D.validate(name, p)
        if not str(r.get("why", "")).strip(): bad.append("say why it is needed ('why')")
        if bad: die(f"request {n} ({name}): " + "; ".join(bad))
        p, e = canon(name, p), D.E[name]
        if e["parse"] in BATCHED and "keywords" in p:
            rest = {k: v for k, v in p.items() if k != "keywords"}
            want = set(p["keywords"])
            for m in cache.all_fresh(name):
                have = want & set(m["params"].get("keywords", []))
                if have and {k: v for k, v in m["params"].items() if k != "keywords"} == rest: reuse.append(m["key"]); want -= have
            for x in send:
                if x["endpoint"] == name and {k: v for k, v in x["params"].items() if k != "keywords"} == rest: want -= set(x["params"]["keywords"])
            if len(want) < len(p["keywords"]): notes.append(f"{name}: {len(p['keywords']) - len(want)} of {len(p['keywords'])} searches are already covered")
            if not want: continue
            p["keywords"] = sorted(want)
        k = key_of(name, p)
        if k in seen: notes.append(f"{name}: a repeated request was left out"); continue
        seen.add(k)
        if k in waiting: notes.append(f"{name}: already queued. Use fetch.py collect"); continue
        if cache.fresh(k): reuse.append(k); notes.append(f"{name}: valid results are already stored"); continue
        cost, basis = D.max_cost(name, p)
        send.append({"key": k, "endpoint": name, "params": p, "why": str(r["why"]).strip(), "max_cost": None if cost is None else str(budget.usd(cost)), "basis": basis})
    body = {"client": client.name, "run": run.name, "provider": "dataforseo", "send": send, "reuse": list(dict.fromkeys(reuse))}
    plan = {**body, "id": plan_id(body), "made": now(), "notes": notes}
    (run / "plans").mkdir(exist_ok=True); save_json(run / "plans" / f"{plan['id']}.json", plan)
    return plan, client, prof


def plan_id(p):
    return hashlib.sha256(json.dumps([p["client"], p["run"], p["provider"], [[x["key"], x["endpoint"], x["params"]] for x in p["send"]], sorted(p["reuse"])], sort_keys=True).encode()).hexdigest()[:12]


def alternatives(name, client, connected):
    out = [f"{p.name} ({'included in your plan' if p.paid == 'plan' else 'free'})" for p, ok, _, _ in choose(D.E[name]["task"], client, connected) if p.id not in ("dataforseo", "manual") and ok]
    if name == "serp": out.append(f"serp_queued, about {budget.show(D.price_of('serp_queued')[0])} instead of {budget.show(D.price_of('serp')[0])}")
    if name == "google_ads_volume": out.append("keyword_overview, if one country is enough")
    return out


def show_plan(plan, client, prof, connected):
    s = plan["send"]
    print(f"PLAN {plan['id']} for {plan['client']}. Nothing has been sent.")
    for x in plan["notes"]: print("  Saved: " + x)
    if not s: print("Everything needed is already stored. Cost: $0"); return
    for i, x in enumerate(s, 1):
        p = x["params"]; n = len(p["keywords"]) if "keywords" in p else None
        print(f"\n{i}. {x['endpoint']} ({D.E[x['endpoint']]['path']})\n   Why: {x['why']}\n   Covers: " + (f"{n} searches" if n else ", ".join(f"{k}={v}" for k, v in p.items() if k not in ("filters", "order_by"))[:150]))
        print(f"   At most: {budget.show(x['max_cost']) if x['max_cost'] else 'unknown, so it will be skipped'}. {x['basis']}")
        a = alternatives(x["endpoint"], client, connected)
        print("   Cheaper: " + ("; ".join(a) if a else "none found"))
    known = [Decimal(x["max_cost"]) for x in s if x["max_cost"]]
    b = budget.summary(client, plan["run"], limit_of(prof))
    print(f"\nRequests: {len(s)}. Highest total cost: {budget.show(sum(known, Decimal(0)))}" + ("" if len(known) == len(s) else f", without {len(s) - len(known)} that can't be priced"))
    print(f"Budget left: this run {budget.show(b['run_left'])}, this month " + (budget.show(b["month_left"]) if b["known"] else "unknown until 'budget.py start' is run") + ". Free trial credit counts as money.")
    g = gates(client, prof)
    if g: print("Paid requests are off now: " + "; ".join(g))
    print(f"Ask the person before going on. After a clear yes:\n  budget.py approve {plan['id']} --max-usd {budget.usd(sum(known, Decimal(0))).normalize():f} --by \"their name\"")


def gates(client, prof):
    g = [] if cr.flag("DATAFORSEO_ENABLED", client) else ["DATAFORSEO_ENABLED isn't true"]
    c = connect.preference(client)
    if c in ("A", "B", "E"): g.append(f"the saved setup choice is {c}, which leaves paid providers out. Change it with connect.py choose C or D")
    return g + budget.closed_gates(client, limit_of(prof))


# ---- run ---------------------------------------------------------------------
def load_plan(run, pid):
    f = Path(run) / "plans" / f"{slugify(pid)}.json"
    if not f.exists(): die(f"there is no plan {pid} in this run")
    p = load_json(f)
    if plan_id(p) != p["id"] or p["id"] != pid: die("this plan was changed after it was made. Make a new one")
    for x in p["send"]:
        if D.validate(x["endpoint"], x["params"]) or key_of(x["endpoint"], x["params"]) != x["key"]: die("this plan was changed after it was made. Make a new one")
    return p


def run_plan(run, pid, sandbox=False):
    run, client, prof = context(run)
    plan, P = load_plan(run, pid), D.PROVIDER
    if plan["client"] != client.name or plan["run"] != run.name: die("this plan belongs to another client or run")
    cache, log, stop, mutex = Cache(client, sandbox), [], threading.Event(), threading.Lock()
    todo = [x for x in plan["send"] if not cache.fresh(x["key"]) and x["key"] not in {y["key"] for y in cache.pending()}]
    user, balance, login = None, None, None
    if todo and not sandbox:
        g = gates(client, prof)
        if g: die("nothing was sent. Paid requests are off: " + "; ".join(g), 1)
        if not budget.approval(pid): die("nothing was sent. This plan has no approval from the last 24 hours", 1)
        login, user = P.account(client), P.user(client)              # free: prices and balance of this account
        try: balance = Decimal(str((user.get("money") or {})["balance"]))
        except (KeyError, ArithmeticError, TypeError): die("nothing was sent. The account balance couldn't be read, so the budget can't be verified", 1)

    def work(x):
        nonlocal balance
        name, e = x["endpoint"], D.E[x["endpoint"]]
        say = lambda state, text, cost=Decimal(0): log.append({"endpoint": name, "key": x["key"], "state": state, "detail": cr.redact(text), "cost": str(cost)})
        if stop.is_set(): return say("skipped", "stopped after an earlier problem")
        rid = None
        if not sandbox:
            cost, basis = D.max_cost(name, x["params"], user)
            if cost is None: return say("skipped", basis)
            cost = budget.usd(cost)
            with mutex:
                if cost > balance: return say("skipped", "the account balance is lower than the highest cost of this request")
                try: rid = budget.reserve(cost, provider="dataforseo", account=login, client=client.name, run_id=f"{client.name}/{run.name}", plan_id=pid, endpoint=name, key=x["key"], profile_limit=limit_of(prof), client_dir=client)
                except budget.BudgetError as err: return say("skipped", str(err))
                balance -= cost

        def settle(actual, note=""):
            if sandbox: return Decimal(0)
            r = budget.settle(rid, actual, note); budget.log_client(client, r)
            if Decimal(r["cost"]) > Decimal(r["reserved"]):
                stop.set(); say("warning", f"charged {budget.show(r['cost'])}, more than the {budget.show(r['reserved'])} set aside. Everything after it was stopped")
            return Decimal(r["cost"])
        try:
            for attempt in range(3):
                try:
                    t = P.send("POST", e["path"], [x["params"]], client, sandbox); break
                except web.ApiError as err:
                    # Only repeat when the provider certainly didn't do, or charge for, the work.
                    if err.retry and not err.maybe_charged and attempt < 2 and not stop.is_set(): time.sleep(WAIT * (attempt + 1)); continue
                    raise
        except web.ApiError as err:
            c = settle(None if err.maybe_charged else getattr(err, "cost", None) or 0, err.kind)
            if err.kind in ("auth", "payment", "limit"): stop.set()
            return say("failed", str(err) + (". It may have been charged, so its highest cost is counted" if err.maybe_charged and not sandbox else ""), c)
        except BaseException:
            settle(None, "interrupted"); raise
        c = settle(t.get("cost"))
        if e["collect"]:
            if not t.get("id"): return say("failed", "the provider accepted the task but gave no id", c)
            cache.hold(x["key"], {"key": x["key"], "id": t["id"], "endpoint": name, "params": x["params"], "cost": str(c), "plan": pid, "sent": now()})
            return say("queued", "use fetch.py collect in a few minutes", c)
        try: D.parse(name, t, get_path(prof, "business.website"))
        except web.ApiError as err: return say("failed", str(err), c)
        cache.put(x["key"], name, x["params"], t, c, pid); say("done", "", c)

    with cf.ThreadPoolExecutor(1 if sandbox else WORKERS) as ex:
        for f in [ex.submit(work, x) for x in todo]: f.result()
    keys = [k for k in plan["reuse"] + [x["key"] for x in plan["send"]] if cache.fresh(k)]
    if sandbox: print(f"SANDBOX: {len(keys)} test replies stored in cache/sandbox. They are made up by the provider and were not added to the research.")
    else: apply(run, keys, log)
    return log


def collect(run, sandbox=False):
    run, client, prof = context(run)
    P, cache, done, log = D.PROVIDER, Cache(client, sandbox), [], []
    for x in cache.pending():
        name, e = x["endpoint"], D.E[x["endpoint"]]
        try:
            if name == "site_audit":
                s = (P.send("GET", f"on_page/summary/{x['id']}", None, client, sandbox).get("result") or [{}])[0]
                if s.get("crawl_progress") != "finished": log.append({"endpoint": name, "state": "waiting", "detail": f"{(s.get('crawl_status') or {}).get('pages_crawled', 0)} pages so far", "cost": "0"}); continue
                rows, off = [], 0
                while True:
                    got = D.items(P.send("POST", e["collect"], [{"id": x["id"], "limit": 1000, "offset": off}], client, sandbox)); rows += got; off += 1000
                    if len(got) < 1000: break
                rows += D.items(P.send("POST", "on_page/non_indexable", [{"id": x["id"], "limit": 1000}], client, sandbox))
                t = {"status_code": 20000, "data": {}, "result": [{"items": rows}]}
            else: t = P.send("GET", e["collect"].format(id=x["id"]), None, client, sandbox)
            D.parse(name, t, get_path(prof, "business.website"))
        except web.ApiError as err:
            log.append({"endpoint": name, "state": "waiting" if err.kind in ("waiting", "timeout", "network", "limit", "server") else "failed", "detail": str(err), "cost": "0"}); continue
        cache.put(x["key"], name, x["params"], t, x["cost"], x["plan"]); cache.drop(x["key"]); done.append(x["key"])
        log.append({"endpoint": name, "state": "done", "detail": "collected", "cost": "0"})
    if done and not sandbox: apply(run, done, [])
    return log


# ---- store with provenance ------------------------------------------------------
def geography(p):
    c = p.get("location_code")
    return next((k.upper() for k, v in MARKETS.items() if v == c), None) or p.get("location_name") or p.get("location_coordinate") or (f"location {c}" if c else "not specific to a place")


LIMITS = {"estimate": "Modelled figures, not visits or measurements.", "observed": "What was seen once, at that time and place. Results vary by person, place and day."}


def add_source(ds, sid, **k):
    ds.d["sources"] = [s for s in ds.d["sources"] if s["id"] != sid] + [{"id": sid, **k}]


def put_rows(ds, section, rows, sid, replace=True):
    old = ds.research.get(section, [])
    ds.research[section] = ([r for r in old if r.get("src") != sid] if replace else old) + [{**r, "src": sid} for r in rows]


def label_ai(rows, prof, comp):
    site, brand = get_path(prof, "business.website"), [norm(b) for b in get_path(prof, "business.brand_terms", []) or []]
    names = [x for x in (re.sub(r"\W", "", norm(c)) for c in get_path(prof, "business.competitor_terms", []) or []) if len(x) > 5]
    comp = set(comp) | {site_host(r["domain"]) for r in rows if r.get("domain") and any(re.sub(r"\W", "", site_host(r["domain"])).startswith(x) for x in names)}
    for r in rows:
        t = norm(r.pop("answer_text", ""))
        r["owner"] = "client" if r.get("domain") and D.ours(r["domain"], site) else "competitor" if site_host(r.get("domain")) in comp and r.get("domain") else "other" if r.get("domain") else ""
        r["brand_mentioned"] = any(re.search(r"(?<!\w)" + re.escape(b) + r"(?!\w)", t) for b in brand) if t and brand else None
        r["url"] = clean_url(r.get("url"))
    return rows


def rivals(ds): return {site_host(c.get("url")) for c in ds.d["competitors"] if c.get("url")}


def apply(run, keys, log):
    run, client, prof = context(run)
    cache, ds = Cache(client), Dataset(Path(run) / "dataset.json")
    n = 0
    for k in dict.fromkeys(keys):
        m = cache.meta(k)
        name, p, e = m["endpoint"], m["params"], D.E[m["endpoint"]]
        out = D.parse(name, cache.task(k), get_path(prof, "business.website"))
        sid = f"dataforseo-{k}"
        add_source(ds, sid, provider="dataforseo", endpoint=name, path=e["path"], retrieved=m["retrieved"], geography=geography(p), language=p.get("language_code") or p.get("language_name") or "", device=p.get("device", "desktop" if e["price"].startswith("serp") else ""),
                   kind=e["evidence"], fresh_days=e["fresh"], cost_usd=m["cost"], limits=[LIMITS[e["evidence"]]])
        words = out.pop("keywords", [])
        if words and e["parse"] == "ai_volume": out["ai_volume"] = [{"query": w["key"], "ai_volume": w.get("ai_volume")} for w in words]
        elif words: to_series(ds, words, name, p, m, prof)
        if "ai_citations" in out: label_ai(out["ai_citations"], prof, rivals(ds))
        for sec, rows in out.items():
            for r in rows:
                for f in ("url", "competitor_url", "from", "to", "website"):
                    if r.get(f): r[f] = clean_url(r[f])
            put_rows(ds, sec, rows, sid); n += len(rows)
        n += len(words)
    usage(ds, client, log)
    save_json(ds.path, ds.d)
    print(f"Stored {n} rows from {len(set(keys))} results, each with its source.")


def to_series(ds, words, name, p, m, prof):
    mk = str(get_path(prof, "locations.primary_market", "all")).lower()
    c = p.get("location_code")
    country = next((k for k, v in MARKETS.items() if v == c), None) if c else None
    geo = geography(p)
    ads = "-ads" if name == "google_ads_volume" else ""
    base = f"dataforseo{ads}-{country or slugify(geo)}-{slugify(p.get('language_code') or p.get('language_name') or 'any')}"
    if name == "search_intent":        # has no place or volume: only fills in intent where the search is known
        hit = {norm(w["key"]): w["intent"] for w in words if w.get("intent")}
        for s in ds.d["series"].values():
            if s["kind"] == "estimate":
                for r in s["rows"]: r.setdefault("intent", hit.pop(norm(r["key"]), None)) if norm(r["key"]) in hit else None
        for k in ds.d["keywords"]:
            i = next((w["intent"] for w in words if norm(w["key"]) == norm(k["query"])), None)
            if i and not k.get("intent"): k["intent"] = i
        return
    ms = sorted({x["month"] for w in words for x in w.get("monthly", [])})[-12:]
    end = dt.date.fromisoformat(m["retrieved"][:10])
    if ms:
        y, q = map(int, ms[-1].split("-")); end = min(end, (dt.date(y + q // 12, q % 12 + 1, 1) - dt.timedelta(1)))
    start = dt.date.fromisoformat(ms[0] + "-01") if ms else end - dt.timedelta(364)
    s = ds.d["series"].setdefault(base, {"source": "dataforseo", "kind": "estimate", "dimension": "query", "country": country or mk, "start": str(start), "end": str(end), "file": "DataForSEO API", "sha256": "", "rows": []})
    s.update(start=str(start), end=str(end), geography=geo, retrieved=m["retrieved"]); s.pop("carried_over", None)
    ix = {norm(r["key"]): r for r in s["rows"]}
    for w in words:
        r = ix.setdefault(norm(w["key"]), {"key": w["key"]})
        r.update({k: v for k, v in w.items() if k != "key"})
    s["rows"] = list(ix.values())


def usage(ds, client, log):
    """This run's requests, for the workbook. Amounts only, never account details."""
    for x in log:
        if x["state"] != "warning": ds.d["api_usage"].append({"when": now(), "provider": "dataforseo", "endpoint": x["endpoint"], "result": x["state"], "cost_usd": x["cost"], "note": x["detail"][:160]})


# ---- other sources -------------------------------------------------------------
def native(a):
    run, client, prof = context(a.run)
    import dataquality as dq
    site, P = get_path(prof, "business.website"), registry()[a.provider]
    ds = Dataset(run / "dataset.json")
    if a.provider == "ga4":
        prop = a.property or cr.text("GA4_PROPERTY_ID", client)
        rows = P.landing_pages(prop, a.start, a.end, client)
        sid = f"ga4-{a.start}-{a.end}"
        add_source(ds, sid, provider="ga4", endpoint="runReport", retrieved=now(), geography="all countries", language="", device="", kind="measured", limits=[f"Organic search sessions, {a.start} to {a.end}. People who refuse tracking aren't counted."])
        put_rows(ds, "behaviour", rows, sid); save_json(ds.path, ds.d); print(f"{len(rows)} landing pages from Google Analytics"); return
    start, end, country = a.start, a.end, a.country
    if a.provider == "gsc":
        prop = a.property
        if not prop:
            prop, bad = dq.best_property(site, P.sites(client))
            if not prop: die(bad[0]["finding"] + " " + bad[0]["action"], 1)
            print(f"Using the property {prop}")
        bad = [x for x in dq.check_property(site, prop) if x["severity"] == "high"]
        if bad and not a.anyway: die("; ".join(x["finding"] + " " + x["action"] for x in bad) + " Add --anyway only if this is really what you want.", 1)
        dims = {"query_page": ["query", "page"], "page_date": ["page", "date"], "total": []}.get(a.dimension, [a.dimension])
        rows = P.rows(prop, start, end, dims, country, client)
        if a.dimension == "total": rows = [{"keys": ["total"], **{k: v for k, v in r.items() if k != "keys"}} for r in rows]
    else:
        if a.dimension != "query": die("Bing gives this skill queries only. Export the other reports by hand")
        prop, country = a.property or site, "all"
        rows, got = P.queries(prop, start, end, client)
        if got: start, end = got[0], min(end, str(dt.date.fromisoformat(got[-1]) + dt.timedelta(6)))
    if not rows: die("the source answered, but has no rows for this period", 1)
    f = client / "inputs" / f"{slugify(a.id)}_{dt.datetime.now():%Y%m%dT%H%M%S}.json"
    f.parent.mkdir(exist_ok=True); save_json(f, {"rows": rows})
    cmd = [sys.executable, str(Path(__file__).with_name("import_data.py")), str(run), str(f), "--id", a.id, "--source", a.provider, "--dimension", a.dimension, "--country", country, "--start", start, "--end", end, "--property", prop] + (["--role", a.role] if a.role else [])
    sys.exit(subprocess.run(cmd).returncode)


def records(a):
    run, client, prof = context(a.run)
    if a.section not in SECTIONS: die("section must be one of: " + ", ".join(SECTIONS))
    reg = registry()
    if a.provider not in reg: die("provider must be one of: " + ", ".join(reg))
    rows = load_json(a.rows)
    need = SECTIONS[a.section]
    if not isinstance(rows, list) or not rows or any(not isinstance(r, dict) or not r.get(need) for r in rows): die(f"the file must hold a list of rows, each with '{need}'")
    kind = a.kind or {"serp_observations": "observed", "ai_citations": "observed", "local_visibility": "observed", "listings": "observed", "technical": "observed"}.get(a.section, reg[a.provider].evidence)
    if a.section == "behaviour" and kind != "measured": die("behaviour holds measured visits only. Third-party traffic estimates belong in competitor_metrics")
    ds = Dataset(run / "dataset.json")
    sid = f"{a.provider}-{slugify(a.endpoint)}-{a.section}" + (f"-{slugify(a.label)}" if a.label else "")
    add_source(ds, sid, provider=a.provider, endpoint=a.endpoint, retrieved=a.retrieved or now(), geography=a.geography or str(get_path(prof, "locations.primary_market", "")).upper(), language=a.language or "", device=a.device or "", kind=kind, limits=[a.limit or LIMITS.get(kind, "")])
    if a.section == "ai_citations":
        for r in rows: r["domain"] = site_host(r.get("domain") or r.get("url")); r.setdefault("type", "citation")
        mentioned = [r.get("brand_mentioned") for r in rows]; label_ai(rows, prof, rivals(ds))
        for r, b in zip(rows, mentioned): r["brand_mentioned"] = b if b is not None else r["brand_mentioned"]
    put_rows(ds, a.section, rows, sid); save_json(ds.path, ds.d); print(f"Stored {len(rows)} rows in {a.section}, labelled {kind}, from {reg[a.provider].name}")


def report(log):
    for x in log: print(f"{x['state'].upper():8}{x['endpoint']} {budget.show(x['cost']) if Decimal(x['cost']) else ''} {x['detail']}".rstrip())
    spent = sum((Decimal(x["cost"]) for x in log), Decimal(0))
    print(f"Counted against the budget: {budget.show(spent)}")
    return any(x["state"] in ("failed", "warning") for x in log)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    s.add_parser("endpoints")
    p = s.add_parser("plan"); p.add_argument("run"); p.add_argument("requests"); p.add_argument("--connected", default="")
    p = s.add_parser("run"); p.add_argument("run"); p.add_argument("plan"); p.add_argument("--sandbox", action="store_true")
    p = s.add_parser("collect"); p.add_argument("run"); p.add_argument("--sandbox", action="store_true")
    p = s.add_parser("native"); p.add_argument("run"); p.add_argument("--provider", required=True, choices=["gsc", "bing", "ga4"]); p.add_argument("--id", default="ga4"); p.add_argument("--dimension", default="query", choices=["query", "page", "date", "total", "query_page", "page_date"])
    p.add_argument("--country", default="all"); p.add_argument("--start", required=True); p.add_argument("--end", required=True); p.add_argument("--property"); p.add_argument("--role", choices=["primary", "previous"]); p.add_argument("--anyway", action="store_true")
    p = s.add_parser("records"); p.add_argument("run"); p.add_argument("rows"); p.add_argument("--provider", required=True); p.add_argument("--endpoint", required=True); p.add_argument("--section", required=True)
    for x in ("--kind", "--retrieved", "--geography", "--language", "--device", "--limit", "--label"): p.add_argument(x, **({"choices": KINDS[:3]} if x == "--kind" else {}))
    a = ap.parse_args()
    if a.cmd == "endpoints":
        for e in D.E.values():
            t, r = D.price_of(e["name"]); print(f"{e['name']:20}{e['what']}. " + " + ".join([f"{budget.show(t)} a request"] * bool(t) + [f"{budget.show(r)} a row or page"] * bool(r)))
        print(f"\nPrices read on {D.PRICES['checked']}. Fields: references/providers/dataforseo.md\n\nNot available here:")
        for k, v in D.UNSUPPORTED.items(): print(f"  {k}: {v}")
    elif a.cmd == "plan":
        pl, client, prof = make_plan(a.run, load_json(a.requests)); show_plan(pl, client, prof, [x for x in a.connected.split(",") if x])
        if not pl["send"] and pl["reuse"]: apply(a.run, pl["reuse"], [])
    elif a.cmd == "run": sys.exit(1 if report(run_plan(a.run, a.plan, a.sandbox)) else 0)
    elif a.cmd == "collect": log = collect(a.run, a.sandbox); print("Nothing is queued") if not log else report(log)
    elif a.cmd == "native": native(a)
    else: records(a)


if __name__ == "__main__":
    cr.guard(main)
