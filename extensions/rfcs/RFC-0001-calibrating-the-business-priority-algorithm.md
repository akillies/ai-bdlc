# RFC-0001: Calibrating the Business Priority Algorithm

- **Status:** Draft
- **Author:** Alexander Kline
- **Date:** 2026-12-01
- **Affects:** spec/direction.md §5, §7, §8; kit/layers/direction.py

## Problem

The algorithm's weights were chosen by reasoning and have not been measured. Customer voice is 1.5 outside a band, focus is 1.5 at the constraint and 0.75 upstream of it, a structural advantage is 1.3, and calibration is held between 0.7 and 1.3. The shares for run, grow, research and reserve are a person's judgment with no guidance on what they should be in each mode. A firm that adopts the layer today cannot tell whether a ranking it disagrees with reflects its business or these constants.

## Proposal

1. Move every weight into `policy.json` with the current values as defaults, so a business can change them with a reason on the record.
2. Record, for each ranked item, the factors that produced its score, and for each closed forecast the realized value. After two quarters, publish the correlation between each factor and realized return.
3. Add a suggested share profile for each mode (survive, sustain, grow), stated as a starting point a person approves, with the source of each figure.
4. Replace the step functions (1.0 or 1.5) with a graded response to how far a signal sits outside its band, if the data supports it.

## Alternatives considered

Leave the constants fixed until evidence arrives. This keeps the layer simple and risks firms rejecting it over a number nobody defends. Learn weights automatically from outcomes. Set aside: a small firm has too few outcomes, and a weight no person chose is a judgment made by the tool.

## Effect on conformance

R-DIR-12 and R-DIR-13 keep their wording. A requirement is added that every weight be stated in policy and that a change carry a reason.

## Effect on AI-SDLC parity

AI-SDLC's product algorithm faces the same question for its own exponents. A shared method for calibrating both would let a company compare them.

## Evidence

None yet. The first evidence will come from the author's own firm. The proposal is wrong if stated overrides stay rare and rankings are accepted without calibration.
