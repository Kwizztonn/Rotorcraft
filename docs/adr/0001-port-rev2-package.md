# ADR 0001: Port the Rev2 calculation package instead of rewriting the physics

Date: 2026-11-30 · Status: accepted

## Context
The 25 Nov 2026 Team 3 package (scripts in seven folders, duplicated modules,
cached JSON inputs) produced the numbers the instructor reviewed. The project
rules require a layered, typed, tested package.

## Decision
Port the Rev2 equations and constants unchanged into `src/rotorcraft/core`, with
the team assumptions named in `common/constants.py`, and lock the baseline with
golden tests (MGW, empty mass, M2 margin, hover power). Quirks are kept and
documented, e.g. the tail-rotor power uses an effective figure of merit 0.70
calibrated at R = 1.55 m plus the profile-power difference for other radii.

## Consequences
Rev. 3 numbers match the reviewed baseline exactly, so every change in the deck
is traceable to a new analysis, not to a re-implementation. Model improvements
(single hover/forward solver, OEM fuel map) will change the golden values and
must update the tests in the same commit.
