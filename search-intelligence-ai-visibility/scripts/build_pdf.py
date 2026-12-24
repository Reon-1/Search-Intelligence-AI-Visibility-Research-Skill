"""Manager_Recommendations.pdf: short, visual, five pages at most."""
import glob
from pathlib import Path
from xml.sax.saxutils import escape
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Rect, String, Line, PolyLine
from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, KeepTogether, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle
from prose import inline
from silib import *

NAVY, GREEN, GREY, PALE, RED = HexColor("#17324D"), HexColor("#1F6F5C"), HexColor("#5B6770"), HexColor("#EEF3F6"), HexColor("#A3271F")


def fonts(profile):
    """Use a font with wide language coverage when one is present. reports.font_path overrides it."""
    pair = get_path(profile, "reports.font_path")
    cands = [(pair, get_path(profile, "reports.font_bold_path") or pair)] if pair else []
    dirs = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu", "/Library/Fonts", "C:/Windows/Fonts"]
    try:
        import matplotlib
        dirs.append(str(Path(matplotlib.get_data_path()) / "fonts/ttf"))
    except ImportError:
        pass
    cands += [(f"{x}/DejaVuSans.ttf", f"{x}/DejaVuSans-Bold.ttf") for x in dirs] + [(f"{x}/Arial.ttf", f"{x}/Arial Bold.ttf") for x in dirs] + [(f"{x}/arial.ttf", f"{x}/arialbd.ttf") for x in dirs]
    for a, b in cands:
        if a and Path(a).exists() and Path(b).exists():
            pdfmetrics.registerFont(TTFont("Body", a)); pdfmetrics.registerFont(TTFont("BodyB", b))
            pdfmetrics.registerFontFamily("Body", normal="Body", bold="BodyB", italic="Body", boldItalic="BodyB")
            return "Body", "BodyB", set(pdfmetrics.getFont("Body").face.charToGlyph)
    return "Helvetica", "Helvetica-Bold", set(range(32, 256)) | set(map(ord, "–—‘’“”•…€™"))


def build(ds, profile, out):
    F, FB, glyphs = fonts(profile)
    size = letter if get_path(profile, "reports.page_size", "letter") == "letter" else A4
    W = size[0] - 88
    st = lambda n, **k: ParagraphStyle(n, **{"fontName": F, "fontSize": 10.5, "leading": 14.5, "textColor": HexColor("#1C2730"), **k})
    S = {"p": st("p", spaceAfter=5), "h1": st("h1", fontName=FB, fontSize=18, leading=22, textColor=NAVY, spaceAfter=3), "sub": st("sub", textColor=GREY, spaceAfter=9),
         "h2": st("h2", fontName=FB, fontSize=13, leading=17, textColor=GREEN, spaceBefore=11, spaceAfter=5, keepWithNext=1), "c": st("c", fontSize=9.5, leading=12.5), "ch": st("ch", fontName=FB, fontSize=9.5, leading=12.5, textColor=white),
         "big": st("big", fontName=FB, fontSize=20, leading=24, textColor=NAVY, alignment=1), "lab": st("lab", fontSize=9, leading=11.5, textColor=GREY, alignment=1)}
    lost = set()

    def P(t, s="p"):
        x = ""
        for a, b, u in inline(ds.resolve(t)):
            lost.update(c for c in a if ord(c) not in glyphs and not c.isspace())
            a = escape(a)
            x += f"<b>{a}</b>" if b else f'<link href="{escape(u)}" color="#1A5FB4">{a}</link>' if u and "://" in u else a
        return Paragraph(x, S[s])

    def table(head, rows, w):
        w = [W * x / sum(w) for x in w]
        t = Table([[P(h, "ch") for h in head]] + [[P("" if v is None else v, "c") for v in r] for r in rows], colWidths=w, repeatRows=1)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), NAVY), ("LINEBELOW", (0, 1), (-1, -1), .5, HexColor("#D5DDE3")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 5.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5)]))
        return t

    def tiles(items):
        t = Table([[P(a, "big") for a, _ in items], [P(b, "lab") for _, b in items]], colWidths=[W / len(items)] * len(items))
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), PALE), ("TOPPADDING", (0, 0), (-1, 0), 8), ("BOTTOMPADDING", (0, 1), (-1, 1), 8), ("INNERGRID", (0, 0), (-1, -1), 0, PALE), ("LINEBEFORE", (1, 0), (-1, -1), 3, white), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    def bars(items, fmt_metric="impressions"):
        h, lab = 21, W * .32
        g = Drawing(W, h * len(items) + 4)
        mx = max(v for _, v in items) or 1
        for i, (n, v) in enumerate(items):
            y = h * (len(items) - 1 - i) + 4
            w = (W - lab - 60) * v / mx
            g.add(String(0, y + 3, n if len(n) < 34 else n[:32] + "…", fontName=F, fontSize=8.5, fillColor=HexColor("#1C2730")))
            g.add(Rect(lab, y, max(w, 1), 14, fillColor=GREEN, strokeColor=None))
            g.add(String(lab + w + 5, y + 2, fmt(v, fmt_metric), fontName=FB, fontSize=8.5, fillColor=NAVY))
        return g

    def trend(rows):
        rows = sorted(rows, key=lambda r: r["key"])
        H_, pad = 130, 30
        g = Drawing(W, H_)
        mx = max(r["impressions"] for r in rows) or 1
        x = lambda i: pad + (W - pad - 8) * i / max(len(rows) - 1, 1)
        y = lambda v: 18 + (H_ - 30) * v / mx
        for v in (0, mx):
            g.add(Line(pad, y(v), W - 8, y(v), strokeColor=HexColor("#D5DDE3"), strokeWidth=.6)); g.add(String(pad - 4, y(v) - 3, fmt(v, "impressions"), fontName=F, fontSize=7.5, textAnchor="end", fillColor=GREY))
        g.add(PolyLine([c for i, r in enumerate(rows) for c in (x(i), y(r["impressions"]))], strokeColor=GREEN, strokeWidth=1.8))
        for i, a in ((0, "start"), (len(rows) - 1, "end")):
            g.add(String(x(i), 5, rows[i]["key"], fontName=F, fontSize=7.5, textAnchor=a, fillColor=GREY))
        return g

    E = []
    page = lambda t, s: E.extend(([PageBreak()] if E else []) + [P(t, "h1"), P(s, "sub")])
    opps, ps = ds.d["opportunities"], ds.series(ds.primary) if ds.primary else None

    page("What to do next to grow from search", f"{ds.meta['client']}. {ds.meta['created']}. Draft for review.")
    E += [tiles(ds.headline()), Spacer(1, 8)]
    if ds.meta.get("summary"): E.append(P(ds.meta["summary"]))
    E += [P(f"The {len(opps)} opportunities, in order" if len(opps) != 1 else "The opportunity", "h2"), table(["", "Opportunity", "Why now", "Expected benefit"], [[str(i), f"**{o['title']}**", o["why"], o["benefit"]] for i, o in enumerate(opps, 1)], [.3, 2, 3.2, 2.4])]
    if ds.meta.get("decision"): E += [P("The decision we need", "h2"), P(ds.meta["decision"])]

    page("Where the site stands in search", (f"{source_name(ps['source'])}, {country_name(ps['country'])}, {period(ps)} ({days(ps)} days)" if ps else "No search performance data yet"))
    if ps:
        if days(ps) < 28: E.append(P("**Limited history.** This is a starting point. There isn’t enough data to call anything a trend."))
        if ds.topics(): E += [P("Times shown, by topic (business and competitor names left out)", "h2"), bars(ds.topics()[:8])]
        dates = next((s["rows"] for s in ds.d["series"].values() if s["dimension"] == "date" and all(s[k] == ps[k] for k in ("source", "country", "start", "end"))), None)
        if dates and len(dates) >= 7: E += [P("Times shown per day", "h2"), trend(dates)]
        top = [k for k in ds.keyword_rows() if k["impressions"] and k.get("class", "non-brand") == "non-brand"][:7]
        E += [P("Searches that show the site most", "h2"), table(["Search", "Times shown", "Average position", "Topic"], [[k["query"], fmt(k["impressions"], "impressions"), fmt(k["position"], "position"), k.get("topic", "")] for k in top], [3, 1.1, 1.3, 2])]
    else:
        E.append(P("The site has no usable search data yet. The opportunities rest on customer questions, competitor pages and third-party estimates."))

    page("AI answers and competitors", "What AI tools said when asked, and who they used as sources")
    if ds.d["ai_tests"]:
        rows = []
        for p in ds.ai_platforms():
            x = ds.ai(p)
            rows.append([p, f"{x['tested']} of {x['planned']}"] + ([str(x[k]) for k in ("cited", "listed", "mentioned", "recommended")] if x["tested"] else ["Not tested"] * 4))
        E += [table(["Platform", "Prompts tested", "Site cited", "Site in search results", "Name mentioned", "Recommended"], rows, [1.5, 1.1, .9, 1.3, 1.2, 1.55]), Spacer(1, 5),
              P("A **citation** is a source the answer used. A **search result** is only a page the tool found. These tests are a snapshot, and answers vary.")]
    else:
        E.append(P("AI answers were not tested in this run."))
    if ds.d["competitors"]: E += [P("Competitor pages we read", "h2"), table(["Competitor", "What it does well", "What it leaves out"], [[c["name"], c.get("strength", ""), c.get("weakness", "")] for c in ds.d["competitors"][:5]], [1.5, 3, 3])]
    if ds.d["gaps"]: E += [P("What we can add that others don’t", "h2"), table(["Gap", "Our original value"], [[g["gap"], g.get("original_value", "")] for g in ds.d["gaps"][:4]], [1, 1])]

    page("What each page will look like", "Now, after the change, and the benefit we expect")
    for i, o in enumerate(opps, 1):
        E.append(KeepTogether([P(f"{i}. {o['title']}", "h2"), P(o["page"], "c"), Spacer(1, 3), table(["Now", "After", "Expected benefit"], [[o["now"], o["change"], o["benefit"]]], [1, 1, 1]), Spacer(1, 6)]))
    E.append(P("Benefits are expectations, not guarantees. Full copy is in the Word guide."))

    page("Approvals, measurement and known issues", "Who decides, how we check results, and what was already on the list")
    if ds.d["approvals"]: E += [P("Please decide", "h2"), table(["Decision", "Who"], [[a["what"], a["who"]] for a in ds.d["approvals"]], [4, 1.4])]
    E += [P("How we’ll measure it", "h2"), table(["When", "What we check"], [["Day 14 after each page’s own publish date", "Live, crawled and indexed. Nothing else yet."], ["Days 30, 60 and 90", "Times shown, position and clicks for that page, against equal periods and unchanged pages"]], [1.6, 3])]
    if ds.d["known_issues"]: E += [P("Previously known issues", "h2"), table(["Issue", "Status", "Urgency"], [[k["issue"], k["status"], k.get("urgency", "")] for k in ds.d["known_issues"][:8]], [4, 1.2, 1])]

    def foot(c, d):
        c.saveState(); c.setFillColor(NAVY); c.rect(0, size[1] - 14, size[0], 14, stroke=0, fill=1)
        c.setFont(F, 7.5); c.setFillColor(GREY); c.drawString(44, 24, f"{ds.meta['client']}  |  {ds.meta['created']}  |  Draft for review"); c.drawRightString(size[0] - 44, 24, f"Page {d.page}"); c.restoreState()
    doc = BaseDocTemplate(str(out), pagesize=size, leftMargin=44, rightMargin=44, topMargin=34, bottomMargin=40, title=f"{ds.meta['client']}: manager recommendations", author="")
    doc.addPageTemplates(PageTemplate("m", [Frame(44, 40, W, size[1] - 74, 0, 0, 0, 0)], onPage=foot))
    doc.build(E)
    if lost:
        print("WARNING: the PDF font can't draw: " + "".join(sorted(lost))[:60] + "  Set reports.font_path in profile.yaml.")
