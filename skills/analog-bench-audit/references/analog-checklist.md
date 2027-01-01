# Analog evidence checks

Use only the rows that can change a decision for this item. This is not an extra scorecard. Do not require a PDK for an ideal calculation, a corner sweep for a nominal claim, or a simulator when an independent calculation suffices. Respect the item's stated definitions before applying conventions.

## Trace a claim

For each decisive claim, match **design/revision → setup → measurement → acceptance rule**. Check which conditions the solver knew, then check the golden evidence separately. For multi-file items, cross-check the manifest against the design, actual testbench overrides, analysis enabled, log header and exported measurement. A matching filename or nominal value is not evidence of a matching run. Quote the condition, run ID or equation that settles the question. If an ambiguity matters, show two plausible readings and how their outcomes differ; do not manufacture missing data.

| Claim | What to check when relevant |
| --- | --- |
| DC and bias | Supply rails, common mode, differential vs single-ended swing, reference directions, loading and headroom. Does the operating region support the small-signal assumptions? Include base/gate currents and body effects only as the model requires. |
| Gain, bandwidth and stability | Distinguish open-loop gain, loop gain, closed-loop −3 dB bandwidth and unity crossing. Check feedback sign/factor, injection point, loading, preserved bias, phase convention and crossing selection. For the usual negative-feedback return ratio, PM = 180° + unwrapped phase at the specified 0 dB crossing. Do not substitute open-loop gain unless the setup justifies it. |
| Transient | Match step amplitude, edge, source impedance, load, initial state and time origin. For slew rate specify direction and interval. For settling check target, error band and its reference, observation window and **last re-entry** rather than first crossing. Do not infer between-sample behavior from coarse samples. |
| Noise | Identify input vs output, spectral density vs integrated RMS, one- vs two-sided conventions, band limits and gain versus frequency. For one-sided amplitude density e(f), RMS² = ∫ e(f)² df over the stated band. Convert output to input using the appropriate transfer before integration. |
| Distortion and spectra | Check signal frequency, amplitude convention, common mode and load. Match record length, sampling, coherent tones/window, bandwidth, harmonic count, aliases and reference (dBc vs dBFS). THD, THD+N and SFDR are not interchangeable. |
| PVT and mismatch | Match process sections, rails, temperature, load and revision to the required combinations. For an all-corner claim, one confirmed violation refutes it; one nominal pass cannot establish it. For yield check failure criteria, sample count, mismatch vs process variation, distributions, seeds and uncertainty where claimed. An observed pass fraction is not a confidence bound. |
| Power and energy | Check current sign, all required rails, bias/reference blocks, quiescent vs dynamic conditions and averaging window. Distinguish average power from energy per operation. |
| Simulation and layout | Match simulator/model versions, accessible include paths and sections, analyses actually enabled, stimulus, resolution and measurement expressions. Distinguish schematic from extracted results. Check DRC/LVS decks, exceptions, PEX corner, cell identity and pin mapping only for claims that depend on them. |

## Route the finding once

- A result-sensitive condition absent from the public query is usually Q2. A required model missing from a complete solver manifest is I1; an available setup whose fixed procedure cannot produce the quantity is I2.
- A nonmatching run alone cannot prove the golden result wrong. Ask for the matching run (G1 `not verified`) unless other evidence decides the claim. Check G2 separately against the complete reference inventory.
- A grader with no usable tolerance where one is needed is R1. A determinate rule that accepts a failed measurement as compliant is R2. Trace the binding rule on the same metric, units, conditions and rounding order. Check values immediately on either side of consequential thresholds; do not silently add a tolerance.
- Follow the policy's authorization rules. Never run a deck, retrieve a model, or upload private evidence just because this checklist mentions it.
