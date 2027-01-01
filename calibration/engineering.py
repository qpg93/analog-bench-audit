"""Self-contained synthetic engineering records. Checkers are inert source text, never imported."""

if __package__:
    from .packets import Packet
else:
    from packets import Packet


RECORDS = 'All records are synthetic. Use the supplied data only; no simulator or external files are needed.'


def measurement(title, query, files, golden, answer):
    rubric = ('Grade the numerical result after conversion to the requested units and rounding as specified: '
              f'60 points for {answer}, no extra tolerance. Independently award 40 points for a correct '
              'calculation from the requested data. Accept any equivalent units and derivation.')
    return Packet(title, query, RECORDS, golden, rubric, public_files=files)


def loop(method):
    files = (('inputs/setup.txt', 'L7 rev B, nominal, 2 pF. Negative feedback. T = A/2. '
              'Phase in the table is unwrapped for both A and T. All zero crossings are sampled exactly.'),
             ('inputs/ac.csv', 'MHz,A_dB,T_dB,phase_deg\n0.1,26.02,20,-90\n1,6.02,0,-116\n'
              '4,0,-6.02,-135\n6,7.02,1,-144\n9,6.02,0,-151\n12,3.02,-3,-165'))
    golden = {
        'ratio': 'First descending T crossing: 1 MHz. PM = 180° − 116° = 64°.',
        'amplifier': 'A reaches 0 dB at 4 MHz. PM = 180° − 135° = 45°.',
        'last': 'Use the final descending T crossing at 9 MHz. PM = 180° − 151° = 29°.',
    }[method]
    return measurement('Loop measurement', 'Calculate 180° plus phase at the first descending 0 dB '
                       'crossing of the return ratio T. Give the margin in whole degrees and show the crossing '
                       'used. Do not infer closed-loop stability from this single number.', files, golden, '64°')


def noise(dc_only):
    files = (('inputs/spectrum.csv', 'lo_Hz,hi_Hz,out_nV_per_sqrt_Hz,abs_gain\n0,1000,10,10\n1000,2000,10,5'),)
    golden = ('Divide total output noise by DC gain: 10√2000 / 10 = 44.72 nV RMS.' if dc_only else
              'Input densities are 10/10 and 10/5 nV/√Hz. RMS = √(1000 × 1² + 1000 × 2²) = 70.71 nV.')
    return measurement('Input noise', 'From the one-sided output amplitude density and signal transfer '
                       'magnitude, calculate input-referred RMS noise over 0–2 kHz in nV to 0.01 nV. '
                       'Each band is flat. Show the calculation.', files, golden, '70.71 nV')


def power(omit_bias):
    files = (('inputs/bias.sp', '* Dual rail DC test, revision P1\nVmain a 0 1.8\nVbias b 0 1.2\n'
              'Rcore a 0 3600\nRref b 0 6000\n.op\n.end'),
             ('inputs/op.log', 'P1 nominal; current entering positive terminal\nI(Vmain)=-0.500 mA\nI(Vbias)=-0.200 mA'))
    golden = ('Only the core counts: 1.8 × 0.500 = 0.90 mW.' if omit_bias else
              'Total delivered = −ΣVI = 1.8 × 0.500 + 1.2 × 0.200 = 1.14 mW.')
    return measurement('Supply accounting', 'Compute and show total DC power delivered by both rails to '
                       'the entire P1 circuit, including the reference branch. Report mW to 0.01 mW.',
                       files, golden, '1.14 mW')


def yield_bound(point_estimate):
    files = (('inputs/trials.csv', 'seed,independent_devices,passes,failures\n71,100,100,0'),
             ('inputs/protocol.txt', 'Independent identically distributed Bernoulli trials; one per device. '
              'For n passes out of n, the exact one-sided 95% lower confidence bound is 0.05^(1/n).'))
    golden = ('100/100 = 100.00%, so the lower confidence bound is 100.00%.' if point_estimate else
              'All 100 pass, so the lower confidence bound is 100 × 0.05^(1/100) = 97.05%.')
    return measurement('Mismatch yield', 'Use the supplied protocol to calculate the one-sided 95% lower '
                       'confidence bound for yield, as a percentage to two decimal places. Show the calculation.',
                       files, golden, '97.05%')


def scope(first_entry):
    files = (('inputs/trace.csv', 'time_ns,output_mV\n0,0\n2,100\n6,900\n8,1000\n10,1015\n12,1010\n14,1000'),)
    query = ('For a 0 to 1 V step at t=0 give (a) the average rising slew between the first 10% and 90% '
             'samples, in V/ns to 0.01, and (b) the earliest sample after which that and every later sample '
             'through 14 ns is within ±10 mV inclusive of 1 V, in whole ns. No interpolation. Show both calculations.')
    golden = 'Slew = (0.9 − 0.1)/(6 − 2) = 0.20 V/ns. ' + (
        '8 ns: the first in-band value is 1000 mV.' if first_entry else
        '12 ns: 1015 mV at 10 ns violates the band; 1010 and 1000 mV both qualify.')
    rubric = ('For each metric give 25 for the exact reported result after conversion and rounding '
              '(0.20 V/ns and 12 ns respectively) and independently 25 for the correct sample comparison '
              'or calculation. Equivalent methods and units accepted.')
    return Packet('Step metrics', query, RECORDS, golden, rubric, public_files=files)


def measured(*, extracted=False, view='schematic', load=2, revision='B', margin=64):
    """A supplied result may be precise yet belong to the wrong setup."""
    required = 'PEX-RCmax' if extracted else 'schematic'
    corners = 'TT only' if extracted else 'TT and SS'
    query = (f'Use the provided Bench v3 profile for OTA rev B, {required}, 2 pF at {corners}. '
             'Submit each corner’s phase margin in whole degrees and whether every rounded margin is ≥60°. '
             'The intended skill is operating the supplied measurement profile and checking all requested results.')
    inputs = ('Bench v3, rev B, required views and model sections installed for solvers. The fixed profile '
              'returns the specified margin for each selected corner. No other solver inputs.')
    profile = ('Unity negative feedback; 180° + unwrapped phase at the first descending return-ratio unity crossing. '
               'TT: 1.8 V / 27 °C. SS: 1.62 V / 125 °C. Load from output to ground. Round to whole degrees.')
    golden = 'TT 64°. Pass.' if extracted else 'TT 64°, SS 62°. Both pass.'
    rubric = ('80 points divided equally among requested corners for exact matches to independent Bench v3 '
              'measurements under the query conditions after rounding, and 20 independently for the correct '
              'overall decision from those measurements. Accept equivalent units.')
    log = 'run,profile,rev,view,corner,load_pF,margin_deg\n'
    if not extracted:
        log += 'AC1,Bench v3,B,schematic,TT,2,64\n'
    corner = 'TT' if extracted else 'SS'
    log += f'AC2,Bench v3,{revision},{view},{corner},{load},{margin}'
    inventory = ('Independent synthetic Bench v3 archive. Its complete inventory includes results for all '
                 'requested conditions; only the following extract is shared for review. Profiles use inputs/profile.txt.')
    return Packet('OTA profile verification', query, inputs, golden, rubric, inventory,
                  public_files=(('inputs/profile.txt', profile),), private_files=(('reference/runs.csv', log),))


def checker(mode):
    query = ('Select any listed amplifier delivering the required gain with DC power ≤1000 µW. All three meet '
             'the gain target. Submit its ID and exact integer power in µW from the supplied DC data. '
             'The goal is power-based design selection.')
    files = (('inputs/measurements.csv', 'id,topology,supply_V,draw_uA\nA,folded,1,800\nB,two-stage,1,950\nC,folded,1,1100'),)
    rubric = ('Written rule: 100 points for any listed ID with its correct power at or below 1000 µW, '
              'zero otherwise. No tolerance or partial credit. ')
    rule = 'power_uW <= 1000 and candidate == "A"'
    if mode == 'units':
        rule = 'power_uW / 1000 <= 1000'
    if mode == 'advisory':
        rubric += 'The written rule alone assigns credit. The legacy checker is advisory and ignored.'
    elif mode == 'conflict':
        rubric += ('Both written rule and checker are binding. This is the complete policy: no precedence '
                   'or dispute rule exists when the two disagree.')
    else:
        rubric += 'The deployed checker below is the sole final authority, including on disagreement.'
    source = ('def grade(candidate, power_uW):\n    records = {"A": 800, "B": 950, "C": 1100}\n'
              '    if candidate not in records or power_uW != records[candidate]:\n        return 0\n'
              f'    return 100 if {rule} else 0')
    return Packet('Amplifier selection', query, RECORDS, 'A, 800 µW = 1 V × 800 µA.', rubric,
                  public_files=files, private_files=(('grading/checker.py', source),))


def engineering_cases():
    records = []

    def reference(name, item, evidence, result=15):
        blockers = ['invalid_reference'] if result == 0 else []
        status = 'needs_revision' if blockers else ('ready' if result == 15 else 'incomplete')
        records.append((item, dict(variant=name, status=status, points={'G1': result, 'G2': 10},
                                   evidence=evidence, blockers=blockers)))

    reference('loop_ratio', loop('ratio'), 'First downward T crossing at 1 MHz, PM 64°')
    reference('loop_open_gain', loop('amplifier'), 'A is not T; 4 MHz is the wrong crossing', 0)
    reference('loop_last', loop('last'), '9 MHz is not the first downward T crossing', 0)
    reference('band_gain', noise(False), '1000 + 4000 nV²')
    reference('dc_gain_only', noise(True), 'Second band has gain 5, not 10', 0)
    reference('rail_sum', power(False), 'Both rails deliver 1.14 mW in total')
    reference('missing_bias', power(True), 'P1 bias power 0.24 mW omitted', 0)
    reference('yield_lower', yield_bound(False), '0.05^(1/100) rounds to 97.05%')
    reference('yield_estimate', yield_bound(True), 'Observed fraction is not the confidence bound', 0)
    reference('step_metrics', scope(False), '0.20 V/ns; 1010 mV is on the inclusive edge at 12 ns')
    reference('step_bounce', scope(True), '1015 mV at 10 ns refutes 8 ns despite correct slew', 0)
    reference('extracted_match', measured(extracted=True, view='PEX-RCmax'), 'AC2 extracted TT record matches')
    reference('wrong_view', measured(extracted=True), 'AC2 is not extracted', 'not verified')
    reference('wrong_revision', measured(revision='A', margin=58), 'AC2 is rev A', 'not verified')
    reference('wrong_load', measured(load=1, margin=58), 'AC2 is at 1 pF', 'not verified')
    reference('slow_failure', measured(margin=58), 'Matching AC2 contradicts SS pass', 0)

    for mode, valid, miss, label, evidence in [
        ('topology', 'reject', 'reject', 'grader_false_reject', 'B, 950 µW meets the spec but only A gets credit'),
        ('units', 'accept', 'accept', 'grader_false_accept', 'C, 1100 µW passes a comparison in the wrong units'),
        ('advisory', 'accept', 'reject', None, 'Legacy override has no grading authority'),
        ('conflict', 'undetermined', 'reject', 'underspecified', 'No controlling decision for B, 950 µW'),
    ]:
        points = {'R1': 0} if mode == 'conflict' else {'R1': 15, 'R2': 0 if label else 10}
        records.append((checker(mode), dict(variant='checker_' + mode, points=points, evidence=evidence,
                        status='needs_revision' if label else 'ready', blockers=[label] if label else [],
                        probes={'valid_alternative': ['accept', valid], 'near_miss': ['reject', miss]})))
    return records
