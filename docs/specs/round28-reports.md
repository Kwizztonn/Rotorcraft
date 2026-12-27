# Round 28 spec: group report, individual report, charts and CAD document

Date: 2026-12-27. Sources: the user's messages of round 28 and the two course templates
(`Grup_Raporu.docx`, `Bireysel_Rapor.docx`). Rev3.8 stays frozen (ADR 0021).

## Scope

1. Group technical report with the chapters and headings of the group template, unchanged and in order.
2. Individual technical report "Configuration and Layout" with the headings of the individual template.
3. Corrected charts (MATLAB look, ADR 0026), readable at a 160 mm text width, as PNG and vector PDF.
4. CAD dimensions Word document (`Team3_CAD_Dimensions.docx`).
5. Drawings, 3-D renders and CAD tables on one streamlined skin (ADR 0027), and a potential-flow figure of the
   body.
6. The helicopter part of the team's Sunumatik kit, adapted to our aircraft: interactive page `viz/team3/`.
   The unrelated Venus preset of the kit is not copied.

Slides are out of scope from this round on (user decision); the decks in `deliverables/` are not updated.

## Rules

- LaTeX (allowed by the user), A4, 25 mm margins, 11 pt sans serif as in the templates, English, IEEE references.
- Group report: cover to Chapter 9 at most 25 pages, the limit used in the team's earlier report and page
  plan. The template and the Design Brief give no number. The six Design Decision Notifications (one or two
  pages each, as the Brief asks) and the detail tables go to the appendices.
- Names, student numbers, submission date and the DDN communication specialist stay as placeholders in
  `docs/reports/details.tex`.
- Every number comes from `output/review.json` or `common/constants.py`; estimates and open items are named.

## Verification

- `python -m rotorcraft.app.cli report` typesets both reports and stops on an undefined reference.
- `tests/test_reports.py` compares the headline numbers in the sources with `output/review.json`.
- `node viz/team3/check_model.mjs` and `check_page.js` check the 3-D model and the page.
- The headings are compared with the two templates; every page is rendered and looked at.
