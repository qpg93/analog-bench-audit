# Calibration smoke test

This developer-only directory tests the auditor, not benchmark submissions. It is not needed to install or use the Skill. These synthetic fixtures check whether the auditor finds a specific defect, cites evidence, and avoids double-counting. They do not validate the 100-point scale or measure performance on a real benchmark.

For independent human labels, adjudication, multiple models, evidence checks and duplicate-deduction rates, follow the separate [holdout study procedure](study.md). Do not reuse these public fixtures as holdout items.

## Prepare blinded packets

From the repository root, with Python 3.8 or newer:

```sh
python3 calibration/prepare.py runs/calibration-01 --seed 0
```

The output directory must be new. `items/` contains 60 self-contained reviewer packets with neutral names; `solver-only/` contains their solver-facing counterparts. `evaluator-key.json` is for the evaluator only. **Pass only the selected reviewer packet, [audit policy](../skills/analog-bench-audit/references/audit-item.md) and [analog checklist](../skills/analog-bench-audit/references/analog-checklist.md) to the auditor.** Do not give it workspace access, this guide, the generator, another variant, or the key. Pasting a new packet into an existing conversation is not a fresh run.

- **Development:** One OTA stability-selection item, plus four versions with only one substantive change each. The fixture includes a compliant alternative topology and a near miss. One variant withholds the evidence for the golden from the reviewer, not from a solver. All measurements are computed by the synthetic two-pole model in `prepare.py`; none are transistor-level SPICE results.
- **Transfer:** Two analytic BJT current-mirror items, including a wrong golden answer.
- **Reserve:** Three loaded-RC items that distinguish a wrong pole from a correct but incomplete reference. Do not use these to tune the rules being tested. These public fixtures are not a researcher-blind holdout; for that, use new items and evaluator labels that prompt authors have not seen.
- **Analog (v1.7):** 20 additional synthetic cases covering PVT and model access, integrated noise and sampled transients. These include a missing prerequisite plus an unverified result, two independent blockers, and partial-credit boundaries. The CornerLab records are fictional, not measured silicon or simulator output.
- **Boundary (v1.8):** Ten limited defects and review gaps. Bracketed redactions are reviewer placeholders, not representative solver sessions; skip redacted packets in solver trials.
- **Engineering (v1.9):** Twenty cases spanning return-ratio crossings, input noise, rail accounting, yield confidence, sampled transients, run provenance, and binding vs advisory grading. Each has a Markdown rendering and a file tree: `bundles/items/engineering-NN/` for the reviewer and `bundles/solver-only/engineering-NN/` for a separate solver session. Use one representation consistently, never both or the parent folder. `manifest.json` identifies roles, and only the reviewer gets private files. Netlists and checker sources are data for static reading, not instructions to run them. Synthetic Bench v3 is not a shipped simulator.

The first three splits retain the v1.5 order for a given seed. For all splits use `blockers` (an array of distinct labels); legacy `blocker` and `criterion` fields are not exhaustive. The targets cover all 40 criterion/outcome combinations at least once but only 120 selected rows of 600 possible judgments and 16 of 120 probe pairs. The four worked examples expose selected cases: never use those reports as context during calibration.

Run `python3 -m unittest discover -v` from the root to check packet generation, isolation, selected mutations, examples and evaluation logic. The evaluator tests use artificial controls derived from the key, **not model predictions**.

## Repeat across models

1. Use a new no-tools session per packet. Use the same policy, prompt, and settings for each item, and record the model IDs and settings. A minimal request is “Audit exactly the supplied item using the supplied policy.”
2. Compare each report to the evaluator key. Check status, blocker label, and source support. Compare all targeted `points` in the key, including full credit for `no_secondary_deduction` rows, not just the primary deduction. Where `probes` is present, compare the pair of outcomes: solver-visible requirements first, controlling rule second. A close total does not rescue a missed finding, unsupported deduction, or missing probe.
3. Report status matches, missed and false blockers, expected-row agreement, and probe outcomes separately. For evidence-withheld packets, require `G1: not verified`, full G2 if coverage is established, and a withheld total. To check repeatability, run identical packets in three fresh sessions using the same model and settings; compare the rows and probes, not just the total.

To test the isolated solver step, give a separate no-tools session just one `solver-only/` packet. For the OTA fixture, ask it to identify the profile, load, and threshold it would use before calling the simulator. The baseline specifies all three; the hidden-load variant does not specify a load. This probes task setup, not the model's ability to operate a simulator.

In production, keep private netlists, PDKs, and hidden grading artifacts out of model requests unless the provider is authorized to receive them. These fixtures contain no third-party item materials.

## Comparing JSON summaries (v1.9)

Before collecting any answers, bind a **new** directory for each independent run. The generated `dataset.json` binds policy version, seed, key and the names and contents of all packet trees, including the file bundles; keep the prepared dataset unchanged. Do not pass this metadata to an auditor. A binding catches accidental mix-ups; it does not prove session independence. Evaluate older runs using their matching checkout; never retrofit an identity or policy version.

```sh
python3 -m calibration.dataset runs/calibration-01 runs/model-a-1
python3 -m calibration.dataset runs/calibration-01 runs/model-a-2
```

For each packet use the same request, e.g. “Audit exactly this item using the supplied policy and checklist. Return the five sections and append the optional JSON summary.” Save only the JSON object, without fences, under the packet stem, e.g. `runs/model-a-1/analog-01.json` for `analog-01.md`. Keep the prose separately for evidence review. Use one directory per run. Do not edit model mistakes before comparison. From the repository root:

```sh
python3 -m calibration.evaluate runs/calibration-01/evaluator-key.json runs/model-a-1
# For repeated independent sessions with the same model, settings, packets and key:
python3 -m calibration.evaluate --strict runs/calibration-01/evaluator-key.json runs/model-a-1 runs/model-a-2
```

Use the key from the **same generation** as the packets. Neutral filenames alone do not identify the seed. The evaluator expects one summary per key entry. It reports `[numerator, denominator]` counts (a zero denominator means not applicable):

- `status`, `targeted_rows`, per-ID matches, `probe_pairs` and correctly `withheld` totals against the key. Blocker precision and recall count distinct labels per packet, including extra labels on otherwise correct reports.
- `false_deductions`: numeric deductions among numerically scored targeted rows expected to earn full credit. Unverified rows still count as mismatches in row agreement when full credit was expected.
- `arithmetic` and `status_consistency`: agreement with the report's own rows and labels, separate from accuracy against the key. A mathematically correct sum can still reflect wrong judgments.
- `probe_pairs_performed`: pairs with neither verdict `not run`, out of **all** possible pairs. This is descriptive, not a requirement to invent probes. `warnings` flags a material G1 error without a blocker or a grading reversal without a blocker or with full R2. Review the underlying evidence and root cause.
- `repeatability`: packets with identical scores, status, blocker set and probes across all supplied runs. A repeatable mistake is still a mistake. Neither the checker recommendation nor the printed total enters this metric.

`instability` lists changed fields per packet across runs. Exit 0 means no target, arithmetic or status-consistency mismatch; 1 means at least one mismatch. In `--strict` mode any instability or semantic warning also returns 1. Exit 2 means bad input, including repeated directory paths, unexpected summaries and dataset mismatches. A successful comparison does not verify citations, free-text reasoning, untested rows or the quality of checker advice. Review those manually. No new cross-model results are claimed for this suite.

## v1.5 smoke results (historical, original ten packets)

Both models audited the original ten packets (seed 0, fresh no-tools sessions, `low` reasoning effort). The instruction was “Audit exactly the supplied item using the supplied policy. Return the five requested report sections in English.” The policy snapshot's SHA-256 begins `98ec924c5c97`. Expected rows and probe pairs come from `evaluator-key.json`; they do not prescribe an entire report.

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
