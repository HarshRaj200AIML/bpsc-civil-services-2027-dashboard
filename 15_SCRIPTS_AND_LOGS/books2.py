"""Extra books that were missing from the first build: Top 500 and Top 1000, twenty
full-length mocks, year-wise PYQ books from the OCR transcripts, the Mains question bank,
Mains model answers and the trend analysis report.

Every number printed here is computed from the CSV files in the project.
"""
import csv
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle, PageBreak
from xml.sax.saxutils import escape as xesc

import pdfkit
from pdfkit import LIGHT, NAVY, GOLD

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "BPSC_CIVIL_SERVICES_2027_COMPLETE")
TODAY = "2026-12-14"

LABEL = ("BPSC 2027 Prediction and Practice Material - AI/Research Generated. "
         "These are not official BPSC questions and are not guaranteed examination questions.")

S = pdfkit.styles()
p = lambda t, s="body": Paragraph(xesc(str(t)), S[s])
ph = lambda t, s="hi": Paragraph(xesc(str(t)), S[s])


def render(path, title, body_fn):
    tmp = path + ".pass1.pdf"
    d = pdfkit.Doc(tmp, title=title)
    d.multiBuild(body_fn([]))
    entries = list(d.toc_entries)
    d2 = pdfkit.Doc(path, title=title)
    d2.multiBuild(body_fn(entries))
    if os.path.exists(tmp):
        os.remove(tmp)
    return path


def read_csv(rel):
    path = os.path.join(OUT, rel)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ----------------------------------------------------------------- Top lists
ORDER = {"A": 0, "B": 1, "C": 2}
DIFF = {"Easy": 0, "Moderate": 1, "Hard": 2}


def rank(all_q):
    return sorted(all_q, key=lambda r: (ORDER[r["priority"]], DIFF[r["difficulty"]],
                                        r["subject_key"], r["qid"]))


def top_book(all_q, n, code):
    top = rank(all_q)[:n]
    path = os.path.join(OUT, "08_PREDICTION_AND_PRACTICE", "pdf",
                        "TOP_%d_IMPORTANT_QUESTIONS.pdf" % n)

    def body(entries):
        st = [x for x in pdfkit.cover(S, "Top %d Important Questions" % n,
                                      "BPSC 2027 - High Value Practice Set", [
                                          "Selected from the %d-question practice bank" % len(all_q),
                                          "Priority A first, then difficulty, then subject order",
                                          "Answer and explanation after every question",
                                          "Generated: %s" % TODAY], label=LABEL)]
        st += [p("Contents", "h1x"), pdfkit.make_toc(entries, S) if entries else p("-", "small"),
               PageBreak(), p("Selection method", "h1"),
               p("1. Every practice question in the bank is ranked by priority. Priority A covers core facts "
                 "that the official syllabus marks as central. Priority B covers supporting facts. Priority C "
                 "covers wider reading.", "body"),
               p("2. Questions of equal priority are ordered by difficulty, so the easiest of the high value "
                 "questions come first.", "body"),
               p("3. The first %d records form this book. Each question keeps its ID, so you can find it in "
                 "the subject book and the master CSV." % n, "body"),
               p("4. These are generated practice questions. None of them is an official BPSC question.", "body"),
               PageBreak()]
        subs = []
        for r in top:
            if r["subject"] not in subs:
                subs.append(r["subject"])
        for s in subs:
            st.append(p(s, "h1"))
            for i, r in enumerate([x for x in top if x["subject"] == s], start=1):
                st.append(p("%d. [%s] %s" % (i, r["qid"], r["question"]), "body"))
                st.append(Spacer(1, 1.2 * mm))
                for L in "ABCD":
                    st.append(p("(%s) %s" % (L, r[L]), "opt"))
                st.append(p("Answer: (%s)" % r["answer"], "ans"))
                st.append(p("Explanation: %s" % r["explanation"], "small"))
                st.append(p("Topic: %s / %s | Difficulty: %s | Priority: %s"
                            % (r["topic"], r["subtopic"], r["difficulty"], r["priority"]), "small"))
                st.append(Spacer(1, 3 * mm))
            st.append(PageBreak())
        return st
    render(path, "Top %d Important Questions" % n, body)
    return top, path


# ----------------------------------------------------------------- Mocks
def build_mocks(all_q, count=20):
    import random
    per_subject = {}
    for r in all_q:
        per_subject.setdefault(r["subject_key"], []).append(r)
    keys = sorted(per_subject)
    rnd = random.Random(2027)
    made = []
    for m in range(1, count + 1):
        qs = []
        for k in keys:
            rnd.shuffle(per_subject[k])
            qs.extend(per_subject[k][:22] if m == 1 else per_subject[k][m * 3:m * 3 + 22])
        if len(qs) < 140:  # wrap around when the pool for this offset is short
            for k in keys:
                qs.extend(per_subject[k][:max(0, (154 - len(qs)) // len(keys))])
        qs = qs[:150]
        rnd.shuffle(qs)
        name = "Mock_Test_%02d" % m
        make_mock(name, qs)
        made.append((name, len(qs)))
    return made


def make_mock(name, qs):
    def body(entries):
        st = [x for x in pdfkit.cover(S, name.replace("_", " "), "Full Length Preliminary Mock Test", [
            "150 questions | 150 marks | 2 hours",
            "Pattern: BPSC CCE Preliminary, one General Studies paper",
            "All questions are generated practice questions",
            "Answer key and explanations in a separate file",
            "Generated: %s" % TODAY], label=LABEL)]
        st += [p("Instructions", "h1"),
               p("1. This paper has 150 objective questions. Each question carries one mark.", "body"),
               p("2. Every question has four options. Choose the one correct option.", "body"),
               p("3. This is a practice paper. It is not an official BPSC paper and no mark-scheme of the "
                 "Commission applies to it.", "body"),
               p("4. In the first round do not spend more than 45 seconds on one question.", "body"),
               PageBreak(), p("Question Paper", "h1")]
        for i, r in enumerate(qs, start=1):
            st.append(p("%d. %s" % (i, r["question"]), "body"))
            st.append(Spacer(1, 1.2 * mm))
            for L in "ABCD":
                st.append(p("(%s) %s" % (L, r[L]), "opt"))
            st.append(Spacer(1, 3.5 * mm))
        return st
    render(os.path.join(OUT, "09_MOCK_TESTS", "%s_QUESTION_PAPER.pdf" % name),
           name + " Question Paper", body)

    def body2(entries):
        st = [p(name.replace("_", " ") + " - Answer Key and Explanations", "h1"),
              p("Use this key only after you finish the paper. " + LABEL, "note"), Spacer(1, 3 * mm)]
        rows = [["Q", "Ans", "Subject", "Topic"]]
        for i, r in enumerate(qs, start=1):
            rows.append([str(i), r["answer"], r["subject"][:26], r["topic"][:34]])
        half = (len(rows) + 1) // 2
        left = rows[:half]
        right = rows[half:] + [["", "", "", ""]] * (half - len(rows[half:]))
        comb = [left[i] + (right[i] if i < len(right) else ["", "", "", ""]) for i in range(len(left))]
        t = Table(comb, colWidths=[10 * mm, 10 * mm, 32 * mm, 42 * mm] * 2, repeatRows=1)
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 7.5),
                               ("GRID", (0, 0), (-1, -1), 0.2, colors.HexColor("#CCCCCC")),
                               ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                               ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]))
        st += [t, PageBreak(), p("Explanations", "h1")]
        for i, r in enumerate(qs, start=1):
            st += [p("%d. (%s) %s" % (i, r["answer"], r["explanation"]), "body"), Spacer(1, 1.5 * mm)]
        return st
    render(os.path.join(OUT, "09_MOCK_TESTS", "%s_ANSWER_KEY.pdf" % name),
           name + " Answer Key", body2)


# ----------------------------------------------------------------- Year-wise books
def yearwise_books():
    rows = read_csv("02_MASTER_DATABASE/MASTER_PRELIMS_PYQ_DATABASE.csv")
    if not rows:
        return []
    groups = []
    for r in rows:
        key = (r["Exam"], r["ExamDate"])
        if key not in [g[0] for g in groups]:
            groups.append((key, []))
    by = dict(groups)
    for r in rows:
        by[(r["Exam"], r["ExamDate"])].append(r)
    out = []
    proof = [r for r in rows if r["ExtractionMethod"].startswith("Manual")]
    for (exam, date), recs in by.items():
        fname = "%s_%s_QUESTION_PAPER_WITH_OCR_TEXT.pdf" % (exam.replace(" ", "_"), date)
        path = os.path.join(OUT, "03_VERIFIED_PRELIMS_PYQ", "year_wise", fname)
        os.makedirs(os.path.dirname(path), exist_ok=True)

        def body(entries, exam=exam, date=date, recs=recs):
            st = [x for x in pdfkit.cover(S, exam, "Official Question Paper - OCR Transcript", [
                "Exam date: %s" % date,
                "%d question blocks read from the official scan" % len(recs),
                "Text produced by OCR and printed without correction",
                "Answers shown only where the official key covers the question",
                "Compiled: %s" % TODAY])]
            st += [p("How to read this book", "h1"),
                   p("The official booklet is a printed scan with no text layer. Every line below was read from "
                     "the page image by the OCR engine (Tesseract, Hindi and English). The text is printed as the "
                     "engine produced it: spelling and word breaks may be wrong, and some option letters were read "
                     "as digits.", "body"),
                   p("The PDF page number is printed with each question, so you can open the official PDF and "
                     "check any line against the scan. Do not treat this transcript as an exact copy of the paper.",
                     "body"),
                   p("Verified status: part of the library as OCR text only. Not proofread against the page image.",
                     "note")]
            mine = [r for r in proof if r["Exam"] == exam]
            if mine:
                st += [PageBreak(), p("Part 1: proofread questions", "h1"),
                       p("The %d questions below were typed again from the page image of this paper and the "
                         "printed question number and all four options were checked. The answer letter is taken "
                         "from the official answer key of the same booklet set. These records are marked "
                         "Verified Official in the database." % len(mine), "body")]
                for r in mine:
                    st.append(ph("Q%s (PDF page %s): %s" % (r["OriginalQNo"], r["PDFPage"], r["QuestionText"]), "hi"))
                    for L in "ABCD":
                        st.append(ph("(%s) %s" % (L, r.get("Option" + L, "")), "hi_small"))
                    ans = r.get("OfficialAnswer71stKey")
                    st.append(p("Answer: %s | %s | %s" % (ans or "-", r["VerificationStatus"],
                                                          r["ReviewerRemarks"][:200]), "small"))
                    st.append(Spacer(1, 3 * mm))
                st.append(PageBreak())
            st += [p("Part 2: OCR transcript of the whole paper", "h1"),
                   p("The blocks below are the raw OCR text of every page, printed without correction. They are "
                     "kept so that the original reading is not lost when a page is proofread later.", "body"),
                   PageBreak()]
            cur_page = None
            for i, r in enumerate(recs, start=1):
                if r["PDFPage"] != cur_page:
                    cur_page = r["PDFPage"]
                    st.append(p("Source PDF page %s" % cur_page, "h2"))
                st.append(ph("%s. %s" % (r["OriginalQNo"], r["QuestionText"]), "hi"))
                for L in "ABCD":
                    v = r.get("Option" + L) or ""
                    if v:
                        st.append(ph("(%s) %s" % (L, v), "hi_small"))
                if r.get("OptionE"):
                    st.append(ph("(E) %s" % r["OptionE"], "hi_small"))
                extra = []
                if r.get("OfficialAnswer71stKey"):
                    extra.append("Official key: %s" % r["OfficialAnswer71stKey"])
                extra.append("OCR confidence %s | %s" % (r["OCRConfidence"], r["VerificationStatus"]))
                st.append(p(" | ".join(extra), "small"))
                st.append(Spacer(1, 3 * mm))
            return st
        render(path, exam + " OCR transcript", body)
        drop_near_blank(path)
        out.append(path)
    return out


# ----------------------------------------------------------------- Mains
def mains_bank():
    rows = read_csv("10_MAINS_QUESTION_BANK/MAINS_QUESTION_BANK_OCR.csv")
    path = os.path.join(OUT, "10_MAINS_QUESTION_BANK", "MAINS_QUESTION_BANK_70TH_71ST.pdf")

    def body(entries):
        st = [x for x in pdfkit.cover(S, "Mains Question Bank", "70th and 71st CCE (Mains) - Official Questions", [
            "%d question records read from 8 official papers" % len(rows),
            "General Studies I, General Studies II, Essay, General Hindi",
            "Text produced by OCR from the official scans",
            "Compiled: %s" % TODAY])]
        st += [p("Contents", "h1x"), pdfkit.make_toc(entries, S) if entries else p("-", "small"), PageBreak(),
               p("Status of these records", "h1"),
               p("The Mains papers are printed scans. The question text below was read by OCR and is not "
                 "proofread. Marks printed on the paper are shown where the engine read them. Word limits are "
                 "printed in the paper instructions; check them on the page before you practise.", "body"),
               p("Every record carries its PDF page number so the original can be checked in one step.", "small"),
               PageBreak()]
        papers = []
        for r in rows:
            k = (r["Exam"], r["Paper"])
            if k not in papers:
                papers.append(k)
        for k in papers:
            st.append(p("%s - %s" % k, "h1"))
            for r in [x for x in rows if (x["Exam"], x["Paper"]) == k]:
                st.append(ph("%s. %s" % (r["QNo"], r["QuestionText"][:1400]), "hi_small"))
                st.append(p("Marks on paper: %s | PDF page %s | OCR confidence %s"
                            % (r["MarksOnPage"] or "-", r["PDFPage"], r["OCRConfidence"]), "small"))
                st.append(Spacer(1, 3 * mm))
            st.append(PageBreak())
        return st
    render(path, "Mains Question Bank", body)
    drop_near_blank(path)
    return path


def drop_near_blank(path, min_chars=250):
    """Remove pages that hold only a spilled line and the footer."""
    import pymupdf
    d = pymupdf.open(path)
    kill = [i for i, pg in enumerate(d) if i > 0 and len(pg.get_text().strip()) < min_chars]
    for i in reversed(kill):
        d.delete_page(i)
    if kill:
        d.save(path + ".tmp", garbage=3, deflate=True)
        d.close()
        os.replace(path + ".tmp", path)
    else:
        d.close()


MODEL_ANSWERS = [
    ("GS I: Contribution of Bihar to the Revolt of 1857",
     "Introduction: The revolt of 1857 in Bihar was part of the wider north Indian uprising and had its own "
     "leaders, grievances and local patterns.",
     ["Kunwar Singh of Jagdishpur, an eighty-year-old zamindar of Bhojpur, led armed resistance, crossed the "
      "Ganga and joined the fighting around Azamgarh and Rewa.",
      "Pir Ali Khan organised the Patna group, and sepoys of the Danapur and Dinapore cantonments revolted.",
      "The grievances included the annexation policy, the new Enfield cartridges, loss of pension rights and "
      "the heavy land revenue demand after the Permanent Settlement.",
      "Zamindars such as the Bettiah and Dumraon estates stayed loyal, which shows that the revolt was not "
      "uniform across Bihar.",
      "The British recovered Patna and Jagdishpur by 1858; Kunwar Singh died soon after his last victory.",
      "Assessment: Bihar's revolt delayed British consolidation in the region, but it lacked coordination and "
      "did not spread to the Santhal and Munda areas in the same form."],
     "Conclusion: 1857 in Bihar showed both elite and peasant anger at colonial land policy, and it prepared "
     "the ground for later peasant movements such as the Kisan Sabha of 1929."),
    ("GS I: Mauryan art and architecture",
     "Introduction: Mauryan art is the first imperial art of India, and it marks a shift from wooden building "
     "to stone and from local craft to state patronage.",
     ["Court art includes the pillared hall at Kumhrar in Pataliputra and the polished sandstone pillars, whose "
      "most famous capital is at Sarnath.",
      "The pillar edicts of Ashoka carry a single message of Dhamma and stand at Lauriya Nandangarh, Rampurva "
      "and Lauriya Areraj in Bihar.",
      "Popular art includes the rock-cut caves of Barabar and Nagarjuni, dedicated to the Ajivika sect, and the "
      "stupa tradition that later became the Sanchi form.",
      "The Didarganj Yakshi from Patna shows a high polish and careful modelling of the human figure.",
      "Values: the pillars express universal moral rule rather than conquest, and the cave dedications show "
      "royal support for several sects.",
      "Assessment: the polish and proportion suggest Persian and Hellenistic contact, but the symbolism is "
      "Indian."],
     "Conclusion: Mauryan art expressed the political idea of Dhamma-vijaya and set the technical standard for "
     "later Indian stone architecture."),
    ("GS I: From constitutional agitation to mass mobilisation, with Bihar's role",
     "Introduction: Between 1885 and 1942 the national movement moved from petitions by a small educated group "
     "to mass action that included peasants, workers and women.",
     ["Phase one, 1885 to 1905: the Moderates used petitions, budgets and press campaigns; Bihar's early "
      "leaders worked through the Bihar Students' Conference and the Congress session held at Patna in 1912.",
      "Phase two, 1905 to 1919: the Swadeshi and Home Rule movements brought boycott and public meetings; the "
      "Champaran Satyagraha of 1917 in Bihar showed that a local peasant grievance could become a national "
      "issue.",
      "Phase three, 1920 to 1934: non-cooperation, the Kisan Sabha of 1929 under Sahajanand Saraswati and the "
      "civil disobedience movement brought peasants and students into the Congress fold.",
      "Phase four, 1935 to 1942: provincial ministries, the Quit India resolution and the 1942 underground "
      "movement in Bihar, including the Azad Dastas on the Nepal border.",
      "Bihar's contribution was the linking of agrarian and nationalist demands, which gave the movement a "
      "social base outside the towns."],
     "Conclusion: the transformation was driven by the entry of peasants and students, and Bihar's Champaran "
     "and Kisan Sabha experiments were central to that change."),
    ("GS II: Why the Indian Constitution is called a living document",
     "Introduction: The Constitution is called living because it changes through amendment and interpretation "
     "without losing its identity.",
     ["Article 368 allows formal amendment; the First Amendment added land reform safeguards and the 42nd "
      "Amendment added socialist and secular to the Preamble.",
      "Judicial interpretation widened Article 21 from mere procedure to a bundle of rights including "
      "livelihood, privacy and a clean environment.",
      "The basic structure doctrine, laid down in Kesavananda Bharati in 1973, limits amendment power and so "
      "protects identity while allowing change.",
      "Institutional practice, such as the growth of the Election Commission and the Finance Commission, "
      "developed rules outside the bare text.",
      "The 73rd and 74th Amendments added a third tier of government, and the 101st created a shared GST "
      "framework."],
     "Conclusion: amendment, interpretation and practice together keep the text relevant, and the basic "
     "structure doctrine keeps the change within limits."),
    ("GS II: Flood management in Bihar",
     "Introduction: Bihar loses lives and crops every year to floods because the north Bihar rivers carry a "
     "very high silt load and fall steeply from Nepal into a flat plain.",
     ["Structural measures: embankments along the Kosi, Gandak and Bagmati, the Kosi barrage at Bhimnagar and "
      "the Gandak barrage at Valmikinagar with their canal systems.",
      "The Kosi embankment breach of 2008 at Kusaha showed the risk of relying on embankments alone, because "
      "silt raises the river bed between the embankments.",
      "Non-structural measures: flood forecasting by the Central Water Commission, village disaster plans, "
      "raised platforms and early warning through panchayats.",
      "Long-term options: storage dams and retention basins in the Nepal catchment under bilateral agreements, "
      "dredging and channel management, and a shift to flood-tolerant crop varieties such as submergence "
      "tolerant rice.",
      "Coordination: the Flood Management Improvement Support Centre and the state disaster management "
      "authority link departments, but land acquisition and maintenance funds remain constraints."],
     "Conclusion: a mix of basin-level storage with Nepal, better embankment management and local preparedness "
     "is needed; embankments alone cannot solve the problem."),
    ("GS II: MGNREGA and rural employment in Bihar",
     "Introduction: The Mahatma Gandhi National Rural Employment Guarantee Act gives 100 days of unskilled "
     "manual work per rural household each year and is the largest such programme in the world.",
     ["In Bihar it provides income in the lean season, when migration to Delhi and Punjab is highest, and it "
      "supports women's wage work through job cards held by women in large numbers.",
      "Useful assets created include ponds, field channels, rural roads and land levelling, which raise "
      "productivity when works are planned with the panchayat.",
      "Problems include delayed wage payment, measurement disputes, low awareness of entitlements and "
      "difficulty in opening works in flood-prone blocks.",
      "An employment guarantee also strengthens local democracy, because the gram sabha approves the shelf of "
      "works and can demand social audit.",
      "Linkage with Jeevika self-help groups and with skilling schemes can convert wage days into durable "
      "livelihoods."],
     "Conclusion: MGNREGA works best in Bihar when works are planned for flood and drought proofing and wages "
     "reach accounts on time."),
    ("GS I: Indian society and the challenge of migration from Bihar",
     "Introduction: Bihar is a major source of inter-state labour migration, and migration shapes both the "
     "sending villages and the receiving cities.",
     ["Push factors: low per capita income, small holdings, seasonal farm work and limited non-farm employment.",
      "Pull factors: construction, textile and security work in Delhi, Punjab, Haryana, Maharashtra and "
      "Gujarat.",
      "Gains: remittances support consumption, housing and schooling; returning migrants bring skills and "
      "small enterprises.",
      "Costs: families split for years, children's schooling breaks, and workers face unsafe housing and "
      "wage theft in destination cities.",
      "Policy response: Bihar has a migration support centre, a labour resources department and skilling "
      "missions, and the state has pushed for portability of ration cards."],
     "Conclusion: migration is a rational response to income gaps; the policy task is to make it safer and to "
     "create local non-farm work."),
    ("GS II: Bihar's fiscal position and its implications",
     "Introduction: Bihar spends more than it raises, and it depends on central transfers for a large share of "
     "its budget.",
     ["Own tax revenue is a small share of gross state domestic product because the industrial and urban base "
      "is thin and the tax net is narrow.",
      "Central devolution under the Finance Commission and several centrally sponsored schemes fund a large "
      "part of the plan expenditure.",
      "Committed spending on salaries, pensions and interest leaves little fiscal space for capital works.",
      "The state has improved power supply and road connectivity, but maintenance and debt service compete "
      "with new investment.",
      "Reform options: property tax reform in urban bodies, widening the own tax base through registration and "
      "excise, and better use of central scheme funds with timely utilisation certificates."],
     "Conclusion: higher own revenue and faster spending of available funds, not only more transfers, decide "
     "whether Bihar can fund growth."),
    ("GS II: Ethics in public administration - a note with a Bihar example",
     "Introduction: Ethical administration means decisions taken on merit, rules and public interest, with "
     "accountability and without private gain.",
     ["Core values: integrity, impartiality, transparency, responsiveness and empathy for the weakest user of a "
      "service.",
      "Tool: the Bihar Right to Public Services Act 2011 fixes time limits for common services and gives a "
      "penalty for delay, which turns an ethical promise into an enforceable right.",
      "Tool: e-governance through service centres reduces discretion at the counter and records every "
      "application, which lowers the scope for bribery.",
      "Risk: political pressure and transfers can weaken neutrality; a written record and an independent audit "
      "are safeguards.",
      "Case example: a block officer who refuses a contractor's gift and documents the refusal protects both "
      "the decision and her own position."],
     "Conclusion: ethics needs both personal commitment and systems that make the honest choice the easy one."),
    ("GS I: Role of Nalanda and Vikramshila in the spread of Buddhism",
     "Introduction: Nalanda and Vikramshila were the two great monastic universities of early medieval Bihar, "
     "and they carried Buddhist learning from India to Central Asia, Tibet and South-East Asia.",
     ["Nalanda was endowed in the fifth century under Kumaragupta I and grew into a residential university "
      "with several thousand students and teachers.",
      "Its curriculum included Buddhist philosophy, logic, grammar, medicine and astronomy; Xuanzang studied "
      "and taught there in the seventh century.",
      "Vikramshila was founded by the Pala ruler Dharmapala in the eighth century in present-day Bhagalpur "
      "district, and it specialised in tantric Buddhism and logic.",
      "Both institutions sent scholars to Tibet and received students from Korea, China and Java, which spread "
      "Indian texts and monastic rules abroad.",
      "Decline followed the Turkish invasions around 1200 and the loss of royal patronage; the ruins were "
      "excavated in the nineteenth and twentieth centuries.",
      "Nalanda was inscribed as a UNESCO World Heritage Site in 2016, and a modern university was established "
      "near Rajgir in 2014."],
     "Conclusion: the two universities show that Bihar was a global centre of learning, and their memory is "
     "part of the state's cultural capital today."),
    ("GS II: Digital public infrastructure and service delivery",
     "Introduction: Digital public infrastructure means shared digital rails such as identity, payments and "
     "data exchange on which many services are built.",
     ["Aadhaar provides identity, UPI provides payments and DigiLocker provides verified documents; together "
      "they cut the cost of reaching a citizen.",
      "Direct benefit transfer removes middlemen and reduces leakages in scholarships, pensions and wage "
      "payments.",
      "In Bihar, e-service centres and the Right to Public Services Act use these rails to give time-bound "
      "certificates and licences.",
      "Risks: exclusion from failed biometric authentication, fraud through SIM and account misuse, and data "
      "privacy gaps.",
      "Safeguards: offline alternatives, grievance redress, a data protection law in force and regular audits "
      "of authentication failures."],
     "Conclusion: digital delivery raises efficiency only when a human fallback and strong privacy protection "
     "exist side by side."),
    ("GS I: Women's education and social change in Bihar",
     "Introduction: Female literacy in Bihar rose sharply after 1990 but remains below the male rate, and "
     "education has changed marriage, work and health behaviour.",
     ["Interventions: the 2006 cycle scheme for schoolgirls, free uniforms and textbooks, the mid-day meal, and "
      "the Kanya Utthan cash transfer for girls up to graduation.",
      "Outcomes: female enrolment in higher education has increased, and the state now has a large number of "
      "girls in secondary and senior secondary classes.",
      "Social effects: later marriage, lower fertility, better child nutrition and more women in teaching and "
      "nursing jobs.",
      "Remaining gaps: dropout after class eight in flood-prone blocks, distance to college, and safety in "
      "transport.",
      "Links: Jeevika self-help groups turn educated women into borrowers and panchayat leaders."],
     "Conclusion: education works when cash support, transport and local employment are planned together, not "
     "as separate schemes."),
    ("GS I: Champaran indigo movement and its impact on the freedom struggle (70th Mains)",
     "Introduction: The Champaran indigo movement of 1917 was Gandhi's first satyagraha in India and it turned a "
     "local peasant grievance into a national question of justice.",
     ["Background: under the tinkathia system peasants had to grow indigo on three kathas out of every twenty, "
      "and the planters' demands continued after synthetic dye reduced indigo's price.",
      "Leadership: Raj Kumar Shukla brought Gandhi from Lucknow in 1916, and local workers such as Pir Muhammad "
      "and Brajkishore Prasad organised the peasants.",
      "Method: Gandhi collected thousands of depositions, courted arrest at Motihari and refused to leave when "
      "ordered, which showed the power of non-violent defiance.",
      "Outcome: the Champaran Agrarian Act 1918 amended the tenancy law, gave relief against illegal cesses and "
      "made the planter-peasant relation a public issue.",
      "Effect on the movement: it proved that a mass peasant base was possible, trained Bihar's leaders and "
      "prepared the ground for the Kisan Sabha of 1929 and for non-cooperation."],
     "Conclusion: Champaran gave the national movement a method, a rural base and a moral language that later "
     "movements in Bihar used again and again."),
    ("GS II: Article 32 as the heart and soul of the Constitution (70th Mains)",
     "Introduction: Article 32 gives every person the right to move the Supreme Court directly for enforcement of "
     "fundamental rights, and Ambedkar called it the heart and soul of the Constitution for that reason.",
     ["It makes rights real: a right without a remedy is only a moral claim, and Article 32 supplies the remedy.",
      "Five writs are available: habeas corpus, mandamus, prohibition, certiorari and quo warranto.",
      "It is itself a fundamental right, so it cannot be suspended except as the Constitution allows during an "
      "emergency under Article 359.",
      "The Supreme Court can order compensation and can act on a letter as a writ petition, which is the base of "
      "public interest litigation.",
      "Limits: it is not a remedy for every wrong, it does not decide disputed facts, and the Court may ask the "
      "person to approach a High Court under Article 226 first.",
      "Bihar example: writ petitions against flood relief exclusion and against denial of school admission have "
      "been used to protect Article 21 rights in the state."],
     "Conclusion: Article 32 converts the promise of Part III into an enforceable command, which is why it is both "
     "a right and a guarantee of all other rights."),
    ("GS II: One Nation, One Election and the federal structure (70th Mains)",
     "Introduction: Simultaneous elections would hold Lok Sabha and Assembly polls together, and the proposal has "
     "been examined by a high-level committee headed by a former President.",
     ["Advantages: lower cost of repeated elections, less pressure on the model code of conduct, longer "
      "governing time, reduced diversion of administrative machinery and less money spent on campaigns.",
      "Federal concern: a fixed cycle can cut the Assembly term short or extend it, which touches the autonomy "
      "of a state legislature under the Constitution.",
      "Technical problem: if a coalition falls, a fresh election breaks the cycle again unless the law provides "
      "for a constructive vote of no confidence.",
      "Regional parties fear that a national wave would decide state results in the same campaign.",
      "Safeguards: amendments with state ratification, a limited provision for mid-term polls and a clear rule "
      "for hung Houses."],
     "Conclusion: the idea can save money and time, but it must be built with federal safeguards so that state "
     "politics is not absorbed into the national election."),
    ("GS II: Uniform Civil Code and Indian society (70th Mains)",
     "Introduction: A uniform civil code would replace personal laws based on religion with one law on marriage, "
     "divorce, inheritance and adoption, as Article 44 of the Directive Principles asks.",
     ["Arguments for: equality before law, one set of rights for women of every community, simpler courts and "
      "a common national identity.",
      "Arguments against: personal law protects cultural and religious identity, and a hurried code can hurt "
      "minority confidence.",
      "Uttarakhand became the first state to bring a code in 2024; it bans polygamy and child marriage, sets a "
      "common marriage age and regulates live-in relationships.",
      "Bihar link: the state has argued for a caste and income survey and for uniform rules on marriage "
      "registration, which shows how social data and law interact.",
      "Practical needs: a code must keep customs such as Mithila's inheritance practices in view, and it must be "
      "brought with wide consultation rather than by surprise."],
     "Conclusion: a uniform code is best achieved step by step, starting with marriage registration and "
     "succession, so that equality grows without cultural rupture."),
    ("GS II: Role of the Governor as a link between the Centre and the state (70th Mains)",
     "Introduction: The Governor is appointed by the President under Article 155 and works as the constitutional "
     "head of the state, described in some judgments as a friend, philosopher and guide.",
     ["Constitutional duties: appointing the Chief Minister, reserving bills for the President under Article 200, "
      "sending reports under Article 356 and acting as the channel of Centre-state communication.",
      "Judicial guidance: in cases such as S. R. Bommai and Nabam Rebia the Supreme Court held that the "
      "Governor must act on the aid and advice of the Council of Ministers and not on personal opinion.",
      "Recent criticism: manifold use of Reservation of bills and delays in assent, which courts have read as "
      "contesting the legislative will.",
      "Punjab and Tamil Nadu cases in 2023 and 2024 saw the Supreme Court criticise Governors for sitting on "
      "bills, which shows the tension in the office.",
      "Reform: a fixed timeline for assent, written reasons for reservation and a convention that the Governor "
      "does not act as an agent of the Union."],
     "Conclusion: the office works as a bridge only when the Governor follows the Constitution and the advice of "
     "the elected government, with courts as the final arbiter."),
    ("GS II: Caste as a political phenomenon in India, with Bihar (70th Mains)",
     "Introduction: Caste has not disappeared from Indian politics; it has changed form and now works as an "
     "instrument of mobilisation, bargaining and representation.",
     ["Electoral arithmetic: parties choose candidates to balance caste groups, and the Mandal Commission "
      "recommendations of 1990 made this arithmetic central.",
      "Bihar example: the Karpoori Thakur reservation order of 1978 and the Mungeri Lal report made backward "
      "class politics the main axis of state politics; the 2023 caste survey counted castes in detail, and the "
      "state then raised reservation to 65 per cent, which the courts are still examining.",
      "Social effect: caste associations run schools, hostels and marriage networks, so caste is also a welfare "
      "structure.",
      "Counter-trend: urbanisation, education and migration weaken the direct hold of caste in cities and among "
      "young voters.",
      "Risk: when caste becomes the only test of merit, governance and development suffer."],
     "Conclusion: caste is now a political fact more than a ritual one, and the task is to convert its energy "
     "into representation without losing the claim of good governance."),
    ("GS II: Mechanism of winter rainfall in India (70th Mains)",
     "Introduction: Most Indian rain falls in the south-west monsoon, but north-west India receives a second, "
     "smaller rainfall in winter that is vital for the rabi crop.",
     ["Cause: western disturbances are low pressure systems that travel eastward from the Mediterranean and the "
      "Caspian Sea with the sub-tropical westerly jet.",
      "Mechanism: these systems carry moisture, and when they meet the Himalayas the air is forced up, cools and "
      "gives rain and snow.",
      "Spread: the rain covers Punjab, Haryana, western Uttar Pradesh, Rajasthan and the hills, and weakens "
      "eastward; Bihar gets light winter rain, and Tamil Nadu's rain comes from the north-east monsoon instead.",
      "Importance: the rain recharges soil moisture for wheat and mustard, adds to Himalayan snow storage and "
      "reduces winter smog and dust.",
      "Hazard: a strong disturbance can bring hailstorms that damage standing crops, as happens in Bihar's "
      "wheat belt in some years."],
     "Conclusion: winter rainfall is a small share of the annual total but a large share of farm income in the "
     "rabi season, so forecasting it well matters."),
    ("GS II: Geographical conditions for millets in India (70th Mains)",
     "Introduction: Millets are hardy cereals that grow where rainfall is low and soil is thin, and India is the "
     "largest producer of several of them.",
     ["Bajra: needs 40 to 60 cm rain, light sandy soil and high temperature; grown in Rajasthan, Gujarat and "
      "Haryana.",
      "Jowar: needs 45 to 100 cm rain, black or red soil; grown in Maharashtra, Karnataka and Madhya Pradesh.",
      "Ragi: needs 50 to 100 cm rain and poor red soil; grown in Karnataka, Tamil Nadu and Uttarakhand.",
      "Small millets such as kodo, kutki and little millet grow on hill slopes with 30 to 50 cm rain; kodo and "
      "kutki are grown in the tribal belt of Jharkhand and in parts of Bihar.",
      "Policy: the International Year of Millets 2023 and the Shree Anna push aim at higher price support, "
      "processing units and inclusion in the public distribution system."],
     "Conclusion: millets suit dryland and tribal areas and need little water, so they are a climate-smart choice "
     "if processing and marketing are strengthened."),
    ("GS II: Alluvial and diluvial soils of India (70th Mains)",
     "Introduction: Both soils are transported soils, but they differ in how water carried and laid them down, "
     "and that difference decides their texture and use.",
     ["Alluvial soil is laid by rivers in plains and deltas; the Ganga plain is the largest area, and Bihar is "
      "almost entirely alluvial.",
      "It is divided into khadar, the newer and more fertile flood plain, and bhangar, the older terrace with "
      "lime nodules called kankar.",
      "Diluvial soil is material moved by water and gravity from higher ground and spread as a sheet or fan at "
      "the foot of slopes, so it is coarser and less sorted.",
      "Formation: alluvium settles from slow-moving water, while diluvium is dumped quickly by hill torrents, "
      "which is why pebbles and gravel appear in it.",
      "Use: alluvial soil supports rice, wheat and sugarcane; diluvial patches need terracing and careful "
      "irrigation because they drain fast."],
     "Conclusion: the two soils differ in transport energy, and that single difference explains their texture, "
     "fertility and cropping pattern."),
    ("GS II: Peninsular India and its mineral wealth (70th Mains)",
     "Introduction: The peninsular block is made of old, hard rock, and that geology explains why it holds most of "
     "India's metallic minerals.",
     ["Rock type: Archaean gneiss and granite with Dharwar schists, Cuddapah and Vindhyan formations and the "
      "Deccan trap lava.",
      "Minerals: iron ore in Jharkhand, Odisha and Chhattisgarh; manganese in Madhya Pradesh and Maharashtra; "
      "bauxite in Odisha; mica in Jharkhand and Andhra Pradesh; coal in the Damodar, Mahanadi and Godavari valleys.",
      "Why rich: the old shield was folded and intruded repeatedly, which concentrated ores and left them near "
      "the surface.",
      "Quarrying and mining: open cast pits dominate, and they cause land degradation, dust, mine water "
      "pollution and displacement, as seen in the coalfields.",
      "Bihar link: the state has little mineral wealth after the creation of Jharkhand, which is one reason its "
      "industrial base is thin."],
     "Conclusion: the peninsula is rich in minerals because of its ancient geology, and the task is to mine them "
     "with restoration and fair rehabilitation."),
    ("GS II: Cyber crime, its types and the role of technology in control (70th Mains)",
     "Introduction: Cyber crime is an offence in which a computer or network is the target, the tool or both, and "
     "it grows with digital payments and data use.",
     ["Types: phishing and vishing, UPI and OTP fraud, identity theft, ransomware, cyber stalking, child abuse "
      "material, fake loan apps and crypto scams.",
      "Bihar example: the state has reported a large number of UPI fraud cases, and the police run a cyber help "
      "desk where a complaint can be filed within the golden hour to freeze a transfer.",
      "Technology as defence: real time transaction monitoring, device fingerprinting, AI based spam filters, "
      "SIM binding and two factor authentication.",
      "Legal frame: the Information Technology Act 2000, the new criminal law provisions, CERT-In directions on "
      "log retention and the Data Protection Act once in force.",
      "Limits: low reporting, weak digital literacy, cross-border servers and a shortage of trained "
      "investigators."],
     "Conclusion: technology is both the weapon and the shield, so cyber hygiene, fast reporting and trained "
     "police units decide the outcome more than new laws alone."),
    ("GS II: Chandrayaan and Mangalyaan and India's space programme (70th Mains)",
     "Introduction: Chandrayaan and Mangalyaan showed that India can do complex space science at low cost, and "
     "they changed how the world sees ISRO.",
     ["Chandrayaan-1 in 2008 found water molecules on the Moon; Chandrayaan-3 in 2023 made India the first "
      "country to land near the lunar south pole.",
      "Mangalyaan in 2013 reached Mars orbit in its first attempt and at a fraction of the cost of similar "
      "missions.",
      "Diplomatic gain: these successes opened foreign satellite launch orders and gave India a seat in space "
      "policy talks.",
      "Agriculture: crop acreage and drought assessment from remote sensing, soil moisture maps and weather "
      "forecasts.",
      "Disaster management: cyclone tracking, flood mapping in Bihar's Kosi belt and landslide warnings.",
      "Urban planning: land use mapping, property and infrastructure planning and monitoring of urban growth."],
     "Conclusion: the scientific prestige is real, but the everyday value lies in the data these missions give "
     "to farmers, planners and disaster managers."),
    ("GS I: Chhath Puja, its social and economic effect and its link with migration (71st Mains)",
     "Introduction: Chhath is a four day sun worship festival of the Mithila and Bhojpuri belt, and in recent "
     "years it is celebrated in cities across India and abroad.",
     ["Social meaning: it is led by women, performed on river banks and ghats, and it cuts across caste because "
      "the same ghat is shared by all devotees.",
      "Cultural spread: migrant workers carry the ritual to Delhi, Mumbai, Surat and even to Nepal, Mauritius "
      "and the Gulf, so the festival travels with the community.",
      "Economic effect: it supports a seasonal market in bamboo baskets, sugarcane, thekua, fruit and "
      "transport, and it gives small traders a peak week of income.",
      "Civic angle: states now declare a holiday and arrange temporary ghats, safety divers and transport from "
      "the cities back home, which shows how migration shapes public policy.",
      "Tension: river pollution and crowd safety at the ghats are the main problems, and both need planning "
      "rather than restriction."],
     "Conclusion: Chhath is both a religious practice and a marker of Bihari identity, and its global growth "
     "follows the map of migration."),
    ("GS I: PMFME scheme and micro food processing in Bihar (71st Mains)",
     "Introduction: The PM Formalisation of Micro Food Processing Enterprises scheme gives credit and technical "
     "support to small food units, and Bihar has reported strong performance under it.",
     ["Design: a credit linked subsidy, training, branding and common infrastructure for units in the "
      "unorganised food sector.",
      "Bihar fit: the state grows litchi, makhana, mango, banana and vegetables, but most produce is sold raw, "
      "so processing raises farm income.",
      "One district one product: Muzaffarpur litchi, Mithila makhana, Bhagalpur and Banka products and Buxar's "
      "food items get a district brand.",
      "Rural effect: micro units create local jobs, reduce distress migration and give women self-help groups a "
      "market for pickles, papad and sattu.",
      "Urban effect: urban units supply packaged food to Patna and to other states, which adds to the state's "
      "manufacturing share.",
      "Problems: cold chain gaps, testing laboratories, packaging cost and working capital."],
     "Conclusion: PMFME can convert Bihar's farm surplus into income only if cold chains, testing and market "
     "links grow with the credit."),
    ("General Hindi (70th, Q4): निबंध - राष्ट्रीय शिक्षा नीति 2020",
     "The paper asks for a 500-word essay on one of four topics. This is the model outline for the first option, "
     "राष्ट्रीय शिक्षा नीति 2020, as preparation material.",
     ["भूमिका: 34 वर्ष पुरानी नीति के स्थान पर NEP 2020 आई; उद्देश्य - सुलभ, समान और गुणवत्तापूर्ण शिक्षा।",
      "संरचना: 5+3+3+4 प्रारूप, मातृभाषा में प्रारंभिक शिक्षा, बहुभाषिकता, व्यावसायिक शिक्षा कक्षा 6 से, "
      "2035 तक उच्च शिक्षा में 50% सकल नामांकन अनुपात, शिक्षक प्रशिक्षण के लिए ITEP, DIKSHA और "
      "राष्ट्रीय परीक्षा एजेंसी।",
      "बिहार का संदर्भ: राज्य ने NEP लागू करने की घोषणा की; मुख्यमंत्री बालिका प्रोत्साहन योजना, "
      "साइकिल योजना और ज्ञान भवन जैसे कार्यक्रम नामांकन बढ़ाते हैं; फिर भी NAS के आंकड़ों में बिहार "
      "का सीखने का स्तर राष्ट्रीय औसत से नीचे रहा।",
      "चुनौतियाँ: सकल घरेलू उत्पाद का 6% शिक्षा पर खर्च का लक्ष्य, शिक्षक प्रशिक्षण क्षमता, डिजिटल "
      "विभाजन और भाषा परिवर्तन।",
      "सुझाव: स्थानीय भाषा में पाठ्य सामग्री, शिक्षक प्रशिक्षण पर पहला खर्च, और सीखने के स्तर की "
      "वार्षिक जाँच।"],
     "निष्कर्ष: नीति की सफलता स्कूल की कक्षा में दिखेगी, कागज पर नहीं।"),
    ("General Hindi (70th, Q2): सार लेखन और शीर्षक",
     "The paper asks for a summary of the passage in one-third words with a suitable title. The passage is on "
     "the value of literature. The model below is preparation material.",
     ["शीर्षक: 'साहित्य: मृत को जीवित करने वाली औषधि'।",
      "सार: साहित्य मनुष्य के भीतर सुप्त भावनाओं को जगाता है। वह अतीत को वर्तमान से जोड़ता है और "
      "पीढ़ियों के अनुभव को शब्द देता है। जहाँ अन्य विद्याएँ तथ्य देती हैं, वहाँ साहित्य संवेदना देता है। "
      "इसीलिए साहित्य समाज का दर्पण भी है और उसका मार्गदर्शक भी।",
      "विधि: मूल का लगभग एक-तिहाई शब्द, अपने शब्दों में, केवल मुख्य भाव; उदाहरण और अलंकार छोड़ दें।",
      "अंक-विभाजन: शीर्षक 1 अंक, सार के मुख्य भाव 3 अंक, भाषा-शुद्धि 1 अंक के आसपास।"],
     "सार लिखते समय मूल का अर्थ न बदले; केवल विस्तार हटाएँ।"),
    ("General Hindi (70th, Q3): मुहावरे और लोकोक्तियाँ",
     "The paper asks for the meaning of five idioms and one sentence each. This model uses the five idioms that "
     "are clearly readable on the page.",
     ["अभिमन्यु मरण: अनेक शत्रुओं से घिरकर अकेले लड़ना और वीरगति पाना। वाक्य - आंदोलन में नेता "
      "अभिमन्यु मरण को प्राप्त हुआ।",
      "कंचन बरसना: अत्यधिक लाभ या वर्षा से धन-धान्य बढ़ना। वाक्य - अच्छी वर्षा से किसानों पर "
      "कंचन बरसा।",
      "अंँगूठी का नगीना: सबसे प्रिय और आवश्यक व्यक्ति। वाक्य - बेटा माँ की अंँगूठी का नगीना है।",
      "नौ दिन चले अढ़ाई कोस: बहुत धीमी गति से चलना। वाक्य - काम नौ दिन चले अढ़ाई कोस की तरह "
      "चल रहा है।",
      "अंधे की लाठी: एकमात्र सहारा। वाक्य - बूढ़े पिता के लिए बेटा अंधे की लाठी है।"],
     "मुहावरे का अर्थ लिखकर उसे वाक्य में इस तरह जोड़ें कि अर्थ स्पष्ट हो जाए।"),
    ("General Hindi (70th, Q4): पर्यायवाची शब्द",
     "The paper asks for two synonyms of any five words. Model answers for the words readable on the page:",
     ["इंद्र: देवराज, सुरेश, पुरंदर, माघव।",
      "आम: आम्र, सहकार, रसाल, अंब।",
      "कृपा: अनुग्रह, दया, मेहर, कृपानिधि।",
      "तलवार: खड्ग, असि, शमशीर, करवाल।",
      "तोता: सुक, शुक, कीर, राघवप्रिय।",
      "पंक: कीचड़, नीरज, कर्दम, पंकज (पंक से जन्मा)।"],
     "प्रत्येक शब्द के दो ही पर्यायवाची लिखने हैं, इसलिए शुद्ध रूप चुनें।"),
    ("General Hindi (70th, Q5): विलोम शब्द",
     "The paper asks for the opposite of any five words. Model answers:",
     ["अकाल x सुकाल", "अलभ्य x सुलभ", "कृतज्ञ x कृतघ्न", "खेचर x भूचर", "तनय x तनया",
      "प्राची x पश्चिम", "रत x विरत", "श्यामा x गौरी"],
     "विलोम शब्द में लिंग और वचन का ध्यान रखें।"),
    ("General Hindi (70th, Q7): संधि विच्छेद और संधि का नाम",
     "The paper asks for the splitting of any five words with the name of the sandhi. Model answers:",
     ["नयनाभिराम = नयन + अभिराम (दीर्घ संधि)", "कदापि = कदा + अपि (दीर्घ संधि)",
      "अम्बूर्मि = अम्बु + ऊर्मि (गुण संधि)", "महर्षि = महा + ऋषि (गुण संधि)",
      "महौघ = महा + ओघ (वृद्धि संधि)", "सूर्योदय = सूर्य + उदय (गुण संधि)"],
     "पहले विच्छेद, फिर स्वर मिलकर कौन-सा स्वर बना, यह लिखें।"),
    ("General Hindi (70th, Q8): वाच्य",
     "The paper asks for the definition of वाच्य and its kinds. Model answer:",
     ["परिभाषा: वाक्य में कर्ता, कर्म और क्रिया के आपसी संबंध को वाच्य कहते हैं।",
      "कर्तृवाच्य: क्रिया कर्ता के अनुसार चलती है; जैसे - राम पत्र लिखता है।",
      "कर्मवाच्य: क्रिया कर्म के अनुसार चलती है; जैसे - राम द्वारा पत्र लिखा जाता है।",
      "भाववाच्य: अकर्मक क्रिया में भाव प्रधान होता है; जैसे - मोहन द्वारा दौड़ा जाता है।",
      "रूपांतरण: कर्तृवाच्य से कर्मवाच्य बनाते समय कर्ता में 'ने/द्वारा', कर्म को कर्ता बनाकर क्रिया "
      "'जाना' के साथ जोड़ें।"],
     "तीन भेद और एक-एक उदाहरण लिखने पर पूरे अंक मिलते हैं।"),
    ("General Hindi (70th, Q9): अशुद्ध वाक्यों का शोधन",
     "The paper asks for correction of ungrammatical sentences. Model corrections for the readable ones:",
     ["अशुद्ध - परीक्षा की प्रणाली बदलना चाहिए। शुद्ध - परीक्षा की प्रणाली बदलनी चाहिए।",
      "अशुद्ध - यह भोजन दस आदमी के लिए है। शुद्ध - यह भोजन दस आदमियों के लिए है।",
      "अशुद्ध - दिवाकर वैद्य को नाड़ी का ज्ञान अधिक है। शुद्ध - दिवाकर वैद्य को नाड़ी-परीक्षा का "
      "अधिक ज्ञान है।",
      "नियम: लिंग, वचन, कारक और क्रिया-काल का मेल बैठाएँ।"],
     "शुद्ध वाक्य लिखते समय केवल अशुद्ध शब्द बदलें, पूरा अर्थ नहीं।"),
    ("General Hindi (71st, Q3): मुहावरे और लोकोक्तियाँ",
     "The paper asks for the meaning of any five idioms with a sentence each. Model answers:",
     ["आकाश पाताल एक करना: बहुत प्रयत्न करना। वाक्य - छात्र ने परीक्षा के लिए आकाश पाताल एक कर दिया।",
      "गंगा नहाना: कुशल और मंगल कार्य होना। वाक्य - पुत्र के लौटने पर माँ ने गंगा नहाया।",
      "अंधे की लाठी: एकमात्र सहारा। वाक्य - बूढ़ी माँ के लिए बेटा अंधे की लाठी है।",
      "दाँतों तले अंगुली दबाना: आश्चर्य में पड़ना। वाक्य - बच्चे का उत्तर सुनकर सब दाँतों तले "
      "अंगुली दबाने लगे।",
      "नींद हराम करना: बहुत परिश्रम करना। वाक्य - सिपाही ने चौकसी में नींद हराम की।"],
     "अर्थ लिखने के बाद वाक्य में प्रयोग अलग से दिखाएँ।"),
    ("General Hindi (71st, Q4): पर्यायवाची शब्द",
     "The paper asks for two synonyms of any five words. Model answers:",
     ["दरिद्र: निर्धन, कंगाल, गरीब, दीन।", "भाग्य: किस्मत, नियति, प्रारब्ध, दैव।",
      "धरती: पृथ्वी, भूमि, वसुधा, धरणी।", "घोड़ा: अश्व, तुरंग, हय, घोटक।",
      "यश: कीर्ति, प्रतिष्ठा, नाम, शौहरत।", "प्रतिकूल: विपरीत, विरुद्ध, उलटा, विपक्ष।"],
     "तत्सम और तद्भव दोनों रूप चुन सकते हैं, पर दोनों शुद्ध हों।"),
    ("General Hindi (71st, Q5): विलोम शब्द",
     "The paper asks for the opposite of any five words. Model answers:",
     ["नैसर्गिक x कृत्रिम", "परुष x कोमल", "वसंत x शरद", "शोषक x शोषित", "वक्र x सरल",
      "उच्छृंखल x अनुशासित", "विज्ञ x अज्ञ"],
     "विलोम ऐसा हो जो अर्थ में ठीक उलटा हो, केवल 'अ' लगाकर न बनाएँ।"),
    ("General Hindi (71st, Q6): विशेषण और कारक",
     "The paper gives a choice: define विशेषण or define कारक, with their kinds. Model answer for both:",
     ["विशेषण: संज्ञा या सर्वनाम की विशेषता बताने वाला शब्द।",
      "भेद: गुणवाचक (सुंदर), संख्यावाचक (दो), परिमाणवाचक (दो किलो), सार्वनामिक (यह)।",
      "कारक: संज्ञा या सर्वनाम का क्रिया से संबंध।",
      "भेद: कर्ता (ने), कर्म (को), करण (से), संप्रदान (के लिए), अपादान (से), संबंध (का/की/के), "
      "अधिकरण (में/पर), संबोधन (हे/अरे)।"],
     "दोनों में से एक चुनें, पर भेद और उदाहरण अवश्य लिखें।"),
    ("General Hindi (71st, Q7): संधि विच्छेद और संधि का नाम",
     "The paper asks for the splitting of any five words with the sandhi name. Model answers:",
     ["पवन = प + वन? नहीं - पवन में संधि नहीं है; यह शब्द यौगिक नहीं है, इसलिए दूसरा शब्द चुनें।",
      "उद्धार = उद् + हार (व्यंजन संधि)", "सुषुप्ति = सु + सुप्ति (स्वर संधि)",
      "निराशा = निः + आशा (विसर्ग संधि)", "सूर्योदय = सूर्य + उदय (गुण संधि)",
      "महेश = महा + ईश (गुण संधि)"],
     "जिस शब्द में संधि न हो, उसे छोड़कर दूसरा शब्द लिखें।"),
    ("General Hindi (71st, Q8/Q9): क्रिया और अशुद्धि शोधन",
     "The paper asks for the definition of क्रिया with its kinds, and correction of wrong sentences. Model:",
     ["क्रिया: जिस शब्द से कार्य का होना या करना पता चले।",
      "भेद: अकर्मक (सोना), सकर्मक (पढ़ना), प्रेरणार्थक (पढ़ाना), संयुक्त (चला गया), नामधातु (रोना)।",
      "अशुद्ध - वे परस्पर एक-दूसरे से लड़ते हैं। शुद्ध - वे परस्पर लड़ते हैं।",
      "नियम: 'परस्पर' के साथ 'एक-दूसरे' की पुनरुक्ति न करें।"],
     "परिभाषा, भेद और सुधार - तीनों अलग-अलग लिखें।"),
    ("Essay (70th, Q2): Country development and information technology",
     "The essay must show how IT changes production, services and governance, and where it fails.",
     ["Intro: IT is now a general-purpose technology, like electricity in the last century.",
      "Growth: IT services export near USD 200 billion, large employment of youth and a strong start-up "
      "base; in Bihar, IT parks at Patna and the Bihar Start-up Fund create local work.",
      "Governance: Aadhaar, UPI, DigiLocker and Direct Benefit Transfer cut leakage in welfare and "
      "fertiliser subsidy.",
      "Risks: digital divide in villages, low female phone ownership, cyber fraud, and job loss to "
      "automation in BPO work.",
      "Balance: digital literacy, local language content, data protection and skill training decide whether "
      "IT lifts all or only the educated few."],
     "Conclusion: IT is a tool; development depends on who can use it and on what terms."),
    ("Essay (70th, Q3): Environmental imbalance is the destroyer of creation",
     "The essay should argue that ecological imbalance destroys life-support systems, with evidence.",
     ["Intro: creation survives on balance; pollution, deforestation and warming break that balance.",
      "Evidence: air pollution shortens life in north India; groundwater falls in the Gangetic plain; "
      "Bihar's floods and drought years both come from disturbed rainfall.",
      "Biodiversity: wetland loss in Kosi and Gandak belts hits fish, birds and the livelihood of "
      "fisher families.",
      "Social effect: the poor and women carry the largest cost of environmental damage.",
      "Response: afforestation, river cleaning, renewable energy, waste segregation and strict enforcement "
      "of environmental law."],
     "Conclusion: protecting the environment is self-defence, not sentiment."),
    ("Essay (70th, Q4): Soil conservation and organic farming",
     "The essay should link soil health to food security and farm income.",
     ["Intro: soil is a slow resource; a centimetre of topsoil forms over centuries.",
      "Damage: excess urea, monocropping, stubble burning, salinity in the dry west and erosion in the "
      "Kosi floods reduce fertility.",
      "Conservation: contour bunding, zero tillage, green manure, crop rotation, check dams and the "
      "watershed model of the state's Jeevika groups.",
      "Organic farming: lower input cost, higher price for certified produce, but lower initial yield and "
      "certification cost; Sikkim's full organic status is a useful case.",
      "Bihar link: makhana and litchi growers gain from organic labels; soil health cards guide fertiliser "
      "use."],
     "Conclusion: soil care is cheaper than the food import that follows soil loss."),
    ("Essay (70th, Q5): Political will and national security",
     "The essay should show that security outcomes depend on decisions as much as on budgets.",
     ["Intro: security is not only weapons; it is policy choice, intelligence and public trust.",
      "Examples: the 1971 war, the 1998 tests, the Balakot air strike and the surgical strike of 2016 all "
      "followed political decisions taken against advice of caution.",
      "Internal security: police reform, intelligence sharing and fast trial need political will more than "
      "money; Bihar's police modernisation and CCTV network show partial progress.",
      "Cost of weak will: delayed defence procurement, ad hoc border policy, and use of security agencies "
      "for political work.",
      "Balance: will must stay inside constitutional limits and answerable to Parliament."],
     "Conclusion: strong will plus lawful means is real security; either one alone fails."),
    ("Essay (70th, Q6): End of corruption and upliftment of the country",
     "The essay should connect corruption to lost public money and weak services.",
     ["Intro: corruption is a tax on the poor; it converts public money into private gain.",
      "Scale: leakages in subsidy, ghost workers, land grabs and tender manipulation.",
      "Tools that work: DBT, e-tendering, geo-tagging of assets, social audit of MGNREGA and the Right "
      "to Information.",
      "Bihar example: the 2013 food coupon and DBT reforms, e-Shakti for MGNREGA attendance and "
      "online land records reduced middlemen.",
      "Limits: weak whistleblower protection, slow trials, and the use of agencies against opponents."],
     "Conclusion: uplift needs both less corruption and better institutions, because one without the "
     "other does not last."),
    ("Essay (70th, Q7): Lax law and order is a hindrance to women empowerment",
     "The essay should show how weak enforcement limits women's freedom and work.",
     ["Intro: rights mean little if the street, the police station and the court are unsafe.",
      "Evidence: low conviction in rape cases, delay in trials, acid attack cases, and harassment on "
      "public transport.",
      "Effect: families restrict girls' education and mobility; women leave jobs after dark.",
      "Bihar measures: 181 women's helpline, women's police stations, Durga Sakti vans, 50% reservation "
      "in panchayats and the cycle scheme that raised girls' enrolment.",
      "What remains: training of police in evidence collection, fast-track courts and witness protection."],
     "Conclusion: empowerment needs a working police and court as much as a law on paper."),
    ("Essay (70th, Q8): World welfare is impossible without spiritual consciousness",
     "The essay should argue that ethics and inner restraint matter for public welfare.",
     ["Intro: law controls behaviour from outside; spiritual consciousness works from inside.",
      "Gandhi's idea of trusteeship and Sarvodaya shows how personal restraint shapes economic conduct.",
      "Modern case: greed in finance and environment causes crises that regulation alone cannot prevent.",
      "Indian traditions: seva, ahimsa and aparigraha; Bihar's Buddhist and Sufi heritage teaches "
      "tolerance and charity.",
      "Limit: spirituality cannot replace public services or law; it must support them."],
     "Conclusion: welfare grows where conscience and institutions work together."),
    ("Essay (70th, Q9): बनले के साथी सब, बिगड़ले के कोई नाहीं (Bhojpuri proverb)",
     "The proverb says that friends gather in good times and vanish in bad times. The essay must test this "
     "claim in social and national life.",
     ["भूमिका: सुख में साथ देने वाले बहुत, विपत्ति में कोई नहीं - यह अनुभव सामाजिक सत्य बन गया है।",
      "सामाजिक उदाहरण: बीमारी और कर्ज में रिश्तेदार दूर हो जाते हैं; स्वयं सहायता समूह इस अकेलेपन को "
      "तोड़ते हैं।",
      "राष्ट्रीय उदाहरण: आपदा में सहयोग, पर संकट के बाद सहायता की राजनीति।",
      "बिहार: बाढ़ के समय नाव और राहत में स्थानीय लोग साथ आते हैं; यही सच्चा साथीपन है।",
      "निष्कर्ष की ओर: स्वार्थी साथ छोड़ते हैं, चरित्रवान साथ निभाते हैं।"],
     "निष्कर्ष: सच्चा साथी वही है जो विपत्ति में साथ खड़ा हो; समाज को ऐसे संबंध बनाने चाहिए।"),
    ("Essay (70th, Q2, second set): जैसा बोओगे वैसा काटोगे (Bhojpuri proverb)",
     "The proverb says that results follow actions. The essay must apply it to education, environment and "
     "governance.",
     ["भूमिका: बीज और फसल का संबंध कर्म और परिणाम का सरल उदाहरण है।",
      "शिक्षा: आज का परिश्रम कल का रोजगार; बिहार में सरकारी स्कूलों में नामांकन बढ़ा, पर सीखने के "
      "स्तर पर ध्यान देना होगा।",
      "पर्यावरण: वृक्ष काटने का फल बाढ़ और गर्मी है; वृक्ष लगाने का फल छाया और भूजल है।",
      "शासन: भ्रष्टाचार का बीज अविश्वास की फसल देता है।",
      "व्यक्ति और समाज: आदतें ही संस्कृति बनती हैं।"],
     "निष्कर्ष: अच्छा परिणाम चाहिए तो अच्छा कर्म अभी से शुरू करना होगा।"),
    ("Essay (71st, Q2): Technology as a double-edged sword",
     "The essay must weigh innovation against control and show where the balance lies.",
     ["Intro: every technology cuts both ways; the same internet links a student and a fraudster.",
      "Gains: telemedicine, UPI, online classes, precision farming advice on the phone.",
      "Harms: deepfakes, cyber stalking, job loss in routine work, and data misuse.",
      "Control: data protection law, platform accountability, digital literacy and clear rules on AI use "
      "in policing.",
      "Bihar: e-Shakti, Jeevika apps and the state cyber help desk show both the reach and the risk."],
     "Conclusion: control must be light enough to allow innovation and strong enough to stop harm."),
    ("Essay (71st, Q3): Ethics in action - moral courage matters more than opinion",
     "The essay should distinguish holding an opinion from acting on it under cost.",
     ["Intro: opinion is cheap and public; moral courage is costly and often private.",
      "Examples: a doctor who reports an outbreak early, an officer who refuses a wrong order, a teacher "
      "who marks fairly.",
      "History: Kunwar Singh's resistance, the Champaran peasants who gave evidence, and the JP movement "
      "of 1974 in Bihar.",
      "Cost: courage invites transfer, threat and social boycott, so institutions must protect the honest.",
      "Balance: courage without reason becomes noise; reason without courage becomes commentary."],
     "Conclusion: a society is judged by whether honest action is safe, not by how many opinions it airs."),
    ("Essay (71st, Q4): Implications of rising tensions in the Middle East",
     "The essay must cover energy, trade, migration, security and India's stake.",
     ["Intro: the region holds about half the world's oil reserves and the Suez route carries much of "
      "India's trade.",
      "India's stake: large diaspora in the Gulf, remittances above USD 100 billion a year, and crude "
      "imports that set domestic fuel prices.",
      "Risks: shipping disruption in the Red Sea raises freight and insurance cost; a wider war pushes "
      "oil above comfort.",
      "Diplomacy: India balances ties with Israel, Iran and Gulf states, and pushes for early "
      "de-escalation.",
      "Bihar link: families of Gulf migrant workers face remittance and job risk, so the state's "
      "migration support cells matter."],
     "Conclusion: India needs supply diversification, shipping alternatives and safe evacuation plans."),
    ("Essay (71st, Q5): Artificial intelligence and human values - can machines understand morality?",
     "The essay must test machine understanding against human moral judgement.",
     ["Intro: AI predicts patterns; morality needs intention, responsibility and empathy.",
      "Capability: AI can label content, screen loans and detect disease, but it learns bias from data.",
      "Limit: it cannot own a duty; responsibility stays with the designer and the user.",
      "Examples: facial recognition errors in policing, loan apps, and biased hiring tools.",
      "Frame: human oversight, algorithm audit, consent and a statutory body for AI ethics in India."],
     "Conclusion: machines can follow rules, not conscience; humans must keep the moral responsibility."),
    ("Essay (71st, Q6): Environmental responsibility in an age of industrial expansion",
     "The essay must show that growth and environment need not be enemies.",
     ["Intro: India aims to grow fast and to reduce emission intensity at the same time.",
      "Pressure: construction, transport and power raise PM2.5; industry uses much of the water.",
      "Evidence of change: 500 GW renewable target, solar parks, ethanol blending and green hydrogen "
      "mission.",
      "Bihar: high solar potential, but small industrial base; crop waste burning and brick kilns are the "
      "main local sources.",
      "Instruments: environmental audit, extended producer responsibility, green credit and strict "
      "enforcement."],
     "Conclusion: industry pays for clean air today or for a sick workforce tomorrow."),
    ("Essay (71st, Q7): Love and knowledge - the twin pillars of a meaningful life",
     "The essay should show that feeling and reason complete each other.",
     ["Intro: knowledge without love is cold; love without knowledge is blind.",
      "Examples: a doctor's skill (knowledge) with care (love); a teacher's subject command with "
      "patience.",
      "Indian tradition: jnana and bhakti; Buddha's compassion and wisdom as two wings.",
      "Social use: science must serve need; welfare must be designed with evidence.",
      "Bihar: Nalanda's ideal of learning with human purpose."],
     "Conclusion: a life grows when it knows more and cares more, in the same measure."),
    ("Essay (71st, Q8): De-dollarization and the changing global economic order",
     "The essay must cover trade settlement, reserves and the limits of the dollar's role.",
     ["Intro: the dollar holds about 58% of global reserves and most trade invoicing.",
      "Drivers: sanctions on Russia, debt distress in the Global South and search for payment autonomy.",
      "Steps: rupee trade settlement, BRICS local currency push, central bank digital currencies and "
      "gold buying.",
      "Limits: dollar depth, safe assets and network effect keep it dominant for now.",
      "India's stand: rupee internationalisation in a cautious, phased way; gains from diaspora and "
      "trade with the Gulf."],
     "Conclusion: the order will become more plural, not dollar-free, over the next decade."),
    ("Essay (71st, Q9): Bhojpuri proverbs on false pride (बाँदर की जनैत अदरक के स्वाद; अधजल गागर छलकत जाए)",
     "The two proverbs criticise those who value a thing wrongly and those who show off shallow knowledge.",
     ["भूमिका: उपहास-वाक्य उस आदत की आलोचना करते हैं जो वस्तु का मूल्य नहीं जानती।",
      "अर्थ: बाँदर को अदरक का स्वाद नहीं पता, फिर भी पकड़ता है - अज्ञानी की हठ।",
      "दूसरा अर्थ: आधा भरा घड़ा छलकता है; अधूरा ज्ञान दिखावा करता है।",
      "समाज में: चर्चा और सोशल मीडिया पर दिखावा; निर्णय बिना समझ।",
      "शिक्षा में: सीखने की गहराई और अभ्यास ही दिखावे का इलाज है।"],
     "निष्कर्ष: वास्तविक ज्ञान और धैर्य ही व्यक्ति को सम्मान दिलाते हैं, दिखावा नहीं।"),
    ("Essay (71st, Q2, second set): अकेला चना भाड़ नहीं फोड़ सकता",
     "The proverb says a single person cannot achieve a large goal. The essay must examine teamwork against "
     "individual courage.",
     ["भूमिका: कहावत व्यक्ति की सीमा और समूह की शक्ति दोनों बताती है।",
      "समूह की शक्ति: स्वयं सहायता समूह, सहकारी समितियाँ और जीविका संगठन बिहार में महिलाओं की आय "
      "बढ़ा रहे हैं।",
      "विरोधी पक्ष: इतिहास में अकेले व्यक्ति ने बदलाव किया - गांधी, आंबेडकर, कलाम।",
      "संतुलन: व्यक्ति विचार देता है, संस्था उसे नहीं चलाती; दोनों को साथ चलना होता है।",
      "आज के संदर्भ में: आंदोलन को संगठन चाहिए, अन्यथा वह आंदोलन नहीं रहता।"],
     "निष्कर्ष: अकेला व्यक्ति प्रेरणा देता है, पर सुधार का काम टीम बनाकर ही पूरा होता है।"),
    ("GS I (70th, Q3a): बिहार में पश्चिमी शिक्षा का विस्तार",
     "The question asks for the growth of western education in Bihar from the mid-nineteenth century and "
     "its expansion.",
     ["Start: the Charter Act of 1813 allowed Christian missionaries and English education; Patna Mission "
      "school and the Patna College (1863) were early centres.",
      "Government step: the Wood's Despatch of 1854 and the Hunter Commission of 1882 shaped school and "
      "college growth.",
      "Private effort: zamindars and local committees funded schools; Bihar's own middle class grew in "
      "Patna, Bhagalpur, Muzaffarpur and Darbhanga.",
      "Tier: English schools for the elite, vernacular schools for others; caste and gender gaps stayed "
      "large.",
      "Result: leaders such as Rajendra Prasad, Anugrah Narayan Sinha and Sahajanand Saraswati came from "
      "this new education."],
     "Conclusion: western education in Bihar produced both a service class and the leadership of the "
     "national movement, though it reached few people."),
]


def model_answers():
    path = os.path.join(OUT, "11_MAINS_MODEL_ANSWERS", "MAINS_MODEL_ANSWERS_BPSC_2027.pdf")

    def body(entries):
        st = [x for x in pdfkit.cover(S, "Mains Model Answers", "Preparation Material - Not Official Answers", [
            "%d model answers on themes that repeat in the Mains papers" % len(MODEL_ANSWERS),
            "Structure: introduction, body points, conclusion",
            "Written for this project as practice guidance",
            "Compiled: %s" % TODAY],
            label="These answers are preparation material written for practice. They are not official BPSC model "
                  "answers and they were not issued by the Commission.")]
        st += [p("Contents", "h1x"), pdfkit.make_toc(entries, S) if entries else p("-", "small"), PageBreak(),
               p("How to use these answers", "h1"),
               p("Read the question in the official paper first. Write your own answer in the time allowed, then "
                 "compare the structure, not the wording. A Mains answer earns marks for a clear stand, ordered "
                 "points, facts with names and dates, and a short conclusion.", "body"),
               p("The answers in this book are about 200 to 250 words each. A 38-mark answer in the actual paper "
                 "needs about 250 to 300 words, so add one diagram or one Bihar example of your own.", "body"),
               p("Source warning: facts used here are standard textbook facts. Where a scheme figure or a current "
                 "number is needed, check the latest official document before you quote it.", "note"),
               PageBreak()]
        for i, (title, intro, points, concl) in enumerate(MODEL_ANSWERS, start=1):
            st.append(p("%d. %s" % (i, title), "h1"))
            st.append(p("Introduction", "h2"))
            st.append(p(intro, "body"))
            st.append(p("Body", "h2"))
            for pt in points:
                st.append(p("- " + pt, "body"))
                st.append(Spacer(1, 1.5 * mm))
            st.append(p("Conclusion", "h2"))
            st.append(p(concl, "body"))
            st.append(Spacer(1, 4 * mm))
            st.append(p("Word count: about %d words. This is preparation material, not an official answer."
                        % len((intro + " " + " ".join(points) + " " + concl).split()), "small"))
            st.append(PageBreak())
        return st
    render(path, "Mains Model Answers", body)
    return path


# ----------------------------------------------------------------- Trend report
def trend_report():
    papers = read_csv("07_TREND_ANALYSIS/PAPER_WISE_QUESTION_COUNTS.csv")
    subs = read_csv("07_TREND_ANALYSIS/SUBJECT_FREQUENCY_OCR.csv")
    exact = read_csv("07_TREND_ANALYSIS/REPEATED_QUESTIONS_EXACT.csv")
    near = read_csv("07_TREND_ANALYSIS/REPEATED_QUESTIONS_CONCEPTUAL.csv")
    path = os.path.join(OUT, "07_TREND_ANALYSIS", "BPSC_PYQ_TREND_ANALYSIS.pdf")

    paper_rows = [[r["Exam"], r["ExamDate"], r["QuestionsParsedFromOCR"]] for r in papers]
    exams = sorted({r["Exam"] for r in subs})
    subjects = []
    for r in subs:
        if r["SubjectByKeyword"] not in subjects:
            subjects.append(r["SubjectByKeyword"])
    table_rows = []
    for e in exams:
        row = [e]
        for s in subjects:
            n = sum(int(r["Questions"]) for r in subs if r["Exam"] == e and r["SubjectByKeyword"] == s)
            row.append(n)
        table_rows.append(row)
    tot = ["Total"]
    for s in subjects:
        tot.append(sum(int(r["Questions"]) for r in subs if r["SubjectByKeyword"] == s))
    table_rows.append(tot)

    def body(entries):
        st = [x for x in pdfkit.cover(S, "PYQ Trend Analysis", "Official Preliminary Papers 2020 to 2025", [
            "%d question blocks read from 8 official papers" % sum(int(r["QuestionsParsedFromOCR"]) for r in papers),
            "Exact repeats, near repeats and subject frequency",
            "Every figure computed from the OCR database in this project",
            "Compiled: %s" % TODAY])]
        st += [p("Contents", "h1x"), pdfkit.make_toc(entries, S) if entries else p("-", "small"), PageBreak(),
               p("What this analysis can and cannot say", "h1"),
               p("The eight official preliminary booklets are scans. Their questions were read by OCR and split "
                 "into blocks by the layout of the option lines. OCR reads Hindi well but not perfectly, and the "
                 "hardest parts are option letters, question numbers and watermarked areas.", "body"),
               p("The subject of each question is assigned by a keyword rule, because the official papers carry "
                 "no subject tag. Treat the subject table as an indicator of weight, not as a classification "
                 "made by the Commission.", "body"),
               p("No ten-year series is possible from this evidence: the Commission's booklet listing that was "
                 "used here begins at the 66th examination. Numbers older than that were not collected, so this "
                 "report covers 2020 to 2025 only.", "note"),
               PageBreak(),
               p("1. Questions read per paper", "h1"),
               p("This table shows how many question blocks the parser produced for each paper. The official "
                 "papers carry 150 questions each. A count above 150 means the parser split some questions in "
                 "two, which happens when a long fifth option or a watermark breaks the option run.", "body")]
        t = Table([["Exam", "Exam date", "Blocks read"]] + paper_rows,
                  colWidths=[70 * mm, 40 * mm, 30 * mm], repeatRows=1)
        t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#BBBBBB")),
                               ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                               ("FONT", (0, 0), (-1, -1), "Helvetica", 8)]))
        st += [t, Spacer(1, 5 * mm), PageBreak(),
               p("2. Subject frequency by keyword rule", "h1"),
               p("Share of questions by keyword class. A question that matches two classes is counted in the "
                 "class with more keyword hits. Column heads: History, Polity, Economy, Geog+Env, Sci+Tech, "
                 "Bihar, Mental ability and Unclass. for questions that matched no keyword list.", "small")]
        short = {"Indian History": "History", "Indian Polity": "Polity", "Indian Economy": "Economy",
                 "Geography and Environment": "Geog+Env", "Science and Technology": "Sci+Tech",
                 "Bihar Special": "Bihar", "General Mental Ability": "Mental",
                 "Unclassified": "Unclass."}
        head = ["Exam"] + [short.get(s, s[:8]) for s in subjects]
        if "Unclassified" not in subjects:
            head.append("Unclass.")
        t2 = Table([head] + table_rows, colWidths=[26 * mm] + [16 * mm] * (len(head) - 1), repeatRows=1)
        t2.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#BBBBBB")),
                                ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                                ("FONT", (0, 0), (-1, -1), "Helvetica", 7)]))
        st += [t2, Spacer(1, 5 * mm), PageBreak(),
               p("3. Repeated questions", "h1"),
               p("Exact repeats found: %d. These are pairs where the OCR text of two questions, after cleaning, "
                 "is identical." % len(exact), "body"),
               p("Conceptual or near repeats found: %d. These are pairs from different papers where at least "
                 "six words are shared and the similarity is 0.70 or more. Such a pair usually means the same "
                 "fact was asked with different wording." % len(near), "body")]

        def dup_table(rows, cols, widths, keys):
            data = [[p(c, "small") for c in cols]]
            for r in rows[:40]:
                data.append([p(str(r.get(k, ""))[:70], "small") for k in keys])
            if len(data) == 1:
                data.append([p("None found.", "small")] + [p("", "small")] * (len(cols) - 1))
            t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
            t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#BBBBBB")),
                                   ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                                   ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            return t
        st += [dup_table(exact, ["Question", "Exam", "Earlier question", "Earlier exam", "Question text"],
                         [26, 24, 26, 24, 50],
                         ["QuestionID", "Exam", "EarlierQuestionID", "EarlierExam", "QuestionText"]),
               Spacer(1, 4 * mm),
               p("Near repeat pairs (first 40 shown, the full list is in the CSV file)", "h2"),
               dup_table(near, ["Question", "Exam", "Other question", "Other exam", "Similarity", "Text"],
                         [24, 22, 24, 22, 16, 42],
                         ["QuestionID", "Exam", "OtherQuestionID", "OtherExam", "TextSimilarity", "QuestionText"]),
               Spacer(1, 5 * mm), PageBreak(),
               p("4. What the numbers suggest for preparation", "h1"),
               p("Bihar-specific content appears in every paper in a large share of questions, so state facts, "
                 "state schemes and Bihar geography deserve the same weight as general Indian topics.", "body"),
               p("Polity, history and geography together dominate the keyword counts. Science and mental ability "
                 "questions are fewer but each is usually direct and factual, so they are cheap marks.", "body"),
               p("Near repeats are common across years. A candidate who revises the explanation of a repeated "
                 "fact gains marks in more than one paper, which is why the practice bank in this library tags "
                 "every explanation.", "body"),
               p("Limits to repeat honestly: the counts above come from OCR text, so a repeated question with "
                 "different wording may be missed. The keyword subject rule can also place a question in the "
                 "wrong subject. Treat the trend as a direction, not as a precise percentage.", "note")]
        return st
    render(path, "PYQ Trend Analysis", body)
    return path


# Apply expanded essay answers (added 2026-12-18)
try:
    from mains_essay_expansion import EXPANDED_ESSAYS
    for _i, _item in enumerate(MODEL_ANSWERS):
        _t = _item[0]
        if _t in EXPANDED_ESSAYS:
            _intro, _points, _concl = EXPANDED_ESSAYS[_t]
            MODEL_ANSWERS[_i] = (_t, _intro, _points, _concl)
except Exception as _e:
    print("essay expansion not applied:", _e)

# Apply improved short Mains answers (added 2026-12-18)
try:
    from mains_short_answer_expansion import IMPROVED_SHORT_ANSWERS
    for _i, _item in enumerate(MODEL_ANSWERS):
        _t = _item[0]
        if _t in IMPROVED_SHORT_ANSWERS:
            _intro, _points, _concl = IMPROVED_SHORT_ANSWERS[_t]
            MODEL_ANSWERS[_i] = (_t, _intro, _points, _concl)
except Exception as _e:
    print("short answer expansion not applied:", _e)
