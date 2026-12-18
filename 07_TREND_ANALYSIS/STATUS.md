# Trend analysis - status

Status: produced, with a stated limit.

Files:

- `BPSC_PYQ_TREND_ANALYSIS.pdf` - the report: questions read per paper, subject frequency, repeated questions and what the numbers suggest.
- `PAPER_WISE_QUESTION_COUNTS.csv` - question blocks read per official paper.
- `SUBJECT_FREQUENCY_OCR.csv` - subject counts per paper, using a keyword rule because the official papers carry no subject tag.
- `REPEATED_QUESTIONS_EXACT.csv` - pairs with identical text after cleaning.
- `REPEATED_QUESTIONS_CONCEPTUAL.csv` - pairs from different papers with shared wording (six or more shared words and 0.70 or more similarity).

Method and limit:

- The source is the OCR text of the eight official preliminary booklets (66th to 71st). OCR is good but not perfect, so an exact repeat with a badly read word can be missed.
- Subject labels come from a keyword rule, not from the Commission.
- No ten-year series is claimed. The official booklet listing used here starts at the 66th examination (2020), so the data covers 2020 to 2025 only.
