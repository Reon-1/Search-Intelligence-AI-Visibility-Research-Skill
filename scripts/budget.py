#!/usr/bin/env python3
"""Hard spending limits. Every paid request is reserved here, at its highest possible cost, before it is sent.

  budget.py status [--client DIR]          limits, spent and remaining this month
  budget.py start --already-spent 0        tell a new ledger what was spent this month before it existed
  budget.py approve <plan_id> --max-usd N --by "Name"    record a person's approval of one plan
  budget.py record --provider NAME --usd N --note TEXT   log a cost made outside this skill

The ledger is private to your user account on this computer. It holds amounts and one-way codes for the
account and client, never names or credentials. Promotional credit counts as money."""
import argparse, contextlib, datetime as dt, hashlib, json, os, sys, time, uuid
from decimal import Decimal, ROUND_UP
from pathlib import Path
import credentials as cr

STEP = Decimal("0.000001")
APPROVAL_HOURS = 24


def usd(x):
    return Decimal(str(x)).quantize(STEP, rounding=ROUND_UP)


def show(x):
    x = Decimal(str(x))
    return f"${x:.2f}" if x == x.quantize(Decimal("0.01")) else f"${x.normalize():f}"


class BudgetError(Exception):
    pass


def state_dir():
    d = Path(os.environ.get("SI_STATE_DIR") or Path.home() / ".local/share/search-intelligence")
    d.mkdir(parents=True, exist_ok=True)
    if os.name == "posix":
        with contextlib.suppress(OSError):
            d.chmod(0o700)
    return d


def code(s):
    return hashlib.sha256(("si:" + str(s)).encode()).hexdigest()[:12]


def month(t=None):
    return (t or dt.datetime.now(dt.timezone.utc)).strftime("%Y-%m")


@contextlib.contextmanager
def lock():
    """One process or thread at a time, so two runs can't both spend the last dollar."""
    f = open(state_dir() / "ledger.lock", "a+")
    try:
        if os.name == "nt":
            import msvcrt
            for i in range(300):
                try:
                    f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); break
                except OSError:
                    time.sleep(.1)
            else:
                raise BudgetError("the spending ledger is locked by another program")
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX)
        yield
    finally:
        if os.name == "nt":
            with contextlib.suppress(OSError):
                import msvcrt
                f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        f.close()


def _load():
    p = state_dir() / "ledger.json"
    if not p.exists():
        return {"version": 1, "opening": {}, "entries": [], "approvals": {}}
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        for e in d["entries"]:
            Decimal(e["reserved"]); Decimal(e["cost"]); e["id"], e["month"], e["status"]
        d["opening"], d["approvals"]
        return d
    except Exception:
        raise BudgetError("the spending ledger can't be read, so the remaining budget is unknown. Paid requests stay off until ledger.json in "
                          f"{state_dir()} is repaired or restored") from None


def _save(d):
    p = state_dir() / "ledger.json"
    t = p.with_name(f"ledger.{os.getpid()}.tmp")
    fd = os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(d, f, indent=1); f.flush(); os.fsync(f.fileno())
    os.replace(t, p)


def _month_spent(d, m, client=None):
    """This computer's ledger, plus anything this client's own log shows that the ledger doesn't."""
    seen = {e["id"]: Decimal(e["cost"]) for e in d["entries"] if e["month"] == m}
    if client and (Path(client) / "usage.jsonl").exists():
        for line in (Path(client) / "usage.jsonl").read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
                if e["month"] == m:
                    seen.setdefault(e["id"], Decimal(e["cost"]))
            except Exception:
                raise BudgetError("this client's usage.jsonl can't be read, so the remaining budget is unknown") from None
    return sum(seen.values(), Decimal(d["opening"].get(m, "0")))


def _month_known(d, m):
    """A ledger started mid-month can't know about earlier spending until someone says what it was."""
    return m in d["opening"] or any(e["month"] < m for e in d["entries"]) or any(k < m for k in d["opening"])


def limits(client=None, profile_limit=None):
    run = cr.money("MAX_RUN_COST_USD", client)
    if profile_limit is not None:
        try:
            run = min(run, max(Decimal(str(profile_limit)), Decimal(0)))
        except Exception:
            run = Decimal(0)
    return {"run": run, "month": cr.money("MAX_MONTHLY_COST_USD", client)}


def summary(client=None, run_id=None, profile_limit=None):
    with lock():
        d = _load()
    m, L = month(), limits(client, profile_limit)
    spent = _month_spent(d, m, client)
    run = sum((Decimal(e["cost"]) for e in d["entries"] if run_id and e["run"] == code(f"{Path(client).name}/{run_id}" if client else run_id)), Decimal(0))
    known = _month_known(d, m)
    return {"month": m, "month_limit": L["month"], "month_spent": spent, "month_left": max(L["month"] - spent, Decimal(0)) if known else None,
            "run_limit": L["run"], "run_spent": run, "run_left": max(L["run"] - run, Decimal(0)), "known": known}


def closed_gates(client=None, profile_limit=None):
    """Every reason paid requests are off, together, so nobody has to find them one at a time."""
    g = []
    if not cr.flag("ALLOW_PAID_REQUESTS", client): g.append("ALLOW_PAID_REQUESTS isn't true")
    if cr.money("MAX_RUN_COST_USD", client) <= 0: g.append("MAX_RUN_COST_USD is 0")
    if cr.money("MAX_MONTHLY_COST_USD", client) <= 0: g.append("MAX_MONTHLY_COST_USD is 0")
    if profile_limit is not None and limits(client, profile_limit)["run"] <= 0 and cr.money("MAX_RUN_COST_USD", client) > 0:
        g.append("spending.additional_limit in this client's profile.yaml is 0")
    return g


def approve(plan_id, max_usd, by):
    if not str(by).strip():
        raise BudgetError("an approval needs the name of the person who gave it")
    if usd(max_usd) <= 0:
        raise BudgetError("the approved amount must be above 0")
    with lock():
        d = _load()
        d["approvals"][plan_id] = {"max": str(usd(max_usd)), "by": str(by).strip()[:80], "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}
        _save(d)


def approval(plan_id):
    with lock():
        a = _load()["approvals"].get(plan_id)
    if not a:
        return None
    age = dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(a["at"])
    return a if dt.timedelta(0) <= age <= dt.timedelta(hours=APPROVAL_HOURS) else None


def reserve(amount, *, provider, account, client, run_id, plan_id, endpoint, key, profile_limit=None, client_dir=None):
    """Set money aside or raise. The check and the write happen under one lock."""
    amount = usd(amount)
    where = client_dir or None
    gates = closed_gates(where, profile_limit)
    if gates:
        raise BudgetError("paid requests are off: " + "; ".join(gates))
    a = approval(plan_id)
    if not a:
        raise BudgetError("this plan has no current approval. Approvals last 24 hours")
    L, m = limits(where, profile_limit), month()
    with lock():
        d = _load()
        if not _month_known(d, m):
            raise BudgetError("this ledger is new, so it can't tell what was already spent this month. Run: budget.py start --already-spent <amount>")
        recent = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)).isoformat(timespec="seconds")
        if any(e["key"] == key and e["status"] == "reserved" and e["client"] == code(client) and e["at"] > recent for e in d["entries"]):
            raise BudgetError("the same request is already being sent, or was interrupted within the last hour. Its cost is still set aside")
        total = lambda f: sum((Decimal(e["cost"]) for e in d["entries"] if f(e)), Decimal(0))
        for name, used, cap in (("approved amount", total(lambda e: e["plan"] == plan_id), Decimal(a["max"])),
                                ("limit for one run", total(lambda e: e["run"] == code(run_id)), L["run"]),
                                ("monthly limit", _month_spent(d, m, where), L["month"])):
            if used + amount > cap:
                raise BudgetError(f"{show(amount)} would pass the {name}: {show(used)} of {show(cap)} is used or set aside")
        e = {"id": uuid.uuid4().hex, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "month": m, "provider": provider,
             "account": code(account), "client": code(client), "run": code(run_id), "plan": plan_id, "endpoint": endpoint, "key": key,
             "reserved": str(amount), "cost": str(amount), "status": "reserved"}
        d["entries"].append(e); _save(d)
    return e["id"]


def settle(rid, actual=None, note=""):
    """actual=None: the provider may have charged, so the full reservation is kept as spent."""
    with lock():
        d = _load()
        e = next(x for x in d["entries"] if x["id"] == rid)
        e["cost"] = e["reserved"] if actual is None else str(usd(actual))
        e["status"] = "assumed" if actual is None else "settled"
        if note: e["note"] = cr.redact(note)[:120]
        _save(d)
        return dict(e)


def log_client(client, entry):
    """The same amounts in the client's own folder, so a restored workspace keeps its history."""
    with lock(), open(Path(client) / "usage.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({k: entry[k] for k in ("id", "at", "month", "provider", "endpoint", "reserved", "cost", "status")}) + "\n")


def start(already):
    with lock():
        d = _load(); m = month()
        if m in d["opening"] or any(e["month"] == m for e in d["entries"]):
            raise BudgetError("this month's ledger is already running")
        d["opening"][m] = str(usd(already)); _save(d)


def record(provider, amount, note=""):
    if usd(amount) < 0: raise BudgetError("the amount can't be negative")
    with lock():
        d = _load()
        d["entries"].append({"id": uuid.uuid4().hex, "at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "month": month(), "provider": provider, "account": "", "client": "",
                             "run": "", "plan": "", "endpoint": "recorded by hand", "key": "", "reserved": str(usd(amount)), "cost": str(usd(amount)), "status": "settled", "note": cr.redact(note)[:120]})
        _save(d)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(dest="cmd", required=True)
    p = s.add_parser("status"); p.add_argument("--client")
    p = s.add_parser("start"); p.add_argument("--already-spent", required=True)
    p = s.add_parser("approve"); p.add_argument("plan"); p.add_argument("--max-usd", required=True); p.add_argument("--by", required=True)
    p = s.add_parser("record"); p.add_argument("--provider", required=True); p.add_argument("--usd", required=True); p.add_argument("--note", default="")
    a = ap.parse_args()
    if a.cmd == "status":
        x = summary(a.client)
        for g in closed_gates(a.client): print("OFF: " + g)
        print(f"Month {x['month']} (UTC): {show(x['month_spent'])} spent or set aside of {show(x['month_limit'])}. " + (f"Left: {show(x['month_left'])}" if x["known"] else "Left: unknown until you run budget.py start"))
        print(f"Limit for one run: {show(x['run_limit'])}")
    elif a.cmd == "start": start(a.already_spent); print("Ledger started for " + month())
    elif a.cmd == "approve": approve(a.plan, a.max_usd, a.by); print(f"Approved: plan {a.plan}, up to {show(usd(a.max_usd))}, by {a.by}, for {APPROVAL_HOURS} hours")
    else: record(a.provider, a.usd, a.note); print("Recorded")


if __name__ == "__main__":
    cr.guard(main)
