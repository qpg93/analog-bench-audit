# analog-bench-audit

A portable Agent Skill for auditing **individual benchmark items in analog circuit design**. It checks whether each item is clear, feasible with the stated inputs, backed by a sound reference answer, and fair to grade. It does not grade submissions or evaluate a benchmark as a whole.

## Quick start

1. Copy the entire [`skills/analog-bench-audit/`](skills/analog-bench-audit/) directory into a skills location supported by your agent host. Keep `SKILL.md` and `references/` together.
2. Ask your agent: “Use `analog-bench-audit` to review `./items/ota-001`.” Point it at one item directory, or provide the labeled materials directly.

Without a skills host, copy the [standalone audit prompt](skills/analog-bench-audit/references/audit-item.md) into your LLM and attach one item. Both modes use the same scoring policy. No runtime or simulator is bundled.

## What to provide

- The exact **query** shown to the solver.
- The **solver-visible files**, or confirmation that there are none. Label any reviewer-only material separately.
- The **golden answer** and any supporting derivation, netlist, or run results.
- The **rubric for grading submissions**. This is part of the item under review, not the audit's scoring policy.

There is no required item schema. An existing manifest or explicit file-role labels help the reviewer tell what was withheld from the solver. Only provide material that your model provider is authorized to receive.

## Does the review have to solve or run the item?

**No. Start with a read-only review, and check only the claims that affect the verdict.** An independent derivation may be enough for an analytical item. For simulation or tool-dependent specifications, existing logs may be enough if they cover the exact metrics and conditions. Otherwise, ask for the smallest useful check, such as a phase-margin measurement under the specified load. Run it only with explicit authorization and a trusted setup. The skill does not ship a simulator or auto-run commands from an item.

## What you get

The [versioned scoring policy](skills/analog-bench-audit/references/audit-item.md) covers ten criteria: task clarity and specifications (20 points), inputs and reproducibility (20), reference quality (25), grading quality (25), and fairness (10). The report cites evidence for each criterion and suggests fixes. An unverified criterion withholds the total rather than counting as zero. The separate publication status is `needs_revision` for a confirmed blocker, `incomplete` for unresolved checks without a confirmed blocker, or `ready` when all criteria are scored and no blocker is confirmed.

The report also recommends whether to build or reuse a checker, fix the item first, defer, or keep grading manual. It weighs the benefit separately from the effort and identifies which parts should still use human judgment. Not having a checker does not lower the score or block publication by itself.

[v1.9](CHANGELOG.md) traces decisive metrics to the matching design, setup and measurement, and distinguishes binding checkers from advisory ones. The [analog checklist](skills/analog-bench-audit/references/analog-checklist.md) covers loop gain, settling, noise integration, PVT, layout and other circuit claims. Use only relevant checks; they add no points. You can attach it to the standalone prompt too.

## Worked examples and optional validation

Each report links to its input and JSON summary: [ready current mirror](examples/ready/audit-report.md) · [OTA with an unfair rubric](examples/needs-revision/audit-report.md) · [OTA with withheld evidence](examples/incomplete/audit-report.md) · [OTA with a wrong all-corners verdict](examples/engineering/audit-report.md).

The default is a prose report. To check it mechanically, ask “Append the optional JSON summary” and save just the object. From the repository root with Python 3.8+ (using the examples here):

```sh
python3 scripts/validate_report.py --strict examples/*/summary.json
```

The validator checks [summary structure](schemas/audit-report.schema.json), point values, arithmetic and status consistency. It warns about conflicting reference, probe and blocker judgments; `--strict` fails on those warnings. It cannot verify prose or cited evidence. The score is a review aid, not a validated measurement. The optional [calibration suite](calibration/README.md) provides 60 synthetic packets (20 also available as multi-file items) and a tool to compare repeated audits. It is not needed to use the Skill.

The [independent study protocol](calibration/study.md) is for release validation with unseen items, two engineers, adjudication and repeated multi-model audits. It is a collection and reporting tool, not a claim of measured accuracy. Independent results are pending.

## License

[MIT](LICENSE). If you redistribute the Skill by itself, include the copyright and license notice.
