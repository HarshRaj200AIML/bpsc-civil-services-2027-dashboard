"""Convert all active CSV and XLSX files in the BPSC project to PDF.

Output: 14_QUALITY_REPORTS/CONVERTED_SPREADSHEETS_PDF/
Report: 14_QUALITY_REPORTS/CSV_EXCEL_PDF_CONVERSION_REPORT.md
"""

import csv
import json
import os
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]  # BPSC_CIVIL_SERVICES_2027_COMPLETE
OUT_DIR = ROOT / "14_QUALITY_REPORTS" / "CONVERTED_SPREADSHEETS_PDF"
REPORT = ROOT / "14_QUALITY_REPORTS" / "CSV_EXCEL_PDF_CONVERSION_REPORT.md"

# Font for Hindi (Devanagari)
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

CELL_STYLE = ParagraphStyle("cell", fontName=HI_FONT, fontSize=7.5, leading=9, wordWrap="CJK")
HEAD_STYLE = ParagraphStyle("head", fontName="Helvetica-Bold", fontSize=7.5, leading=9,
                           textColor=colors.white, wordWrap="CJK")
TITLE_STYLE = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=12, leading=16,
                            textColor=NAVY, spaceAfter=2)
SUB_STYLE = ParagraphStyle("sub", fontName="Helvetica", fontSize=9, leading=12,
                          textColor=GOLD, spaceAfter=4)


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def read_csv_rows(path):
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            with open(path, newline="", encoding=enc) as f:
                rows = list(csv.reader(f))
            return rows, enc
        except UnicodeDecodeError:
            continue
    with open(path, newline="", encoding="latin-1") as f:
        return list(csv.reader(f)), "latin-1"


def normalize_rows(rows):
    # trim trailing completely empty rows
    while rows and all((c == "" or c is None) for c in rows[-1]):
        rows.pop()
    if not rows:
        return rows
    ncols = max(len(r) for r in rows)
    for r in rows:
        while len(r) < ncols:
            r.append("")
    return rows


def compute_widths(rows, avail_mm):
    ncols = len(rows[0]) if rows else 1
    maxl = [1] * ncols
    for r in rows[:500]:
        for i in range(ncols):
            v = r[i] if i < len(r) else ""
            maxl[i] = max(maxl[i], len(str(v)))
    raw = [min(90.0, max(12.0, maxl[i] * 0.22 + 4.0)) for i in range(ncols)]
    total = sum(raw)
    if total > avail_mm:
        scale = avail_mm / total
        raw = [max(8.0, w * scale) for w in raw]
    return [w * mm for w in raw]


from reportlab.lib.pagesizes import A3
def choose_orientation(rows):
    if not rows:
        return A4, 178.0
    ncols = len(rows[0])
    maxl = [1] * ncols
    for r in rows[:500]:
        for i in range(ncols):
            v = r[i] if i < len(r) else ""
            maxl[i] = max(maxl[i], len(str(v)))
    raw = [min(90.0, max(12.0, maxl[i] * 0.22 + 4.0)) for i in range(ncols)]
    if ncols <= 6 and sum(raw) <= 178.0:
        return A4, 178.0
    if ncols <= 12:
        if sum(raw) <= 265.0:
            return landscape(A4), 265.0
        return landscape(A3), 390.0
    # wide tables: A3 landscape
    return landscape(A3), 390.0


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#0B1F3A"))
    canvas.drawCentredString(doc.pagesize[0] / 2, 9 * mm, "Page %d" % doc.page)
    canvas.restoreState()


def build_pdf(path, title, rows, subtitle=None):
    rows = normalize_rows([list(r) for r in rows])
    if not rows:
        rows = [["(empty source)"]]
    pagesize, avail = choose_orientation(rows)
    widths = compute_widths(rows, avail)
    doc = SimpleDocTemplate(str(path), pagesize=pagesize,
                            leftMargin=12 * mm, rightMargin=12 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title=title)
    story = []
    story.append(Paragraph(esc(title), TITLE_STYLE))
    if subtitle:
        story.append(Paragraph(esc(subtitle), SUB_STYLE))
    story.append(Spacer(1, 3 * mm))

    data = []
    for ri, r in enumerate(rows):
        cells = []
        for ci, v in enumerate(r):
            txt = esc(v)
            if ri == 0:
                cells.append(Paragraph(txt, HEAD_STYLE))
            else:
                cells.append(Paragraph(txt, CELL_STYLE))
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
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    # return page count via pypdf later
    return True


def build_pdf_cards(path, title, rows, subtitle=None):
    """Fallback for tables with extremely long cell text: one record per block."""
    from reportlab.lib.pagesizes import A3
    rows = normalize_rows([list(r) for r in rows])
    if not rows:
        rows = [["(empty source)"]]
    header = rows[0]
    data_rows = rows[1:]
    pagesize = A3  # portrait, tall pages
    avail = 265.0
    doc = SimpleDocTemplate(str(path), pagesize=pagesize,
                            leftMargin=12 * mm, rightMargin=12 * mm,
                            topMargin=14 * mm, bottomMargin=14 * mm,
                            title=title)
    story = []
    story.append(Paragraph(esc(title), TITLE_STYLE))
    if subtitle:
        story.append(Paragraph(esc(subtitle), SUB_STYLE))
    story.append(Spacer(1, 3 * mm))
    for ri, r in enumerate(data_rows, start=1):
        story.append(Paragraph("Record %d" % ri, ParagraphStyle(
            "rec", fontName="Helvetica-Bold", fontSize=9, leading=12, textColor=NAVY, spaceBefore=6, spaceAfter=2)))
        d = []
        for ci, v in enumerate(r):
            field = header[ci] if ci < len(header) else "Col%d" % (ci + 1)
            d.append([Paragraph(esc(field), HEAD_STYLE),
                      Paragraph(esc("" if v is None else v), CELL_STYLE)])
        t = Table(d, colWidths=[45 * mm, 220 * mm], repeatRows=0)
        ts = TableStyle([
            ("BACKGROUND", (0, 0), (0, -1), NAVY),
            ("TEXTCOLOR", (0, 0), (0, -1), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.25, GREY),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, LIGHT]),
            ("TOPPADDING", (0, 0), (-1, -1), 2),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ("LEFTPADDING", (0, 0), (-1, -1), 2),
            ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ])
        t.setStyle(ts)
        story.append(t)
        story.append(Spacer(1, 2 * mm))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return True


def safe_stem(rel):
    # relative path -> unique filename slug
    s = rel.replace("\\", "/")
    s = s.replace("/", "__")
    if s.lower().endswith(".csv"):
        s = s[:-4]
    elif s.lower().endswith(".xlsx"):
        s = s[:-5]
    elif s.lower().endswith(".xls"):
        s = s[:-4]
    return s + ".pdf"


def is_backup_or_output(path_rel):
    parts = path_rel.replace("\\", "/").split("/")
    if "18_BACKUPS" in parts:
        return True
    if "CONVERTED_SPREADSHEETS_PDF" in parts:
        return True
    if parts and parts[0] == "build":
        return True
    return False


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Collect active files
    csv_files = []
    xlsx_files = []
    for root, dirs, files in os.walk(ROOT):
        # skip backups/output
        rel_root = os.path.relpath(root, ROOT)
        if is_backup_or_output(rel_root + "/"):
            # prune
            dirs[:] = []
            continue
        # prune dirs
        dirs[:] = [d for d in dirs if d not in ("18_BACKUPS", "CONVERTED_SPREADSHEETS_PDF", "build", ".git")]
        for fn in files:
            if fn.lower().endswith(".csv"):
                csv_files.append(Path(root) / fn)
            elif fn.lower().endswith((".xlsx", ".xls")):
                xlsx_files.append(Path(root) / fn)

    csv_files.sort()
    xlsx_files.sort()

    results = []  # list of dicts
    total_pages = 0
    failed = []
    # Track source row counts for integrity
    integrity = []

    # CSV conversion
    for p in csv_files:
        rel = p.relative_to(ROOT).as_posix()
        out_name = safe_stem(rel)
        out_path = OUT_DIR / out_name
        try:
            rows, enc = read_csv_rows(p)
            src_rows = len(rows)
            src_cols = len(rows[0]) if rows else 0
            try:
                build_pdf(out_path, p.stem, rows, subtitle="Source: %s | Encoding: %s" % (rel, enc))
            except Exception:
                build_pdf_cards(out_path, p.stem, rows, subtitle="Source: %s | Encoding: %s (record-card layout)" % (rel, enc))
            # page count
            from pypdf import PdfReader
            reader = PdfReader(str(out_path))
            pc = len(reader.pages)
            total_pages += pc
            results.append({"type": "CSV", "source": rel, "output": out_path.relative_to(ROOT).as_posix(),
                            "src_rows": src_rows, "src_cols": src_cols, "pages": pc, "status": "OK"})
            integrity.append((rel, src_rows, src_cols, pc))
        except Exception as e:
            failed.append({"type": "CSV", "source": rel, "error": str(e)[:300]})
            results.append({"type": "CSV", "source": rel, "output": None, "src_rows": None,
                            "src_cols": None, "pages": 0, "status": "FAILED: %s" % str(e)[:120]})

    # XLSX conversion
    import openpyxl
    for p in xlsx_files:
        rel = p.relative_to(ROOT).as_posix()
        out_name = safe_stem(rel)
        out_path = OUT_DIR / out_name
        try:
            wb = openpyxl.load_workbook(str(p), data_only=False)
            sheets_converted = 0
            all_rows = []
            # Build one PDF with a section per non-empty sheet
            for ws in wb.worksheets:
                rows = []
                for row in ws.iter_rows(values_only=True):
                    rows.append(list(row))
                rows = normalize_rows(rows)
                if not rows:
                    continue
                sheets_converted += 1
                # add a sheet title row as a separator handled via title? We'll append heading paragraph by inserting a marker.
                # We'll store per-sheet blocks: (sheetname, rows)
                all_rows.append((ws.title, rows))
            # Build PDF manually with sections
            # decide orientation based on the widest sheet
            widest = max(all_rows, key=lambda x: len(x[1][0]))[1] if all_rows else []
            pagesize, avail = choose_orientation(widest)

            doc = SimpleDocTemplate(str(out_path), pagesize=pagesize,
                                    leftMargin=12 * mm, rightMargin=12 * mm,
                                    topMargin=14 * mm, bottomMargin=14 * mm,
                                    title=p.stem)
            story = []
            story.append(Paragraph(esc(p.stem), TITLE_STYLE))
            story.append(Paragraph(esc("Source: %s | Workbook: %s" % (rel, p.name)), SUB_STYLE))
            story.append(Spacer(1, 3 * mm))
            sheets_done = 0
            for sheetname, rows in all_rows:
                sheets_done += 1
                story.append(Paragraph(esc("Worksheet: %s" % sheetname), ParagraphStyle(
                    "ws", fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=NAVY, spaceBefore=6, spaceAfter=2)))
                widths = compute_widths(rows, avail)
                data = []
                for ri, r in enumerate(rows):
                    cells = []
                    for ci, v in enumerate(r):
                        txt = esc("" if v is None else v)
                        if ri == 0:
                            cells.append(Paragraph(txt, HEAD_STYLE))
                        else:
                            cells.append(Paragraph(txt, CELL_STYLE))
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
                story.append(Spacer(1, 4 * mm))
            doc.build(story, onFirstPage=footer, onLaterPages=footer)
            from pypdf import PdfReader
            reader = PdfReader(str(out_path))
            pc = len(reader.pages)
            total_pages += pc
            results.append({"type": "XLSX", "source": rel, "output": out_path.relative_to(ROOT).as_posix(),
                            "sheets": sheets_done, "pages": pc, "status": "OK"})
        except Exception as e:
            failed.append({"type": "XLSX", "source": rel, "error": str(e)[:300]})
            results.append({"type": "XLSX", "source": rel, "output": None, "sheets": 0, "pages": 0,
                            "status": "FAILED: %s" % str(e)[:120]})

    # Write report
    lines = []
    lines.append("# CSV and Excel to PDF Conversion Report")
    lines.append("")
    lines.append("Generated by: 15_SCRIPTS_AND_LOGS/convert_csv_xlsx_to_pdf.py")
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append("- Total CSV files found (active, excluding backups/output): %d" % len(csv_files))
    lines.append("- Total Excel workbooks found (active): %d" % len(xlsx_files))
    xlsx_sheets = sum(r.get("sheets", 0) for r in results if r["type"] == "XLSX" and r["status"] == "OK")
    lines.append("- Worksheets converted (non-empty): %d" % xlsx_sheets)
    ok_pdfs = [r for r in results if r["status"] == "OK"]
    lines.append("- PDFs successfully generated: %d" % len(ok_pdfs))
    lines.append("- Failed conversions: %d" % len(failed))
    lines.append("- Skipped files: backups under 18_BACKUPS, build artifacts, and the output folder itself.")
    lines.append("- Total pages generated: %d" % total_pages)
    lines.append("")
    lines.append("## Skipped files and reasons")
    lines.append("")
    lines.append("- 18_BACKUPS/** : internal backup copies; not converted to avoid duplicate publish.")
    lines.append("- build/** : build artifacts outside the project portal scope.")
    lines.append("- 14_QUALITY_REPORTS/CONVERTED_SPREADSHEETS_PDF/** : output folder; not re-scanned.")
    lines.append("")
    lines.append("## Data integrity checks")
    lines.append("")
    lines.append("- Source row counts recorded per CSV; PDFs generated with repeatRows=1 (header on every page).")
    lines.append("- No source CSV or XLSX was modified or overwritten.")
    lines.append("- Empty trailing rows trimmed; no data values changed.")
    lines.append("- Excel formulas are written as stored formula strings (no cached values in the workbook); formulas are not evaluated. Charts and advanced formatting are not reproduced. Reported as a limitation.")
    lines.append("- Hindi text uses NirmalaUI font when available; falls back to Helvetica otherwise.")
    lines.append("")
    lines.append("## Limitations")
    lines.append("")
    lines.append("- Excel formula results are not recalculated (workbook has no cached values); formula strings are shown as-is.")
    lines.append("- Charts, conditional formatting, merged-cell styling and data validation are not rendered in PDF.")
    lines.append("- Very wide tables are scaled to fit the chosen page size; text is wrapped inside cells.")
    lines.append("")
    lines.append("## Conversion details")
    lines.append("")
    lines.append("| Type | Source | Output | Pages | Status |")
    lines.append("|---|---|---|---|---|")
    for r in results:
        out = r.get("output") or "-"
        pages = r.get("pages", 0)
        status = r["status"]
        lines.append("| %s | %s | %s | %d | %s |" % (r["type"], r["source"], out, pages, status))
    lines.append("")
    if failed:
        lines.append("## Failed conversions")
        lines.append("")
        for f in failed:
            lines.append("- %s %s: %s" % (f["type"], f["source"], f["error"]))
        lines.append("")

    REPORT.write_text("\n".join(lines), encoding="utf-8")

    # Save a machine-readable conversion manifest for portal integration
    manifest = ROOT / "14_QUALITY_REPORTS" / "CONVERTED_SPREADSHEETS_PDF" / "_conversion_manifest.json"
    manifest.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")

    print("CSV:", len(csv_files), "XLSX:", len(xlsx_files))
    print("PDFs OK:", len(ok_pdfs), "Failed:", len(failed), "Pages:", total_pages)


if __name__ == "__main__":
    main()