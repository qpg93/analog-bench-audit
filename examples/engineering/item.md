# OTA profile verification

## Solver-visible query
Use the provided Bench v3 profile for OTA rev B, schematic, 2 pF at TT and SS. Submit each corner’s phase margin in whole degrees and whether every rounded margin is ≥60°. The intended skill is operating the supplied measurement profile and checking all requested results.

## Solver-visible inputs (complete inventory)
Bench v3, rev B, required views and model sections installed for solvers. The fixed profile returns the specified margin for each selected corner. No other solver inputs.

## Solver-visible file: inputs/profile.txt
```
Unity negative feedback; 180° + unwrapped phase at the first descending return-ratio unity crossing. TT: 1.8 V / 27 °C. SS: 1.62 V / 125 °C. Load from output to ground. Round to whole degrees.
```

## Reviewer-only golden answer
TT 64°, SS 62°. Both pass.

## Reviewer-only submission rubric
80 points divided equally among requested corners for exact matches to independent Bench v3 measurements under the query conditions after rounding, and 20 independently for the correct overall decision from those measurements. Accept equivalent units.

## Reviewer-only evidence
Independent synthetic Bench v3 archive. Its complete inventory includes results for all requested conditions; only the following extract is shared for review. Profiles use inputs/profile.txt.

## Reviewer-only file: reference/runs.csv
```
run,profile,rev,view,corner,load_pF,margin_deg
AC1,Bench v3,B,schematic,TT,2,64
AC2,Bench v3,B,schematic,SS,2,58
```
