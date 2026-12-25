"""Research_and_Tracking.xlsx. Formulas are written with their computed value, so previews are never blank."""
import xlsxwriter
from silib import *


def build(ds, profile, out):
    wb = xlsxwriter.Workbook(str(out), {"strings_to_formulas": False, "strings_to_urls": False})
    F = lambda **k: wb.add_format({"font_name": "Arial", "font_size": 10, "valign": "top", "text_wrap": True, **k})
    f = {"t": F(bold=True, font_size=15, font_color="#17324D", text_wrap=False), "n": F(font_color="#5B6770", text_wrap=False), "h": F(bold=True, bg_color="#17324D", font_color="#FFFFFF", border=1, border_color="#C9D3DB"),
         "c": F(border=1, border_color="#C9D3DB"), "i": F(num_format="#,##0", indent=1, border=1, border_color="#C9D3DB"), "p": F(num_format="0.0", border=1, border_color="#C9D3DB"),
         "%": F(num_format="0.0%", border=1, border_color="#C9D3DB"), "$": F(num_format="0.0000##", border=1, border_color="#C9D3DB"), "b": F(bold=True, font_size=12, font_color="#1F6F5C", text_wrap=False)}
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
    research(ds, sheet, table, R)
    wb.close()


def research(ds, sheet, table, R):
    """Sheets added in 1.1. Each row names its source, and the four kinds of evidence keep their own label."""
    from dataquality import check_all
    X, S = ds.research, {x["id"]: x for x in ds.d["sources"]}
    cut = lambda rows, n=500: rows[:n]
    none = "Not researched in this run"

    def by(r):
        x = S.get(r.get("src"), {})
        return f"{source_name(x.get('provider', '?'))}, {x.get('kind', '?')}, {str(x.get('retrieved', ''))[:10]}"

    def tab(ws, r, head, rows, fm, heading=None):
        """Like table(), but says when a list was shortened or never researched."""
        k = [x for x in rows]
        a, b = table(ws, r, head, cut(k) or [[none] + [""] * (len(head) - 1)], fm, heading)
        if len(k) > 500: ws.write(b + 1, 0, f"First 500 of {len(k):,} rows. The rest are in dataset.json."); b += 1
        return b + 3

    ws = sheet("Keyword Opportunities", "Keyword opportunities", "Ranked by evidence. The score orders the list and forecasts nothing. Unknown factors lower the confidence instead of being guessed.", [34, 8, 12, 52, 48, 34, 12, 11, 12, 11, 24, 30])
    ws.freeze_panes(4, 1)
    tab(ws, 3, ["Search", "Score", "Confidence", "Why it was selected", "Next step", "Close searches, same page", "Impressions (measured)", "Average position (measured)", "Monthly volume (estimate)", "Difficulty (estimate)", "Season", "Not known"],
        [[o["query"], o["score"], o["confidence"], o["why_selected"], o["action"], ", ".join(o.get("cluster", [])[:8]), o.get("impressions"), o.get("position"), o.get("volume"), o.get("difficulty"), o.get("season", ""), ", ".join(o.get("unknown", [])).replace("_", " ")] for o in ds.d["keyword_opportunities"]], {1: "i", 6: "i", 7: "p", 8: "i", 9: "i"})
    if ds.d["keyword_opportunities"]:
        ws = sheet("Opportunity Factors", "How each score was made", "1 is low and 5 is high. The word after each score says what it rests on.", [34] + [15] * 10)
        ws.freeze_panes(4, 1)
        F = ["visibility", "demand", "relevance", "intent", "competition", "conversion", "content_gap", "local", "ai_citation", "ease"]
        tab(ws, 3, ["Search", "Visibility", "Demand", "Relevance", "Intent", "Chance against competition", "Conversion", "Content gap", "Local fit", "AI citation", "Ease"], [[o["query"]] + [f"{o['factors'][k]['score']} {o['factors'][k]['basis']}" if k in o["factors"] else "unknown" for k in F] for o in ds.d["keyword_opportunities"]], {})

    ws = sheet("Competitor Gaps", "Competitor gaps", "Third-party estimates and result pages seen once. Use them to find ideas, then check the live pages.", [38, 28, 14, 44, 14, 14, 12, 34])
    r = tab(ws, 3, ["Search", "Competitor", "Their position", "Their page", "This site’s position", "Monthly volume", "Difficulty", "Source"], [[g["query"], g.get("competitor"), g.get("competitor_position"), g.get("competitor_url"), g.get("client_position") or "Not seen", g.get("volume"), g.get("difficulty"), by(g)] for g in sorted(X.get("competitor_gaps", []), key=lambda g: -(g.get("volume") or 0))], {2: "i", 4: "i", 5: "i", 6: "i"}, "Searches where competitors rank")
    r = tab(ws, r, ["Domain", "Searches it ranks for", "Estimated visits", "Shared searches", "Average position", "In the top 10", "", "Source"], [[g["domain"], g.get("ranking_searches"), g.get("est_visits"), g.get("shared_searches"), g.get("avg_position"), g.get("top10"), "", by(g)] for g in X.get("competitor_metrics", [])], {1: "i", 2: "i", 3: "i", 4: "p", 5: "i"}, "Competing domains")
    r = tab(ws, r, ["Page", "Domain", "Estimated visits", "", "Searches it ranks for", "", "", "Source"], [[g["url"], g.get("domain"), g.get("est_visits"), "", g.get("ranking_searches"), "", "", by(g)] for g in X.get("competitor_pages", [])], {2: "i", 4: "i"}, "Their strongest pages")
    tab(ws, r, ["Search", "First results", "This site’s position", "What else Google showed", "AI Overview", "", "", "Source"], [[g["query"], ", ".join(t.get("domain") or "" for t in g.get("top", [])[:5]), g.get("client_position") or f"Not in the first {g.get('results_read') or '?'}", ", ".join(g.get("features", [])).replace("_", " "), bool(g.get("ai_overview")), "", "", by(g)] for g in X.get("serp_observations", [])], {2: "i"}, "Google results seen")

    ws = sheet("Backlink Opportunities", "Backlink opportunities", "Third-party link data. A high spam score is a reason to look, not proof. Contact nobody without approval.", [38, 34, 12, 12, 14, 14, 34])
    r = tab(ws, 3, ["Site", "Links to these competitors", "Rank", "Spam score", "", "", "Source"], [[g["domain"], ", ".join(g.get("links_to") or []), g.get("rank"), g.get("spam_score"), "", "", by(g)] for g in sorted(X.get("backlink_opportunities", []), key=lambda g: (-len(g.get("links_to") or []), -(g.get("rank") or 0)))], {2: "i", 3: "i"}, "Sites that link to competitors and not to this site")
    r = tab(ws, r, ["Domain", "Links", "Referring domains", "Rank", "Spam score", "Broken links", "Source"], [[g["domain"], g.get("links"), g.get("referring_domains"), g.get("rank"), g.get("spam_score"), g.get("broken_links"), by(g)] for g in X.get("backlink_summary", [])], {i: "i" for i in range(1, 6)}, "Totals")
    r = tab(ws, r, ["Linking domain", "Links to", "Links", "Spam score", "First seen", "Lost", "Source"], [[g["domain"], g.get("links_to"), g.get("links"), g.get("spam_score"), g.get("first_seen"), g.get("lost"), by(g)] for g in X.get("referring_domains", [])], {2: "i", 3: "i"}, "Linking domains")
    r = tab(ws, r, ["Link from", "Link to", "New", "Lost", "Spam score", "Anchor", "Source"], [[g["from"], g.get("to"), g.get("new"), g.get("lost"), g.get("spam_score"), g.get("anchor"), by(g)] for g in X.get("links", [])], {4: "i"}, "Single links")
    r = tab(ws, r, ["Domain to look at", "", "", "Spam score", "", "", "Source"], [[g["domain"], "", "", g.get("spam_score"), "", "", by(g)] for g in sorted(X.get("spam_scores", []), key=lambda g: -(g.get("spam_score") or 0))], {3: "i"}, "Spam scores")
    tab(ws, r, ["Period ending", "", "New links", "Lost links", "New domains", "Lost domains", "Source"], [[g["month"], "", g.get("new_links"), g.get("lost_links"), g.get("new_domains"), g.get("lost_domains"), by(g)] for g in X.get("backlink_history", [])], {i: "i" for i in range(2, 6)}, "New and lost over time")

    ws = sheet("Local Visibility", "Local visibility", "Map results depend on where the person stands. Compare rows only when place, device and date are the same.", [36, 18, 26, 16, 54, 34])
    r = tab(ws, 3, ["Search", "Where", "Place", "This site’s position", "First results", "Source"], [[g["query"], g.get("surface"), S.get(g.get("src"), {}).get("geography", ""), g.get("client_position") or f"Not in the first {g.get('results_read') or '?'}", ", ".join(str(t.get("name")) for t in g.get("top", [])[:5]), by(g)] for g in X.get("local_visibility", [])], {3: "i"}, "Positions seen")
    names = {}
    for g in X.get("listings", []): names.setdefault(norm(g["name"]), []).append(g)
    differ = lambda g: "Differs between sources" if any(re.sub(r"\D", "", str(o.get("phone") or ""))[-9:] != re.sub(r"\D", "", str(g.get("phone") or ""))[-9:] for o in names[norm(g["name"])] if o.get("phone") and g.get("phone")) else ""
    tab(ws, r, ["Business", "Phone", "Address", "Rating", "Website and phone check", "Source"], [[g["name"], g.get("phone"), g.get("address"), g.get("rating"), " ".join(filter(None, [g.get("website"), differ(g)])), by(g)] for g in X.get("listings", [])], {3: "p"}, "Listings")

    ws = sheet("AI Citations", "AI citations", "Sources seen in AI answers. Answers change from day to day, so a missing citation is not proof. Counts of hand-run tests are on the AI Answers sheet.", [26, 46, 30, 50, 14, 16, 34])
    ws.freeze_panes(4, 1); C = X.get("ai_citations", [])
    r = tab(ws, 3, ["Where", "Question or search", "Source domain", "Source page", "Owner", "Brand named in the answer", "Source"], [[g["platform"], g.get("query"), g.get("domain") or "No sources shown", g.get("url"), g.get("owner"), "" if g.get("brand_mentioned") is None else g["brand_mentioned"], by(g)] for g in C], {}, "Sources seen")
    seen = {}
    for g in C:
        k = (g["platform"], g.get("query")); y = seen.setdefault(k, [False, False, g]); y[0] |= bool(g.get("brand_mentioned")); y[1] |= g.get("owner") == "client"
    r = tab(ws, r, ["Where", "Question or search", "What to check", "", "", "", "Source"], [[p, q, "The answer names the brand but doesn’t cite its site. Read it: the facts may come from elsewhere, or be about another business", "", "", "", by(g)] for (p, q), (m, own, g) in seen.items() if m and not own], {}, "Possible mix-ups about the brand")
    tab(ws, r, ["Domain", "Where", "Answers that use it", "", "", "", "Source"], [[g["domain"], g.get("platform"), g.get("mentions"), "", "", "", by(g)] for g in X.get("ai_domains", [])], {2: "i"}, "Domains AI answers use most")

    ws = sheet("Technical and Behaviour", "Technical checks and visitor behaviour", "Problems that stop a page from appearing come before new content.", [54, 44, 14, 16, 16, 34])
    order = {"high": 0, "medium": 1, "low": 2}
    r = tab(ws, 3, ["Page", "Issue", "Severity", "Detail", "", "Source"], [[g["url"], g.get("issue"), g.get("severity"), g.get("detail"), "", by(g)] for g in sorted(X.get("technical", []), key=lambda g: order.get(g.get("severity"), 3))], {}, "Technical checks")
    tab(ws, r, ["Landing page", "", "Sessions", "Engaged sessions", "Key events", "Source"], [[g["page"], "", g.get("sessions"), g.get("engaged_sessions"), g.get("key_events"), by(g)] for g in X.get("behaviour", [])], {2: "i", 3: "i", 4: "i"}, "Visits from organic search")

    ws = sheet("Data Quality", "Data quality and limitations", "What could make a figure misleading, and where each figure came from.", [24, 26, 60, 50, 22, 14, 14, 40])
    r = tab(ws, 3, ["Check", "How serious", "Finding", "What to do"], [[g["check"], g["severity"], g["finding"], g["action"]] for g in check_all(ds)], {}, "Checks")
    r = tab(ws, r, ["Provider", "Kind of evidence", "Endpoint or report", "Limits", "Place", "Language", "Device", "Retrieved"], [[source_name(g["provider"]), g["kind"], g["endpoint"], " ".join(g.get("limits") or []), g.get("geography"), g.get("language"), g.get("device"), str(g["retrieved"])[:16].replace("T", " ")] for g in ds.d["sources"]], {}, "Where the research came from")
    tab(ws, r, ["Limit"], [[R(x)] for x in ds.d["limitations"]], {}, "Limits of this research")

    ws = sheet("Provider Availability", "Provider availability", "What could be used when this run was made. No provider is required.", [28, 16, 14, 30, 60, 60])
    tab(ws, 3, ["Provider", "State", "Evidence", "Cost", "Details", "Used for"], [[g["provider"], g["state"], g["evidence"], g["cost"], g["detail"], g["used_for"]] for g in ds.d["provider_status"]], {})

    ws = sheet("API Usage and Costs", "API usage and costs", "Paid requests made in this run. A cost marked as counted at its highest was never confirmed by the provider.", [22, 26, 16, 14, 70])
    u = ds.d["api_usage"]
    rows = [[str(g["when"])[:16].replace("T", " "), f"{source_name(g['provider'])}: {g['endpoint']}", g["result"], float(g["cost_usd"]), g.get("note", "")] for g in u]
    if rows: rows.append(["Total", "", "", (f"=SUM(D5:D{4 + len(u)})", round(sum(float(g["cost_usd"]) for g in u), 6)), ""])
    else: rows = [["No paid requests were made", "", "", 0, ""]]
    table(ws, 3, ["When (UTC)", "Request", "Result", "Cost in US dollars", "Note"], rows, {3: "$"})
