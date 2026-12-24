"""Content_and_Implementation.docx"""
from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Inches, Pt, RGBColor
from prose import handoff_prompt, inline
from silib import *

NAVY, GREEN, GREY = RGBColor(0x17, 0x32, 0x4D), RGBColor(0x1F, 0x6F, 0x5C), RGBColor(0x5B, 0x67, 0x70)


def build(ds, profile, out):
    d = Document()
    s = d.sections[0]
    s.page_width, s.page_height = (Inches(8.5), Inches(11)) if get_path(profile, "reports.page_size", "letter") == "letter" else (Inches(8.27), Inches(11.69))
    s.left_margin = s.right_margin = Inches(0.9); s.top_margin = s.bottom_margin = Inches(0.8)
    W = s.page_width - s.left_margin - s.right_margin
    for n, sz, col in (("Normal", 11, None), ("Title", 24, NAVY), ("Heading 1", 18, NAVY), ("Heading 2", 14, GREEN), ("Heading 3", 12, NAVY)):
        st = d.styles[n]; st.font.name = "Arial"; st.font.size = Pt(sz)
        rf = st.element.get_or_add_rPr().get_or_add_rFonts()
        for a in list(rf.attrib):
            if "heme" in a: del rf.attrib[a]
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): rf.set(qn(a), "Arial")
        if col is not None: st.font.color.rgb = col; st.font.bold = True
    d.styles["Normal"].paragraph_format.space_after = Pt(6)
    R = ds.resolve

    def shade(el, color):
        x = OxmlElement("w:shd"); x.set(qn("w:val"), "clear"); x.set(qn("w:color"), "auto"); x.set(qn("w:fill"), color); el.append(x)

    def runs(p, text, bold=False, size=None):
        for t, b, u in inline(R(text)):
            if u:
                h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), p.part.relate_to(u if "://" in u or u.startswith(("mailto:", "tel:")) else ds.meta["website"].rstrip("/") + "/" + u.lstrip("/"), RT.HYPERLINK, is_external=True))
                r = p.add_run(t); r.font.color.rgb = RGBColor(0x1A, 0x5F, 0xB4); r.font.underline = True; h.append(r._r); p._p.append(h)
            else:
                r = p.add_run(t)
            r.bold = bold or b or None
            if size: r.font.size = Pt(size)
        return p

    P = lambda t, style=None, **k: runs(d.add_paragraph(style=style), t, **k)

    def note(t, color="FFF6DA"):
        p = P(t); shade(p._p.get_or_add_pPr(), color); return p

    def table(head, rows, widths=None):
        t = d.add_table(rows=1, cols=len(head)); t.style = "Table Grid"; t.autofit = False
        pr = t._tbl.tblPr; mar = OxmlElement("w:tblCellMar")
        for side, w in (("top", 50), ("left", 90), ("bottom", 50), ("right", 90)):
            x = OxmlElement("w:" + side); x.set(qn("w:w"), str(w)); x.set(qn("w:type"), "dxa"); mar.append(x)
        look = pr.find(qn("w:tblLook")); look.addprevious(mar) if look is not None else pr.append(mar)
        bd = OxmlElement("w:tblBorders")
        for side in ("top", "left", "bottom", "right", "insideH", "insideV"):
            x = OxmlElement("w:" + side); x.set(qn("w:val"), "single"); x.set(qn("w:sz"), "4"); x.set(qn("w:space"), "0"); x.set(qn("w:color"), "C9D3DB"); bd.append(x)
        (pr.find(qn("w:tblLayout")) if pr.find(qn("w:tblLayout")) is not None else mar).addprevious(bd)
        widths = widths or [1] * len(head)
        ww = [int(W * w / sum(widths)) for w in widths]
        def fill(cells, vals, hd):
            for c, v, w in zip(cells, vals, ww):
                c.width = w; p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(1)
                runs(p, "" if v is None else v, bold=hd, size=9.5)
                if hd:
                    shade(c._tc.get_or_add_tcPr(), "17324D")
                    for r in p.runs: r.font.color.rgb = RGBColor(255, 255, 255)
        fill(t.rows[0].cells, head, True)
        x = OxmlElement("w:tblHeader"); x.set(qn("w:val"), "true"); t.rows[0]._tr.get_or_add_trPr().append(x)
        for r in rows or [["Nothing recorded"] + [""] * (len(head) - 1)]:
            row = t.add_row(); fill(row.cells, r, False)
            x = OxmlElement("w:cantSplit"); x.set(qn("w:val"), "true"); row._tr.get_or_add_trPr().append(x)
        for i, w in enumerate(ww): t.columns[i].width = w
        d.add_paragraph().paragraph_format.space_after = Pt(4)

    H = lambda t, l=1: d.add_heading(t, l)
    opp = {o["id"]: o for o in ds.d["opportunities"]}
    d.add_paragraph("Content and implementation guide", style="Title")
    P(f"{ds.meta['client']}  |  Run {ds.meta['run_id']}  |  {ds.meta['created']}", size=9)
    note("**Status: draft for review.** Nothing here has been published. Listed reviewers sign off before anything goes live.")
    if ds.meta.get("summary"): P(ds.meta["summary"])
    if ds.d["changes"]:
        H("What changed in this version", 2); table(["Topic", "Change"], [[c["topic"], c["detail"]] for c in ds.d["changes"]], [1, 3])
    H("Pages in this guide", 2)
    table(["ID", "Page", "What visitors get"], [[c["opportunity"], c["url"], opp[c["opportunity"]]["change"]] for c in ds.d["content"]], [1, 3, 5])

    for i, c in enumerate(ds.d["content"], 1):
        o = opp[c["opportunity"]]
        d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
        H(f"{i}. {o['title']}"); P("**Goal:** " + c.get("objective", o["benefit"]))
        H("Evidence", 2); P(o["why"])
        ev = []
        for e in o.get("evidence", []):
            s_, r = ds.series(e["series"]), ds.row(e["series"], e["key"])
            if r is None: raise DataError(f"{o['id']}: evidence '{e['key']}' is not in {e['series']}")
            ev.append([e["key"], fmt(r.get("impressions"), "impressions"), fmt(r.get("position"), "position"), fmt(r.get("volume"), "volume"), f"{source_name(s_['source'])}, {country_name(s_['country'])}, {period(s_)}, {s_['kind']}"])
        table(["Search or page", "Impressions", "Average position", "Monthly volume", "Source"], ev, [2.6, 1.5, 1.2, 1.2, 2.8])
        table(["Item", "Detail"], [["Page", f"{c['url']} ({'existing page, same URL' if c.get('page_exists', True) else 'new page'})"], ["Page title", f"{c['title']} ({len(c['title'])} characters)"], ["Meta description", f"{c['meta_description']} ({len(c['meta_description'])} characters)"], ["H1", c["h1"]], ["Main search", c["main_keyword"]], ["Supporting searches", ", ".join(c.get("supporting_keywords", [])) or "None"]], [1, 4])
        if c.get("keep_replace_add"):
            H("Keep, replace, add", 2); table(["Section on the page now", "Action", "Exact change"], [[x["section"], x["action"].upper(), x["change"]] for x in c["keep_replace_add"]], [2, 1, 3])
        H("Page copy", 2); note(f"START OF PAGE COPY: {c['opportunity']}", "D8EDE6")
        P("H1: " + c["h1"], bold=True, size=15)
        for b in c["blocks"]:
            t = b["type"]
            if t in ("h2", "h3"): P(f"{t.upper()}: {b['text']}", bold=True, size=13 if t == "h2" else 11.5).paragraph_format.keep_with_next = True
            elif t == "p": P(b["text"])
            elif t == "bullets": [P(x, "List Bullet") for x in b["items"]]
            elif t == "steps": [P(f"{n}. {x}") for n, x in enumerate(b["items"], 1)]
            elif t == "table": table(b["headers"], b["rows"])
            elif t == "note": note("**Implementation note, not page copy:** " + b["text"])
            else: raise DataError(f"unknown content block type '{t}'")
        note(f"END OF PAGE COPY: {c['opportunity']}", "D8EDE6")
        if c.get("incoming_links"):
            H("Links to this page", 2); table(["From", "Link text", "Now"], [[l["page"], l["text"], "Already there. Leave it." if l["status"] == "exists" else "Missing. Add it in step 2."] for l in c["incoming_links"]], [2, 3, 2])
        H("Approval", 2); [P(f"**[{x['who'].upper()}]** {x['what']}", "List Bullet") for x in c.get("review", [])] or P("The page owner checks the copy.")
        H("Acceptance criteria", 2)
        table(["Check", "Passes when"], [[x["check"], x["passes_when"]] for x in c.get("acceptance", [])] + [["Other pages", "No other page changed, except the approved step 2 links if the prompt lists them"], ["Phone", "Nothing is cut off at 360 pixels wide"]], [1, 3])
        H("Prompt for Claude Code", 2); P("Use this only after the copy is approved. Attach this guide.")
        for l in handoff_prompt(c, o, ds.meta["client"], ds.meta["website"]): note(l, "EEF2F5")

    d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    H("Previously known issues"); P("These were already on record before this research. They are listed apart from the growth opportunities.")
    table(["Issue", "Where", "Status", "Urgency"], [[k["issue"], k.get("where", ""), k["status"], k.get("urgency", "")] for k in ds.d["known_issues"]], [4, 2, 1.3, 1.2])
    H("Decisions needed"); table(["Decision", "Who"], [[x["what"], x["who"]] for x in ds.d["approvals"]], [4, 1.5])
    if ds.d["client_questions"]:
        H("Questions for the business"); [P(q, "List Bullet") for q in ds.d["client_questions"]]
    H("Facts and sources")
    table(["Claim", "Status", "Source", "Review by"], [[x["claim"], x["status"], x.get("source", ""), x.get("review_by", "")] for x in ds.d["facts"]], [4, 1.2, 3, 1.5])
    H("Measuring results"); P("Each page’s checks count from its own publish date. On day 14, check only that the page is live, crawled and indexed. On days 30, 60 and 90, compare the same country and equal numbers of days, next to pages that didn’t change. A rise after publishing doesn’t prove the change caused it.")
    f = s.footer.paragraphs[0]; r = f.add_run(f"{ds.meta['client']}  |  Draft for review  |  Page "); r.font.size = Pt(8); r.font.color.rgb = GREY
    for typ, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        r = f.add_run(); r.font.size = Pt(8)
        x = OxmlElement("w:fldChar" if typ else "w:instrText")
        if typ: x.set(qn("w:fldCharType"), typ)
        else: x.text = txt
        r._r.append(x)
    z = d.settings.element.find(qn("w:zoom"))
    if z is not None: z.set(qn("w:percent"), "100")
    d.save(str(out))
