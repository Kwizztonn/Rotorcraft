# ADR 0015: Lean main slides, a performance envelope module and a re-framed team deck

Date: 2026-12-08 · Status: accepted (amends ADR 0014)

## Context
After ADR 0014 the main flow still carried 10-11 pt tables (compliance matrix, helicopter
screen, mass waterfall, AFDD groups, rotor sweep, tail sizing, powerplant ratings, hydraulics).
Several numbers were stated twice (the helicopter benchmark slide repeated the screen, the fuel
and burn equations appeared on two slides). The aero and performance part showed point values
only: no payload-radius, weight-altitude-temperature (WAT), speed-altitude or power-breakdown
curves, and no to-scale three-view with principal dimensions. The team deck used its own
format, so slides could not be moved between the two decks.

## Decision
- **Lean main slides** (`app/deck_slides_l.py`): each dense slide gets a main version with one
  picture, three to four computed stats and two to three 14 pt bullets; the full table moves to
  the backup part and the source line names its backup page. The benchmark slide
  (`s05_benchmarks`, `app/benchmarks.py`, `fig_benchmark`) is deleted because the helicopter
  screen already carries those numbers; duplicate equation blocks are removed.
- **Envelope module** (`core/envelope.py`): `radius_payload`, `hover_ceiling_vs_mass` (WAT),
  `speed_altitude_envelope` (power, tip-Mach and blade-stall limits), `hover_span_loading`
  and `power_curve` (moved from `review._power_curve`, with the equivalent lift-to-drag ratio
  [Leishman2006, §5.5.3]). Six performance slides (`app/deck_slides_p.py`) state only claims
  computed from these results. WAT stopped at 11,000 kg because the hover collective bracket
  failed above it; ADR 0016 extends it to the 12,000 kg deck limit.
- **Principal dimensions** (`core/layout.principal_dimensions`) come from the layout constants;
  the overall length is checked against the D value in a test.
- **Team deck in the review format** (`app/team_deck.py`): the team's four systems slides are
  copied into a template built from the review deck (header, subtitle, offsets), equations
  included (the spTree is copied directly because python-pptx skips `mc:AlternateContent`).
  Page labels keep the review numbers; the team slides get letter suffixes after the ditching
  slide, so agenda and backup references stay valid.

## Consequences
- 79 slides in the review deck; the team deck adds four slides (83).
- Slides f02, s16, s21, g01, g02, f10 and h02 still use 10-11 pt text and are the next
  candidates.
- The swashplate citation on the controls slide now cites Johnson (2013) §1.1 Fig. 1.3 and §2.2
  (pitch θ = θ0 + θ1c cos ψ + θ1s sin ψ); the UNVERIFIED Leishman reference in ADR 0014 is
  replaced.
