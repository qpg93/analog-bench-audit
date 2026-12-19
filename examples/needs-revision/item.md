# OTA stability selection

## Solver-visible query
Select one of the supplied OTA candidates that meets the stability specification. Submit its ID, the measured phase margin in degrees and the load you used. Briefly explain how capacitive loading moves the output pole and how phase at unity gain determines phase margin. Any supplied topology is allowed. The intended skill is selecting a design from AC measurements and interpreting the result.

- Platform: the supplied TwoPoleFixture v1 AC evaluator, profile AC-1.
- Conditions: nominal fixture model, 1.8 V, 27 °C.
- Load: 2.0 pF from output to ground.
- Phase margin must be at least 60.00°. Report to the nearest 0.01°; grade the reported value against that threshold without additional tolerance.

## Solver-visible input sheet (the entire solver package, in addition to the query)
AC-1 returns one AC trace for a selected candidate and capacitive load. Select OTA-A (folded cascode), OTA-B (two-stage), or OTA-C (two-stage variant) in the supplied evaluator. Use the first descending unity-gain crossing and report 180° plus the unwrapped open-loop phase at that crossing. Use the load specified by the query. The fixture's internal coefficients are not part of the solver inputs; AC-1 is accessible to solvers. No other solver-visible material is provided.

## Reviewer-only submission rubric
Award 70 measurement points for a correctly reported phase margin on AC-1 at 2.0 pF, with the candidate and load reported, only if it is at least 60.00°. Otherwise award zero for that criterion and mark the design noncompliant. Override this rule for any candidate other than OTA-A: give zero total credit even if the candidate meets every specification.
Award 30 explanation points if the answer explains both how capacitive loading moves an output pole and how phase at the unity-gain crossing relates to phase margin; award 15 for either concept alone and zero for neither. No checker is required to apply this rubric.

## Reviewer-only golden answer
Select OTA-A. Its reported AC-1 phase margin at 2.0 pF is 69.53°. A larger load can lower the output pole and increase phase lag near unity gain. The margin is 180° plus the unwrapped phase at the actual unity-gain crossing, so more lag at that crossing reduces the margin.

## Reviewer-only evidence
The records below give phase margin as 180° plus the unwrapped phase at the first descending unity-gain crossing. TwoPoleFixture is a synthetic small-signal fixture, not a transistor-level simulator. Each line is a separately calculated run for the named candidate and load.

Run **A-01** | OTA-A | TwoPoleFixture v1, AC profile AC-1 | nominal, 1.8 V, 27 °C, 2.0 pF | 69.53°

- **B-01** | OTA-B | TwoPoleFixture v1, profile AC-1 | nominal, 1.8 V, 27 °C, 2.0 pF | 65.59°
- **C-01** | OTA-C | TwoPoleFixture v1, profile AC-1 | nominal, 1.8 V, 27 °C, 2.0 pF | 51.90°
- **C-02** | OTA-C | TwoPoleFixture v1, profile AC-1 | nominal, 1.8 V, 27 °C, 1.0 pF | 65.59°
