# ADR 0018: CAD hand-over document and the mass-by-zone picture

Date: 2026-12-13 · Status: accepted

## Context
A team member models the aircraft in CAD and needs every dimension in one place. Another
group's review showed a mass-allocation pie, a structural concept and a CG picture with the
helicopter cut into zones; the team wants the same pages. The weight model lumps each group at
one CG point, so it gives no mass per zone.

## Decision
- `app/cad_doc.py` builds `output/cad/Team3_CAD_Dimensions.docx` (python-docx) plus CSV
  coordinate tables in mm. The document holds geometry only; every length is a whole number of
  millimetres with no thousands separator, because the reader is Turkish and "6,850" reads as 6.85.
  The mass allocation, zone and structure pictures are deck slides (`app/deck_slides_m.py`). The document is built from `geometry_dict` and
  `review.json` through
  `python -m rotorcraft.app.cli cad` (also in `all`). Metres become millimetres only at this
  output boundary (`common.units.m_to_mm`).
- Mass by zone (`core/zones.py`, `app/cad_mass.py`): the body shell (body + crashworthiness,
  1,182 kg) is spread over the zones in proportion to skin area; nose and main gear are split by
  the lever rule; the tail drive shafts go to the boom; rotor, gearbox and engines form an
  "upper deck" zone; every other group and the useful load stay at their weight-model x. The
  zones keep every kilogram (tested).
- The structure page is a concept: frames at the points where concentrated loads enter the
  shell (`STRUCTURE_FRAMES_M`), no member sizing.

## Consequences
- Skin-area spreading puts the shell centroid near x = 7.17 m against the 6.92 m assumed in the
  weight model, so the zone picture's CG is 5.6 cm aft of the weight-model CG (6.609 vs 6.553 m
  at M1 take-off). The weight model stays the reference for CG limits; the document states the gap.
- Skin-area weighting is a team assumption for a semi-monocoque shell without a structural model
  (no source); a frame-and-skin mass build-up would replace it.
