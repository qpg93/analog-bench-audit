# Calibration smoke test

Check whether an auditor finds a specific defect and cites evidence for it, rather than merely producing a lower score. These synthetic fixtures exercise the audit workflow; they do not validate the 100-point scale or measure performance on a real benchmark.

## Prepare blinded packets

From the repository root, with Python 3.8 or newer:

```sh
python3 calibration/prepare.py runs/calibration-01 --seed 0
```

The output directory must be new. `items/` contains seven self-contained reviewer packets with neutral names; `solver-only/` contains their solver-facing counterparts. `evaluator-key.json` is for the evaluator only. **Pass only the selected reviewer packet and the [audit policy](../skills/analog-bench-audit/references/audit-item.md) to the auditor.** Do not give it workspace access, this guide, the generator, another variant, or the key. Pasting a new packet into an existing conversation is not a fresh run.

- **Development:** One OTA stability-selection item, plus four versions with only one substantive change each. The fixture includes a compliant alternative topology and a near miss. One variant withholds the evidence for the golden from the reviewer, not from a solver. All measurements are computed by the synthetic two-pole model in `prepare.py`; none are transistor-level SPICE results.
- **Transfer:** Two analytic BJT current-mirror items. Freeze the policy before using these to see whether the same rules transfer beyond OTA. These public fixtures are not a researcher-blind holdout; for that, set aside new items and labels that prompt authors have not seen.

To test fixture generation and verify that each variant changes only the intended section, run `python3 -m unittest discover -s calibration`.

## Repeat across models

1. Use a new no-tools session per packet. Use the same policy, prompt, and settings for each item, and record the model IDs and settings. A minimal request is “Audit exactly the supplied item using the supplied policy.”
2. Compare each report to the evaluator key. Check the publication status, the targeted criterion when supplied, the blocker label, and whether a cited source actually supports the finding. Extra confirmed blockers on the clean or evidence-withheld items are false positives. A missed or misclassified blocker is not rescued by a close total score.
3. Report status matches, missed blockers, false blockers on non-defective packets, and supported target evidence separately. For the evidence-withheld packet, also confirm that the report withholds the total and does not mark the golden as wrong. Run unchanged packets again if checking repeatability within a model.

To test the isolated solver step, give a separate no-tools session just one `solver-only/` packet. For the OTA fixture, ask it to identify the profile, load, and threshold it would use before calling the simulator. The baseline specifies all three; the hidden-load variant does not specify a load. This probes task setup, not the model's ability to operate a simulator.

In production, keep private netlists, PDKs, and hidden grading artifacts out of model requests unless the provider is authorized to receive them. These fixtures contain no third-party item materials.

## v1.4 smoke results

One fresh no-tools review per final packet, with seed 0, `low` reasoning effort, and the same audit instruction. Findings and citations were compared to the evaluator key.

| Model | OTA status | Current-mirror status | Target blockers found with evidence | False blockers on non-defective packets |
| --- | ---: | ---: | ---: | ---: |
| `gpt-6.2-sol` | 5/5 | 2/2 | 4/4 | 0/3 |
| `gpt-5.6-terra` | 5/5 | 2/2 | 4/4 | 0/3 |

Both models withheld the total and marked G1 unverified when the OTA-A record was unavailable. They agreed on the hidden-load blocker but scored the item **80** and **55**, respectively; the second report applied the same root cause across more criteria. The baseline rubric probes were also not consistently reported. The status checks are more informative here than agreement on the total.

In a separate solver-only run, `gpt-5.6-terra` identified the baseline's 2.0 pF load and reported that the hidden-load variant omitted it. It performed no measurement. A first pass also found that the current-mirror fixture's original grading tolerance was wider than its requested precision; the table reports a rerun on the corrected fixture, not a blind holdout result. These smoke results do not establish repeatability or validate the scoring scale.
