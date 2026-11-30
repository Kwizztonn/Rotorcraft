# ADR 0002: Native PowerPoint equations through pandoc OMML

Date: 2026-11-30 · Status: accepted

## Context
The previous decks showed formulas as pictures, which cannot be edited in
PowerPoint. The team asked for formulas "in PPTX format".

## Decision
Write each formula once in LaTeX (`app/deck_content.py`), convert it with pandoc
(texmath) to Office Math, insert it as an `mc:AlternateContent` text box with an
`a14:m` paragraph and runs in Cambria Math, and add a Matplotlib-mathtext PNG as
the `mc:Fallback` for viewers without equation support (LibreOffice preview,
some web viewers).

## Consequences
Equations are editable in PowerPoint 2010+; the LaTeX subset must work in both
texmath and mathtext (e.g. `\leq`, not `\le`). Building the deck needs pandoc.
