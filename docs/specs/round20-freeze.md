# Round 20 spec: chapter audit, design freeze, deck clean-up, CAD dimension deck

Date: 2026-12-19. Source: user request of round 20 and the interview answers
("Ayırt et + güncelle", "Ayrı PPTX, DOCX kalsın", "A ya küçük model düzenlemeleri yap ve design
briefteki kurallara ve isterlere dikkat et ana sınırlayıcılar onlar").

## Goal

Freeze the Rev3.8 design. The Design Brief is the governing constraint; the textbook chapters
(book_seperated folder) are the second source. Every sizing number stays as closed in Rev3.8.

## Scope

1. **Design Brief re-check.** Every "shall" of §§2.2-2.4, DDN 1-6 and Table XX against
   `output/review.json` and the compliance matrix. Result in `docs/chapter_audit.md`.
2. **Chapter audit.** Aerodynamics, performance and systems chapters of Leishman, Johnson, Prouty,
   Seddon and Bramwell, one row per check: book value, ours, verdict. Same file.
3. **Small model edits (outputs only, MGW unchanged):**
   - Hover roll attitude with the hub moment and the tail-rotor height
     [Bramwell2001, Eqs. 4.16-4.17], from the existing `flapping_trim` equilibrium, reported as
     `flapping.hover_roll_min_deg` / `hover_roll_max_deg` next to the force-only `hover.roll_deg`.
   - Vortex-ring band 0.23-1.25 v_h and vertical autorotation descent about 2 v_h
     [Prouty1990, Ch. 2], in `core/ops_limits.py`, reported as `hover.ops`.
   - Tail-rotor drive design torque = 2 × hover tail-rotor torque [Prouty1990, p. 116], same place.
4. **Freeze record.** ADR 0021, backup slide "Book check by chapter" and an operating-limits
   slide in our review deck; the team deck gets the same two slides in its backup.
5. **Deck clean-up (both decks).** A backup slide does not repeat its main slide's picture or
   headline; it keeps the detail table under its own title. Team CAD and structure slides get
   titles from what they show. Stale "Rev3.x" notes move to Rev3.8. The Sunumatik renders that
   are not Team 3 geometry are removed.
6. **CAD dimension deck.** `deliverables/cad/Team3_CAD_Dimensions_Rev3.8.pptx` on the ITU
   template: one drawing and its mm table per slide, from the same figure and table functions as
   the DOCX. The DOCX and PDF stay.

## Out of scope

- Re-sizing. Prouty Ch. 1 (scanned, no text layer) is not read.
- Graduate rotor task §2.5 (struck in the course brief).

## Verification

- New core functions: tests first (`tests/test_ops_limits.py`), bad input raises.
- `tests/test_review.py`: hover roll with the hub moment is smaller in magnitude than the
  force-only roll; MGW golden unchanged.
- ruff, mypy, lint-imports, full `pytest --cov`, coverage json, critical coverage and test ratio
  (report-only), `validate.py` on all three decks, rendered-page visual check.
