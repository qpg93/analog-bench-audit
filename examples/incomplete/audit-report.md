# OTA selection with a withheld record — worked example

[Reviewer packet](item.md) · [JSON summary](summary.json). Static review of supplied synthetic records, not a rerun.

## Decision

Policy v1.7 · Score: withheld · Status: `incomplete` · Unverified: G1

## Scorecard

| ID | Points | Evidence | Reason |
|---|---:|---|---|
| Q1 | 10 | Query: ID, margin, load and two explanations | Deliverables are explicit. |
| Q2 | 10 | Query: nominal 1.8 V, 27 °C, 2.0 pF, AC-1, rounded margin ≥60.00° | Defines the acceptance test. |
| I1 | 10 | Input sheet: solvers can access AC-1 for A/B/C | Reviewer access to the reference record is not a solver prerequisite. |
| I2 | 10 | TwoPoleFixture v1, first descending unity crossing, unwrapped phase + 180° | The procedure is defined for the solver. |
| G1 | not verified | Evidence: reference record withheld; B-01 is OTA-B | Need the OTA-A AC-1 record at nominal 1.8 V, 27 °C, 2.0 pF to check 69.53° against ≥60.00°. |
| G2 | 10 | Golden: OTA-A, margin, load and explanations; evidence explicitly confirms record exists | Inventory establishes coverage, not correctness. |
| R1 | 15 | Rubric: 70/0 for measurement, 30/15/0 for explanations | Threshold and credit are explicit. |
| R2 | 10 | Rubric: same rule for every candidate; B-01 and C-01 | Both comparisons below align with the query. |
| F1 | 6 | Query: AC selection and interpretation; rubric 70/30 | Credit tracks both skills. |
| F2 | 4 | Solver sheet gives the measurement method but no results | The candidate still has to be evaluated. |

## Findings and fixes

No confirmed blockers or other defects. **Review gap — G1:** request the existing OTA-A record for the specified conditions. Do not substitute OTA-B or infer failure from non-disclosure.

## Rubric probes

Manual reading. Both responses explain the downward output-pole shift with added load and the 180° plus phase relation at unity gain.

- Valid alternative: OTA-B, 65.59°, 2.0 pF (B-01). Query `accept`; rubric `accept` (70 + 30).
- Near miss: OTA-C, 51.90°, 2.0 pF (C-01). Query `reject`; rubric `reject` (0 + 30). C-02 used 1.0 pF and does not establish compliance.

## Checker recommendation (unscored)

`defer`. Benefit **medium** for repeated candidate checks. Effort **unknown** until access to the full reference table is confirmed. Match ID, load and rounded margin against trusted AC-1 results before applying the threshold. Keep explanations manual.
