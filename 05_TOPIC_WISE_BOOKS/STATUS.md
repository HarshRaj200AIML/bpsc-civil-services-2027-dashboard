# Topic-wise books

Status: topic-wise question data is complete, a separate topic-wise PDF book is not produced.

Where the topic data is:

- `02_MASTER_DATABASE/SYLLABUS_MASTER.csv` - official subject and area list.
- `08_PREDICTION_AND_PRACTICE/csv/` - all 1,400 practice questions with a `Topic` and `Subtopic` column.
- `16_EXCEL_DASHBOARD/BPSC_2027_MASTER_TRACKER.xlsx`, sheet `Topic-wise Analysis` - number of questions per topic and the difficulty mix inside each topic.
- `07_TREND_ANALYSIS/SUBJECT_FREQUENCY_OCR.csv` - topic and subject weight read from the official papers by keyword rule.

Reason no separate book: the seven subject books in `04_SUBJECT_WISE_BOOKS` are already ordered by topic inside each subject, so a topic-wise book would print the same questions a second time.

To build one later: run `py build/build.py` after adding a topic grouping function to `build/books2.py`; the question records already carry the topic field.
