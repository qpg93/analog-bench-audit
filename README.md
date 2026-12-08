# analog-bench-audit

Audit individual analog circuit design benchmark items with Python checks and LLM judges.

The unit of review is **one benchmark item**, not an entire benchmark or a model's submission. The goal is to give item authors a score out of 100, an evidence-backed explanation, and a list of issues to fix before publishing.

## What an item contains

- A prompt with the task, constraints, and expected deliverables.
- Any input files the solver is allowed to see.
- A private reference solution (golden answer), with supporting artifacts when applicable.
- A grading rubric that explains how to score a submission. This is separate from the policy used to audit the item itself.

Items may cover circuit knowledge, design workflows, tool use, or end-to-end design tasks.

## How an audit will work

Python checks will verify facts that can be tested directly, such as missing files, rubric consistency, or reference measurements from a simulator. An LLM judge will assess questions that need interpretation, such as whether a specification is ambiguous or whether the rubric accepts valid alternative designs. A versioned policy will combine the findings into a score and a separate publication status. If required checks cannot run, the report will mark the audit incomplete rather than treating missing evidence as a failure.

## Status

This is the initial project scaffold. The CLI and scoring pipeline are not implemented yet. The first milestone is to validate two example items—a circuit analysis problem and a simulatable design task—and produce a report that cites the evidence behind each finding.
