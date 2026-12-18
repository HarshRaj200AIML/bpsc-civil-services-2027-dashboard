# Scripts used to build this library

- `pdfkit.py` - PDF layout, cover page, contents, page numbers.
- `build.py` - validates the practice data and writes the CSV files, the subject books, the
  consolidated book, the Top 100 book, the mock tests and the revision notes.
- `excel.py` - writes `16_EXCEL_DASHBOARD/BPSC_2027_MASTER_TRACKER.xlsx` (18 sheets).
- `finalize.py` - writes the source register, the CSV databases, the five PDF reports,
  the progress files and the final ZIP.
- `data/` - the question bank and the source register, as plain Python lists.

Run order:
    py build.py
    py excel.py
    py finalize.py

Set `BPSC_STAGE` to the folder that holds the downloaded official PDFs if you want
`build.py` to copy them again.
