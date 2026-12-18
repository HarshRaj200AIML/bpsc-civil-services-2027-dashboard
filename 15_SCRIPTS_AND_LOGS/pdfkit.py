"""PDF helpers: navy/gold theme, cover, TOC, page numbers (English only)."""
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (BaseDocTemplate, Frame, PageTemplate, Paragraph,
                                Spacer, Table, TableStyle, PageBreak, KeepTogether)
from reportlab.platypus.tableofcontents import TableOfContents

NAVY = colors.HexColor("#0B1F3A")
GOLD = colors.HexColor("#C9A227")
LIGHT = colors.HexColor("#F5F1E3")

SS = getSampleStyleSheet()

# Devanagari text needs a font with those glyphs. Nirmala UI ships with Windows; if it is
# absent the Hindi paragraphs fall back to Helvetica and the text will not render, so the
# build prints a warning in that case.
HI_FONT = "Helvetica"
try:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    pdfmetrics.registerFont(TTFont("NirmalaUI", "C:/Windows/Fonts/Nirmala.ttc", subfontIndex=0))
    HI_FONT = "NirmalaUI"
except Exception:
    print("WARNING: Devanagari font not available, Hindi text may not render")


def styles():
    s = {}
    s["title"] = ParagraphStyle("title", parent=SS["Title"], fontName="Helvetica-Bold",
                                fontSize=26, leading=32, textColor=NAVY, spaceAfter=10)
    s["subtitle"] = ParagraphStyle("subtitle", parent=SS["Normal"], fontName="Helvetica",
                                   fontSize=13, leading=18, textColor=GOLD, alignment=TA_CENTER)
    s["h1"] = ParagraphStyle("h1", parent=SS["Heading1"], fontName="Helvetica-Bold",
                             fontSize=15, leading=20, textColor=NAVY, spaceBefore=6, spaceAfter=8)
    s["h2"] = ParagraphStyle("h2", parent=SS["Heading2"], fontName="Helvetica-Bold",
                             fontSize=12, leading=16, textColor=GOLD, spaceBefore=8, spaceAfter=4)
    s["body"] = ParagraphStyle("body", parent=SS["BodyText"], fontName="Helvetica",
                               fontSize=9.5, leading=13, alignment=TA_JUSTIFY, textColor=colors.black)
    s["small"] = ParagraphStyle("small", parent=s["body"], fontSize=8, leading=11,
                                textColor=colors.HexColor("#444444"))
    s["opt"] = ParagraphStyle("opt", parent=s["body"], leftIndent=12, spaceAfter=1)
    s["ans"] = ParagraphStyle("ans", parent=s["body"], leftIndent=12, textColor=NAVY,
                              fontName="Helvetica-Bold")
    s["note"] = ParagraphStyle("note", parent=s["body"], fontSize=8.5, leading=12,
                               textColor=colors.HexColor("#8a1c1c"))
    s["toc"] = ParagraphStyle("toc", parent=s["body"], fontSize=9.5)
    s["h1x"] = ParagraphStyle("h1x", parent=s["h1"])
    s["hi"] = ParagraphStyle("hi", parent=s["body"], fontName=HI_FONT, fontSize=10, leading=15)
    s["hi_small"] = ParagraphStyle("hi_small", parent=s["hi"], fontSize=8.5, leading=12,
                                   textColor=colors.HexColor("#333333"))
    s["hi_ans"] = ParagraphStyle("hi_ans", parent=s["hi"], textColor=NAVY)
    return s


class Doc(BaseDocTemplate):
    def __init__(self, path, title="", subtitle="", **kw):
        BaseDocTemplate.__init__(self, path, pagesize=A4,
                                 leftMargin=16 * mm, rightMargin=16 * mm,
                                 topMargin=20 * mm, bottomMargin=18 * mm,
                                 title=title, author="BPSC 2027 Preparation Library", **kw)
        self.run_title = title
        self.toc_entries = []
        frame = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="n")
        self.addPageTemplates([PageTemplate(id="std", frames=[frame], onPage=self._deco)])

    def _deco(self, canv, doc):
        canv.saveState()
        canv.setStrokeColor(GOLD)
        canv.setLineWidth(1.2)
        canv.line(doc.leftMargin, A4[1] - 14 * mm, A4[0] - doc.rightMargin, A4[1] - 14 * mm)
        canv.setFont("Helvetica", 7.5)
        canv.setFillColor(NAVY)
        canv.drawString(doc.leftMargin, A4[1] - 12 * mm, (self.run_title or "")[:90])
        canv.drawRightString(A4[0] - doc.rightMargin, A4[1] - 12 * mm, "BPSC CIVIL SERVICES 2027")
        canv.setFillColor(GOLD)
        canv.line(doc.leftMargin, 14 * mm, A4[0] - doc.rightMargin, 14 * mm)
        canv.setFillColor(NAVY)
        canv.setFont("Helvetica", 8)
        canv.drawCentredString(A4[0] / 2, 9 * mm, "Page %d" % doc.page)
        canv.restoreState()

    def afterFlowable(self, flowable):
        if isinstance(flowable, Paragraph) and flowable.style.name in ("h1", "h2"):
            txt = flowable.getPlainText()
            key = "h%d-%s-%d" % (1 if flowable.style.name == "h1" else 2, txt[:40], self.page)
            self.toc_entries.append((0 if flowable.style.name == "h1" else 1, txt, self.page))
            self.notify("TOCEntry", (0 if flowable.style.name == "h1" else 1, txt, self.page, key))


def make_toc(entries, st):
    """Simple two-column TOC table built from collected entries."""
    rows = [[Paragraph(t, st["toc"]), Paragraph(str(p), st["toc"])] for lvl, t, p in entries]
    if not rows:
        rows = [[Paragraph("No entries", st["toc"]), Paragraph("-", st["toc"])]]
    t = Table(rows, colWidths=[150 * mm, 20 * mm])
    t.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 0.25, colors.HexColor("#DDDDDD")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
    ]))
    return t


def cover(st, title, subtitle, lines, label=None):
    story = [Spacer(1, 45 * mm), Paragraph(title, st["title"]), Paragraph(subtitle, st["subtitle"]),
             Spacer(1, 12 * mm)]
    box = Table([[Paragraph(l, ParagraphStyle("c", parent=st["body"], alignment=TA_CENTER,
                                              fontSize=10.5, leading=15, textColor=NAVY))]
                 for l in lines], colWidths=[150 * mm])
    box.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1, GOLD),
                             ("BACKGROUND", (0, 0), (-1, -1), LIGHT),
                             ("TOPPADDING", (0, 0), (-1, -1), 8),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story += [box]
    if label:
        story += [Spacer(1, 8 * mm),
                  Paragraph(label, ParagraphStyle("lbl", parent=st["note"], alignment=TA_CENTER,
                                                   fontSize=9))]
    story += [Spacer(1, 30 * mm),
              Paragraph("Bihar Public Service Commission - Combined Competitive Examination",
                        ParagraphStyle("f", parent=st["small"], alignment=TA_CENTER)),
              PageBreak()]
    return story


def build(path, story, title, subtitle=""):
    d = Doc(path, title=title, subtitle=subtitle)
    d.multiBuild(story)
    return d
