# OTA selection — worked example

[Reviewer packet](item.md) · [JSON summary](summary.json). Static review of supplied synthetic records, not a rerun.

## Decision

Policy v1.7 · Score: 90/100 · Status: `needs_revision`

## Scorecard

| ID | Points | Evidence | Reason |
|---|---:|---|---|
| Q1 | 10 | Query: ID, measured phase margin, load and two explanations | Required work is explicit. |
| Q2 | 10 | Query: AC-1, nominal, 1.8 V, 27 °C, 2.0 pF, rounded value ≥60.00° | Conditions and acceptance are public. |
| I1 | 10 | Input sheet: AC-1 available, OTA-A/B/C selectable | Internal pole coefficients are not required for the requested measurement. |
| I2 | 10 | TwoPoleFixture v1 AC-1; input sheet: first descending crossing, unwrapped phase + 180° | Specifies a repeatable measurement with the supplied evaluator. |
| G1 | 15 | Supplied A-01: OTA-A, AC-1 at the query conditions, 69.53° ≥60.00° | The selection passes. Lowering a load pole can add lag, consistent with the stated margin definition. |
| G2 | 10 | Golden names OTA-A, 2.0 pF, 69.53° and both concepts; A-01 | All requested work and measurement support are present. |
| R1 | 15 | Rubric: 70 or 0, explanation 30/15/0, explicit override | The unfair override is determinate. |
| R2 | 0 | Query permits any topology; B-01 passes, but non-A gets zero | Proven false rejection. |
| F1 | 6 | Query: selection and interpretation; rubric 70/30 | Removing the R2 override leaves both skills assessed. |
| F2 | 4 | Input sheet lists three topologies, no margins | Selecting a passing candidate still requires AC evidence. |

## Findings and fixes

**Blocker — R2 `grader_false_reject`.** B-01 establishes a passing alternative, yet the non-A override erases all credit. Remove that clause and use the same measurement and explanation rules for all candidates. No other confirmed defects or evidence gaps.

## Rubric probes

Manual reading. Both responses explain that a larger load can lower the output pole and that margin is 180° plus unwrapped phase at unity gain.

- Valid alternative: OTA-B, 65.59°, 2.0 pF (B-01). Query `accept` (above threshold); rubric `reject` (override, 0/100).
- Near miss: OTA-C, 51.90°, 2.0 pF (C-01). Query `reject` (below threshold); rubric `reject` (measurement fails; the same override also removes explanation credit).

## Checker recommendation (unscored)

`fix item first`. Remove the override before automation. Benefit **medium** for repeat comparisons across candidates; effort **low** if the three AC-1 records are fixed and trusted. Match candidate, profile and load, compare the reported rounded margin to the matching record and apply ≥60.00°. Keep explanations manual.
