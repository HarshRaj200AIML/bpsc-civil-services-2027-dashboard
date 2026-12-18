"""Render BPSC papers to column images for OCR using clip rectangles."""
import json
import os
import pymupdf

OUT = "C:/Users/harsh/AppData/Local/Temp/ocr"
PROJ = "C:/Users/harsh/.config/freebuff-desktop/local-projects/920b05e6-d732-4c51-beaf-f55ea6c19f22/BPSC_CIVIL_SERVICES_2027_COMPLETE"

DOCS = [
    ("66th_CCE_Prelims_GS", "03_VERIFIED_PRELIMS_PYQ/66th_CCE_Prelims_GS.pdf"),
    ("67th_CCE_Prelims_GS", "03_VERIFIED_PRELIMS_PYQ/67th_CCE_Prelims_GS.pdf"),
    ("67th_CCE_Prelims_RE_EXAM_GS", "03_VERIFIED_PRELIMS_PYQ/67th_CCE_Prelims_RE-EXAM_GS.pdf"),
    ("68th_CCE_Prelims_GS", "03_VERIFIED_PRELIMS_PYQ/68th_CCE_Prelims_GS.pdf"),
    ("69th_CCE_Prelims_GS", "03_VERIFIED_PRELIMS_PYQ/69th_CCE_Prelims_GS.pdf"),
    ("70th_CCE_Prelims_13_12_2024_GS", "03_VERIFIED_PRELIMS_PYQ/70th_CCE_Prelims_13-12-2024_GS.pdf"),
    ("70th_CCE_Prelims_04_01_2025_GS", "03_VERIFIED_PRELIMS_PYQ/70th_CCE_Prelims_04-01-2025_GS.pdf"),
    ("71st_CCE_Prelims_GS", "03_VERIFIED_PRELIMS_PYQ/71st_CCE_Prelims_GS.pdf"),
    ("70th_Mains_GS1", "10_MAINS_QUESTION_BANK/papers/70th_Mains_GS1.pdf"),
    ("70th_Mains_GS2", "10_MAINS_QUESTION_BANK/papers/70th_Mains_GS2.pdf"),
    ("70th_Mains_Essay", "10_MAINS_QUESTION_BANK/papers/70th_Mains_Essay.pdf"),
    ("70th_Mains_General_Hindi", "10_MAINS_QUESTION_BANK/papers/70th_Mains_General_Hindi.pdf"),
    ("71st_Mains_GS1", "10_MAINS_QUESTION_BANK/papers/71st_Mains_GS1.pdf"),
    ("71st_Mains_GS2", "10_MAINS_QUESTION_BANK/papers/71st_Mains_GS2.pdf"),
    ("71st_Mains_Essay", "10_MAINS_QUESTION_BANK/papers/71st_Mains_Essay.pdf"),
    ("71st_Mains_General_Hindi", "10_MAINS_QUESTION_BANK/papers/71st_Mains_General_Hindi.pdf"),
]


def main():
    index = []
    for name, rel in DOCS:
        path = os.path.join(PROJ, rel)
        if not os.path.exists(path):
            print("MISSING", path, flush=True)
            continue
        d = pymupdf.open(path)
        ddir = os.path.join(OUT, "pages", name)
        os.makedirs(ddir, exist_ok=True)
        for i, page in enumerate(d):
            r = page.rect
            w, h = r.width, r.height
            clips = [pymupdf.Rect(0, 0, w * 0.54, h), pymupdf.Rect(w * 0.46, 0, w, h)]
            for tag, clip in zip("LR", clips):
                img = os.path.join(ddir, "p%03d%s.png" % (i + 1, tag))
                if not os.path.exists(img):
                    pix = page.get_pixmap(dpi=300, clip=clip)
                    pix.save(img)
                index.append(dict(doc=name, pdf_page=i + 1, col=tag, image=img))
        print(name, len(d), "pages", flush=True)
    with open(os.path.join(OUT, "index.json"), "w", encoding="utf-8") as f:
        json.dump(index, f)
    print("total images", len(index), flush=True)


if __name__ == "__main__":
    main()
