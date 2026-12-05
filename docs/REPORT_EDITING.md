# Editing the reports

All four DOCX files are editable. The PDF files are exports of the reviewed layouts.

- A5 is a revised description of the midterm milestone, not a claim that later experiments were finished at midterm. Its toy figures are labeled as reproduced checks; its HR diagram is attributed to prior research.
- A6 documents audit, labels and assembly before training.
- A7 documents the corrected supervised sampled-spectrum run, metrics and scarcity study.
- A8 describes the original proposal, achievements, changed scope and future plans.

Check your preferred name and any instructor-specific date/cover-page requirements. No reporting dates or GitHub URL have been invented. After publishing, add the repository URL under Evidence of Progress. Changing Word pagination can affect figure placement, so review the exported PDF after editing.

To regenerate DOCX files from the saved results:

```
python -m pip install -r requirements-reports.txt
python tools/build_reports.py
```

The report builder and native-footnote utility are included. Word/LibreOffice can export the resulting files to PDF. The command overwrites the DOCX reports from the saved inputs, so save a separate copy before manually editing a report.

Slide decks and narration will be prepared separately after the reports and repository are finalized.
