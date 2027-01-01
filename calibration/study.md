# Independent audit study — v2.0 release protocol

**Status: tooling only. No independent study results or release approval.** This study tests the frozen v1.9 scoring policy. The 60 public packets are development fixtures, not the holdout. A study release and the policy version it evaluates are separate: never relabel responses after collection.

Use Python 3.8+ from the repository root. The commands are local and dependency-free. They neither call models nor send data. Keep the entire experiment under the ignored `runs/` directory, outside all model workspaces. The coordinator, not a model, operates this directory. Use approved providers and non-secret metadata only. Never include private PDKs or identifying logs without permission.

## 1. Prepare independent inputs

An independent curator supplies unseen, self-contained UTF-8 reviewer packets under `runs/holdout/`, one `.md` per item, including file-role labels and any pertinent attachment contents. No examiner key, comments about expected defects or other files. Use a mixture of blocked and non-blocked items. Include realistic coexisting defects, clean designs, incomplete evidence and grading alternatives. Record the sampling plan, item families and intended scope of inference before looking at results. Two packets are the structural minimum for both denominators, **not** a recommended sample size.

Prepare `runs/plan.json` in this format. Replace the illustrative values with two independently working analog engineers, a different adjudicator and at least two actual model IDs. Use pseudonymous human IDs. Confirm `independent_items` only after checking provenance and absence from training/tuning materials under your control.

```json
{
  "independent_items": true,
  "engineers": ["engineer-A", "engineer-B"],
  "adjudicator": "engineer-C",
  "models": {
    "model-version-A": "provider, reasoning and sampling settings",
    "model-version-B": "provider, reasoning and sampling settings"
  },
  "repeats": 3
}
```

```sh
python3 -m calibration.study prepare runs/study runs/holdout runs/plan.json
```

This creates a **new** study, copies the policy, checklist and prompt, assigns neutral case names in sorted input order and fingerprints the materials and plan. It rejects duplicates and exact public packet copies after whitespace normalization. It cannot prove novelty, professional credentials, independence or permission to share an item. Preserve the private source-to-case mapping separately.

## 2. Label and adjudicate before model runs

Give each engineer only `materials/` and their own `labels-1.json` or `labels-2.json`. Do not show the other engineer's labels or any model outputs. Fill every row with its exact anchor or `"not verified"`, all distinct blocker labels (`[]` if none), and a `basis` citing the decisive evidence and explaining deductions. Publication status follows from the scores and blockers. No blank judgments or invented numeric estimates.

```sh
python3 -m calibration.study disputes runs/study
```

The coordinator supplies the adjudicator with the items, both independent assessments, and the generated `adjudication.json`. Resolve every disagreement on scores or blocker sets with a complete final label and evidence in `basis`. Leave the generated empty item mapping intact if the two panels agree. Review any conflicting rationales even when scores agree. If the packet or scoring policy must change, start a new study; do not patch the frozen materials.

```sh
python3 -m calibration.study lock runs/study
```

Lock checks completeness, records pre-adjudication agreement and creates `runs/study/runs/model-NN-run-NN/` directories. The lock covers the panel and adjudication, not just the final answer. Keep a read-only copy of the locked inputs. Fingerprints detect accidental changes, not deliberate rewriting by the coordinator.

## 3. Collect all responses

For each assigned model, repeat and item, open a fresh no-tools session. Provide **only** `materials/prompt.txt`, `materials/audit-item.md`, `materials/analog-checklist.md` and that one `materials/case-NNNN.md`. Use the locked settings. Do not give directory access. Vary case order independently of defect labels. Save under the assigned run directory:

- `reports/case-NNNN.md`: the unedited prose response;
- `summaries/case-NNNN.json`: the appended object, without fences;
- `run.json`: fill `sessions` with a unique non-secret session reference for each case. Do not change any other fields.

Preserve raw responses privately. Do not repair answers, discard bad runs or create a new ID for a reused session. The tool requires complete structurally valid summaries. Missing/malformed outputs prevent a complete report; record their frequency and the affected model and case separately. Do not selectively retry for a better result. Arithmetic and status mistakes in structurally valid reports remain measurable.

## 4. Blind evidence review

```sh
python3 -m calibration.study review runs/study
```

This checks all runs and stages neutral folders in `runs/study/review/`. Inspect for identity clues in free text before claiming blinding; do not rewrite answers. Give qualified readers the frozen policy and checklist and one such folder at a time, not the mapping, model metadata, panel labels or other responses. Each reader completes `review.json`:

- `reviewer` and `notes`: pseudonymous reviewer ID and source-based explanation, including any disputed attribution or summary/prose mismatch.
- `supported`: for **every numeric row** enter `true` only if the cited source exists, matches the conditions and supports the stated judgment. Missing or irrelevant citations count as `false`. Not-verified rows are excluded, not rewarded.
- `duplicate_deductions`: list only extra deducted row IDs caused solely by a defect already counted elsewhere. If correcting the first defect leaves an independent problem, do not mark a duplicate. Use `[]` when none. Resolve disputed evidence reviews before aggregation and preserve the rationale.

## 5. Report and decide

```sh
python3 -m calibration.study report runs/study > runs/study-results.json
```

The command checks that review copies still match the source responses. It outputs aggregate counts, model IDs and settings, study fingerprints, and per-repeat counts without case text, session IDs, human names or notes. Check metadata before sharing. Each pair is `[numerator, denominator]`; zero denominators mean not applicable. Report both counts, not just percentages.

- `pre_adjudication_agreement`: engineer agreement on individual rows, blocker sets and statuses before resolution. `adjudicated` counts disputed packets.
- `missed_blocked_packets`: expected blocked items receiving **no** blocker / all expected blocked items. `false_blocked_packets`: non-blocked items receiving any blocker / all expected non-blocked items.
- `missed_labels`: missed blocker labels / expected labels. `spurious_labels`: extra labels / predicted labels. A wrong label can count in both even if the item was correctly stopped.
- `targeted_rows`: exact score agreement with the panel, across all ten rows including unverified. `row_repeatability`: rows identical across every repeat / all item-row pairs. `repeatability` also requires identical statuses, blocker sets and probes. Agreement alone does not establish correctness.
- `citation_support`: supported numeric rows / reviewed numeric rows. `duplicate_deductions`: redundant deductions / all numeric deductions. See the [smoke test](README.md) for arithmetic, status consistency and other counts. No probe accuracy is inferred from unconstrained probe choices.

A successful command means complete data, not a passing model. Repeats of a packet are not independent items. Report the number of distinct items and families, selection limits, malformed outputs, individual runs, disagreement and uncertainty. Review high-impact misses qualitatively. Decide whether each problem concerns the policy, the auditor, or an ambiguous label. **Do not change weights on this evidence alone**: document the rationale and test any proposed change on a new untouched set. Release v2.0 only after human review of the actual results and a publishable, privacy-checked report. Artificial unit-test controls do not count.
