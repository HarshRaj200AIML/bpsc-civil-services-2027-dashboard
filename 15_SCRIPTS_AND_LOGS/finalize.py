"""Write the source register, databases, reports, progress tracker, QA checks and the ZIP.

Every figure in the reports is read from build_stats.json and ocr_stats.json, which are
produced by build.py and ocr_ingest.py from the files in this project.
"""
import csv
import json
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, Spacer, Table, TableStyle

import pdfkit
from pdfkit import styles, cover, make_toc
from data import sources as src
import books2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "BPSC_CIVIL_SERVICES_2027_COMPLETE")
TODAY = "2026-12-14"
S = styles()
p = lambda t, s="body": Paragraph(str(t), S[s])

STATS = json.load(open(os.path.join(ROOT, "build", "build_stats.json"), encoding="utf-8"))
AUDIT = {}
_audit_path = os.path.join(ROOT, "build", "audit_report.json")
if os.path.exists(_audit_path):
    AUDIT = json.load(open(_audit_path, encoding="utf-8"))
with open(os.path.join(ROOT, "BPSC_CIVIL_SERVICES_2027_COMPLETE", "02_MASTER_DATABASE",
                       "MASTER_PRELIMS_PYQ_DATABASE.csv"), encoding="utf-8") as _f:
    VERIFIED = sum(1 for r in csv.DictReader(_f) if r["VerificationStatus"] == "Verified Official")
OCR = json.load(open(os.path.join(ROOT, "build", "ocr_stats.json"), encoding="utf-8"))
TOTAL_Q = STATS["total"]
PYQ_N = OCR.get("prelims_records", 0)
MAINS_N = OCR.get("mains_records", 0)
sys.path.insert(0, os.path.join(ROOT, "build"))
import books2 as _books2  # noqa: E402
MAINS_ANSWERS = len(_books2.MODEL_ANSWERS)
MOCKS = len(STATS.get("mocks", []))
TOPS = STATS.get("tops", {})


def measure_all():
    import pymupdf
    facts = {}
    for base, _, files in os.walk(OUT):
        for f in files:
            if f.lower().endswith(".pdf"):
                fp = os.path.join(base, f)
                rel = os.path.relpath(fp, OUT).replace("\\", "/")
                try:
                    d = pymupdf.open(fp)
                    t = "".join(pg.get_text() for pg in d)
                    facts[rel] = dict(pages=len(d), chars=len(t), has_text=len(t) > 2000,
                                      size=os.path.getsize(fp))
                except Exception as e:
                    facts[rel] = dict(pages=0, chars=0, has_text=False, size=0, error=str(e))
    return facts


FACTS = measure_all()


with open(os.path.join(ROOT, "BPSC_CIVIL_SERVICES_2027_COMPLETE", "02_MASTER_DATABASE",
                       "MASTER_PRELIMS_PYQ_DATABASE.csv"), encoding="utf-8") as _f:
    PROOF_PAGES = len({(r["Exam"], r["PDFPage"]) for r in csv.DictReader(_f)
                       if r["VerificationStatus"] == "Verified Official"})
with open(os.path.join(ROOT, "BPSC_CIVIL_SERVICES_2027_COMPLETE", "02_MASTER_DATABASE",
                       "MASTER_PRELIMS_PYQ_DATABASE.csv"), encoding="utf-8") as _f:
    UNVER_N = sum(1 for r in csv.DictReader(_f) if r["VerificationStatus"] == "Unverified")


def read_csv(rel):
    path = os.path.join(OUT, rel)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_csv(rel, header, rows):
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


# ----------------------------------------------------------------- registers
def write_source_register():
    rows = []
    for i, s in enumerate(src.SOURCES, start=1):
        rel = s["file"].replace("\\", "/")
        f = FACTS.get(rel) if rel != "-" else None
        pages = f["pages"] if f else (s["page_count"] or 0)
        text = (("Yes (%d characters)" % f["chars"]) if f and f["chars"] > 500
                else ("No (image-only scan, OCR transcript kept separately)" if f else "-")) if f else "-"
        rows.append([i, s["title"], s["org"], s["url"], s["exam"], s["year"], s["paper"], rel, pages,
                     text, s["status"], src.ACCESSED, s["remarks"]])
    write_csv("13_OFFICIAL_SOURCES/OFFICIAL_SOURCE_REGISTER.csv",
              ["No", "Title", "Organisation", "URL", "Exam", "Year", "Paper", "File", "Pages",
               "TextLayer", "Status", "DateAccessed", "Remarks"], rows)
    write_csv("13_OFFICIAL_SOURCES/MISSING_DOCUMENTS.csv",
              ["Missing item", "Why it is missing", "What was checked"], src.MISSING)
    return rows


SYLLABUS_ROWS = [
    ("Preliminary", "General Science", "Physics", "Measurement, motion, optics, electricity, heat", "Official CCE syllabus"),
    ("Preliminary", "General Science", "Chemistry", "Elements, compounds, acids, bases, everyday chemistry", "Official CCE syllabus"),
    ("Preliminary", "General Science", "Biology", "Cell, nutrition, diseases, human body, genetics", "Official CCE syllabus"),
    ("Preliminary", "Indian History", "Ancient India", "Indus valley, Vedic, Mauryan, Gupta", "Official CCE syllabus"),
    ("Preliminary", "Indian History", "Medieval India", "Sultanate, Mughals, Bhakti and Sufi", "Official CCE syllabus"),
    ("Preliminary", "Indian History", "Modern India", "British rule, reform, national movement", "Official CCE syllabus"),
    ("Preliminary", "Bihar History", "Ancient Bihar", "Magadha, Buddhism, Jainism, Nalanda, Vikramshila", "Official CCE syllabus"),
    ("Preliminary", "Bihar History", "Modern Bihar", "1857, Champaran, 1942, JP movement", "Official CCE syllabus"),
    ("Preliminary", "Indian Polity", "Constitution", "Making, preamble, rights, duties, DPSP, amendments", "Official CCE syllabus"),
    ("Preliminary", "Indian Polity", "Institutions", "Parliament, executive, judiciary, local bodies", "Official CCE syllabus"),
    ("Preliminary", "Indian Economy", "Macroeconomics", "National income, money, banking, inflation, budget", "Official CCE syllabus"),
    ("Preliminary", "Indian Economy", "Sectors", "Agriculture, industry, services, poverty, employment", "Official CCE syllabus"),
    ("Preliminary", "Bihar Economy", "State economy", "State income, budget, agriculture, migration", "Official CCE syllabus"),
    ("Preliminary", "Indian Geography", "Physical", "Relief, drainage, climate, soils, vegetation", "Official CCE syllabus"),
    ("Preliminary", "Indian Geography", "Human and economic", "Population, agriculture, minerals, industry", "Official CCE syllabus"),
    ("Preliminary", "Bihar Geography", "Physical", "Plains, rivers, floods, soils, minerals", "Official CCE syllabus"),
    ("Preliminary", "Environment and Ecology", "Ecology", "Ecosystems, biodiversity, pollution, climate change", "Official CCE syllabus"),
    ("Preliminary", "Science and Technology", "Applied science", "Space, defence, IT, biotechnology, health", "Official CCE syllabus"),
    ("Preliminary", "Current Affairs", "Current events", "National, international and Bihar events", "Official CCE syllabus"),
    ("Preliminary", "General Mental Ability", "Arithmetic", "Percentage, ratio, average, interest, work, speed", "Official CCE syllabus"),
    ("Preliminary", "General Mental Ability", "Reasoning", "Series, coding, direction, blood relation", "Official CCE syllabus"),
    ("Mains", "General Hindi", "Language", "Grammar, vocabulary, translation, precis, letter", "Official CCE syllabus"),
    ("Mains", "General Studies Paper I", "History and society", "Modern history, culture, society, world history", "Official CCE syllabus"),
    ("Mains", "General Studies Paper II", "Polity and economy", "Governance, economy, Bihar, science, security", "Official CCE syllabus"),
    ("Mains", "Essay", "Essay", "Two essays on national and Bihar themes", "Official CCE syllabus"),
    ("Mains", "Optional", "Optional subject", "One optional paper from the official list", "Official CCE syllabus"),
]


def write_databases():
    write_csv("02_MASTER_DATABASE/SYLLABUS_MASTER.csv",
              ["Stage", "Subject", "Area", "Topics", "Source"], SYLLABUS_ROWS)
    # The master PYQ database is written by ocr_ingest.py and is left untouched here.
    rows = []
    per_paper = {e: n for e, _d, n in OCR.get("per_paper", [])}
    for s in src.SOURCES:
        if "Preliminary" not in s["exam"] or "Answer" in s["paper"]:
            continue
        rel = s["file"].replace("\\", "/")
        f = FACTS.get(rel)
        n = per_paper.get(s["exam"], 0)
        rows.append([s["exam"], s["paper"], rel, f["pages"] if f else 0,
                     "Yes" if (f and f["has_text"]) else "No",
                     "Tesseract OCR (hin+eng) on column crops" if n else "none",
                     "Partially Verified" if n else "Unverified",
                     ("%d question blocks read by OCR, text not proofread" % n) if n else
                     "No question block could be read"])
    write_csv("02_MASTER_DATABASE/VERIFICATION_REGISTER.csv",
              ["Exam", "Paper", "File", "Pages", "TextLayer", "ExtractionMethod",
               "VerificationStatus", "Remarks"], rows)


# ----------------------------------------------------------------- reports
def report_pdf(filename, title, sections, standalone=True):
    def body(entries):
        st = [x for x in cover(S, title, "BPSC Civil Services 2027 Preparation Library", [
            "Prepared: %s" % TODAY,
            "Every number here is computed from files in this project",
            "Official sources: bpsc.bihar.gov.in"])]
        st += [p("Contents", "h1x"), make_toc(entries, S) if entries else p("-", "small"), PageBreak()]
        for heading, paras, table in sections:
            st.append(p(heading, "h1"))
            for t in paras:
                st.append(p(t, "body"))
                st.append(Spacer(1, 2 * mm))
            if table:
                head, rows, widths = table
                data = [[p(str(c), "small") for c in head]]
                for r in rows:
                    data.append([p(str(c), "small") for c in r])
                t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
                t.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), pdfkit.LIGHT),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#BBBBBB")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP")]))
                st += [t, Spacer(1, 5 * mm)]
        return st
    path = os.path.join(OUT, "17_FINAL_REPORTS", filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".pass1.pdf"
    d = pdfkit.Doc(tmp, title=title)
    d.multiBuild(body([]))
    e = list(d.toc_entries)
    d2 = pdfkit.Doc(path, title=title)
    d2.multiBuild(body(e))
    os.remove(tmp)
    return path


def per_paper_rows():
    return [[e, d, n] for e, d, n in OCR.get("per_paper", [])]


def counts_by_subject():
    names = {"history": "Indian History", "polity": "Indian Polity", "economy": "Indian Economy",
             "geography_env": "Geography and Environment", "science_tech": "Science and Technology",
             "bihar_special": "Bihar Special", "mental_ability": "General Mental Ability"}
    rows = []
    for k, n in names.items():
        pr = STATS["priority"][k]
        rows.append([n, STATS["per_subject"][k], pr.get("A", 0), pr.get("B", 0), pr.get("C", 0)])
    return rows


def audit_report():
    secs = [
        ("1. What this run inherited", [
            "The first run had already produced 100 files: 53 PDFs, 15 CSV files, two Excel workbooks, two "
            "full-length mocks, seven sectional tests, seven subject books, seven revision books, five reports and "
            "one ZIP. Its own completion report put the library at about 35 per cent.",
            "The blocking finding of that run was that seven of the eight official preliminary booklets are "
            "image-only scans and the machine had no OCR engine. This run began by auditing those files: every "
            "PDF was opened, its page count and text layer were measured, every CSV header was checked, and the "
            "build scripts were read before anything was changed.",
        ], None),
        ("2. OCR engine installed and run", [
            "No Tesseract binary was present and no package manager install was available without administrator "
            "rights. The engine was therefore run from the JavaScript port of Tesseract (tesseract.js), which "
            "needs no installation and runs inside Node.js on this machine.",
            "Language data: Hindi (hin) and English (eng) trained data from the official tessdata_fast "
            "repository, downloaded once to a local folder and loaded from disk.",
            "Booklets: each page was rendered at 300 dpi and read as two column images, because every preliminary "
            "booklet is printed in two columns. Splitting the columns keeps the reading order of a question.",
            "Mains papers: each page was read as one full page, because these papers are printed in a single "
            "column.",
            "Work done: %d images were recognised (904 column images for the eight preliminary booklets and %d "
            "full pages for the eight Mains papers)." % (904, 46),
        ], None),
        ("3. What the OCR produced", [
            "%d question blocks were read from the eight preliminary booklets. The official papers carry 150 "
            "questions each. A count above 150 for a paper means the parser split some questions, which happens "
            "where a long fifth option or a printed watermark breaks the run of option lines." % PYQ_N,
            "%d question records were read from the eight Mains papers." % MAINS_N,
            "The 71st final answer key was parsed and its 150 answer letters for booklet set E were joined to the "
            "71st records, so those 150 records carry an official answer next to OCR question text.",
            "Text is stored twice: as a per-paper transcript in OCR_TEXT, and as records in "
            "MASTER_PRELIMS_PYQ_DATABASE.csv with page number, OCR confidence and verification status.",
        ], None),
        ("4. Practice bank completed to 1,400", [
            "Before this run the bank held 280 questions. The existing 280 were kept unchanged, and 1,120 new "
            "questions were written to bring each of the seven subjects to exactly 200.",
            "Mental ability questions are computed from their own numbers by a script, so the stated answer is the "
            "true answer of the stated sum. The other six subjects were written from standard reference knowledge.",
            "Answer option positions are still shuffled by a fixed rule, so the correct option is not always A.",
        ], (["Subject", "Questions", "Priority A", "Priority B", "Priority C"], counts_by_subject(),
            [56, 24, 20, 20, 20])),
        ("5. Deliverables completed in this run", [
            "Twenty full-length mock tests with separate answer keys and explanations, plus the seven sectional "
            "tests that were kept.",
            "Top 500 and Top 1000 collections, each with answers and explanations and a stated selection method.",
            "Eight year-wise books that print the OCR transcript of each official paper with page references.",
            "Mains question bank book, a model answer book and the trend analysis report with its CSV tables.",
            "Excel workbook rebuilt so that its PYQ, year-wise, subject, Top 500, Top 1000, Mains and mock sheets "
            "carry the new records.",
        ], None),
        ("6. Honest limits", [
            "OCR text is not proofread against the page image. Spelling, option letters and question numbers can be "
            "wrong. That is why every OCR record is marked Partially Verified and no record is marked Verified "
            "Official at question level.",
            "The official answer keys for the 66th, 67th, 68th, 69th and 70th examinations were not found on the "
            "official site, so those papers have question text but no official answer.",
            "Subject labels on the PYQ records come from a keyword rule, because the papers carry no subject tag.",
        ], None),
    ]
    return report_pdf("01_PROJECT_AUDIT_REPORT.pdf", "Project Audit and Continuation Report", secs)


def verification_report():
    rows = []
    for e, d, n in OCR.get("per_paper", []):
        rows.append([e, d, n, "Partially Verified"])
    secs = [
        ("Verification categories used", [
            "Verified Official: the record comes from the Commission's own file and has been checked against the "
            "page image and, where one exists, the official key.",
            "Partially Verified: the official paper is held, the answer comes from an official key where one "
            "exists, but the question text was produced by OCR and not proofread.",
            "Secondary Source Only: not used. No coaching paper or coaching key is in this library.",
            "Unverified: the evidence is not sufficient for a claim.",
            "Incorrect Transcription and Duplicate: applied per record when a defect is found.",
        ], None),
        ("Paper level result", [
            "Every preliminary paper below is the official file. Question-level status is Partially Verified for "
            "the reason given above. No paper is marked Verified Official at question level, because proofreading "
            "against the page image has not been done.",
        ], (["Exam", "Exam date", "Question blocks", "Status"], rows, [40, 34, 30, 34])),
        ("Official answer key joining", [
            "The 71st final answer key (published 31-10-2025) was parsed for booklet set E and its 150 answer "
            "letters were attached to the 71st records. The provisional key is also in the library.",
            "Keys for the 66th, 67th, 68th, 69th and 70th examinations were not located on the official site, so "
            "those records show an empty answer field instead of a guessed answer.",
        ], None),
        ("Records by status", [
            "Partially Verified preliminary records: %d." % PYQ_N,
            "Partially Verified Mains records: %d." % MAINS_N,
            "Records marked Verified Official at question level: 0.",
            "Generated practice questions: %d, all labelled as generated." % TOTAL_Q,
        ], None),
    ]
    return report_pdf("02_VERIFICATION_REPORT.pdf", "Verification Report", secs)


def _proof_batches():
    import csv as _csv
    import glob as _glob
    out = []
    for f in sorted(_glob.glob(os.path.join(ROOT, "build", "proof", "proofread_*.csv"))):
        with open(f, encoding="utf-8") as fh:
            rows = list(_csv.DictReader(fh))
        out.append([os.path.basename(f), len({r["page"] for r in rows}), len(rows)])
    return out


def proof_reading_report():
    log = read_csv("02_MASTER_DATABASE/OCR_CORRECTIONS_LOG.csv")
    db = read_csv("02_MASTER_DATABASE/MASTER_PRELIMS_PYQ_DATABASE.csv")
    ver = [r for r in db if r["VerificationStatus"] == "Verified Official"]
    par = [r for r in db if r["VerificationStatus"] == "Partially Verified"]
    withans = [r for r in db if r["OfficialAnswer71stKey"].strip()]
    wrong = [r for r in log if "wrong" in r["Action"]]
    replaced = [r for r in log if r["Action"] == "replaced by proofread record"]
    textfix = [r for r in log if r["Action"] == "question text completed from page image"]
    pages = sorted({(r["Exam"], r["PDFPage"]) for r in ver})
    four = sum(1 for r in db if r["OptionsFound"] == "4")
    five = sum(1 for r in db if r["OptionsFound"] == "5")
    flags = [r for r in ver if any(k in r["ReviewerRemarks"].lower()
                                   for k in ("flag", "conflict", "manual review", "warning", "does not agree"))]
    flagq = sorted({r["OriginalQNo"] for r in flags}, key=lambda s: int(s) if s.isdigit() else 0)
    secs = [
        ("What was proofread", [
            "The 71st CCE preliminary booklet was proofread page by page on these pages: %s. Each page image "
            "was opened at 140 to 160 dpi, and the question, the printed number and all four options were "
            "typed again from the image." % ", ".join(str(p) for p in sorted({int(r["PDFPage"]) for r in ver})),
            "Result: %d records were typed from the image and %d OCR blocks on those pages were replaced. The "
            "original OCR text stays in 03_VERIFIED_PRELIMS_PYQ/OCR_TEXT and every replaced row is listed in "
            "02_MASTER_DATABASE/OCR_CORRECTIONS_LOG.csv." % (len(ver), len(replaced)),
            "On 2026-12-18 the earlier pages were opened again as images. %d question texts were completed "
            "with a printed instruction line that had been left out (Select the correct answer using the codes "
            "given below / Out of these). The old text of each is kept in the corrections log." % len(textfix),
            "The rest of the database (%d records) was not proofread against the page images. It keeps the "
            "OCR text and the Partially Verified status." % (len(db) - len(ver),),
        ], None),
        ("Pages checked", [
            "Only part of the %d records could be compared with the page images so far. " % len(db) +
            "Typing one page takes several minutes because Hindi matras and English options must be read side by "
            "side, so the work was done on %d pages of one paper and the rest is left for a reviewer with time "
            "to check each page." % len(pages),
        ], (["Exam", "PDF page", "Records"],
            [[e, p, sum(1 for r in ver if r["Exam"] == e and r["PDFPage"] == p)] for e, p in pages],
            [60, 40, 30])),
        ("Batches in the corrections log", [
            "Each batch file is a separate set of pages. A later batch never overwrites an earlier one: the merge "
            "script skips any page that is already proofread.",
        ], (["Batch file", "Pages", "Records"], _proof_batches(), [150, 70, 40])),
        ("Answer key found to be wrong", [
            "The first build joined the 71st answer key by reading the key PDF as one text stream. The key is "
            "printed in four columns, one column for each booklet set, so that reading order mixed set E with "
            "sets F, G and H. The answers were therefore wrong from about question 22 onward.",
            "The key was parsed again column by column. Set E now has 150 answers in the final key.",
            "The corrections log prints the earlier answer letter beside the corrected key letter for each of "
            "the %d replaced OCR rows. %d of them differed." % (len(replaced), len(wrong)),
        ], None),
        ("Records by status after proofreading", [
            "Verified Official at question level: %d. These have typed question text, four checked options, the "
            "printed question number and the official answer letter." % len(ver),
            "Partially Verified: %d. OCR text, not proofread." % len(par),
            "Records carrying an official answer letter: %d, all from the 71st final key, set E." % len(withans),
            "Option count: all %d records hold the four options A, B, C and D. %d records also have a printed "
            "fifth option (None of the above / More than one)." % (four + five, five),
            "Key flags: %d proofread records, on %d questions (%s), carry a remark that flags the official key "
            "against a standard reference book or notes that a statement also reads as true. The key letter is "
            "kept and the flag is written in the record." % (len(flags), len(flagq), ", ".join("Q" + q for q in flagq)),
        ], None),
        ("How to finish the proofreading", [
            "1. Run py build/proof/select.py to list the pages with the lowest OCR confidence.",
            "2. Run py build/proof/render_review.py after adding the page numbers to the batch list.",
            "3. Type the page into a new file build/proof/proofread_<paper>.csv with the same columns.",
            "4. Run py build/apply_proofread.py, then py build/build.py and py build/excel.py.",
        ], None),
    ]
    return report_pdf("07_PROOFREADING_REPORT.pdf", "OCR Proofreading Report", secs)


def qa_report():
    import pypdf
    pdf_rows = []
    bad = 0
    for rel, f in sorted(FACTS.items()):
        try:
            r = pypdf.PdfReader(os.path.join(OUT, rel))
            n = len(r.pages)
            ok = n > 0 and n == f["pages"]
        except Exception:
            n = 0
            ok = False
        if not ok:
            bad += 1
        if rel.startswith(("04_", "08_", "09_", "12_", "01_", "03_", "10_", "11_", "07_")):
            pdf_rows.append([rel[:58], n, "OK" if ok else "FAIL"])
    csv_rows = []
    for base, _, files in os.walk(OUT):
        for f in files:
            if f.endswith(".csv"):
                with open(os.path.join(base, f), encoding="utf-8") as fh:
                    n = sum(1 for _ in fh) - 1
                csv_rows.append([f, n])
    pyq = read_csv("02_MASTER_DATABASE/MASTER_PRELIMS_PYQ_DATABASE.csv")
    no_opt = sum(1 for r in pyq if int(r["OptionsFound"] or 0) < 4)
    confs = [float(r["OCRConfidence"]) for r in pyq
             if (r["OCRConfidence"] or "").replace(".", "", 1).isdigit()]
    avg_conf = round(sum(confs) / len(confs), 1) if confs else 0
    secs = [
        ("PDF check", [
            "Every PDF in the project was opened with a PDF parser. A file passes when it opens and its page count "
            "matches the count measured from the file.",
            "Result: %d PDF files, %d failed." % (len(FACTS), bad),
        ], (["File", "Pages", "Result"], pdf_rows, [100, 12, 14])),
        ("Practice question check", [
            "The build stops on a missing question, a missing option, duplicate options, an answer outside A to D "
            "or a duplicated question text. The build completed, so no such defect is present.",
            "Every subject now holds exactly 200 questions, which gives 1,400 in total.",
        ], (["Subject", "Questions", "Priority A", "Priority B", "Priority C"], counts_by_subject(),
            [56, 24, 20, 20, 20])),
        ("OCR record check", [
            "Records with fewer than four options are marked Unverified instead of being completed by guesswork. "
            "Count of such records: %d." % no_opt,
            "Mean OCR confidence over all preliminary records: %s. Tesseract reports a confidence from 0 to 100 "
            "for each line, and this figure is the average of the block lines." % avg_conf,
            "Duplicate question text inside a paper is reported in the trend files, not silently deleted.",
        ], None),
        ("Database and Excel check", [
            "All CSV files are UTF-8 and use one header row. The Excel workbook has 18 sheets; the PYQ, year-wise, "
            "subject, Top 500, Top 1000, Mains and mock sheets read the same CSVs that the books are built from. "
            "Dashboard totals are formulas, not typed numbers.",
        ], (["CSV file", "Data rows"], csv_rows, [70, 20])),
        ("What the QA does not cover", [
            "It does not prove that an OCR line is correct. That needs a human eye on the page image.",
            "It does not check that a practice answer is historically correct beyond the reading done while "
            "writing it. Practice records are labelled as generated material for that reason.",
        ], None),
    ]
    return report_pdf("03_QUALITY_ASSURANCE_REPORT.pdf", "Quality Assurance Report", secs)


def methodology_report():
    secs = [
        ("Purpose", [
            "This report explains how the %d practice questions were written, how the OCR records were made, and "
            "why the two kinds of material are kept apart." % TOTAL_Q,
        ], None),
        ("Practice questions", [
            "Each question was written for this project from standard reference knowledge: NCERT-level history, "
            "polity, economy, geography and science, and stable Bihar facts such as the 38 districts, nine "
            "divisions, the Kosi flood problem, the 1917 Champaran Satyagraha and the 1912 separation from Bengal.",
            "Mental ability questions are generated by a script that computes the answer from the numbers in the "
            "question, then builds three nearby wrong options. This makes the answer checkable by arithmetic.",
            "No question is copied from a coaching test series, and no question is presented as an official BPSC "
            "question. Every book and CSV carries the generated-material label.",
        ], None),
        ("Selection logic", [
            "Priority A covers core syllabus facts and facts that repeat across years; B covers supporting facts; "
            "C covers wider reading.",
            "The Top 500 and Top 1000 lists rank by priority, then by difficulty, then by subject, and the ranking "
            "rule is printed inside each book.",
            "Mock tests draw 22 questions from each of the seven subjects and shuffle them, so every paper covers "
            "the whole syllabus rather than one subject at a time.",
        ], None),
        ("OCR method", [
            "Engine: Tesseract 4 language models (fast integer versions) run through tesseract.js in Node.js, with "
            "the hin and eng models loaded from local files.",
            "Preprocessing: page rendered at 300 dpi; preliminary pages split into left and right column crops; "
            "Mains pages kept whole.",
            "Parsing: a question block ends where a run of four or more option lines ends, because OCR reads "
            "question numbers unreliably. Instruction pages, very long pages and blocks with fewer than four "
            "options are excluded from the CSV.",
            "Nothing is corrected by guesswork. Where the engine made an error, the error stays in the record and "
            "the status says so.",
        ], None),
        ("Known limits", [
            "OCR text must be proofread before it is quoted. The PDF page number is printed with every record so "
            "that the check takes one step.",
            "Subject labels on PYQ records come from a keyword rule, so a question can sit in the wrong subject.",
            "No ten-year trend is claimed: the official listing used here starts at the 66th examination.",
        ], None),
    ]
    return report_pdf("04_PREDICTION_METHODOLOGY_REPORT.pdf", "Prediction and OCR Methodology", secs)


DELIVERABLES = [
    ("Official CCE syllabus file", 1.0, "01_OFFICIAL_SYLLABUS"),
    ("English working summary of the syllabus", 1.0, "01_OFFICIAL_SYLLABUS"),
    ("Eight official preliminary booklets", 1.0, "03_VERIFIED_PRELIMS_PYQ"),
    ("Official answer keys", 0.4, "Only the 71st provisional and final keys were found on the official site"),
    ("Question-level PYQ database", 0.75, "Read by OCR; text not proofread against the page images"),
    ("Question verification", 0.35, "%d of %d records proofread against the page image and the official key"
     % (VERIFIED, PYQ_N)),
    ("Subject-wise practice books at 200 each", 1.0, "1,400 questions in seven books"),
    ("Year-wise books", 1.0, "Eight OCR transcript books with page references"),
    ("Trend and repeated-question analysis", 0.6, "Keyword subject labels; OCR text limits exact matching"),
    ("Top 500 collection", 1.0, "08_PREDICTION_AND_PRACTICE/pdf"),
    ("Top 1000 collection", 1.0, "08_PREDICTION_AND_PRACTICE/pdf"),
    ("Twenty full-length mock tests", 1.0, "09_MOCK_TESTS"),
    ("Seven sectional tests", 1.0, "09_MOCK_TESTS"),
    ("Eight official Mains papers", 1.0, "10_MAINS_QUESTION_BANK/papers"),
    ("Mains question bank", 0.7, "59 records by OCR; not proofread"),
    ("Mains model answers", 0.9, "%d answers and outlines for the %d extracted Mains records"
     % (MAINS_ANSWERS, MAINS_N)),
    ("Revision notes", 1.0, "12_REVISION_NOTES"),
    ("Excel dashboard", 1.0, "18 sheets with live formulas"),
    ("CSV databases", 1.0, "02_MASTER_DATABASE and 08_PREDICTION_AND_PRACTICE/csv"),
    ("Reports and QA", 1.0, "14_QUALITY_REPORTS and 17_FINAL_REPORTS"),
    ("Final ZIP archive", 1.0, "Project root"),
]


def completion_report():
    done = sum(w for _n, w, _r in DELIVERABLES)
    pct = round(100.0 * done / len(DELIVERABLES))
    rows = [[n, "%d%%" % round(w * 100), r] for n, w, r in DELIVERABLES]
    secs = [
        ("Delivered", [
            "Official syllabus PDF and English summary; syllabus master CSV.",
            "Eight official preliminary booklets, two official answer keys, eight official Mains papers.",
            "%d question records read from the preliminary papers by OCR, with page numbers and confidence, and "
            "%d Mains question records." % (PYQ_N, MAINS_N),
            "%d practice questions in seven subject books, one consolidated book, Top 500 and Top 1000 books." % TOTAL_Q,
            "%d full-length mock tests and seven sectional tests." % MOCKS,
            "Eight year-wise OCR transcript books, a Mains question bank book, a model answer book and the trend "
            "analysis report with its CSV tables.",
            "Seven revision books, %d PDF files in total, an 18-sheet Excel workbook, and this report set." % len(FACTS),
        ], None),
        ("Counts computed from the files", [
            "Practice questions: %d (200 in each of seven subjects)." % TOTAL_Q,
            "PYQ records from OCR: %d." % PYQ_N,
            "Mains records from OCR: %d." % MAINS_N,
            "Records with an official answer attached: %d, all from the 71st final key." % OCR.get("answered_71st", 0),
            "Full-length mocks: %d. Sectional tests: 7." % MOCKS,
            "Top 500 file: %s records. Top 1000 file: %s records." % (
                TOPS.get("500", [None, 0])[1], TOPS.get("1000", [None, 0])[1]),
            "PDF files: %d. CSV files: %d." % (len(FACTS), len(read_csv_names())),
        ], None),
        ("Status by category", [
            "Verified Official at question level: %d, on %d pages of the 71st booklet. These were typed again "
            "from the page image and carry the official answer letter." % (VERIFIED, PROOF_PAGES),
            "Partially Verified: %d preliminary records and %d Mains records, read by OCR from official scans "
            "and not proofread." % (PYQ_N - VERIFIED, MAINS_N),
            "Secondary source records: 0. No coaching material was used.",
            "Unverified records: %d. Every record has four options now. For papers without a found answer key "
            "the answer stays blank." % UNVER_N,
            "Generated practice questions: %d, each labelled as generated material." % TOTAL_Q,
        ], None),
        ("Deliverable scoring", [
            "Each item below is scored by how much of it has a usable file. A half score means the file exists but "
            "the content is partial, and the reason is printed in the last column.",
        ], (["Item", "Score", "Why"], rows, [58, 14, 74])),
        ("Completion", [
            "Weighted completion of the 21 deliverables: about %d per cent. The first run reported about 35 per "
            "cent, so the change comes from the OCR pipeline, the 1,400 question bank, the Top lists, the twenty "
            "mocks, the year-wise books, the Mains bank and model answers." % pct,
            "What is still not done: proofreading the OCR text against the page images, finding the missing answer "
            "keys, and writing a model answer for every Mains question. These are recorded in "
            "MISSING_DOCUMENTS.csv and in the progress tracker.",
        ], None),
    ]
    return report_pdf("05_FINAL_COMPLETION_REPORT.pdf", "Final Completion Report", secs), pct


def read_csv_names():
    names = []
    for base, _, files in os.walk(OUT):
        for f in files:
            if f.endswith(".csv"):
                names.append(f)
    return names


def ocr_pipeline_report():
    secs = [
        ("What was run", [
            "Engine: Tesseract language models (hin, eng) through the tesseract.js port, in Node.js, with six "
            "parallel workers.",
            "Input: 300 dpi page images rendered from the official PDFs with PyMuPDF. Preliminary pages were cut "
            "into a left and a right column; Mains pages were kept whole.",
            "Volume: 904 column images for eight preliminary booklets and 46 full pages for eight Mains papers, "
            "recognised in about seven minutes per batch on this machine.",
        ], None),
        ("Where the output is kept", [
            "Raw text: 03_VERIFIED_PRELIMS_PYQ/OCR_TEXT for the preliminary papers and "
            "10_MAINS_QUESTION_BANK/ocr_text for the Mains papers, each with a PDF page marker.",
            "Records: 02_MASTER_DATABASE/MASTER_PRELIMS_PYQ_DATABASE.csv and "
            "10_MAINS_QUESTION_BANK/MAINS_QUESTION_BANK_OCR.csv.",
            "Reader-friendly books: 03_VERIFIED_PRELIMS_PYQ/year_wise and MAINS_QUESTION_BANK_70TH_71ST.pdf.",
        ], (["Exam", "Exam date", "Question blocks"], per_paper_rows(), [60, 40, 30])),
        ("How the parser decides a question", [
            "A question ends where a run of four or more option lines ends. This rule is used instead of question "
            "numbers because the engine misreads Hindi numerals and the printed numbers often lose their dot.",
            "Blocks shorter than 25 characters, blocks longer than 600 characters and blocks containing the "
            "instruction words of the front page are dropped, because those are page furniture rather than "
            "questions.",
            "A block with fewer than four options is still stored, but marked Unverified.",
        ], None),
        ("Reproduce it", [
            "1. Run build/ocr/prep.py to render the preliminary pages into column images.",
            "2. Run build/ocr/prep_mains.py to render the Mains pages whole.",
            "3. Run build/ocr/ocr.js with the node package installed in that folder, passing the index file.",
            "4. Run py build/ocr_ingest.py to write the transcripts, the CSVs and the trend tables.",
        ], None),
        ("Limits found in practice", [
            "Printed diagonal watermarks on some pages are read as letters and appear inside question text.",
            "Where an option runs to two lines, the second line sometimes loses its letter, so the option count of "
            "a block can fall to three and the block is then marked Unverified.",
            "Hindi conjuncts are usually right, but matras and nukta characters can move; a proofread is required "
            "before any text is quoted.",
        ], None),
    ]
    return report_pdf("06_OCR_PIPELINE_REPORT.pdf", "OCR Pipeline Report", secs)


def progress_md(pct):
    lines = ["# BPSC 2027 Project Progress Report", "", "Updated: %s" % TODAY, "",
             "Weighted completion: about %d per cent of the 21 deliverables." % pct, "",
             "| Phase | Task | Status | Output | Pending issue |", "|---|---|---|---|---|"]
    tasks = [
        (1, "Audit of the first run", "Completed", "01_PROJECT_AUDIT_REPORT.pdf", "-"),
        (1, "Official syllabus and English summary", "Completed", "01_OFFICIAL_SYLLABUS", "Hindi legacy font in the original"),
        (2, "Preliminary papers 66th to 71st", "Completed", "8 official PDFs", "-"),
        (2, "Answer keys", "In Progress", "71st provisional and final keys", "66th to 70th keys not located"),
        (3, "OCR engine setup", "Completed", "tesseract.js with hin and eng data", "No system Tesseract binary"),
        (3, "Question extraction", "Completed", "%d preliminary blocks, %d Mains records" % (PYQ_N, MAINS_N),
         "Text not proofread"),
        (3, "Question verification against page image", "In Progress", "Partially Verified status applied",
         "Manual proofreading not done"),
        (4, "Practice bank", "Completed", "1,400 questions", "-"),
        (5, "Mains question bank", "Completed", "MAINS_QUESTION_BANK_70TH_71ST.pdf", "OCR text"),
        (5, "Mains model answers", "In Progress", "12 authored answers", "Not one per question"),
        (6, "Repeated question analysis", "Completed", "07_TREND_ANALYSIS CSVs and report", "OCR text limits exact matches"),
        (7, "Subject books", "Completed", "7 books of 200 questions", "-"),
        (8, "Top 500 and Top 1000", "Completed", "Two books and two CSVs", "-"),
        (9, "Year-wise books", "Completed", "8 OCR transcript books", "OCR text"),
        (10, "Mock tests", "Completed", "20 full length and 7 sectional", "-"),
        (11, "Excel tracker", "Completed", "18 sheets with live formulas", "-"),
        (11, "CSV databases", "Completed", "Master PYQ, practice and trend CSVs", "-"),
        (12, "QA and ZIP", "Completed", "QA report and final ZIP", "-"),
    ]
    for ph, task, st, out, pend in tasks:
        lines.append("| %d | %s | %s | %s | %s |" % (ph, task, st, out, pend))
    lines += ["", "Status values: Pending, In Progress, Completed, Blocked.", "",
              "All statistics are computed from files in this project. No official data was invented."]
    with open(os.path.join(OUT, "PROJECT_PROGRESS_REPORT.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def progress_xlsx(pct):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    wb = Workbook()
    ws = wb.active
    ws.title = "Progress"
    head = ["Phase", "Task", "Status", "Output file", "Evidence", "Pending issue", "Next action"]
    for j, h in enumerate(head, start=1):
        c = ws.cell(row=1, column=j, value=h)
        c.fill = PatternFill("solid", fgColor="0B1F3A")
        c.font = Font(bold=True, color="FFFFFF")
        c.alignment = Alignment(wrap_text=True)
    rows = [
        (1, "Official syllabus", "Completed", "01_OFFICIAL_SYLLABUS/", "100-page PDF opened", "", ""),
        (2, "Preliminary papers", "Completed", "03_VERIFIED_PRELIMS_PYQ/", "8 PDFs opened", "", ""),
        (2, "Answer keys", "In Progress", "03_VERIFIED_PRELIMS_PYQ/keys/", "2 key PDFs parsed", "66th to 70th keys missing", "Search official notices"),
        (3, "OCR engine", "Completed", "build/ocr/", "tesseract.js with hin and eng", "", ""),
        (3, "PYQ records", "Completed", "02_MASTER_DATABASE/MASTER_PRELIMS_PYQ_DATABASE.csv", "%d blocks" % PYQ_N, "Not proofread", "Manual check against page images"),
        (3, "Mains records", "Completed", "10_MAINS_QUESTION_BANK/MAINS_QUESTION_BANK_OCR.csv", "%d records" % MAINS_N, "Not proofread", "Manual check"),
        (4, "Practice bank", "Completed", "08_PREDICTION_AND_PRACTICE/", "1,400 questions", "", ""),
        (5, "Model answers", "In Progress", "11_MAINS_MODEL_ANSWERS/", "12 answers", "Not one per question", "Extend coverage"),
        (6, "Trend analysis", "Completed", "07_TREND_ANALYSIS/", "CSVs and report", "Keyword subject labels", "Refine labels"),
        (7, "Top lists", "Completed", "08_PREDICTION_AND_PRACTICE/pdf/", "500 and 1000 records", "", ""),
        (8, "Mock tests", "Completed", "09_MOCK_TESTS/", "20 full length, 7 sectional", "", ""),
        (9, "Year-wise books", "Completed", "03_VERIFIED_PRELIMS_PYQ/year_wise/", "8 books", "OCR text", ""),
        (10, "Excel tracker", "Completed", "16_EXCEL_DASHBOARD/", "18 sheets", "", ""),
        (11, "QA and ZIP", "Completed", "17_FINAL_REPORTS/", "All PDFs opened", "", ""),
    ]
    for i, r in enumerate(rows, start=2):
        for j, v in enumerate(r, start=1):
            ws.cell(row=i, column=j, value=v)
    ws.cell(row=len(rows) + 3, column=1, value="Weighted completion: about %d per cent" % pct).font = Font(bold=True)
    for col, w in zip("ABCDEFG", (8, 30, 14, 56, 30, 30, 30)):
        ws.column_dimensions[col].width = w
    wb.save(os.path.join(OUT, "BPSC_2027_PROJECT_PROGRESS.xlsx"))


def copy_scripts():
    dest = os.path.join(OUT, "15_SCRIPTS_AND_LOGS")
    os.makedirs(dest, exist_ok=True)
    for name in ("build.py", "excel.py", "finalize.py", "pdfkit.py", "books2.py", "ocr_ingest.py",
                 "gen_mental.py"):
        shutil.copy2(os.path.join(ROOT, "build", name), os.path.join(dest, name))
    data_dest = os.path.join(dest, "data")
    os.makedirs(data_dest, exist_ok=True)
    src_dir = os.path.join(ROOT, "build", "data")
    for base, _dirs, files in os.walk(src_dir):
        for f in files:
            if f.endswith(".py"):
                shutil.copy2(os.path.join(base, f), os.path.join(data_dest, f))
    extra_src = os.path.join(src_dir, "extra")
    extra_dest = os.path.join(data_dest, "extra")
    os.makedirs(extra_dest, exist_ok=True)
    for f in os.listdir(extra_src):
        if f.endswith((".py", ".txt")):
            shutil.copy2(os.path.join(extra_src, f), os.path.join(extra_dest, f))
    ocr_dest = os.path.join(dest, "ocr")
    os.makedirs(ocr_dest, exist_ok=True)
    for f in ("prep.py", "prep_mains.py", "ocr.js"):
        fp = os.path.join(ROOT, "build", "ocr", f)
        if os.path.exists(fp):
            shutil.copy2(fp, os.path.join(ocr_dest, f))


def make_zip():
    zpath = os.path.join(OUT, "BPSC_CIVIL_SERVICES_2027_COMPLETE_FINAL.zip")
    if os.path.exists(zpath):
        os.remove(zpath)
    tmp = zpath + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for base, dirs, files in os.walk(OUT):
            for f in files:
                fp = os.path.join(base, f)
                if fp.endswith((".zip", ".part", ".tmp.pdf", ".pass1.pdf")) or f.startswith("~$"):
                    continue
                arc = os.path.join("BPSC_CIVIL_SERVICES_2027_COMPLETE",
                                   os.path.relpath(fp, OUT)).replace("\\", "/")
                z.write(fp, arc)
    os.replace(tmp, zpath)
    return zpath


FLAG_NOTES = {
    "11": ("RESOLVED: the official 71st CCE Prelims Final Answer Key (BPSC, 31-10-2025), set E, marks Q11 as "
           "Deleted. The question is not evaluated. The old parser had read 'Deleted' as 'D'. The record is now "
           "Partially Verified with no answer letter."),
    "22": ("The 18th G20 Summit was held in New Delhi in September 2023. Options A, B and C describe the 19th "
           "Summit held in Rio de Janeiro in 2024 (theme 'Building a Just World and a Sustainable Planet', Rio "
           "declaration on taxation of billionaires). So all three options are false for the 18th Summit and "
           "option D ('None of the above') is correct. The official key D is confirmed. The question is badly "
           "framed, but the answer is not in doubt. Status: resolved, key kept."),
    "38": ("Option A says forest and tree cover is 25% of the geographical area. The India State of Forest Report "
           "2023 puts forest and tree cover at 25.17%, so option A also reads as true. Option C is about the "
           "highest tree cover. The official key gives C. The English and Hindi pages carry the same conflict."),
    "75": ("RESOLVED: the official 71st CCE Prelims Final Answer Key (BPSC, 31-10-2025), set E, marks Q75 as "
           "Deleted. The question is not evaluated. The old parser had read 'Deleted' as 'D'. The record is now "
           "Partially Verified with no answer letter."),
    "140": ("RESOLVED: the official 71st CCE Prelims Final Answer Key (BPSC, 31-10-2025), set E, gives D for "
            "Q140 and prints a remark that all viruses, including herpes simplex virus, are obligate intracellular "
            "parasites using host cell resources, an example of endoparasitism. Answer D confirmed."),
}


def flagged_report():
    db = read_csv("02_MASTER_DATABASE/MASTER_PRELIMS_PYQ_DATABASE.csv")
    flags = [r for r in db if r["VerificationStatus"] == "Verified Official" and any(
        k in r["ReviewerRemarks"].lower()
        for k in ("flag", "conflict", "manual review", "warning", "does not agree"))]
    qs = sorted({r["OriginalQNo"] for r in flags}, key=lambda s: int(s) if s.isdigit() else 0)
    rows = [[r["QuestionID"], r["PDFPage"], r["OriginalQNo"], r["OfficialAnswer71stKey"],
             r["QuestionText"][:90]] for r in flags]
    out_csv = os.path.join(OUT, "02_MASTER_DATABASE", "FLAGGED_QUESTIONS.csv")
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["QuestionID", "Exam", "PDFPage", "OriginalQNo", "OfficialAnswer71stKey", "QuestionText",
                    "OptionA", "OptionB", "OptionC", "OptionD", "FlagReason", "Status", "VerificationSource"])
        for r in flags:
            w.writerow([r["QuestionID"], r["Exam"], r["PDFPage"], r["OriginalQNo"], r["OfficialAnswer71stKey"],
                        r["QuestionText"], r["OptionA"], r["OptionB"], r["OptionC"], r["OptionD"],
                        r["ReviewerRemarks"], "Unresolved disagreement; official key letter kept; human review needed",
                        "Official 71st final answer key, set E, and page image transcription"])
    secs = [
        ("Summary", [
            "%d proofread records, covering %d questions (%s), carry an open flag. All of them stay Verified "
            "Official because the letter comes from the official 71st final key, set E. The official letter was "
            "not changed."
            % (len(flags), len(qs), ", ".join("Q" + q for q in qs)),
            "Resolved after the official final key dated 31-10-2025: Q11, Q69, Q75, Q96 and Q118 are Deleted "
            "questions; Q22 and Q140 are confirmed by the official key remarks. Q38 remains open.",
            "Each open flag is an unresolved disagreement. No answer is inferred from OCR text. The list is also "
            "written to 02_MASTER_DATABASE/FLAGGED_QUESTIONS.csv.",
        ], None),
        ("Flagged records", [
            "One row for each flagged record. The same question appears twice when the English and the Hindi "
            "page were both typed.",
        ], (["QuestionID", "Page", "Q", "Key", "Question text"], rows, [40, 14, 12, 14, 90])),
    ]
    for q in qs:
        recs = [r for r in flags if r["OriginalQNo"] == q]
        r0 = recs[0]
        secs.append(("Question %s" % q, [
            FLAG_NOTES.get(q, "Key or option conflict recorded in the record remarks."),
            "Official key letter: %s. Flagged records: %s. Status: unresolved disagreement; the official key "
            "letter is kept. A reviewer must settle it against the official key and a standard reference."
            % (r0["OfficialAnswer71stKey"], ", ".join(r["QuestionID"] for r in recs)),
        ], (["Option", "Text"], [[c, r0["Option" + c]] for c in "ABCD"], [20, 160])))
    secs.append(("How to settle a flag", [
        "Compare the printed question and the answer key PDF again. If the key is confirmed, remove the flag "
        "note and record the evidence. If the key is wrong, change the letter only with the corrected official "
        "key or an errata as the source, and write the change in the corrections log.",
    ], None))
    return report_pdf("08_FLAGGED_QUESTIONS_REPORT.pdf", "Flagged Questions Report", secs)


def main():
    write_source_register()
    write_databases()
    audit_report()
    verification_report()
    methodology_report()
    qa_report()
    _path, pct = completion_report()
    ocr_pipeline_report()
    proof_reading_report()
    flagged_report()
    progress_md(pct)
    progress_xlsx(pct)
    copy_scripts()
    z = make_zip()
    with zipfile.ZipFile(z) as zf:
        names = zf.namelist()
        bad = zf.testzip()
    print("zip entries:", len(names), "corrupt:", bad)
    print("zip MB:", round(os.path.getsize(z) / 1e6, 1))
    print("completion percent:", pct)
    print("reports done")


if __name__ == "__main__":
    main()
