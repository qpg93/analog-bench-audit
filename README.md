# analog-bench-audit

Audit individual analog circuit design benchmark items with a reusable LLM prompt.

The unit of review is **one benchmark item**, not an entire benchmark or a model's submission. The goal is to give item authors a score out of 100, an evidence-backed explanation, and a list of issues to fix before publishing.

## What an item contains

- A prompt with the task, constraints, and expected deliverables.
- Any input files the solver is allowed to see.
- A private reference solution (golden answer), with supporting artifacts when applicable.
- A grading rubric that explains how to score a submission. This is separate from the policy used to audit the item itself.

Items may cover circuit knowledge, design workflows, tool use, or end-to-end design tasks.

## Quick start

1. Copy [the audit prompt](prompts/audit-item.md) into your LLM of choice.
2. Append or attach one item package. Label the query, solver-visible files, golden answer, and grading rubric. Include any verification logs or measurements you want the reviewer to assess, and mark reviewer-only material. Only share material the model provider is authorized to receive.
3. Read the scorecard and publication status separately. Fix blockers first, then rerun the audit on the revised item. If key evidence was unavailable, the review withholds the total rather than counting unverified criteria as zero.

This is a prompt-only workflow: there is no CLI or bundled simulator. The prompt can review supplied simulation evidence, but a model's report is not a substitute for running the testbench.

## How to test the prompt

The scoring anchors make the rubric more explicit, but the weights and model judgments have not been empirically calibrated. Treat the score as a review aid, not a validated measurement of item quality.

Audit an original item and a copy with one known change in separate sessions without telling the model which is which. For example, remove a load condition that changes pass/fail, introduce an error that flips the golden answer's compliance verdict, or change the rubric to reject a compliant alternative topology. Check whether the report identifies the affected criterion, cites the right evidence, and flags the blocker on the changed copy without flagging it on the original. Repeat a few unchanged items to check whether the criterion scores and blocker decisions are stable.
