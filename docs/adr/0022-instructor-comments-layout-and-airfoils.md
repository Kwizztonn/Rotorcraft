# ADR 0022: Layout and airfoil corrections after the design review

Date: 2026-12-27 · Status: accepted (nose-gear direction confirmed by the user on 2026-12-27; pack size in item 6 superseded by ADR 0024)

## Context

The instructor's notes on the 24 December presentation ask about the retreating-blade-stall chart,
the specific-range chart, the space in the sponsons, the tail shaft, the nose gear and the sponson
shape. The Rev3.8 freeze (ADR 0021) stays: no mass, power, fuel or speed changes here.

## Decision

1. **Retreating-blade stall per panel.** `panel_stall_ratios` returns the largest C_l / C_l,max of
   each airfoil panel. The old curve was the maximum over the disc; it bent near 125 kt because the
   critical section moved from the inner SC1095 panel to the outer one.
2. **One measure per chart.** The specific-range chart no longer carries the stall ratio on a
   second axis.
3. **Real blade sections.** The CAD model and documents use the tabulated SC1095 and SC1094 R8
   coordinates [Bousman2003, Tables 1-2] instead of a generic section.
4. **Sponson shape.** The section is symmetric. Only the ends taper (nose 0.20 m to 70 % x 75 %,
   tail 0.30 m to 60 % x 70 %). A longer nose taper would cut into the fuel cell.
5. **Fuel volume from the drawn shape.** The cell follows the nose taper and has 0.10 m corner
   radii: 2,434 L usable, against 2,359 L needed. The plain box gave 2,504 L (ADR 0019).
6. **Float pack between the cell and the main-gear strut**, x 7.85-8.09 m, not on top of the cell
   (ADR 0019 had no room there). The bay holds 139 L; one stowed sponson float needs about 90 L with
   a 1 mm fabric, a packing factor of 3 and 207 bar gas bottles (team assumptions; replaced in ADR 0024 by
   the measured CH-46 pack, bottle pressure as on the S-76 [FAA1996Ditching]).
7. **Floats sized for fresh water**, 1000 kg/m^3, as the rule asks [FAAAC29-2C, MG 10]: 12.0 m^3
   instead of 11.7 m^3.
8. **Nose gear retracts aft**, like the main gear, about a trunnion at z 0.95 m. The wheel stows at
   x 2.30-2.90 m. A forward swing would cut the rising nose belly.
9. **Tail drive shaft follows the boom top**, 0.15 m below it, which leaves 0.10 m to the skin
   (0.094 m measured on the 3-D mesh; 0.091 m to the smooth skin of ADR 0027). The old path came within
   about 6 mm.

## Consequences

- The aft-swinging nose gear gets no help from the airflow in an emergency extension, so it needs a
  spring or hydraulic assist (CS 29.729).
- The fuel volume margin falls from 6 % to 3 %. The cell cannot grow aft: the float pack is there.
- The team's Creo model must take over items 3-6, 8 and 9.

## Alternatives rejected

- **Smooth the stall curve.** The bend is a real change of critical station; hiding it would be wrong.
- **Cell to x 8.00 m for more fuel.** It leaves about 52 L for the float pack.
- **Long streamlined sponson nose.** The usable fuel falls below the need.
