# Changelog

## Unreleased — v2.0 study preparation

- Added a local [independent study workflow](calibration/study.md) to freeze inputs, collect two engineering labels, resolve disagreements, check repeated model sessions and aggregate human evidence reviews.
- The scoring policy remains v1.9. Independent holdout data, human adjudication, actual multi-model results and the release decision are pending. No weight changes or accuracy claims.

## v1.9

- Added a per-condition evidence trace and an [all-corners worked example](examples/engineering/audit-report.md). Explain the first repair and the remaining independent defect before deducting twice.
- Distinguished deployed, advisory and conflicting graders. Trace the controlling rule, including units and rounding, without automatically executing item code.
- Expanded the suite to 60 packets. Twenty also render as isolated file trees with manifests, synthetic measurements, circuit inputs or checker source. Dataset identity now covers both renderings. Test coverage is not model accuracy.

## v1.8

- Render solver packets from public fields, not reviewer Markdown. Check the OTA threshold on the reported margin.
- Added ten boundary packets covering the remaining scoring anchors. Bind runs to frozen dataset identities, reject repeated run paths and report unstable fields and probe coverage.
- Added opt-in strict evaluation and semantic warnings for contradictory audit judgments. No changes to point weights, blocker precedence or the JSON fields. Earlier summaries remain valid; evaluate earlier runs with their matching release.

## v1.7

- Added a selective [analog checklist](skills/analog-bench-audit/references/analog-checklist.md) for matching circuit claims to operating conditions and evidence. No new criteria or mandatory simulations.
- Expanded the synthetic suite from 10 to 30 packets. The new split covers corner failures and missing evidence, noise integration, sampled settling, grading boundaries and independent defects. The evaluator key uses `blockers` for multiple labels.
- Added [summary comparison and repeatability checks](calibration/README.md), including separate arithmetic and judgment metrics. Historical model results are unchanged; the expanded suite has not been validated against production items.
- Added repository CI and synchronized the four quick starts. Existing Markdown-only use remains supported.

## v1.6

- Distinguished R2 equivalence from ambiguous grading, partial credit from acceptance, and publication blockers from score deductions.
- Added optional JSON summaries, a [schema](schemas/audit-report.schema.json), a dependency-free [validator](scripts/validate_report.py) and full worked examples of all three publication decisions.
- Made packet separation fail closed when a boundary is missing, including under optimized Python. Enabled root-level test discovery.

## v1.5

- Original ten-packet calibration suite, root-cause scoring, grading probes and the unscored checker recommendation. See the [historical report excerpt](examples/audit-report.md).
