"""Convert all active TXT and Markdown files in the BPSC project to PDF.

Output: 14_QUALITY_REPORTS/CONVERTED_TEXT_PDF/
"""

import os
import re
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Preformatted

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "14_QUALITY_REPORTS" / "CONVERTED_TEXT_PDF"

HI_FONT = "Helvetica"
try:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    pdfmetrics.registerFont(TTFont("NirmalaUI", "C:/Windows/Fonts/Nirmala.ttc", subfontIndex=0))
    HI_FONT = "NirmalaUI"
except Exception:
    pass

NAVY = colors.HexColor("#0B1F3A")
GOLD = colors.HexColor("#C9A227")
LIGHT = colors.HexColor("#F5F1E3")
GREY = colors.HexColor("#BBBBBB")

BODY = ParagraphStyle("body", fontName=HI_FONT, fontSize=9.5, leading=13, spaceAfter=6)
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=15, leading=20, textColor=NAVY, spaceBefore=10, spaceAfter=6)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=12.5, leading=17, textColor=NAVY, spaceBefore=8, spaceAfter=4)
H3 = ParagraphStyle("h3", fontName="Helvetica-Bold", fontSize=11, leading=15, textColor=NAVY, spaceBefore=6, spaceAfter=3)
H4 = ParagraphStyle("h4", fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=NAVY, spaceBefore=4, spaceAfter=2)
CODE = ParagraphStyle("code", fontName="Courier", fontSize=8.5, leading=11, spaceAfter=4,
                      backColor=colors.HexColor("#F2F2F2"), leftIndent=6, rightIndent=6)
BULLET = ParagraphStyle("bullet", fontName=HI_FONT, fontSize=9.5, leading=13, leftIndent=14, spaceAfter=3)
QUOTE = ParagraphStyle("quote", fontName="Helvetica-Oblique", fontSize=9.5, leading=13, leftIndent=12, spaceAfter=4,
                       textColor=colors.HexColor("#444444"))
TITLE = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=NAVY, spaceAfter=2)
SUB = ParagraphStyle("sub", fontName="Helvetica", fontSize=9, leading=12, textColor=GOLD, spaceAfter=6)


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline_md(text):
    # escape first
    t = esc(text)
    # inline code
    t = re.sub(r"`([^`]+)`", lambda m: "<font name=\"Courier\" size=\"9\">" + m.group(1) + "</font>", t)
    # bold
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"__([^_]+)__", r"<b>\1</b>", t)
    # italic
    t = re.sub(r"\*([^*]+)\*", r"<i>\1</i>", t)
    t = re.sub(r"_([^_]+)_", r"<i>\1</i>", t)
    # links [text](url)
    t = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", t)
    return t


def is_binary(path):
    try:
        with open(path, "rb") as f:
            chunk = f.read(4096)
        if b"\x00" in chunk:
            return True
        # try decode
        chunk.decode("utf-8")
        return False
    except Exception:
        try:
            chunk.decode("latin-1")
            return False
        except Exception:
            return True


def read_text(path):
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            with open(path, "r", encoding=enc) as f:
                return f.read(), enc
        except UnicodeDecodeError:
            continue
    with open(path, "r", encoding="latin-1") as f:
        return f.read(), "latin-1"


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#0B1F3A"))
    canvas.drawCentredString(doc.pagesize[0] / 2, 9 * mm, "Page %d" % doc.page)
    canvas.restoreState()


def build_pdf(path, title, story_blocks, subtitle=None):
    doc = SimpleDocTemplate(str(path), pagesize=A4,
                            leftMargin=16 * mm, rightMargin=16 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm,
                            title=title)
    story = []
    story.append(Paragraph(esc(title), TITLE))
    if subtitle:
        story.append(Paragraph(esc(subtitle), SUB))
    story.append(Spacer(1, 3 * mm))

    for block in story_blocks:
        kind = block[0]
        if kind == "para":
            story.append(Paragraph(block[1], BODY))
        elif kind == "heading":
            lvl = block[1]
            txt = block[2]
            style = {1: H1, 2: H2, 3: H3}.get(lvl, H4)
            story.append(Paragraph(esc(txt) if False else txt, style))
        elif kind == "bullet":
            story.append(Paragraph(block[1], BULLET))
        elif kind == "code":
            for line in block[1].split("\n"):
                story.append(Paragraph(esc(line) if line.strip() else "&nbsp;", CODE))
        elif kind == "quote":
            story.append(Paragraph(block[1], QUOTE))
        elif kind == "table":
            rows = block[1]
            if not rows:
                continue
            ncols = max(len(r) for r in rows)
            for r in rows:
                while len(r) < ncols:
                    r.append("")
            widths = None
            avail = 178.0
            # scale widths based on content
            maxl = [1] * ncols
            for r in rows:
                for i in range(ncols):
                    maxl[i] = max(maxl[i], len(str(r[i])))
            raw = [min(60.0, max(18.0, maxl[i] * 0.2 + 6)) for i in range(ncols)]
            total = sum(raw)
            if total > avail:
                scale = avail / total
                raw = [max(12.0, w * scale) for w in raw]
            widths = [w * mm for w in raw]
            data = []
            for ri, r in enumerate(rows):
                cells = []
                for ci, v in enumerate(r):
                    txt = inline_md(str(v)) if ri > 0 else esc(str(v))
                    if ri == 0:
                        cells.append(Paragraph(esc(str(v)), ParagraphStyle(
                            "th", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=colors.white)))
                    else:
                        cells.append(Paragraph(txt, ParagraphStyle(
                            "td", fontName=HI_FONT, fontSize=8.5, leading=11)))
                data.append(cells)
            t = Table(data, colWidths=widths, repeatRows=1)
            ts = TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.25, GREY),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
                ("LEFTPADDING", (0, 0), (-1, -1), 2),
                ("RIGHTPADDING", (0, 0), (-1, -1), 2),
            ])
            t.setStyle(ts)
            story.append(t)
            story.append(Spacer(1, 3 * mm))
        elif kind == "hr":
            story.append(Spacer(1, 2 * mm))
        elif kind == "spacer":
            story.append(Spacer(1, block[1] * mm))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return True


def parse_markdown(text):
    lines = text.split("\n")
    blocks = []
    i = 0
    n = len(lines)
    # accumulate paragraph lines
    para = []

    def flush_para():
        nonlocal para
        if para:
            joined = " ".join(x.strip() for x in para if x.strip())
            if joined:
                blocks.append(("para", inline_md(joined)))
            para = []

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # code block
        if stripped.startswith("```"):
            flush_para()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # skip closing
            blocks.append(("code", "\n".join(code_lines)))
            continue

        # blank line
        if stripped == "":
            flush_para()
            i += 1
            continue

        # heading
        m = re.match(r"^(#{1,6})\s+(.*)$", stripped)
        if m:
            flush_para()
            level = len(m.group(1))
            blocks.append(("heading", level, inline_md(m.group(2))))
            i += 1
            continue

        # horizontal rule
        if re.match(r"^(\*{3,}|-{3,}|_{3,})\s*$", stripped):
            flush_para()
            blocks.append(("hr",))
            i += 1
            continue

        # table: line contains | and next line is separator
        if "|" in line and i + 1 < n and re.match(r"^\s*\|?[\s\-:|]+\|?\s*$", lines[i + 1].strip()):
            flush_para()
            table_lines = []
            while i < n and "|" in lines[i]:
                table_lines.append(lines[i])
                i += 1
            rows = []
            for tl in table_lines:
                # skip separator rows
                if re.match(r"^\s*\|?[\s\-:|]+\|?\s*$", tl.strip()):
                    continue
                cells = [c.strip() for c in tl.strip().strip("|").split("|")]
                rows.append(cells)
            blocks.append(("table", rows))
            continue

        # blockquote
        if stripped.startswith(">"):
            flush_para()
            qtext = stripped.lstrip(">").strip()
            blocks.append(("quote", inline_md(qtext)))
            i += 1
            continue

        # unordered list
        m = re.match(r"^(\s*)([-*+])\s+(.*)$", line)
        if m:
            flush_para()
            indent = len(m.group(1))
            prefix = "• "
            blocks.append(("bullet", "  " * (indent // 2) + prefix + inline_md(m.group(3))))
            i += 1
            continue

        # ordered list
        m = re.match(r"^(\s*)(\d+)\.\s+(.*)$", line)
        if m:
            flush_para()
            indent = len(m.group(1))
            blocks.append(("bullet", "  " * (indent // 2) + m.group(2) + ". " + inline_md(m.group(3))))
            i += 1
            continue

        para.append(line)
        i += 1

    flush_para()
    return blocks


def parse_plain(text):
    # render as paragraphs preserving blank-line separation
    blocks = []
    para = []
    for line in text.split("\n"):
        if line.strip() == "":
            if para:
                joined = " ".join(x.strip() for x in para if x.strip())
                if joined:
                    blocks.append(("para", esc(joined).replace("\n", "<br/>")))
                para = []
        else:
            para.append(line)
    if para:
        joined = " ".join(x.strip() for x in para if x.strip())
        if joined:
            blocks.append(("para", esc(joined)))
    if not blocks:
        blocks.append(("para", esc(text)))
    return blocks


def safe_stem(rel):
    s = rel.replace("\\", "/")
    s = s.replace("/", "__")
    low = s.lower()
    for ext in (".markdown", ".md", ".txt"):
        if low.endswith(ext):
            s = s[: -len(ext)]
            break
    return s + ".pdf"


def is_backup_or_output(parts):
    if "18_BACKUPS" in parts:
        return True
    if "CONVERTED_SPREADSHEETS_PDF" in parts or "CONVERTED_TEXT_PDF" in parts:
        return True
    if "build" in parts:
        return True
    return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    txt_files = []
    md_files = []
    for root, dirs, files in os.walk(ROOT):
        parts = root.replace("\\", "/").split("/")
        if is_backup_or_output(parts):
            dirs[:] = []
            continue
        dirs[:] = [d for d in dirs if not d.startswith('.') and d not in ("18_BACKUPS", "CONVERTED_SPREADSHEETS_PDF", "CONVERTED_TEXT_PDF", "build")]
        for fn in files:
            low = fn.lower()
            if low.endswith(".txt"):
                txt_files.append(Path(root) / fn)
            elif low.endswith((".md", ".markdown")):
                md_files.append(Path(root) / fn)

    txt_files.sort()
    md_files.sort()

    all_files = [(f, "TXT") for f in txt_files] + [(f, "MD") for f in md_files]

    results = []
    total_pages = 0
    skipped = []

    for p, kind in all_files:
        rel = p.relative_to(ROOT).as_posix()
        out_name = safe_stem(rel)
        out_path = OUT_DIR / out_name
        try:
            if is_binary(p):
                skipped.append({"source": rel, "reason": "binary file"})
                continue
            text, enc = read_text(p)
            if text.strip() == "":
                skipped.append({"source": rel, "reason": "empty file"})
                continue
            if kind == "MD":
                blocks = parse_markdown(text)
            else:
                blocks = parse_plain(text)
            title = p.stem
            build_pdf(out_path, title, blocks, subtitle="Source: %s | Encoding: %s" % (rel, enc))
            from pypdf import PdfReader
            reader = PdfReader(str(out_path))
            pc = len(reader.pages)
            total_pages += pc
            results.append({"type": kind, "source": rel, "output": out_path.relative_to(ROOT).as_posix(),
                            "pages": pc, "chars": len(text), "status": "OK"})
        except Exception as e:
            results.append({"type": kind, "source": rel, "output": None, "pages": 0, "chars": 0,
                            "status": "FAILED: %s" % str(e)[:200]})
            skipped.append({"source": rel, "reason": "conversion error: %s" % str(e)[:120]})

    # write a text conversion report (append-style summary printed)
    ok = [r for r in results if r["status"] == "OK"]
    print("TXT:", len(txt_files), "MD:", len(md_files))
    print("OK:", len(ok), "Skipped/Failed:", len(results) - len(ok) + len(skipped))
    print("Pages:", total_pages)

    # Save manifest
    import json
    manifest = OUT_DIR / "_text_conversion_manifest.json"
    manifest.write_text(json.dumps({"results": results, "skipped": skipped}, indent=2, ensure_ascii=False), encoding="utf-8")

    # Write/append to main conversion report
    report_path = ROOT / "14_QUALITY_REPORTS" / "CSV_EXCEL_PDF_CONVERSION_REPORT.md"
    # We'll create a separate section file instead of overwriting; but user wants update. Append text section.
    lines = []
    lines.append("")
    lines.append("## TXT and Markdown conversion (extended)")
    lines.append("")
    lines.append("- Total TXT files found (active, excluding backups/output): %d" % len(txt_files))
    lines.append("- Total Markdown files found (active): %d" % len(md_files))
    lines.append("- TXT/MD PDFs successfully generated: %d" % len(ok))
    lines.append("- Skipped TXT/MD files: %d" % len(skipped))
    lines.append("- Total TXT/MD pages generated: %d" % total_pages)
    lines.append("")
    if skipped:
        lines.append("### Skipped TXT/MD files and reasons")
        lines.append("")
        for s in skipped:
            lines.append("- %s: %s" % (s["source"], s["reason"]))
        lines.append("")
    lines.append("### TXT/MD conversion details")
    lines.append("")
    lines.append("| Type | Source | Output | Pages | Status |")
    lines.append("|---|---|---|---|---|")
    for r in results:
        out = r.get("output") or "-"
        lines.append("| %s | %s | %s | %d | %s |" % (r["type"], r["source"], out, r.get("pages", 0), r["status"]))
    lines.append("")

    # Append to report if exists
    if report_path.exists():
        existing = report_path.read_text(encoding="utf-8")
        # remove previous extended section if present
        marker = "\n## TXT and Markdown conversion (extended)"
        if marker in existing:
            existing = existing.split(marker)[0].rstrip() + "\n"
        report_path.write_text(existing + "\n" + "\n".join(lines), encoding="utf-8")
    else:
        report_path.write_text("# CSV and Excel to PDF Conversion Report\n\n" + "\n".join(lines), encoding="utf-8")

    print("done")


if __name__ == "__main__":
    main()
