# ADR 0030: Results outside the model limits are refused

Date: 2026-12-28 · Status: accepted; the user asked for an evaluation of an outside review of commit e351e92

## Context

The review named seven calculation errors and some gaps in the tests. Each point was reproduced with the model before
any change. Rev3.8 is frozen, so masses, powers, fuel, speeds and dimensions must stay the same.

| Point of the review | Check | Effect on a published number |
|---|---|---|
| 1. Runway failures before the TDP start with zero climb rate | right | none; the hidden margin is smaller |
| 2. V_max uses points where the rotor trim did not converge | right, but another start does not help | chart points at 4,000 m and 4,500 m |
| 3. A radius below 50 km returns fuel in a negative cruise | right | none |
| 4. A headwind above about 90 kt gives a speed below the wind | right | none |
| 5. A rejected take-off keeps the 30 s power without a time limit | right | none; all paths last less than 30 s |
| 6. Another engine changes the empty mass, not the engine group (team budget) | right | none |
| 7. The reserve speed is 147.5 kt in one table and 145 kt in the mission | right | main deck, cruise-speed slide |

The review also proposed to start the trim again from the neighbour point. A wide search from many starts ends at the
same force error (4,000 m, 174 kt; 4,500 m, 160 and 170 kt). The rotor cannot make the thrust there, so there is no
solution to find.

## Decision

- **No trim, no number.** `max_speed_m_s` returns None when the crossing would use an unsolved point. The
  speed-altitude rows carry `trim_kt`, the fastest solved speed. `PowerGrid.power_kw` and the power curves raise
  `ConvergenceError`. The chart ends the power line at 3,500 m; blade stall is the lower limit above 1 km anyway.
- **The same rule elsewhere.** Every call of the full review with an unsolved rotor state was listed. One published
  row used one: 220 rpm in the rotor-speed trade. The sweep starts at 230 rpm now. `size_design` steps its upper search
  mass down from 11.8 t to the first one with a trim solution, so that a light engine option is not refused.
- **Mission inputs.** `SizingError` when the radius is shorter than climb plus descent, when the wind leaves no ground
  speed, and when the best-range search has no speed above the headwind. The radius-payload search starts at 75 km.
- **Rejected take-off.** Earlier failures start with the climb rate of the normal path,
  w = 6 (H_TDP − H_hover) q (1 − q) a / V_TDP with q = V / V_TDP. The power drops to 110 % of the continuous power when
  the 30 s end.
- **Mass.** The empty mass is the sum of the groups in both budgets. In the team budget the engine group follows the
  engine count and dry mass; the installation part (205 kg) does not.
- **Reserve speed.** The slide shows the flown 145 kt and the 147.5 kt optimum.

## Consequences

| Value | Before | After |
|---|---|---|
| Lowest rotor speed, runway failure at any speed up to 9.5 m/s | 91.8 % | 90.8 % (floor 90 %) |
| Runway TDP speed | 9.5 m/s | 9.5 m/s |
| Power-limited speed at 4,000 m / 4,500 m, MGW | 173.4 / 169.3 kt | none; last solved speed 170 / 152 kt |
| Rotor speed 220 rpm at V_LRC: stall ratio, cruise power | 1.74, 1,988 kW | no row; the rotor cannot make the thrust |
| Radius 25 km | −25 km cruise, −100 kg fuel | error |
| Engine group with two CT7-2E1, team budget | 650.0 kg | 603.6 kg |

The take-off margin is thin: 0.8 % of rotor speed above the floor, and 0.6 % with a time step four times smaller. The
floor (90 %), the pilot delay (1 s) and the flare are assumptions of ADR 0028.

## Alternatives rejected

- **Clip a negative cruise to zero**: hides a wrong input.
- **Raise the runway TDP speed**: the frozen value still meets the floor.
- **Start the trim from the neighbour point**: gives the same error, see above.
