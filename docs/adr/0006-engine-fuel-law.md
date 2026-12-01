# ADR 0006: Fuel law from the selected engine's MCP fuel flow

Date: 2026-12-01 · Status: accepted (supersedes the fuel-law part of ADR 0003)

## Context
RFP §6 allows a known engine's weight, MCP and fuel flow at MCP. The Rev3 law
(95 δ√θ + 0.29 P) was a team fit, 10 % above the CT7 family's published MCP
fuel flow. GE publishes no CT7-8A6 SFC; the closest published value is the
T700/T6A1 (military CT7-6) MCP SFC of 0.452 lb/(shp h). GE's 1986 ERF paper
gives 0.328 kg/(kW h) at part-power cruise for the class.

## Decision
Two-engine law in referred form with the NDARC RPTEM shape:
m_dot = 2 f0 sfc P_MCP δ√θ + (1 − f0) sfc / (1 − 0.045) P_installed, f0 = 0.20,
sfc = 0.452 lb/(shp h); it returns the catalogue MCP fuel flow exactly. The
team law, the lecture RTM322 chart and the NDARC typical engine stay as
sensitivities (`core.fuel_audit`).

## Consequences
On the Rev3 aircraft the law moves MGW by only −4.6 kg (the team law was high
at MCP and low at idle). The larger idle part raises V_BR and V_LRC (≈ 158 kt),
so the power grid extends to 170 kt and a V_LRC above the grid now raises
SizingError instead of silently flying the grid limit. Open: an OEM part-load
map for the -8A6.
