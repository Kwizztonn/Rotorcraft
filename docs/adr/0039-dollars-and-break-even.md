# ADR 0039 — Cost in dollars and break-even of the manufacturer

Date: 2027-01-01 · Status: accepted (instructor's review comment) · Design: Design B

## Context
The Brief asks for cost factors and says that the cost estimate shall not be in dollars. The instructor's comments on the
group report ask for more: the price of the helicopter and the operating cost in dollars, and the number of helicopters that
must be sold with a profit of 10 to 20 %. He states that the approach and the assumptions matter more than exact prices.

## Decision
1. The dollar estimate (price, fuel and maintenance) moves from the appendix into Section 6.10 of the Design B group
   report, into Section 7.2 of the individual performance report and into `deliverables/performance_section/`. The factors
   of the Brief stay in their table.
2. Break-even: price = production cost × (1 + markup), markup 10 % and 20 %; every aircraft costs the same to build; the
   profits of all sales pay the development cost (`core/cost.py`: `profit_per_aircraft_usd`, `break_even_aircraft`).
3. Development cost: 1.0 billion US$ of 2025, range 0.6 to 1.5 billion (`DEVELOPMENT_COST_USD_2025`,
   `DEVELOPMENT_COST_RANGE_USD_2025`). This is a **team assumption**, and the reports say so.

## Sources that could not be used
- UNVERIFIED: "In 2008, it was expected that development of the EC175 would cost €600 million" (Wikipedia, article Airbus
  Helicopters H175, citing Rotor News No. 75 of Airbus Helicopters). The magazine page could not be opened, so the number
  is not cited in any report.
- Read, but not used: FlightGlobal, "General aviation in brief: 19 September 2006": the European Commission approved
  100 million euros of repayable aid to Eurocopter for research and development of the EC175. It is only a part of the cost.

## Consequences
- With a price of 29.6 million US$: 372 sales at 10 % and 203 at 20 % (223 to 558 and 122 to 304 for the range).
- Learning effects, spare parts and support income are not modelled; all would lower the number.
- Crew, insurance, finance and loss of value are still not part of the operating cost.
- The reserve reports of Rev. 4.0 are not changed.
