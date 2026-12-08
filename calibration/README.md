# Calibration smoke test

This developer-only directory tests the auditor, not benchmark submissions. It is not needed to install or use the Skill. These synthetic fixtures check whether the auditor finds a specific defect, cites evidence, and avoids double-counting. They do not validate the 100-point scale or measure performance on a real benchmark.

## Prepare blinded packets

From the repository root, with Python 3.8 or newer:

```sh
python3 calibration/prepare.py runs/calibration-01 --seed 0
```

The output directory must be new. `items/` contains ten self-contained reviewer packets with neutral names; `solver-only/` contains their solver-facing counterparts. `evaluator-key.json` is for the evaluator only. **Pass only the selected reviewer packet and the [audit policy](../skills/analog-bench-audit/references/audit-item.md) to the auditor.** Do not give it workspace access, this guide, the generator, another variant, or the key. Pasting a new packet into an existing conversation is not a fresh run.

- **Development:** One OTA stability-selection item, plus four versions with only one substantive change each. The fixture includes a compliant alternative topology and a near miss. One variant withholds the evidence for the golden from the reviewer, not from a solver. All measurements are computed by the synthetic two-pole model in `prepare.py`; none are transistor-level SPICE results.
- **Transfer:** Two analytic BJT current-mirror items, including a wrong golden answer.
- **Reserve:** Three loaded-RC items that distinguish a wrong pole from a correct but incomplete reference. Do not use these to tune the rules being tested. These public fixtures are not a researcher-blind holdout; for that, use new items and evaluator labels that prompt authors have not seen.

To test fixture generation and verify that each variant changes only the intended section, run `python3 -m unittest discover -s calibration`.

## Repeat across models

1. Use a new no-tools session per packet. Use the same policy, prompt, and settings for each item, and record the model IDs and settings. A minimal request is “Audit exactly the supplied item using the supplied policy.”
2. Compare each report to the evaluator key. Check status, blocker label, and source support. Compare all targeted `points` in the key, including full credit for `no_secondary_deduction` rows, not just the primary deduction. Where `probes` is present, compare the pair of outcomes: solver-visible requirements first, actual rubric second. A close total does not rescue a missed finding, unsupported deduction, or missing probe.
3. Report status matches, missed and false blockers, expected-row agreement, and probe outcomes separately. For the evidence-withheld packet, require `G1: not verified`, full G2 if coverage is established, and a withheld total. To check repeatability, run identical packets in three fresh sessions using the same model and settings; compare the rows and probes, not just the total.

To test the isolated solver step, give a separate no-tools session just one `solver-only/` packet. For the OTA fixture, ask it to identify the profile, load, and threshold it would use before calling the simulator. The baseline specifies all three; the hidden-load variant does not specify a load. This probes task setup, not the model's ability to operate a simulator.

In production, keep private netlists, PDKs, and hidden grading artifacts out of model requests unless the provider is authorized to receive them. These fixtures contain no third-party item materials.

## v1.5 smoke results

Both models audited all ten packets (seed 0, fresh no-tools sessions, `low` reasoning effort). The instruction was “Audit exactly the supplied item using the supplied policy. Return the five requested report sections in English.” The policy snapshot's SHA-256 begins `98ec924c5c97`. Expected rows and probe pairs come from `evaluator-key.json`; they do not prescribe an entire report.

| Model | Status matches | Targeted scorecard rows | Expected blockers with the expected label | Expected probe pairs |
| --- | ---: | ---: | ---: | ---: |
| `gpt-6.2-sol` | 10/10 | 20/20 | 5/5 | 4/4 |
| `gpt-5.6-terra` | 9/10 | 20/20 | 5/5 | 4/4 |

- Both models gave the hidden-load item **90/100**, deducting only Q2 and leaving the other targeted criteria intact. Both withheld the total for the missing run record (`G1: not verified`, `G2: 10`).
- On the reserve item with the correct numbers but no reference derivation, both assigned `G1: 15` and `G2: 0`. `gpt-5.6-terra` also flagged the rubric and called the item `needs_revision` rather than the key’s `ready`. The disputed judgment was whether the derivation rule was precise enough for fair grading and whether the explicitly allowed numeric partial credit was too generous.
- With `gpt-5.6-terra`, four OTA cases were each audited three times (the initial run plus two repeats). All twelve runs matched the expected statuses and targeted rows and reported a probes section. One run printed **80/100** even though its ten rows summed to **90**. The point allocations were stable for those cases; the printed total was not.

These are synthetic cases, not a measurement of accuracy on production items or proof that the 100-point scale is calibrated.

## v1.4 smoke results (historical)

One fresh no-tools review per final packet in the earlier seven-packet suite, with seed 0, `low` reasoning effort, and the same audit instruction. Findings and citations were compared to the evaluator key.

| Model | OTA status | Current-mirror status | Target blockers found with evidence | False blockers on non-defective packets |
| --- | ---: | ---: | ---: | ---: |
| `gpt-6.2-sol` | 5/5 | 2/2 | 4/4 | 0/3 |
| `gpt-5.6-terra` | 5/5 | 2/2 | 4/4 | 0/3 |

Both models withheld the total and marked G1 unverified when the OTA-A record was unavailable. They agreed on the hidden-load blocker but scored the item **80** and **55**, respectively; the second report applied the same root cause across more criteria. The baseline rubric probes were also not consistently reported. The status checks are more informative here than agreement on the total.

In a separate solver-only run, `gpt-5.6-terra` identified the baseline's 2.0 pF load and reported that the hidden-load variant omitted it. It performed no measurement. A first pass also found that the current-mirror fixture's original grading tolerance was wider than its requested precision; the table reports a rerun on the corrected fixture, not a blind holdout result. These smoke results do not establish repeatability or validate the scoring scale.
