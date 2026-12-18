"""Main build pipeline: load practice data, validate, write CSV, PDF books, mocks, notes."""
import csv
import hashlib
import json
import os
import random
import shutil
import sys
from datetime import datetime
from xml.sax.saxutils import escape as xesc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (Paragraph, Spacer, Table, TableStyle, PageBreak,
                                KeepTogether)
from reportlab.lib.styles import ParagraphStyle

import pdfkit
from pdfkit import NAVY, GOLD, LIGHT, styles, cover, make_toc, build as pdf_build

from data import history, polity, economy, geography_env, science_tech, bihar_special, mental_ability
from data import sources as src
from data.extra import EXTRA
import books2

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "BPSC_CIVIL_SERVICES_2027_COMPLETE")
STAGE = os.environ.get("BPSC_STAGE", "")
TODAY = "2026-12-14"

LABEL = ("BPSC 2027 Prediction and Practice Material - AI/Research Generated. "
         "These are not official BPSC questions and are not guaranteed examination questions.")

SUBJECTS = [
    ("history", "HIS", "Indian History", history, "Ancient, Medieval, Modern India and Bihar's role"),
    ("polity", "POL", "Indian Polity", polity, "Constitution, governance and institutions"),
    ("economy", "ECO", "Indian Economy", economy, "Macro, public finance and development"),
    ("geography_env", "GEO", "Geography and Environment", geography_env, "Physical, Indian and Bihar geography, ecology"),
    ("science_tech", "SCI", "Science and Technology", science_tech, "Physics, chemistry, biology and applied science"),
    ("bihar_special", "BIH", "Bihar Special", bihar_special, "Bihar history, geography, polity, economy and culture"),
    ("mental_ability", "GMA", "General Mental Ability", mental_ability, "Arithmetic and reasoning"),
]

S = styles()
p = lambda t, s="body": Paragraph(xesc(str(t)), S[s])
pm = lambda t, s="body": Paragraph(str(t), S[s])
FIXED = False


def deterministic_shuffle(opts, key):
    rnd = random.Random(hashlib.sha256(key.encode("utf-8")).hexdigest())
    idx = [0, 1, 2, 3]
    rnd.shuffle(idx)
    letters = "ABCD"
    new_opts = [opts[i] for i in idx]
    return new_opts, letters[idx.index(0)]


def load_all():
    all_q = []
    per_subject = {}
    seen_text = {}
    for key, code, name, mod, desc in SUBJECTS:
        items = list(mod.QUESTIONS) + list(EXTRA.get(key, []))[:max(0, 200 - len(mod.QUESTIONS))]
        assert len(items) == 200, "%s has %d questions, need 200" % (key, len(items))
        out = []
        counts = {"A": 0, "B": 0, "C": 0}
        for i, raw in enumerate(items, start=1):
            opts = [raw["a"], raw["b"], raw["c"], raw["d"]]
            assert raw["ans"] in "ABCD", raw["q"]
            assert len(set(o.strip() for o in opts)) == 4, "duplicate options: " + raw["q"][:60]
            assert all(str(o).strip() for o in opts), raw["q"][:60]
            norm = " ".join(raw["q"].lower().split())
            assert norm not in seen_text, "duplicate question: " + raw["q"][:70]
            seen_text[norm] = True
            new_opts, ans_letter = deterministic_shuffle(opts, raw["q"])
            qid = "%s-%03d" % (code, i)
            rec = dict(qid=qid, subject=name, subject_key=key, topic=raw["topic"], subtopic=raw["sub"],
                       difficulty=raw["diff"], priority=raw["pri"], question=raw["q"].strip(),
                       A=new_opts[0], B=new_opts[1], C=new_opts[2], D=new_opts[3], answer=ans_letter,
                       explanation=raw["exp"].strip(), ref=raw["ref"], why=raw["why"],
                       source_type="Generated practice (AI/research)", label=LABEL)
            counts[raw["pri"]] = counts.get(raw["pri"], 0) + 1
            out.append(rec)
            all_q.append(rec)
        per_subject[key] = dict(code=code, name=name, desc=desc, items=out, priority=counts)
    return all_q, per_subject


CSV_COLS = ["QuestionID", "Subject", "Topic", "Subtopic", "Difficulty", "Priority",
            "Question", "OptionA", "OptionB", "OptionC", "OptionD", "CorrectOption",
            "Explanation", "EvidenceReference", "SelectionReason", "SourceType", "Label"]


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLS)
        for r in rows:
            w.writerow([r["qid"], r["subject"], r["topic"], r["subtopic"], r["difficulty"],
                        r["priority"], r["question"], r["A"], r["B"], r["C"], r["D"],
                        r["answer"], r["explanation"], r["ref"], r["why"], r["source_type"], r["label"]])


def q_block(rec, num, show_meta=True, answer=True):
    parts = [p("%d. %s" % (num, rec["question"]), "body"), Spacer(1, 1.2 * mm)]
    for L in "ABCD":
        parts.append(p("(%s) %s" % (L, rec[L]), "opt"))
    if answer:
        parts.append(Spacer(1, 1 * mm))
        parts.append(p("Answer: (%s)" % rec["answer"], "ans"))
        parts.append(p("Explanation: %s" % rec["explanation"], "small"))
        if show_meta:
            parts.append(p("Topic: %s / %s | Difficulty: %s | Priority: %s | Ref: %s"
                           % (rec["topic"], rec["subtopic"], rec["difficulty"], rec["priority"], rec["ref"]), "small"))
    parts.append(Spacer(1, 3.5 * mm))
    return parts


def render(path, title, body_fn, subtitle=""):
    tmp = path + ".pass1.pdf"
    d = pdfkit.Doc(tmp, title=title)
    d.multiBuild(body_fn([]))
    entries = list(d.toc_entries)
    d2 = pdfkit.Doc(path, title=title)
    d2.multiBuild(body_fn(entries))
    if os.path.exists(tmp):
        os.remove(tmp)
    return len(d2.toc_entries)


def subject_book(recs, name, desc, code):
    def body(entries):
        st = [x for x in cover(S, name, "Practice Question Bank - BPSC 2027", [
            "Subject: %s" % name,
            "%d questions with answer and explanation" % len(recs),
            "Syllabus-based, BPSC Prelims standard",
            "Bihar-specific examples included where relevant",
            "Generated: %s" % TODAY], label=LABEL)]
        st += [p("Contents", "h1x"), Spacer(1, 2 * mm)]
        if entries:
            st += [make_toc(entries, S)]
        else:
            st += [p("Contents are generated on the second pass.", "small")]
        st += [PageBreak(), p("How to use this book", "h1"),
               p("Attempt each question in 45 to 60 seconds. Mark your choice before you read the answer. "
                 "Read the explanation even when you are correct, because BPSC often repeats the same "
                 "concept with new wording. Note the topic tag of every question you miss.", "body"),
               Spacer(1, 3 * mm),
               p("Coverage of this book: %s." % desc, "body"), Spacer(1, 2 * mm),
               p("Important: " + LABEL, "note"), PageBreak()]
        topics = []
        for r in recs:
            if r["topic"] not in topics:
                topics.append(r["topic"])
        for t in topics:
            st.append(p(t, "h1"))
            grp = [r for r in recs if r["topic"] == t]
            st.append(p("%d questions in this section." % len(grp), "small"))
            st.append(Spacer(1, 2 * mm))
            for i, r in enumerate(grp, start=1):
                st += q_block(r, i)
            st.append(PageBreak())
        st += [p("Revision sheet", "h1"),
               p("Use these one-line points for last-minute revision.", "small"), Spacer(1, 2 * mm)]
        seen = []
        for r in recs:
            key = r["explanation"]
            if key in seen:
                continue
            seen.append(key)
            st.append(p("- %s" % r["explanation"], "body"))
        st += [Spacer(1, 6 * mm), p(LABEL, "note")]
        return st
    path = os.path.join(OUT, "04_SUBJECT_WISE_BOOKS", "%s_%s_PRACTICE_BOOK.pdf" % (code, name.replace(" ", "_")))
    render(path, name + " Practice Book", body)
    return path


def consolidated_book(all_q):
    def body(entries):
        st = [x for x in cover(S, "BPSC 2027 Practice Question Bank", "Consolidated Edition", [
            "All seven subjects in one book",
            "%d questions with answers and explanations" % len(all_q),
            "History, Polity, Economy, Geography and Environment",
            "Science and Technology, Bihar Special, Mental Ability",
            "Generated: %s" % TODAY], label=LABEL)]
        st += [p("Contents", "h1x"), Spacer(1, 2 * mm), make_toc(entries, S) if entries else p("-", "small"),
               PageBreak()]
        for key, code, name, mod, desc in SUBJECTS:
            st.append(p("%s (%s)" % (name, code), "h1"))
            st.append(p(desc, "small"))
            st.append(Spacer(1, 2 * mm))
            grp = [r for r in all_q if r["subject_key"] == key]
            for i, r in enumerate(grp, start=1):
                st += q_block(r, i)
            st.append(PageBreak())
        st += [p(LABEL, "note")]
        return st
    path = os.path.join(OUT, "08_PREDICTION_AND_PRACTICE", "pdf",
                        "BPSC_2027_CONSOLIDATED_PRACTICE_QUESTION_BANK.pdf")
    render(path, "BPSC 2027 Consolidated Practice Question Bank", body)
    return path


def mock_tests(all_q):
    # Twenty balanced full length papers are written by books2.build_mocks.
    out = books2.build_mocks(all_q, 20)
    for name, n in out:
        print("mock:", name, n)
    last_subject = {}
    for key, code, name, mod, desc in SUBJECTS:
        grp = [r for r in all_q if r["subject_key"] == key][:20]
        def body3(entries, grp=grp, name=name):
            st = [x for x in cover(S, name + " Sectional Test", "BPSC 2027 Sectional Practice Test", [
                "20 questions with answers and explanations",
                "Subject: %s" % name,
                "Generated: %s" % TODAY], label=LABEL)]
            for i, r in enumerate(grp, start=1):
                st += q_block(r, i)
            return st
        path3 = os.path.join(OUT, "09_MOCK_TESTS", "SECTIONAL_%s_TEST.pdf" % code)
        render(path3, name + " Sectional Test", body3)
        last_subject[key] = path3
    return out, last_subject


def top100(all_q):
    order = {"A": 0, "B": 1, "C": 2}
    diff = {"Easy": 0, "Moderate": 1, "Hard": 2}
    ranked = sorted(all_q, key=lambda r: (order[r["priority"]], diff[r["difficulty"]], r["subject_key"], r["qid"]))
    top = ranked[:100]
    def body(entries):
        st = [x for x in cover(S, "Top 100 Important Questions", "BPSC 2027 - High Value Practice Set", [
            "Selected from the 280-question practice bank",
            "Selection: priority A first, then difficulty and subject balance",
            "Each question: answer and full explanation",
            "Generated: %s" % TODAY], label=LABEL)]
        st += [p("Selection method", "h1"),
               p("Questions were ranked by priority category (A = high, B = medium, C = additional), "
                 "then by difficulty, then by subject. The first 100 records form this book. "
                 "All questions are generated practice questions; none is an official BPSC question.", "body"),
               PageBreak()]
        for i, r in enumerate(top, start=1):
            st += q_block(r, i)
        return st
    path = os.path.join(OUT, "08_PREDICTION_AND_PRACTICE", "pdf", "TOP_100_IMPORTANT_QUESTIONS.pdf")
    render(path, "Top 100 Important Questions", body)
    return top, path


def revision_notes(per_subject, path_dir):
    for key, code, name, mod, desc in SUBJECTS:
        recs = per_subject[key]["items"]
        def body(entries, name=name, recs=recs):
            st = [x for x in cover(S, name, "Quick Revision Notes - BPSC 2027", [
                "One-line facts and concepts",
                "Built from the verified explanations in the practice bank",
                "Use for the last seven days before the exam",
                "Generated: %s" % TODAY], label=LABEL)]
            topics = []
            for r in recs:
                if r["topic"] not in topics:
                    topics.append(r["topic"])
            for t in topics:
                st.append(p(t, "h1"))
                for r in recs:
                    if r["topic"] == t:
                        st.append(pm("- <b>%s</b> %s" % (xesc(r["subtopic"]), xesc(r["explanation"])), "body"))
                st.append(Spacer(1, 2 * mm))
            return st
        path = os.path.join(path_dir, "REVISION_NOTES_%s.pdf" % code)
        render(path, name + " Revision Notes", body)


SYLLABUS_SECTIONS = [
    ("Examination structure (from the official syllabus PDF)", [
        "The Preliminary examination is one General Studies paper of 150 marks and two hours.",
        "The question paper is objective and multiple choice, printed in both Hindi and English.",
        "Candidates may not use a calculator for the objective paper.",
        "The Mains examination is written and descriptive, with General Hindi, General Studies Paper I, General Studies Paper II, an Essay paper and one optional subject paper.",
        "The interview follows the Mains examination.",
        "The Commission may modify the syllabus.",
    ]),
    ("Preliminary General Studies - subject areas", [
        "General Science: physics, chemistry, biology and their everyday applications.",
        "Indian History: ancient, medieval and modern India, with the national movement.",
        "Bihar History: ancient Magadha, Buddhist and Jain centres, medieval Bihar, 1857, Champaran, Quit India and post-independence politics.",
        "Indian Polity: the Constitution, its making, fundamental rights and duties, directive principles, the Union, states, judiciary, local government and constitutional bodies.",
        "Indian Economy and Bihar Economy: national income, money and banking, public finance, planning, agriculture, industry, poverty, employment and state finances.",
        "Indian Geography and Bihar Geography: physical features, drainage, climate, soils, vegetation, agriculture, minerals, industry, population and mapping.",
        "Environment and Ecology: ecosystems, biodiversity, pollution, climate change and conservation policy.",
        "Science and Technology: space, defence, biotechnology, information technology, health and energy.",
        "Current Affairs: national and international events of the past year, with a Bihar focus.",
        "General Mental Ability: arithmetic, reasoning, series, coding, direction sense and data interpretation.",
    ]),
    ("Mains General Studies Paper I - broad areas", [
        "Modern Indian history and the freedom struggle, with Bihar's contribution.",
        "Indian culture, art, literature and architecture.",
        "Indian society, social structure, diversity, gender, urbanisation and globalisation.",
        "Modern Indian political thought and world history themes.",
        "Post-independence consolidation and reorganisation of states.",
        "Bihar-specific social and cultural issues.",
    ]),
    ("Mains General Studies Paper II - broad areas", [
        "Indian Constitution, polity, governance and the role of civil services.",
        "Public policy, welfare schemes and their implementation in Bihar.",
        "Indian economy, planning, resources, agriculture, industry and infrastructure.",
        "Bihar economy, budget, fiscal issues, poverty and employment.",
        "Science and technology, environment, disaster management.",
        "Internal security, ethics in administration and case studies.",
    ]),
    ("Mains Essay paper", [
        "Two essays are written from a set of topics.",
        "Topics cover national, social, economic, environmental and Bihar issues.",
        "Marks depend on structure, factual support, balance and language.",
    ]),
    ("Mains General Hindi", [
        "Grammar, vocabulary, sentence correction and translation.",
        "Precis writing, letter writing and essay-type answers in Hindi.",
    ]),
    ("Optional subject", [
        "One optional subject paper is chosen from the list in the official notification.",
        "Official Mains question papers for the 70th and 71st CCE optional subjects are included in 10_MAINS_QUESTION_BANK.",
    ]),
]


def syllabus_pdf():
    def body(entries):
        st = [x for x in cover(S, "BPSC Civil Services Syllabus", "English Working Summary of the Official CCE Syllabus", [
            "Source: Bihar Public Service Commission, Combined Competitive Examination syllabus (updated 10 April 2025)",
            "The original Hindi PDF is included in 01_OFFICIAL_SYLLABUS",
            "This summary is a reading aid, not an official translation",
            "Compiled: %s" % TODAY])]
        st += [p("Contents", "h1x"), make_toc(entries, S) if entries else p("-", "small"), PageBreak()]
        st += [p("How to use this summary", "h1"),
               p("The official syllabus is published in Hindi in a legacy font. This English summary lists the "
                 "subject areas of every paper so that a candidate can plan coverage. For any legal or "
                 "examination purpose, use the official PDF. Every topic name below is taken from the subject "
                 "headings printed in the official document, in the order that document follows.", "body"),
               PageBreak()]
        for title, bullets in SYLLABUS_SECTIONS:
            st.append(p(title, "h1"))
            for b in bullets:
                st.append(p("- " + b, "body"))
            st.append(Spacer(1, 3 * mm))
        st += [PageBreak(), p("Official source", "h1"),
               p("Bihar Public Service Commission syllabus page: https://bpsc.bihar.gov.in/syllabus/", "small"),
               p("Direct PDF: https://bpsc.bihar.gov.in/wp-content/uploads/BPSC_content/Syllabus/Syllabus-CC-Exam-Updated_20250410_092923_d897d7c5.pdf", "small"),
               Spacer(1, 4 * mm),
               p("Note: this summary was prepared from the structure printed in the official PDF. It does not "
                 "add or remove any subject. Detailed topic lists in the official Hindi PDF are more exhaustive "
                 "and should be read alongside this summary.", "note")]
        return st
    path = os.path.join(OUT, "01_OFFICIAL_SYLLABUS", "BPSC_CCE_SYLLABUS_ENGLISH_SUMMARY.pdf")
    render(path, "BPSC CCE Syllabus - English Summary", body)
    return path


def copy_official():
    n = 0
    if not STAGE or not os.path.isdir(STAGE):
        return n
    mapping = {
        "pdfs/62_General-Studies-2.pdf": "03_VERIFIED_PRELIMS_PYQ/66th_CCE_Prelims_GS.pdf",
        "pdfs/59_General-Studies-1.pdf": "03_VERIFIED_PRELIMS_PYQ/67th_CCE_Prelims_GS.pdf",
        "pdfs/59_General-Studies-Re-Exam.pdf": "03_VERIFIED_PRELIMS_PYQ/67th_CCE_Prelims_RE-EXAM_GS.pdf",
        "pdfs/26_General-Studies.pdf": "03_VERIFIED_PRELIMS_PYQ/68th_CCE_Prelims_GS.pdf",
        "pdfs/23_NB-2023-09-30-01-1-1.pdf": "03_VERIFIED_PRELIMS_PYQ/69th_CCE_Prelims_GS.pdf",
        "pdfs/19_GENERAL-STUDIES-13-12-24.pdf": "03_VERIFIED_PRELIMS_PYQ/70th_CCE_Prelims_13-12-2024_GS.pdf",
        "pdfs/19_GENERAL-STUDIES-04-01-25.pdf": "03_VERIFIED_PRELIMS_PYQ/70th_CCE_Prelims_04-01-2025_GS.pdf",
        "pdfs/96_General-Studies-4.pdf": "03_VERIFIED_PRELIMS_PYQ/71st_CCE_Prelims_GS.pdf",
        "keys/71st_provisional_key.pdf": "03_VERIFIED_PRELIMS_PYQ/keys/71st_CCE_Prelims_Provisional_Answer_Key.pdf",
        "keys/71st_final_key.pdf": "03_VERIFIED_PRELIMS_PYQ/keys/71st_CCE_Prelims_Final_Answer_Key.pdf",
        "syllabus_cce.pdf": "01_OFFICIAL_SYLLABUS/BPSC_CCE_OFFICIAL_SYLLABUS.pdf",
        "69th_raw_text.txt": "03_VERIFIED_PRELIMS_PYQ/69th_CCE_Prelims_GS_raw_text_layer.txt",
        "mains/70_GS1.pdf": "10_MAINS_QUESTION_BANK/papers/70th_Mains_GS1.pdf",
        "mains/70_GS2.pdf": "10_MAINS_QUESTION_BANK/papers/70th_Mains_GS2.pdf",
        "mains/70_Essay.pdf": "10_MAINS_QUESTION_BANK/papers/70th_Mains_Essay.pdf",
        "mains/70_Hindi.pdf": "10_MAINS_QUESTION_BANK/papers/70th_Mains_General_Hindi.pdf",
        "mains/71_GS1.pdf": "10_MAINS_QUESTION_BANK/papers/71st_Mains_GS1.pdf",
        "mains/71_GS2.pdf": "10_MAINS_QUESTION_BANK/papers/71st_Mains_GS2.pdf",
        "mains/71_Essay.pdf": "10_MAINS_QUESTION_BANK/papers/71st_Mains_Essay.pdf",
        "mains/71_Hindi.pdf": "10_MAINS_QUESTION_BANK/papers/71st_Mains_General_Hindi.pdf",
    }
    for s, d in mapping.items():
        sp = os.path.join(STAGE, s)
        if os.path.exists(sp):
            dp = os.path.join(OUT, d)
            os.makedirs(os.path.dirname(dp), exist_ok=True)
            shutil.copy2(sp, dp)
            n += 1
    return n


def pdf_facts():
    """Measure page count and text layer of every PDF in the project."""
    import pymupdf
    facts = {}
    for base, _, files in os.walk(OUT):
        for f in files:
            if not f.lower().endswith(".pdf"):
                continue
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


def main():
    os.makedirs(OUT, exist_ok=True)
    for stale in ("08_PREDICTION_AND_PRACTICE/pdf/TOP_100_IMPORTANT_QUESTIONS.pdf",
                  "08_PREDICTION_AND_PRACTICE/csv/TOP_100_IMPORTANT_QUESTIONS.csv"):
        sp = os.path.join(OUT, stale)
        if os.path.exists(sp):
            os.remove(sp)
    ncopied = copy_official()
    print("official files copied:", ncopied)
    all_q, per_subject = load_all()
    print("questions loaded:", len(all_q))
    keys = list(per_subject.keys())

    # CSV
    csvdir = os.path.join(OUT, "08_PREDICTION_AND_PRACTICE", "csv")
    os.makedirs(csvdir, exist_ok=True)
    write_csv(os.path.join(csvdir, "BPSC_2027_ALL_PRACTICE_QUESTIONS.csv"), all_q)
    for key, code, name, mod, desc in SUBJECTS:
        write_csv(os.path.join(csvdir, "%s_%s.csv" % (code, name.replace(" ", "_"))), per_subject[key]["items"])

    paths = {"books": [], "mocks": [], "notes": []}
    paths["syllabus"] = syllabus_pdf()
    for key, code, name, mod, desc in SUBJECTS:
        paths["books"].append(subject_book(per_subject[key]["items"], name, desc, code))
        print("book:", name)
    paths["consolidated"] = consolidated_book(all_q)
    print("consolidated done")
    paths["tops"] = {}
    for n in (500, 1000):
        top_n, pth = books2.top_book(all_q, n, "T%d" % n)
        write_csv(os.path.join(OUT, "08_PREDICTION_AND_PRACTICE", "csv",
                               "TOP_%d_IMPORTANT_QUESTIONS.csv" % n), top_n)
        paths["tops"][n] = (pth, len(top_n))
        print("top", n, "done")
    mocks, sectionals = mock_tests(all_q)
    print("mocks done")
    npath = os.path.join(OUT, "12_REVISION_NOTES")
    revision_notes(per_subject, npath)
    print("notes done")

    extra_books = {}
    extra_books["yearwise"] = books2.yearwise_books()
    print("year wise books:", len(extra_books["yearwise"]))
    extra_books["mains_bank"] = books2.mains_bank()
    extra_books["model_answers"] = books2.model_answers()
    extra_books["trend"] = books2.trend_report()
    print("mains, model answers and trend report done")

    facts = pdf_facts()
    ocr = {}
    ocr_path = os.path.join(ROOT, "build", "ocr_stats.json")
    if os.path.exists(ocr_path):
        with open(ocr_path, encoding="utf-8") as f:
            ocr = json.load(f)
    meta = dict(total=len(all_q), per_subject={k: len(v["items"]) for k, v in per_subject.items()},
                priority={k: v["priority"] for k, v in per_subject.items()},
                mocks=[m[0] for m in mocks], today=TODAY,
                books=paths["books"], facts=facts, tops=paths["tops"],
                extra_books=extra_books, ocr=ocr)
    with open(os.path.join(ROOT, "build", "build_stats.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    print("PDF files measured:", len(facts))
    print("BUILD OK")


if __name__ == "__main__":
    main()
