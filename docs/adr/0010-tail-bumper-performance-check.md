# ADR 0010: Tail bumper, tail hub 3.10 m, rigid gear; performance book check

Date: 2026-12-08 · Status: accepted (supersedes the tail-height decision of ADR 0009)

## Context
ADR 0009 raised the tail-rotor hub to 3.00 m and checked only the lowest
tail-rotor tip. The disc first touches along the lower tangent from the wheel
contact, not at the lowest tip, and nothing protected the ventral fin. The
team asked for a tail bumper and for the gear (oleo) stroke to be left out
and stated openly. The team also asked for every book chapter in the course
folder to be checked against the performance calculations.

## Decision
- Tail bumper at the ventral-fin heel, x = 17.30 m, z = 1.33 m
  (`TAIL_BUMPER_X_M`, `TAIL_BUMPER_Z_M`). It is the first ground contact at
  8.3° nose-up about the main wheels (`layout.tail_down_angle_deg`), above
  Prouty's 8° [Prouty1990, Ch. 10].
- Tail-rotor hub 3.10 m (`TAIL_HUB_HEIGHT_M`). The disc touches at 8.9°
  (`layout.tail_rotor_strike_angle_deg`, lower tangent atan2(z, dx) −
  asin(r/d)), 0.6° after the bumper. At 3.00 m the margin would be 0.26°.
- Gear is rigid: the oleo stroke and tyre deflection are not modelled. The
  deck and the review say so.
- Performance: no change. Hover, power curve, speeds, climb and descent agree
  with the closed-form book relations [Seddon2011, Ch. 7; Johnson2013, Ch. 7;
  Prouty1990, Ch. 2-3; Leishman2006, Ch. 5-6] (`docs/assumptions.md` §9).
  The climb/descent factor 1.12 stays; Prouty's worked example gives a climb
  efficiency of 91 % (factor 1.10), and Johnson's energy method treats climb
  and descent alike, so the same factor on the descent relief is consistent.

## Consequences
- Sizing unchanged (MGW 9,650.8 kg); the hub height enters only the reported
  hub roll moment. Goldens unchanged.
- With a real oleo the static stroke lowers the tail; the 0.6° bumper margin
  and the 0.3° margin above 8° must be rechecked with the detailed gear.
- Hover induced power uses BEMT with tip loss times 1.055, an effective
  κ = 1.107. The generic book κ = 1.15 would add about 3.9 % induced power;
  only the OEI hover margin (+14.5 kW) is sensitive to it (§10).
- Leishman's civil stall rule (1.15 g or 30° bank at MGW without stall,
  §6.4.3) holds at sea level but not at V_LRC at 1,830 m ISA+15: 4-6 % of the
  disc passes c_l,max; stall-free to 145 kt at MGW. Left open (bank or speed
  limit for turns at cruise altitude); the sizing is not changed.
