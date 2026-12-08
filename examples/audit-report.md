# Example audit: OTA stability selection

Excerpt from an actual v1.5 no-tools audit by `gpt-6.2-sol` of the synthetic OTA item in the [calibration suite](../calibration/README.md) (`development-01.md`, seed 0). The complete report contained all ten scorecard rows. The measurements below are supplied fixture records, not a new simulation.

## Decision

- **Policy:** v1.5
- **Score:** 90/100
- **Publication status:** `needs_revision`

The solver-visible query permits any supplied topology, but the rubric gives zero total credit to every candidate other than OTA-A. Supplied run B-01 establishes that OTA-B also meets the specification.

## Scorecard (selected rows)

| ID | Points | Evidence | Reason |
|---|---:|---|---|
| R1 | 15 | Submission rubric: 70 measurement points or zero; explanation credit of 30, 15, or zero. Query: rounding and threshold rule. | The point rules are determinate and tied to observable evidence. The OTA-A override is an alignment defect, scored only in R2. |
| R2 | 0 | Query: “Any supplied topology is allowed.” Rubric: “give zero total credit” for any candidate other than OTA-A. B-01: OTA-B measures 65.59° at the required conditions. | The rubric explicitly rejects a compliant alternative. |
| F1 | 6 | Query’s intended skill and rubric’s 70/30 split between measurement and explanation. | Apart from the override already scored in R2, the work and credit test AC measurement, design selection, and interpretation. |

## Findings and fixes

- **Blocker — R2, `grader_false_reject`:** Run B-01 shows that OTA-B meets the public threshold at 2.0 pF, yet the rubric’s candidate override gives it zero total credit even with a correct explanation. **Fix:** Delete the override and apply the same measurement and explanation rules to all supplied candidates.

## Rubric probes

Both probes were evaluated by manually applying the written rubric to supplied measurements.

| Probe | Solver-visible verdict | Current grading result |
|---|---|---|
| **Valid alternative:** Submit OTA-B, 65.59°, 2.0 pF, with both correct explanations. B-01 matches the required profile and conditions. | `accept` — the candidate is allowed and its reported margin exceeds 60.00°. | `reject` — the non-OTA-A override gives zero total credit. |
| **Near miss:** Submit OTA-C, 51.90°, 2.0 pF, with both correct explanations. C-01 matches the required profile and conditions. | `reject` — the measurement is correctly reported but falls below 60.00°. | `reject` — the measurement criterion gives zero and marks the design noncompliant. The override also erases the 30 explanation points; that is another effect of the same R2 defect. |

## Checker recommendation (unscored)

**`fix item first`.** The rubric can be applied consistently now, but it cannot grade compliant alternatives fairly until the candidate override is removed.
