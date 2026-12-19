# BJT current mirror — worked example

[Reviewer packet](item.md) · [JSON summary](summary.json). Static review and independent calculation; no simulator.

## Decision

Policy v1.7 · Score: 100/100 · Status: `ready`

## Scorecard

| ID | Points | Evidence | Reason |
|---|---:|---|---|
| Q1 | 10 | Query: show node balance and report collector current | Both deliverables are explicit. |
| Q2 | 10 | Query: matched, forward active, β = 50, no Early effect, 100 µA, nearest 0.01 µA | The assumptions and precision determine a unique magnitude. |
| I1 | 10 | Query: no attachments; simple two-transistor mirror | The topology and parameters suffice. |
| I2 | 10 | Query: tied bases and diode-connected collector | Equal base-emitter voltages give equal collector currents under these assumptions. No device model is needed. |
| G1 | 15 | Independent KCL: 100 = 52 I_B in µA; 50 × 100/52 = 96.1538… µA | Rounds to the golden's 96.15 µA. |
| G2 | 10 | Golden: I_REF = I_C + 2 I_B and numerical result | Includes the required balance and current. |
| R1 | 15 | Rubric: independent 50/50, unit conversion and rounding | No extra tolerance or implicit pass mark. |
| R2 | 10 | Rubric: equivalent derivations and sign conventions | The base-current route below earns full credit. |
| F1 | 6 | Query: finite base current; 50 points each for balance and result | Both assess the intended analysis. |
| F2 | 4 | Query only: β and reference current | Neither the balance nor the answer is supplied. |

## Findings and fixes

No confirmed blockers, other defects or evidence gaps.

## Rubric probes

Manual application to the **current criterion**, with equation credit shown separately:

- Valid alternative: solve for base current first, 52 I_B = 100 µA, then report −96.15 µA with the opposite current arrow. Query `accept` (same physical current); rubric `accept` (50 current + 50 balance).
- Near miss: same correct balance but report 96.16 µA. Query `reject` (wrong rounding); rubric `reject` (0 current + 50 balance). Partial credit does not validate the number.

## Checker recommendation (unscored)

`keep manual`. Benefit **low** for a single short calculation. Effort **medium** to parse free-form units and signed values reliably. If reused at scale, first request a labeled current field, then compare its absolute value in µA after rounding. Leave equivalent balance equations to a reviewer.
