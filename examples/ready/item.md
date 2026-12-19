# BJT current mirror

## Solver-visible query
A simple two-transistor NPN current mirror uses identical devices with beta = 50. The reference branch sources 100 µA into the tied bases and the diode-connected transistor's collector. Both devices are in forward active operation; neglect the Early effect. Calculate the output collector current, report it rounded to the nearest 0.01 µA, and show the reference-node current balance. The intended skill is accounting for finite base current. There are no solver-visible attachments.

## Reviewer-only golden answer
I_REF = I_C + 2 I_B = I_C(1 + 2/50), giving I_C = 96.15 µA.

## Reviewer-only submission rubric
Award 50 points for a reference-node equation that accounts for both base currents and 50 if the output current magnitude, converted to µA and rounded to the nearest 0.01 µA, equals 96.15 µA. Apply no additional numerical tolerance. Grade the two criteria independently. Accept any equivalent derivation or sign convention for the output current. No checker is required.
