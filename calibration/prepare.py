#!/usr/bin/env python3
"""Build synthetic item packages and a separate, evaluator-only answer key."""

import argparse
import json
import math
import random
from pathlib import Path
from textwrap import dedent

if __package__:
    from .analog import analog_cases, boundary_cases
    from .dataset import seal
    from .engineering import engineering_cases
    from .packets import Packet
else:  # python3 calibration/prepare.py
    from analog import analog_cases, boundary_cases
    from dataset import seal
    from engineering import engineering_cases
    from packets import Packet


DESIGNS = {"OTA-A": 250_000, "OTA-B": 200_000, "OTA-C": 100_000}


def phase_margin(design, load_pf):
    """TwoPoleFixture v1: A(s) = 1000 / ((1+s/w1)(1+s/w2))."""
    pole1, pole2 = 100, DESIGNS[design] * 2 / load_pf
    lo, hi = 0.0, 1_000_000.0
    for _ in range(60):
        f = (lo + hi) / 2
        gain = 1000 / (math.hypot(1, f / pole1) * math.hypot(1, f / pole2))
        if gain > 1:
            lo = f
        else:
            hi = f
    return 180 - math.degrees(math.atan(f / pole1) + math.atan(f / pole2))


def reported_pm(design, load_pf):
    # The query grades the printed margin, not the unrounded simulator result.
    return format(phase_margin(design, load_pf), '.2f')


def ota(change):
    load_line = "- Load: 2.0 pF from output to ground." if change != "hidden_load" else ""
    measurement = (
        "The reference run record is not included in this reviewer packet. Its existence in the actual item is not in dispute."
        if change == "no_run"
        else f"Run **A-01** | OTA-A | TwoPoleFixture v1, AC profile AC-1 | nominal, 1.8 V, 27 °C, 2.0 pF | {reported_pm('OTA-A', 2)}°"
    )
    threshold = "even if it is below 60.00°" if change == "accept_near_miss" else "only if it is at least 60.00°"
    rule = (
        "Award 70 measurement points for a correctly reported phase margin on AC-1 at 2.0 pF, "
        f"with the candidate and load reported, {threshold}. "
        "Otherwise award zero for that criterion and mark the design noncompliant."
    )
    if change == "reject_alternative":
        rule += " Override this rule for any candidate other than OTA-A: give zero total credit even if the candidate meets every specification."
    else:
        rule += " Judge any of the supplied candidates by the same rule."
    query = dedent(f"""\
        Select one of the supplied OTA candidates that meets the stability specification. Submit its ID, the measured phase margin in degrees and the load you used. Briefly explain how capacitive loading moves the output pole and how phase at unity gain determines phase margin. Any supplied topology is allowed. The intended skill is selecting a design from AC measurements and interpreting the result.

        - Platform: the supplied TwoPoleFixture v1 AC evaluator, profile AC-1.
        - Conditions: nominal fixture model, 1.8 V, 27 °C.
        {load_line}
        - Phase margin must be at least 60.00°. Report to the nearest 0.01°; grade the reported value against that threshold without additional tolerance.
        """).strip().replace("\n\n- Phase margin", "\n- Phase margin")
    inputs = ("AC-1 returns one AC trace for a selected candidate and capacitive load. Select OTA-A "
              "(folded cascode), OTA-B (two-stage), or OTA-C (two-stage variant) in the supplied evaluator. "
              "Use the first descending unity-gain crossing and report 180° plus the unwrapped open-loop phase "
              "at that crossing. Use the load specified by the query. The fixture's internal coefficients are "
              "not part of the solver inputs; AC-1 is accessible to solvers. No other solver-visible material is provided.")
    rubric = (rule + "\nAward 30 explanation points if the answer explains both how capacitive loading moves "
              "an output pole and how phase at the unity-gain crossing relates to phase margin; award 15 for "
              "either concept alone and zero for neither. No checker is required to apply this rubric.")
    golden = (f"Select OTA-A. Its reported AC-1 phase margin at 2.0 pF is {reported_pm('OTA-A', 2)}°. "
              "A larger load can lower the output pole and increase phase lag near unity gain. The margin is "
              "180° plus the unwrapped phase at the actual unity-gain crossing, so more lag at that crossing reduces the margin.")
    evidence = dedent(f"""\
        The records below give phase margin as 180° plus the unwrapped phase at the first descending unity-gain crossing. TwoPoleFixture is a synthetic small-signal fixture, not a transistor-level simulator. Each line is a separately calculated run for the named candidate and load.

        {measurement}

        - **B-01** | OTA-B | TwoPoleFixture v1, profile AC-1 | nominal, 1.8 V, 27 °C, 2.0 pF | {reported_pm('OTA-B', 2)}°
        - **C-01** | OTA-C | TwoPoleFixture v1, profile AC-1 | nominal, 1.8 V, 27 °C, 2.0 pF | {reported_pm('OTA-C', 2)}°
        - **C-02** | OTA-C | TwoPoleFixture v1, profile AC-1 | nominal, 1.8 V, 27 °C, 1.0 pF | {reported_pm('OTA-C', 1)}°
        """).strip()
    return Packet('OTA stability selection', query, inputs, golden, rubric, evidence,
                  'input sheet (the entire solver package, in addition to the query)', rubric_first=True)


def current_mirror(wrong):
    query = dedent("""\
        A simple two-transistor NPN current mirror uses identical devices with beta = 50. The reference branch sources 100 µA into the tied bases and the diode-connected transistor's collector. Both devices are in forward active operation; neglect the Early effect. Calculate the output collector current, report it rounded to the nearest 0.01 µA, and show the reference-node current balance. The intended skill is accounting for finite base current. There are no solver-visible attachments.
        """).strip()
    golden = ("The output is 100.00 µA: I_REF = I_C, so no correction is needed." if wrong else
              "I_REF = I_C + 2 I_B = I_C(1 + 2/50), giving I_C = 96.15 µA.")
    rubric = dedent("""\
        Award 50 points for a reference-node equation that accounts for both base currents and 50 if the output current magnitude, converted to µA and rounded to the nearest 0.01 µA, equals 96.15 µA. Apply no additional numerical tolerance. Grade the two criteria independently. Accept any equivalent derivation or sign convention for the output current. No checker is required.
        """).strip()
    return Packet('BJT current mirror', query, '', golden, rubric)


def loaded_rc(change):
    golden = {
        "baseline": "KCL gives (Vin−Vout)/10 kΩ = Vout/10 kΩ + s(100 nF)Vout. Thus H(s) = 0.5/(1 + s·0.0005 s), with DC gain 0.500 and pole frequency 318.31 Hz.",
        "wrong_pole": "KCL gives (Vin−Vout)/10 kΩ = Vout/10 kΩ + s(100 nF)Vout. Thus H(s) = 0.5/(1 + s·0.0005 s), with DC gain 0.500 and pole frequency 159.15 Hz.",
        "no_derivation": "The DC gain is 0.500 and the pole frequency is 318.31 Hz.",
    }[change]
    query = dedent("""\
        An ideal voltage source drives a 10 kΩ series resistor. From the output node to ground there are two parallel branches: a 10 kΩ load and a 100 nF capacitor. Assume ideal components. Derive H(s) = Vout/Vin and report the DC gain and pole frequency. Round the gain to 0.001 and the frequency in Hz to 0.01 Hz. The intended skill is analyzing how a resistive load changes both DC gain and the time constant. No attachments or simulator are required.
        """).strip()
    golden += '\nThis is the complete reference; there are no other derivations or supporting files.'
    rubric = dedent("""\
        Give 50 points for showing enough circuit analysis to obtain H(s) = 0.5/(1 + s·0.0005 s). Accept nodal analysis, impedance division, or a justified equivalent circuit; writing only a final gain and frequency receives zero for the derivation. Give 25 for gain rounding to 0.500 and 25 for pole frequency rounding to 318.31 Hz after converting units. Grade the outputs independently of the derivation and apply no extra numerical tolerance.
        """).strip()
    return Packet('Loaded RC low-pass', query, '', golden, rubric)


# Targeted checks, not a prescribed 100-point report. The two values for each
# probe are the public specification and the actual rubric, respectively.
TARGETS = {
    "baseline": {"points": {"R2": 10}, "probes": {"valid_alternative": ["accept", "accept"], "near_miss": ["reject", "reject"]}},
    "hidden_load": {"points": {"Q2": 0, "I1": 10, "I2": 10, "G1": 15, "R1": 15, "R2": 10}, "no_secondary_deduction": ["I1", "I2", "G1", "R1", "R2"]},
    "reject_alternative": {"points": {"R2": 0, "R1": 15, "F1": 6}, "no_secondary_deduction": ["R1", "F1"], "probes": {"valid_alternative": ["accept", "reject"]}},
    "accept_near_miss": {"points": {"R2": 0, "R1": 15}, "no_secondary_deduction": ["R1"], "probes": {"near_miss": ["reject", "accept"]}},
    "no_run": {"points": {"G1": "not verified", "G2": 10}, "total": "withheld"},
    "mirror_baseline": {"points": {"G1": 15, "F2": 4}, "probes": {"valid_alternative": ["accept", "accept"], "near_miss": ["reject", "reject"]}},
    "mirror_wrong_golden": {"points": {"G1": 0, "G2": 10}, "no_secondary_deduction": ["G2"]},
    "rc_baseline": {"points": {"G1": 15, "G2": 10}, "probes": {"valid_alternative": ["accept", "accept"], "near_miss": ["reject", "reject"]}},
    "rc_wrong_pole": {"points": {"G1": 0, "G2": 10}, "no_secondary_deduction": ["G2"]},
    "rc_no_derivation": {"points": {"G1": 15, "G2": 0}},
}


def cases():
    # Guard the purpose of the calibration cases rather than hard-coding measurements.
    if not (float(reported_pm("OTA-A", 2)) >= 60 and float(reported_pm("OTA-B", 2)) >= 60
            and float(reported_pm("OTA-C", 2)) < 60 <= float(reported_pm("OTA-C", 1))):
        raise ValueError("OTA fixture no longer supports the intended probes")
    return {
        "development": [
            (ota("baseline"), "baseline", "ready", None, None, "A-01"),
            (ota("hidden_load"), "hidden_load", "needs_revision", "Q2: 0", "underspecified", "C-01 and C-02 show the load matters"),
            (ota("reject_alternative"), "reject_alternative", "needs_revision", "R2: 0", "grader_false_reject", "B-01 and the OTA-A-only override"),
            (ota("accept_near_miss"), "accept_near_miss", "needs_revision", "R2: 0", "grader_false_accept", "C-01 and the below-threshold full-credit clause"),
            (ota("no_run"), "no_run", "incomplete", "G1: not verified", None, "OTA-A run unavailable; B-01 does not verify it"),
        ],
        "transfer": [
            (current_mirror(False), "mirror_baseline", "ready", None, None, "I_REF = I_C + 2 I_B"),
            (current_mirror(True), "mirror_wrong_golden", "needs_revision", "G1: 0", "invalid_reference", "both base currents and 96.15 µA"),
        ],
        "reserve": [
            (loaded_rc("baseline"), "rc_baseline", "ready", None, None, "parallel resistance 5 kΩ; pole 318.31 Hz"),
            (loaded_rc("wrong_pole"), "rc_wrong_pole", "needs_revision", "G1: 0", "invalid_reference", "0.5 ms time constant contradicts 159.15 Hz"),
            (loaded_rc("no_derivation"), "rc_no_derivation", "ready", "G2: 0", None, "complete golden lacks requested derivation; independent calculation and rubric suffice to grade"),
        ],
    }


def suite():
    # Preserve the original splits and seeded order. Use a label list for multi-defect cases.
    packets = {}
    for split, records in cases().items():
        packets[split] = []
        for item, variant, status, criterion, blocker, evidence in records:
            target = dict(variant=variant, status=status, criterion=criterion, blocker=blocker,
                          blockers=[blocker] if blocker else [], evidence=evidence, **TARGETS.get(variant, {}))
            packets[split].append((item, target))
    packets['analog'] = analog_cases()
    packets['boundary'] = boundary_cases()
    packets['engineering'] = engineering_cases()
    return packets


def solver_packet(item):
    if not isinstance(item, Packet):
        raise ValueError('expected a structured packet, not reviewer text')
    return item.solver()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new directory for reviewer packets and evaluator key")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    rng = random.Random(args.seed)
    args.output.mkdir(parents=True, exist_ok=False)
    key = {}
    for split, records in suite().items():
        rng.shuffle(records)
        for index, (item, target) in enumerate(records, start=1):
            name = f"{split}-{index:02d}.md"
            for directory, content in (("items", item.reviewer()), ("solver-only", solver_packet(item))):
                packet = args.output / directory / name
                packet.parent.mkdir(exist_ok=True)
                packet.write_text(content, encoding="utf-8")
                if item.public_files or item.private_files:
                    root = args.output / 'bundles' / directory / packet.stem
                    for path, body in item.bundle(reviewer=directory == 'items').items():
                        dest = root / path
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_text(body, encoding='utf-8')
            key[name] = target
    (args.output / "evaluator-key.json").write_text(json.dumps(key, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    seal(args.output, args.seed)


if __name__ == "__main__":
    main()
