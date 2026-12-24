"""Research_and_Tracking.xlsx. Formulas are written with their computed value, so previews are never blank."""
import xlsxwriter
from silib import *


def build(ds, profile, out):
    wb = xlsxwriter.Workbook(str(out), {"strings_to_formulas": False, "strings_to_urls": False})
    F = lambda **k: wb.add_format({"font_name": "Arial", "font_size": 10, "valign": "top", "text_wrap": True, **k})
    f = {"t": F(bold=True, font_size=15, font_color="#17324D", text_wrap=False), "n": F(font_color="#5B6770", text_wrap=False), "h": F(bold=True, bg_color="#17324D", font_color="#FFFFFF", border=1, border_color="#C9D3DB"),
         "c": F(border=1, border_color="#C9D3DB"), "i": F(num_format="#,##0", indent=1, border=1, border_color="#C9D3DB"), "p": F(num_format="0.0", border=1, border_color="#C9D3DB"),
         "%": F(num_format="0.0%", border=1, border_color="#C9D3DB"), "b": F(bold=True, font_size=12, font_color="#1F6F5C", text_wrap=False)}
    used = set()

    def sheet(name, title, note, widths):
        ws = wb.add_worksheet(name)
        ws.hide_gridlines(2)
        ws.write(0, 0, title, f["t"]); ws.write(1, 0, note, f["n"])
        for i, w in enumerate(widths):
            ws.set_column(i, i, w)
        ws.set_landscape(); ws.fit_to_pages(1, 0)
        return ws

    def table(ws, r, head, rows, fm=None, heading=None):
        if heading:
            ws.write(r, 0, heading, f["b"]); r += 1
        for j, h in enumerate(head):
            ws.write(r, j, h, f["h"])
        for i, row in enumerate(rows or [["Nothing recorded"] + [""] * (len(head) - 1)], r + 1):
            for j, v in enumerate(row):
                x = f[(fm or {}).get(j, "c")]
                if isinstance(v, tuple):
                    ws.write_formula(i, j, v[0], x, v[1])
                elif v is None or v == "":
                    ws.write_blank(i, j, None, x)
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    ws.write_number(i, j, v, x)
                else:
                    ws.write_string(i, j, ("Yes" if v else "No") if isinstance(v, bool) else str(v), x)
        return r + 1, r + len(rows or [0])   # zero-based first and last data row

    R = ds.resolve
    # 1. Overview
    ws = sheet("Overview", f"{ds.meta['client']}: research and tracking", f"Run {ds.meta['run_id']}. Every figure comes from one checked dataset.", [34, 44, 16, 14, 14, 40])
    _, r = table(ws, 3, ["Figure", "What it is"], [[int(a.replace(",", "")) if a.replace(",", "").isdigit() else a, b] for a, b in ds.headline()])
    _, r = table(ws, r + 2, ["Data series", "What it holds", "Measured or estimated", "Country", "Days", "Period and file"],
                 [[k, f"{source_name(s['source'])}, by {s['dimension']}", s["kind"], country_name(s["country"]), days(s),
                   f"{period(s)}; {s['file']}{'; carried over' if s.get('carried_over') else ''}"] for k, s in ds.d["series"].items()], {4: "i"}, "Data used")
    _, r = table(ws, r + 2, ["Change in this version", "Detail"], [[c["topic"], R(c["detail"])] for c in ds.d["changes"]], heading="Changes")
    table(ws, r + 2, ["Limits of this research"], [[R(x)] for x in ds.d["limitations"]], heading="Limits")

    # 2. Keywords
    rows = ds.keyword_rows()
    ps = ds.series(ds.primary) if ds.primary else None
    note = f"{source_name(ps['source'])}, {country_name(ps['country'])}, {period(ps)}. Per-query figures. Impressions are times the site was shown, not total demand." if ps else "No search performance data was available."
    ws = sheet("Keywords", "Keywords and search performance", note, [38, 12, 12, 10, 20, 14, 14, 14, 24, 34])
    ws.freeze_panes(4, 1)
    new = {"confirmed_new": "New: not recorded in earlier data", "not_new": "Shown earlier", "unconfirmed": "Can’t tell: no earlier data"}
    body = []
    for i, k in enumerate(rows, 5):
        ctr = (f'=IF(B{i}>0,D{i}/B{i},0)', (k["clicks"] or 0) / k["impressions"]) if k["impressions"] else None
        body.append([k["query"], k["impressions"], round(k["position"], 1) if k["position"] is not None else None, k["clicks"], k.get("topic", ""),
                     k.get("class", "non-brand"), k.get("intent", ""), ctr, new[ds.newness(k["query"])] if k["impressions"] else "Not shown yet", k.get("target_page", "")])
    a, b = table(ws, 3, ["Search", "Impressions", "Average position", "Clicks", "Topic", "Class", "Intent", "Click rate", "New or existing", "Target page"], body, {1: "i", 2: "p", 3: "i", 7: "%"})
    if rows:
        ws.autofilter(3, 0, b, 9)
    if ps and rows:
        tp, r = ds.topics(), b + 3
        rg = lambda c: f"${c}${a + 1}:${c}${b + 1}"
        start = r + 2
        t = [[n, (f'=SUMIFS({rg("B")},{rg("E")},A{start + i + 1},{rg("F")},"non-brand")', v)] for i, (n, v) in enumerate(tp)]
        kw_all = sum(k["impressions"] or 0 for k in rows)
        nb = sum(v for _, v in tp)
        e = start + len(tp)
        t.append(["Brand and competitor names", (f'=SUMIFS({rg("B")},{rg("F")},"<>non-brand")', kw_all - nb)])
        named = ds.total(ds.primary, "impressions")
        t.append(["Queries not classified in this sheet", named - kw_all])
        t.append(["All named queries", (f"=SUM(B{start + 1}:B{e + 2})", named)])
        tot = ds.property_total()
        if tot is not None:
            t.append(["Searches the source doesn’t name", (f"=B{e + 5}-B{e + 3}", tot - named)])
            t.append(["Site total", tot])
        table(ws, r, ["Topic", "Impressions"], t, {1: "i"}, "How the totals add up")
        if tp:
            ch = wb.add_chart({"type": "bar"})
            ch.add_series({"name": "Impressions", "categories": ["Keywords", start, 0, start + len(tp) - 1, 0], "values": ["Keywords", start, 1, start + len(tp) - 1, 1], "fill": {"color": "#1F6F5C"}, "data_labels": {"value": True}, "gap": 60})
            ch.set_title({"name": "Impressions by topic", "name_font": {"size": 12}}); ch.set_legend({"none": True}); ch.set_y_axis({"reverse": True}); ch.set_x_axis({"visible": False, "major_gridlines": {"visible": False}})
            ws.insert_chart(r, 4, ch, {"x_scale": 1.2})

    # 3. Estimates stay on their own sheet
    ws = sheet("Keyword Estimates", "Third-party keyword estimates", "Modelled demand and difficulty. Never add these to, or compare them with, measured impressions.", [42, 16, 16, 16, 14, 40])
    table(ws, 3, ["Search", "Monthly volume", "Difficulty", "Source", "Country", "Period"],
          [[x["key"], x.get("volume"), x.get("difficulty"), source_name(s["source"]), country_name(s["country"]), period(s)] for s in ds.d["series"].values() if s["kind"] == "estimate" for x in s["rows"]], {1: "i", 2: "i"})

    # 4. Questions
    ws = sheet("Customer Questions", "Questions real customers ask", "Each question says where it came from.", [6, 52, 26, 22, 44, 30])
    table(ws, 3, ["ID", "Question", "Source type", "Topic", "Evidence", "Answered on the site?"], [[q["id"], q["question"], q["source_type"], q.get("topic", ""), R(q.get("evidence", "")), q.get("answered", "")] for q in ds.d["questions"]])

    # 5. AI answers
    ws = sheet("AI Answers", "AI answers and their sources", "Cited, listed, mentioned and recommended are four different things. Untested platforms are not zeros.", [18, 50, 14, 14, 14, 14, 16, 60])
    rows = []
    for p in ds.ai_platforms():
        x = ds.ai(p)
        rows.append([p, x["tested"], x["not_tested"]] + ([x["cited"], x["listed"], x["mentioned"], x["recommended"]] if x["tested"] else ["Not tested"] * 4))
    _, r = table(ws, 3, ["Platform", "Prompts tested", "Not tested", "Site cited", "Site listed", "Brand mentioned", "Brand recommended"], rows)
    _, r = table(ws, r + 2, ["Platform", "Prompt", "Date", "Place", "Status", "Mentioned", "Recommended", "How it was tested"],
                 [[x["platform"], x["prompt"], x.get("date", ""), x.get("region", ""), x["status"], bool(x.get("brand_mentioned")) if x["status"] == "tested" else "", bool(x.get("brand_recommended")) if x["status"] == "tested" else "", x.get("method", "")] for x in ds.d["ai_tests"]], heading="Prompts")
    table(ws, r + 2, ["Platform", "URL", "Type", "Owner", "Prompt ID"], [[x["platform"], y["url"], y["type"].replace("_", " "), y["owner"], x["id"]] for x in ds.d["ai_tests"] for y in x.get("results", [])], heading="Sources")

    # 6. Competitors and gaps
    ws = sheet("Competitors and Gaps", "Competitors and content gaps", "Only pages that were opened and read.", [30, 46, 46, 46])
    _, r = table(ws, 3, ["Competitor", "Page", "What it does well", "What it leaves out"], [[c["name"], c.get("url", ""), c.get("strength", ""), c.get("weakness", "")] for c in ds.d["competitors"]])
    table(ws, r + 2, ["Gap", "Evidence", "What we could add that others can’t", "Checked on the live site"], [[g["gap"], R(g.get("evidence", "")), g.get("original_value", ""), g.get("checked", "")] for g in ds.d["gaps"]], heading="Gaps")

    # 7. Tracker: new growth work and known issues are separate tables
    ws = sheet("Implementation Tracker", "Implementation tracker", "Each page has its own publish date. Its 14, 30, 60 and 90 day checks count from that date.", [8, 42, 34, 14, 14, 13, 13, 13, 13, 13])
    dfm = F(num_format="yyyy-mm-dd", border=1, border_color="#C9D3DB"); f["d"] = dfm
    rows = []
    for i, o in enumerate(ds.d["opportunities"], 6):
        im = o.get("implementation", {})
        pd_ = im.get("publish_date")
        ser = (date(pd_) - dt.date(1899, 12, 30)).days if pd_ else None
        rows.append([o["id"], o["title"], o["page"], im.get("status", "proposed"), im.get("approved_by", ""), ser] + [(f'=IF(F{i}="","",F{i}+{n})', ser + n if ser else "") for n in (14, 30, 60, 90)])
    _, r = table(ws, 3, ["ID", "Opportunity", "Page", "Status", "Approved by", "Published", "Day 14", "Day 30", "Day 60", "Day 90"], rows, {j: "d" for j in range(5, 10)}, "New growth opportunities")
    table(ws, r + 2, ["ID", "Issue", "Where", "Status", "Urgency", "Last checked"], [[k["id"], k["issue"], k.get("where", ""), k["status"], k.get("urgency", ""), k.get("checked", "")] for k in ds.d["known_issues"]], heading="Previously known issues")

    # 8. Facts
    ws = sheet("Fact Check", "Facts used in the drafts", "Verified means the primary source was opened and says this. Assumptions are never published as facts.", [8, 60, 16, 50, 18, 14, 34])
    table(ws, 3, ["ID", "Claim", "Status", "Source", "Source type", "Checked", "Needs review by"], [[x["id"], x["claim"], x["status"], x.get("source", ""), x.get("source_type", ""), x.get("checked", ""), x.get("review_by", "")] for x in ds.d["facts"]])

    # 9. Baseline
    ws = sheet("Performance Baseline", "Performance baseline", "The starting point for later reviews. Compare the same country and equal numbers of days.", [44, 14, 16, 12, 40])
    r = 3
    for sid, s in ds.d["series"].items():
        if s["kind"] != "measured" or s["dimension"] not in ("page", "query", "total", "date"):
            continue
        rows = [["Total", ds.total(sid, "impressions"), ds.total(sid, "position"), ds.total(sid, "clicks"), ""]]
        if s["dimension"] in ("page", "query"):
            keys = {norm(e["key"]) for o in ds.d["opportunities"] for e in o.get("evidence", [])} | {norm(o["page"]) for o in ds.d["opportunities"]}
            rows += [[x["key"], x.get("impressions"), x.get("position"), x.get("clicks"), "Tracked"] for x in s["rows"] if norm(x["key"]) in keys or any(norm(x["key"]).endswith(k) for k in keys if k.startswith("/") and len(k) > 1)]
        _, r = table(ws, r, [f"By {s['dimension']}", "Impressions", "Average position", "Clicks", "Note"], rows, {1: "i", 2: "p", 3: "i"}, f"{sid}: {source_name(s['source'])}, {country_name(s['country'])}, {period(s)}, {days(s)} days")
        r += 2
    wb.close()
