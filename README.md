# analog-bench-audit

[简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [Français](README.fr.md)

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

See an [example audit report](examples/audit-report.md) for the scorecard, blocker, and grading probes. The score is a review aid, not a validated measurement. The optional [calibration smoke test](calibration/README.md) tests the auditor with blinded synthetic cases; it is not needed to use the Skill.

## License

[MIT](LICENSE). If you redistribute the Skill by itself, include the copyright and license notice.
