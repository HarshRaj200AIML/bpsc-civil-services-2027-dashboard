"""Turn the OCR output of the BPSC papers into project text files and CSV records.

The OCR engine is Tesseract (hin+eng) run through tesseract.js. Each preliminary page
is read as two column crops, each Mains page as a full page. Nothing here corrects
uncertain text: the raw recognised text is stored, and every derived record carries a
verification status that says it came from OCR and was not proofread against the image.
"""
import csv
import json
import os
import re
import shutil
import statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "BPSC_CIVIL_SERVICES_2027_COMPLETE")
TMP = "C:/Users/harsh/AppData/Local/Temp/ocr"

PRELIMS = [
    ("66th_CCE_Prelims_GS", "66th CCE", "2020-12-27", "37-A",
     "03_VERIFIED_PRELIMS_PYQ/66th_CCE_Prelims_GS.pdf"),
    ("67th_CCE_Prelims_GS", "67th CCE", "2021-09-12", "",
     "03_VERIFIED_PRELIMS_PYQ/67th_CCE_Prelims_GS.pdf"),
    ("67th_CCE_Prelims_RE_EXAM_GS", "67th CCE (re-exam)", "2022-04-08", "",
     "03_VERIFIED_PRELIMS_PYQ/67th_CCE_Prelims_RE-EXAM_GS.pdf"),
    ("68th_CCE_Prelims_GS", "68th CCE", "2022-11-13", "",
     "03_VERIFIED_PRELIMS_PYQ/68th_CCE_Prelims_GS.pdf"),
    ("69th_CCE_Prelims_GS", "69th CCE", "2023-10-01", "",
     "03_VERIFIED_PRELIMS_PYQ/69th_CCE_Prelims_GS.pdf"),
    ("70th_CCE_Prelims_13_12_2024_GS", "70th CCE", "2024-12-13", "",
     "03_VERIFIED_PRELIMS_PYQ/70th_CCE_Prelims_13-12-2024_GS.pdf"),
    ("70th_CCE_Prelims_04_01_2025_GS", "70th CCE", "2025-01-04", "",
     "03_VERIFIED_PRELIMS_PYQ/70th_CCE_Prelims_04-01-2025_GS.pdf"),
    ("71st_CCE_Prelims_GS", "71st CCE", "2025-09-13", "E",
     "03_VERIFIED_PRELIMS_PYQ/71st_CCE_Prelims_GS.pdf"),
]

MAINS = [
    ("70th_Mains_GS1", "70th CCE (Mains)", "General Studies Paper I"),
    ("70th_Mains_GS2", "70th CCE (Mains)", "General Studies Paper II"),
    ("70th_Mains_Essay", "70th CCE (Mains)", "Essay"),
    ("70th_Mains_General_Hindi", "70th CCE (Mains)", "General Hindi"),
    ("71st_Mains_GS1", "71st CCE (Mains)", "General Studies Paper I"),
    ("71st_Mains_GS2", "71st CCE (Mains)", "General Studies Paper II"),
    ("71st_Mains_Essay", "71st CCE (Mains)", "Essay"),
    ("71st_Mains_General_Hindi", "71st CCE (Mains)", "General Hindi"),
]

STATUS_OCR = "Partially Verified"
NOTE_OCR = ("Text produced by Tesseract OCR (hin+eng) from the official scan and not proofread "
            "against the page image. Check the page before you quote the wording.")

DEV_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")


def norm_digits(s):
    return s.translate(DEV_DIGITS)


def read_column(doc, page, col):
    img = os.path.join(TMP, "pages", doc, "p%03d%s.png" % (page, col))
    jp = img[:-4] + ".json"
    if not os.path.exists(jp):
        return []
    with open(jp, encoding="utf-8") as f:
        d = json.load(f)
    return [(ln["text"].strip(), ln.get("conf", 0)) for ln in d.get("lines", []) if ln["text"].strip()]


def full_page(doc, page):
    img = os.path.join(TMP, "full", "%s_p%03d.png" % (doc, page))
    jp = img[:-4] + ".json"
    if not os.path.exists(jp):
        return []
    with open(jp, encoding="utf-8") as f:
        d = json.load(f)
    return [(ln["text"].strip(), ln.get("conf", 0)) for ln in d.get("lines", []) if ln["text"].strip()]


def full_page_nums(doc):
    ddir = os.path.join(TMP, "full")
    if not os.path.isdir(ddir):
        return []
    nums = sorted(int(re.search(r"_p(\d{3})\.png$", f).group(1))
                  for f in os.listdir(ddir)
                  if f.startswith(doc + "_p") and f.endswith(".png"))
    return nums


def pages_of(doc):
    ddir = os.path.join(TMP, "pages", doc)
    if not os.path.isdir(ddir):
        return []
    nums = sorted({int(re.search(r"p(\d{3})[LR]\.png$", f).group(1))
                   for f in os.listdir(ddir) if re.search(r"p(\d{3})[LR]\.png$", f)})
    return nums


def dump_text(doc, dest_dir, cols=True):
    """Write the OCR text of one paper with page markers."""
    os.makedirs(dest_dir, exist_ok=True)
    path = os.path.join(dest_dir, doc + "_OCR.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("OCR transcript of the official BPSC paper %s\n" % doc)
        f.write("Engine: Tesseract (hin+eng) via tesseract.js, 300 dpi page images.\n")
        f.write("This text is machine output. It is not corrected and not proofread.\n\n")
        if cols:
            for n in pages_of(doc):
                f.write("\n===== PDF page %d =====\n" % n)
                for tag in "LR":
                    for t, _ in read_column(doc, n, tag):
                        f.write(t + "\n")
        else:
            ddir = os.path.join(TMP, "full")
            nums = full_page_nums(doc)
            for n in nums:
                f.write("\n===== PDF page %d =====\n" % n)
                for t, _ in full_page(doc, n):
                    f.write(t + "\n")
    return path


QSTART = re.compile(r"^\s*[\(\[\|]?\s*(\d{1,3})\s*[\.\)]\s*(\S.*)?$")
OPT = re.compile(r"^\s*[\(\[\{]?\s*([A-Ea-e8Oo0IiLl2])\s*[\)\]\.\:\,]\s*(\S.*)?$")


FURNITURE = re.compile(
    r"^(p\.?\s?t\.?\s?o\.?|\[?\s*p\.?t\.?o\s*\]?|GA[- ]?\d{2,4}|\d{1,2}\s*/\s*GA.*|[|\]\[ ]*|\d{1,3})\s*$", re.I)


def parse_mcq(doc):
    """Split the OCR lines of one paper into question blocks.

    Question numbers are read unreliably by OCR, so the block boundary is taken from the
    option pattern instead: a run of four or more option lines ends the block, and the lines
    before it are the question stem. This keeps the reading order of the two column crops.
    """
    streams = []
    for n in pages_of(doc):
        for tag in "LR":
            for t, c in read_column(doc, n, tag):
                streams.append((n, t, c))
    blocks = []
    stem, opts, confs, page0 = [], [], [], None
    for page, text, conf in streams:
        t = norm_digits(text).strip()
        if not t or FURNITURE.match(t):
            continue
        mo = OPT.match(t)
        body = (mo.group(2) or "").strip() if mo else ""
        is_opt = bool(mo) and len(body) > 0
        if is_opt:
            if not opts:
                page0 = page
            opts.append(body)
            confs.append(conf)
            continue
        if len(opts) >= 4:
            blocks.append(dict(stem=stem, opts=opts, conf=confs, page=page0 or page))
            stem, opts, confs, page0 = [t], [], [conf], page
            continue
        if opts:
            # continuation of the last option that the OCR read without its marker
            opts[-1] = (opts[-1] + " " + t).strip()
            confs.append(conf)
            continue
        stem.append(t)
        confs.append(conf)
    if len(opts) >= 4:
        blocks.append(dict(stem=stem, opts=opts, conf=confs, page=page0 or 0))

    out = []
    for i, b in enumerate(blocks, start=1):
        text = " ".join(x for x in b["stem"] if x).strip()
        m = None
        for line in b["stem"]:
            m = QSTART.match(norm_digits(line))
            if m:
                break
        qno = int(m.group(1)) if m and 1 <= int(m.group(1)) <= 200 else i
        out.append(dict(qno=qno, page=b["page"], stem_text=text,
                        opts=[o.strip() for o in b["opts"]][:5],
                        confidence=round(statistics.mean(b["conf"]), 1) if b["conf"] else 0.0))
    junk = ("उपरोक्त", "उपर्युक्त", "एक से अधिक", "कोई नहीं", "अधिक")
    instr = ("Time Allowed", "Roll Number", "Booklet Series", "INSTRUCTIONS", "Answer Sheet",
             "OMR", "निर्देश", "अनुक्रमांक", "उत्तर पत्रक")
    clean = []
    for b in out:
        s = b["stem_text"]
        if len(s) < 25 or len(s) > 600:
            continue
        if sum(1 for w in instr if w.lower() in s.lower()) >= 1:
            continue
        if sum(1 for w in junk if w in s) >= 2 and len(s) < 70:
            continue
        clean.append(b)
    return clean


def key_71st():
    """Answers of the official 71st final key, set E, as {qno: letter}."""
    import pymupdf
    path = os.path.join(OUT, "03_VERIFIED_PRELIMS_PYQ", "keys", "71st_CCE_Prelims_Final_Answer_Key.pdf")
    if not os.path.exists(path):
        return {}
    d = pymupdf.open(path)
    text = "\n".join(p.get_text() for p in d)
    pairs = re.findall(r"(\d{1,3})\.\s*\n?\s*([A-D])\b", text)
    answers = {}
    for q, a in pairs:
        q = int(q)
        if 1 <= q <= 150 and q not in answers:
            answers[q] = a
    return answers


def parse_mains(doc):
    """Split one Mains paper into numbered questions."""
    ddir = os.path.join(TMP, "full")
    if not os.path.isdir(ddir):
        return []
    nums = full_page_nums(doc)
    items = []
    cur = None
    for n in nums:
        for t, c in full_page(doc, n):
            t2 = norm_digits(t)
            m = re.match(r"^\s*(\d{1,2})\.\s+(\S.*)?$", t2)
            if m and 1 <= int(m.group(1)) <= 30 and len(m.group(2) or "") > 3:
                if cur:
                    items.append(cur)
                cur = dict(qno=int(m.group(1)), page=n, lines=[m.group(2) or ""], conf=[c])
            elif cur is not None:
                cur["lines"].append(t2)
                cur["conf"].append(c)
    if cur:
        items.append(cur)
    for it in items:
        it["text"] = " ".join(it["lines"]).strip()
        marks = re.findall(r"\[(\d{1,3})\]", it["text"])
        it["marks"] = marks[0] if marks else ""
        it["confidence"] = round(statistics.mean(it["conf"]), 1) if it["conf"] else 0.0
    return items


KEYWORDS = [
    ("Indian Polity", ["संविधान", "अनुच्छेद", "राष्ट्रपति", "संसद", "न्यायपालिका", "मौलिक अधिकार",
                       "पंचायत", "राज्यपाल", "निर्वाचन", "constitution", "article", "president",
                       "parliament", "judiciary", "panchayat"]),
    ("Indian Economy", ["अर्थव्यवस्था", "बजट", "मुद्रास्फीति", "बैंक", "जीडीपी", "कर", "आय", "रोजगार",
                        "economy", "budget", "inflation", "bank", "gdp", "tax", "employment"]),
    ("Geography and Environment", ["नदी", "पर्वत", "जलवायु", "मृदा", "वर्षा", "पर्यावरण", "प्रदूषण",
                                   "वन", "जैव", "river", "mountain", "climate", "soil", "rain",
                                   "environment", "pollution", "forest"]),
    ("Science and Technology", ["विज्ञान", "कोशिका", "ऊर्जा", "रोग", "विटामिन", "उपग्रह", "तकनीक",
                                "science", "cell", "energy", "disease", "vitamin", "satellite"]),
    ("Bihar Special", ["बिहार", "पटना", "मगध", "मिथिला", "कोसी", "नालंदा", "वैशाली", "bihar", "patna",
                       "magadha", "mithila", "nalanda", "vaishali"]),
    ("Indian History", ["मौर्य", "गुप्त", "मुगल", "स्वतंत्रता", "कांग्रेस", "1857", "गांधी", "अशोक",
                        "maurya", "gupta", "mughal", "freedom", "congress", "gandhi", "ashoka"]),
    ("General Mental Ability", ["संख्या", "श्रृंखला", "कोड", "औसत", "प्रतिशत", "अनुपात", "number",
                                "series", "code", "average", "percentage", "ratio"]),
]


def classify(text):
    low = text.lower()
    best, score = "", 0
    for name, words in KEYWORDS:
        s = sum(1 for w in words if w.lower() in low)
        if s > score:
            best, score = name, s
    return best or "Unclassified"


def norm_text(t):
    return " ".join(re.sub(r"[^\w\u0900-\u097F ]", " ", t.lower()).split())


def main():
    os.makedirs(os.path.join(OUT, "02_MASTER_DATABASE"), exist_ok=True)
    pdir = os.path.join(OUT, "03_VERIFIED_PRELIMS_PYQ", "OCR_TEXT")
    mdir = os.path.join(OUT, "10_MAINS_QUESTION_BANK", "ocr_text")
    for doc, *_ in PRELIMS:
        dump_text(doc, pdir, cols=True)
    for doc, _, _ in MAINS:
        dump_text(doc, mdir, cols=False)
    print("transcripts written")

    answers = key_71st()
    print("71st key answers parsed:", len(answers))

    rows = []
    per_paper = []
    for doc, exam, date, bookset, pdfrel in PRELIMS:
        blocks = parse_mcq(doc)
        per_paper.append((exam, date, len(blocks)))
        for b in blocks:
            ans, note = "", NOTE_OCR
            if doc.startswith("71st") and b["qno"] in answers:
                ans = answers[b["qno"]]
                note = NOTE_OCR + " The answer letter is taken from the official 71st final key, set E."
            rows.append(dict(
                qid="%s-%03d" % (doc.split("_")[0], b["qno"]), exam=exam, date=date, setname=bookset,
                qno=b["qno"], text=b["stem_text"], opts=b["opts"], ans=ans, conf=b["confidence"],
                subject=classify(b["stem_text"] + " " + " ".join(b["opts"])),
                pdf=pdfrel, page=b["page"], note=note,
                status=STATUS_OCR if len(b["opts"]) >= 4 else "Unverified"))
        print(exam, date, "records", len(blocks))

    csv_path = os.path.join(OUT, "02_MASTER_DATABASE", "MASTER_PRELIMS_PYQ_DATABASE.csv")
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["QuestionID", "Exam", "ExamDate", "BookletSet", "OriginalQNo", "QuestionText",
                    "OptionA", "OptionB", "OptionC", "OptionD", "OptionE", "OptionsFound",
                    "OfficialAnswer71stKey", "SubjectByKeyword", "SourceFile", "PDFPage",
                    "ExtractionMethod", "OCRConfidence", "VerificationStatus", "ReviewerRemarks"])
        for r in rows:
            o = (r["opts"] + ["", "", "", "", ""])[:5]
            w.writerow([r["qid"], r["exam"], r["date"], r["setname"], r["qno"], r["text"], o[0], o[1],
                        o[2], o[3], o[4] if len(r["opts"]) > 4 else "", len(r["opts"]), r["ans"],
                        r["subject"], r["pdf"], r["page"], "Tesseract OCR (hin+eng), column crops",
                        r["conf"], r["status"], r["note"]])
    print("prelims records:", len(rows), "->", csv_path)

    # Mains
    mrows = []
    for doc, exam, paper in MAINS:
        items = parse_mains(doc)
        for it in items:
            mrows.append([doc, exam, paper, it["qno"], it["text"], it["marks"],
                          "10_MAINS_QUESTION_BANK/papers/%s.pdf" % doc, it["page"],
                          "Tesseract OCR (hin+eng), full page", it["confidence"], STATUS_OCR,
                          "Question stem read from the scan by OCR. Word limit and marks should be "
                          "checked on the page before use."])
        print(paper, exam, "records", len(items))
    mpath = os.path.join(OUT, "10_MAINS_QUESTION_BANK", "MAINS_QUESTION_BANK_OCR.csv")
    with open(mpath, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["PaperCode", "Exam", "Paper", "QNo", "QuestionText", "MarksOnPage", "SourceFile",
                    "PDFPage", "ExtractionMethod", "OCRConfidence", "VerificationStatus", "ReviewerRemarks"])
        w.writerows(mrows)
    print("mains records:", len(mrows))

    # Duplicate analysis on the OCR question stems
    seen = {}
    dups = []
    for r in rows:
        k = norm_text(r["text"])
        if len(k) < 25:
            continue
        if k in seen:
            dups.append([r["qid"], r["exam"], seen[k][0], seen[k][1], "Exact text match", r["text"][:120]])
        else:
            seen[k] = (r["qid"], r["exam"])
    lows = [(r["qid"], r["exam"], set(norm_text(r["text"]).split()), r["text"]) for r in rows]
    near = []
    for i in range(len(lows)):
        for j in range(i + 1, len(lows)):
            a, b = lows[i][2], lows[j][2]
            if not a or not b:
                continue
            inter = len(a & b)
            if inter < 6:
                continue
            jac = inter / float(len(a | b))
            if jac >= 0.7 and lows[i][1] != lows[j][1]:
                near.append([lows[i][0], lows[i][1], lows[j][0], lows[j][1], "%.2f" % jac,
                             lows[i][3][:110]])
    tdir = os.path.join(OUT, "07_TREND_ANALYSIS")
    os.makedirs(tdir, exist_ok=True)
    with open(os.path.join(tdir, "REPEATED_QUESTIONS_EXACT.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["QuestionID", "Exam", "EarlierQuestionID", "EarlierExam", "MatchType", "QuestionText"])
        w.writerows(dups)
    with open(os.path.join(tdir, "REPEATED_QUESTIONS_CONCEPTUAL.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["QuestionID", "Exam", "OtherQuestionID", "OtherExam", "TextSimilarity", "QuestionText"])
        w.writerows(near)
    with open(os.path.join(tdir, "PAPER_WISE_QUESTION_COUNTS.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Exam", "ExamDate", "QuestionsParsedFromOCR"])
        w.writerows(per_paper)
    with open(os.path.join(tdir, "SUBJECT_FREQUENCY_OCR.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Exam", "SubjectByKeyword", "Questions"])
        exams = sorted({r["exam"] for r in rows})
        subs = sorted({r["subject"] for r in rows})
        for e in exams:
            for s in subs:
                n = sum(1 for r in rows if r["exam"] == e and r["subject"] == s)
                if n:
                    w.writerow([e, s, n])
    print("trend csv written: exact dups", len(dups), "near dups", len(near))

    summary = dict(prelims_records=len(rows), mains_records=len(mrows),
                   per_paper=per_paper, key_answers=len(answers),
                   exact_dups=len(dups), near_dups=len(near),
                   answered_71st=sum(1 for r in rows if r["ans"]))
    with open(os.path.join(ROOT, "build", "ocr_stats.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
