#!/usr/bin/env python3
"""Add one export to dataset.json as a labelled data series.

  import_data.py <run_dir> <file> --id gsc-us-now --source gsc --dimension query \\
      --country usa --start 2026-01-01 --end 2026-02-28 [--role primary|previous] [--kind measured|estimate]

Reads CSV, TSV, XLSX and JSON (a list of rows, a Search Console API reply, or {"rows": [...]}).
Country and dates are required on purpose: unlabelled figures get mixed up later.
Dimensions: query, page, date, total, query_page, page_date. For the last two, the row also keeps
its 'page' or 'date'. A query_page series can never be used for query totals (see qc.py)."""
import argparse, csv, io
from pathlib import Path
from silib import *

ALIAS = {
    "key": ["top queries", "queries", "query", "keyword", "keywords", "top pages", "pages", "page", "url", "landing page", "date", "country", "consulta", "consultas principales", "página"],
    "clicks": ["clicks", "clics", "traffic", "est. visits"],
    "impressions": ["impressions", "impresiones", "impr"],
    "ctr": ["ctr", "avg. ctr"],
    "position": ["position", "posición", "avg. position", "average position", "avg position", "rank"],
    "volume": ["volume", "search volume", "monthly searches"],
    "difficulty": ["sd", "search difficulty", "difficulty", "seo difficulty", "kd"],
}


EURO = False   # set when a file writes 12,4 for twelve point four; then 1.200 means 1200


def num(v):
    if v in (None, "", "-", "–"):
        return None
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip().replace("\u00a0", "").replace(" ", "")
    pct = s.endswith("%")
    s = s.rstrip("%")
    if EURO:
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", s):
        s = s.replace(",", "")
    try:
        x = float(s)
    except ValueError:
        return None
    x = x / 100 if pct else x
    return int(x) if x.is_integer() else x


def read(path):
    p = Path(path)
    if p.suffix.lower() == ".json":
        j = load_json(p)
        while isinstance(j, dict):
            j = next((j[k] for k in ("rows", "data", "results", "response_data") if k in j), None)
        if not isinstance(j, list):
            die("the JSON file has no list of rows")
        return j
    if p.suffix.lower() in (".xlsx", ".xlsm"):
        from openpyxl import load_workbook
        rows = [list(r) for r in load_workbook(p, data_only=True, read_only=True).worksheets[0].iter_rows(values_only=True)]
    else:
        raw = p.read_bytes()
        txt = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
        first = txt.split("\n", 1)[0]
        rows = list(csv.reader(io.StringIO(txt), delimiter="\t" if "\t" in first else ";" if first.count(";") > first.count(",") else ","))
    rows = [r for r in rows if any(c not in (None, "") for c in r)]
    if not rows:
        die(f"{p.name} is empty")
    return [dict(zip([str(h or "").strip() for h in rows[0]], r)) for r in rows[1:]]


def tidy(raw, dim):
    global EURO
    EURO = any(re.fullmatch(r"\d+,\d{1,2}\s?%?", str(v).strip()) for r in raw for k, v in r.items() if str(k).strip().lower() in ALIAS["ctr"] + ALIAS["position"] + ["ctr"])
    out = []
    parts = {"query_page": ("query", "page"), "page_date": ("page", "date")}.get(dim)
    for r in raw:
        low = {str(k).strip().lower(): v for k, v in r.items()}
        o = {}
        if isinstance(r.get("keys"), list):
            o["key"] = r["keys"][0]
            if parts:
                if len(r["keys"]) < 2:
                    die(f"dimension {dim} needs two keys per row")
                o[parts[1]] = r["keys"][1]
        elif parts:
            if not all(x in low for x in parts):
                die(f"dimension {dim} needs the columns {parts[0]} and {parts[1]}")
            o["key"], o[parts[1]] = low[parts[0]], str(low[parts[1]])[:10] if parts[1] == "date" else low[parts[1]]
        elif dim == "total":
            o["key"] = "total"
        else:
            o["key"] = next((low[a] for a in ALIAS["key"] if low.get(a) not in (None, "")), None)
        if o["key"] in (None, ""):
            continue
        o["key"] = str(o["key"])[:10] if dim == "date" else str(o["key"]).strip()
        for m in ("clicks", "impressions", "position", "volume", "difficulty"):
            v = next((low[a] for a in ALIAS[m] if a in low), None)
            if v is not None and num(v) is not None:
                o[m] = num(v)
        out.append(o)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run"); ap.add_argument("file")
    ap.add_argument("--id", required=True); ap.add_argument("--source", required=True)
    ap.add_argument("--dimension", required=True, choices=["query", "page", "date", "total", "query_page", "page_date"])
    ap.add_argument("--country", required=True, help="country code, or 'all'")
    ap.add_argument("--start", required=True); ap.add_argument("--end", required=True)
    ap.add_argument("--kind", choices=["measured", "estimate"]); ap.add_argument("--role", choices=["primary", "previous"])
    ap.add_argument("--property", help="the Search Console property or site the export came from, so its address can be checked")
    a = ap.parse_args()
    kind = a.kind or ("measured" if a.source in ("gsc", "bing") else "estimate")
    rows = tidy(read(a.file), a.dimension)
    if not rows:
        die("no rows were recognised. Check the column names.")
    if date(a.end) < date(a.start):
        die("the end date is before the start date")
    if a.role and (a.dimension != "query" or kind != "measured"):
        die("only a measured per-query series can be primary or previous. Adding up a query-by-page export counts one search several times.")
    fil = Path(a.file).with_name("Filters.csv")
    if fil.exists():
        t = fil.read_text(encoding="utf-8-sig").lower()
        if a.country != "all" and "country" not in t:
            die("Filters.csv next to this export shows no country filter, but you labelled it as one country. Use --country all or export again.")
        if a.country == "all" and "country" in t:
            die("Filters.csv shows a country filter, but you labelled this export 'all'.")
    ds = Dataset(Path(a.run) / "dataset.json")
    ds.d["series"][a.id] = {"source": a.source, "kind": kind, "dimension": a.dimension, "country": a.country.lower(),
                            "start": a.start, "end": a.end, "file": Path(a.file).name, "sha256": sha(a.file), "rows": rows}
    if a.property:
        ds.d["series"][a.id]["property"] = a.property
    if a.role:
        ds.meta[a.role + "_series"] = a.id
    save_json(ds.path, ds.d)
    n = days(ds.d["series"][a.id])
    print(f"{a.id}: {len(rows)} rows, {n} days, {a.country}, {kind}")
    if a.role == "primary":
        print("History: " + ("28 days or more. Compare equal windows only." if n >= 28 else "under 28 days. Report a starting point, not a trend."))
    from dataquality import check_series
    for x in check_series(ds, a.id):
        print(f"CHECK ({x['severity']}): {x['finding']} {x['action']}")
