#!/usr/bin/env python3
"""Performance review and run-to-run comparison.
  review.py checkpoints <run_dir> [--series <page_date id>] [--today YYYY-MM-DD]
  review.py diff <old_run_dir> <new_run_dir>
Checkpoints count from each page's own publish date. Windows are equal in length, for the same country,
and pages that didn't change are shown beside each result."""
import argparse
from pathlib import Path
from silib import *

LAG = 3          # search data arrives two to three days late
FEW = 100        # below this many impressions, a change is mostly noise


def agg(rows, a, b, match):
    x = [r for r in rows if a <= date(r["date"]) <= b and match(r["key"])]
    imp = sum(r.get("impressions") or 0 for r in x)
    return {"impressions": imp, "clicks": sum(r.get("clicks") or 0 for r in x),
            "position": sum((r.get("impressions") or 0) * (r.get("position") or 0) for r in x) / imp if imp else None}


def pct(a, b):
    return "no earlier data" if not a else f"{round((b - a) / a * 100) or 0:+d}%"


def checkpoints(a):
    ds = Dataset(Path(a.run) / "dataset.json")
    today = date(a.today) if a.today else dt.date.today()
    sid = a.series or next((k for k, s in ds.d["series"].items() if s["dimension"] == "page_date"), None)
    s = ds.series(sid) if sid else None
    path = lambda u: "/" + re.sub(r"^https?://[^/]+/?", "", u).strip("/")
    live = {path(o["page"]) for o in ds.d["opportunities"] if (o.get("implementation") or {}).get("status") == "live"}
    print(f"Performance review, {today}. " + (f"{source_name(s['source'])}, {country_name(s['country'])}, {period(s)}." if s else "No page-by-date series is loaded, so only due dates are shown."))
    out = []
    for o in ds.d["opportunities"]:
        im = o.get("implementation") or {}
        print(f"\n{o['id']} {o['title']} ({o['page']})")
        if im.get("status") != "live" or not im.get("publish_date"):
            print("  Not live yet, so no checkpoint applies."); continue
        pub = date(im["publish_date"])
        for n in (14, 30, 60, 90):
            due = pub + dt.timedelta(n)
            r = {"id": o["id"], "day": n, "date": str(due)}
            if today < due + dt.timedelta(LAG if n > 14 else 0): r["result"] = f"Not due until {due + dt.timedelta(LAG if n > 14 else 0)}"
            elif n == 14: r["result"] = "Due. Check only that the page is live, crawled and indexed (check_live.py and URL inspection)"
            elif not s: r["result"] = "Due. Import a page_date series first"
            else:
                w = min(28, (pub - date(s["start"])).days)
                if w < 7: r["result"] = "Too little data from before publishing to compare"
                elif date(s["end"]) < due: r["result"] = f"The data stops at {s['end']}. Import data up to {due}"
                else:
                    b0, b1, a0 = pub - dt.timedelta(w), pub - dt.timedelta(1), due - dt.timedelta(w - 1)
                    me = lambda k: path(k) == path(o["page"])
                    ctl = lambda k: path(k) not in live
                    b, x, cb, cx = agg(s["rows"], b0, b1, me), agg(s["rows"], a0, due, me), agg(s["rows"], b0, b1, ctl), agg(s["rows"], a0, due, ctl)
                    few = min(b["impressions"], x["impressions"]) < FEW
                    r.update(window_days=w, before=b, after=x, controls_before=cb, controls_after=cx, too_few=few)
                    r["result"] = (f"{w} days before and after. Impressions {b['impressions']:,} to {x['impressions']:,} ({pct(b['impressions'], x['impressions'])}); position {fmt(b['position'], 'position')} to {fmt(x['position'], 'position')}; clicks {b['clicks']:,} to {x['clicks']:,}. "
                                   f"Unchanged pages: impressions {pct(cb['impressions'], cx['impressions'])}." + (" Too few impressions to judge." if few else " A difference from the unchanged pages is a sign, not proof."))
            out.append(r); print(f"  Day {n} ({due}): {r['result']}")
    save_json(Path(a.run) / "performance_review.json", {"today": str(today), "series": sid, "checkpoints": out})


def diff(a):
    x, y = Dataset(Path(a.old) / "dataset.json"), Dataset(Path(a.new) / "dataset.json")
    if not (x.primary and y.primary): die("both runs need a primary series")
    p, q = x.series(x.primary), y.series(y.primary)
    for k in ("source", "country"):
        if p[k] != q[k]: die(f"these runs can't be compared: {k} is {p[k]} in one and {q[k]} in the other", 1)
    print(f"Old: {period(p)} ({days(p)} days). New: {period(q)} ({days(q)} days). {country_name(p['country'])}.")
    if (p["start"], p["end"]) == (q["start"], q["end"]): print("Same period in both runs: the search data has not been refreshed.")
    if date(q["start"]) <= date(p["end"]): print("The periods overlap, so don't present the difference as growth.")
    old, new = ({norm(r["key"]): r for r in s["rows"]} for s in (p, q))
    print(f"Searches only in new: {len(new.keys() - old.keys())}. Only in old: {len(old.keys() - new.keys())}. In both: {len(new.keys() & old.keys())}.")
    rate = days(p) != days(q)
    if rate: print("Lengths differ, so impressions are shown per day.")
    v = lambda r, s: (r.get("impressions") or 0) / (days(s) if rate else 1)
    mv = sorted(((v(new[k], q) - v(old[k], p), k) for k in new.keys() & old.keys()), key=lambda t: -abs(t[0]))[:15]
    for c, k in mv: print(f"  {k}: {v(old[k], p):.4g} to {v(new[k], q):.4g}, position {fmt(old[k].get('position'), 'position')} to {fmt(new[k].get('position'), 'position')}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = ap.add_subparsers(required=True)
    p = s.add_parser("checkpoints"); p.add_argument("run"); p.add_argument("--series"); p.add_argument("--today"); p.set_defaults(f=checkpoints)
    p = s.add_parser("diff"); p.add_argument("old"); p.add_argument("new"); p.set_defaults(f=diff)
    a = ap.parse_args()
    try: a.f(a)
    except DataError as e: die(str(e))
