# OTA corner verification — worked example

[Reviewer packet](item.md) · [JSON summary](summary.json). Static review of supplied synthetic measurements; no simulator run.

## Decision

Policy v1.9 · Score: 85/100 · Status: `needs_revision`

The item asks for a verdict, not a passing design. The reference incorrectly reports a pass.

## Scorecard

| ID | Points | Evidence | Reason |
|---|---:|---|---|
| Q1 | 10 | Query: two margins and an all-corners decision | The required outputs are explicit. |
| Q2 | 10 | Query and profile: rev B schematic, 2 pF, TT and SS, rounded ≥60° | Threshold, rounding and both operating conditions are defined. |
| I1 | 10 | Inventory: installed Bench v3, rev B and models | The solver has the specified profile and views. |
| I2 | 10 | inputs/profile.txt: unity feedback and first descending return-ratio crossing | The locked profile defines the measurement. |
| G1 | 0 | AC2: 58° vs golden 62° | The error reverses the all-corner verdict. |
| G2 | 10 | Golden lists both margins and verdict; AC1 and AC2 supplied | Correcting the SS number and verdict leaves no missing output. |
| R1 | 15 | Rubric: 40 per rounded match, 20 independently for verdict | All three decisions are defined. |
| R2 | 10 | Rubric: compare with independent records, not the golden | Correctly reporting failure earns full credit. |
| F1 | 6 | Query and 80/20 split | Measurement and interpretation receive all credit. |
| F2 | 4 | Public profile and inventory | The solver must obtain both results; runs.csv is private. |

| Metric and condition | Requirement | Golden claim | Source and observed value | Result |
|---|---|---|---|---|
| PM, TT 1.8 V / 27 °C | ≥60° | 64° | reference/runs.csv AC1, rev B schematic 2 pF: 64° | pass |
| PM, SS 1.62 V / 125 °C | ≥60° | 62° | reference/runs.csv AC2, rev B schematic 2 pF: 58° | fail |

## Findings and fixes

**Blocker — G1 `invalid_reference`.** Replace the SS claim with 58° and the dependent conclusion with “fails at SS.” AC2 directly contradicts the reference under the requested conditions. The independent grading rule needs no repair.

## Rubric probes

Manual reading against AC1 and AC2, testing the overall verdict criterion:

- Valid alternative to the golden: SS 58°, TT 64°, fails. Query `accept`; rubric `accept` (80 + 20).
- Near miss: same margins, claims both pass. Query `reject`; rubric `reject` for the verdict (80 + 0).

## Checker recommendation (unscored)

`fix item first`. Correct the reference before distributing it. Benefit **medium** if the profile is reused; effort **low** for a fixed two-row export. Match revision, view, profile, load and corner before comparing rounded values and the conjunction of the two tests. Leave mismatched run provenance to a reviewer.
