"""Re-render the Mains papers as full pages (single column) for OCR."""
import json
import os
import pymupdf

OUT = "C:/Users/harsh/AppData/Local/Temp/ocr"
PROJ = "C:/Users/harsh/.config/freebuff-desktop/local-projects/920b05e6-d732-4c51-beaf-f55ea6c19f22/BPSC_CIVIL_SERVICES_2027_COMPLETE"

DOCS = [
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
        d = pymupdf.open(os.path.join(PROJ, rel))
        ddir = os.path.join(OUT, "full")
        os.makedirs(ddir, exist_ok=True)
        for i, page in enumerate(d):
            img = os.path.join(ddir, "%s_p%03d.png" % (name, i + 1))
            if not os.path.exists(img):
                page.get_pixmap(dpi=300).save(img)
            index.append(dict(doc=name, pdf_page=i + 1, col="F", image=img))
        print(name, len(d), flush=True)
    with open(os.path.join(OUT, "index_full.json"), "w", encoding="utf-8") as f:
        json.dump(index, f)
    print("total", len(index), flush=True)


if __name__ == "__main__":
    main()
