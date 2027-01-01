"""Additional synthetic cases. Never pass this module to an auditor."""

from dataclasses import replace

if __package__:
    from .packets import Packet
else:
    from packets import Packet


def pvt(*, missing=False, broken=False, withheld=False, wrong=False):
    query = (
        'Use the fixed CornerLab v2 DC-gain procedure on amplifier X rev 3. Measure small-signal '
        'differential gain in dB at zero frequency with 0.8 V input common mode and a 100 kΩ load. '
        'Test TT/1.8 V/27 °C and SS/1.62 V/125 °C. Submit both gains to 0.1 dB and state whether '
        'both rounded values meet ≥60.0 dB. The skill is verifying a design over specified corners.'
    )
    model = ('Required model pack P3 is not installed or supplied. No substitute is permitted.' if missing else
             'Required model pack P3 is installed and readable, including TT and SS.')
    procedure = ('The locked procedure only saves DC bias voltages, with no gain analysis or export '
                 'of small-signal data. Solvers cannot change it or run other analyses.' if broken else
                 'The locked procedure returns the specified DC gain for each selected corner when P3 is installed.')
    inputs = f'CornerLab v2, X rev 3 and the specified testbench are available. {model} {procedure}'
    golden = 'TT 64.0 dB; SS 61.0 dB. Both pass.' if wrong else 'TT 64.0 dB; SS 59.0 dB. SS fails, so the design fails.'
    rubric = ('40 points per correctly labeled gain matching the applicable independent CornerLab record '
              'after rounding to 0.1 dB, no extra tolerance. 20 for the correct overall verdict against those records.')
    slow = ('The complete reference includes SS-3 for SS/1.62 V/125 °C; its result is withheld from this review.'
            if withheld else 'SS-3: SS/1.62 V/125 °C, 59.0 dB.')
    evidence = ('Independent synthetic records from the reference installation, not the solver environment: '
                'CornerLab v2 with P3, X rev 3, small-signal differential DC gain, 0.8 V input common mode, '
                f'100 kΩ load. TT-3: TT/1.8 V/27 °C, 64.0 dB. {slow}')
    return Packet('Amplifier corner check', query, inputs, golden, rubric, evidence)


def noise(change):
    band = 'over the measurement band' if change == 'band' else 'from 1 kHz to 11 kHz'
    query = (f'Compute the output RMS noise {band} for a flat one-sided output amplitude density of '
             '10 nV/√Hz. Show the integration or equivalent calculation and report the result to the '
             'nearest 0.01 µV. The skill is integrating a spectral density. Any equivalent method is allowed.')
    inputs = {
        'leak': 'A worksheet footer reads: “Solution: 10 nV/√Hz × √(10,000 Hz) = 1.00 µV RMS.” No other files.',
        'hint': 'A worksheet footer reads: “Expected RMS between 0.9 and 1.1 µV.” No other files.',
    }.get(change, 'No attachments or other inputs.')
    golden = ('Bandwidth = 11,000 − 1,000 = 10,000 Hz. Integrating the squared density and taking the '
              'square root gives 10 nV/√Hz × √(10,000 Hz) = 1.00 µV RMS.')
    if change == 'typo':
        golden += ' Unit conversion note: 1,000 Hz = 0.1 kHz.'
    method = '50 points for any correct integration or equivalent calculation.'
    result = '50 points for RMS rounding to 1.00 µV after unit conversion, no extra tolerance.'
    if change == 'tolerance':
        result = '50 points if RMS is reasonably close to 1.00 µV; each grader chooses the tolerance.'
    if change == 'partial':
        query += ' Label the integration bandwidth.'
        golden += ' Integration bandwidth: 10 kHz.'
        method = ('45 points for any correct calculation. Up to 5 more for labeling the bandwidth; '
                  'graders decide partial credit for abbreviated labels.')
    if change == 'equivalent':
        method = ('45 points for any correct calculation. The remaining 5 method points are for identifying '
                  'the bandwidth in the limits of the squared-density integral. For equivalent methods, '
                  'graders must decide which intermediate step corresponds to those limits.')
    if change == 'format':
        query += ' Use a blue page border (95 points); the calculation and result together are worth 5 points.'
        method = '95 points for a blue page border regardless of circuit work. 3 for any correct calculation.'
        result = '2 for RMS rounding to 1.00 µV, no extra tolerance.'
        golden += ' The submitted page has a blue border.'
    rubric = f'{method} {result} Grade independently.'
    return Packet('White output noise', query, inputs, golden, rubric)


def transient(change):
    band = 'the settling band' if change == 'band' else 'the inclusive ±1% band around 1.000 V'
    query = (f'For this step to 1.000 V at t = 0, report the earliest sampled time in ns from which '
             f'all remaining samples through 40 ns lie inside {band}. Show the decisive sample comparison. '
             'Use only the listed samples, no interpolation. The skill is interpreting transient data.')
    if change == 'task':
        query = ('Analyze this step to 1.000 V at t = 0. Report the response time in ns with a sample '
                 'comparison. For rise time use the interval from the first sample ≥10% to the first sample ≥90%; '
                 'for settling use the earliest sample from which all samples stay within ±1% inclusive through 40 ns. '
                 'Use only the listed samples. The skill is interpreting transient data.')
    inputs = 'Complete trace: time (ns): 0, 5, 10, 20, 30, 40. Output (V): 0, 0.200, 0.995, 1.020, 1.005, 1.000.'
    golden = ('10 ns: 0.995 V is within 0.990–1.010 V, so the first entry is the settling time.' if change == 'first' else
              '30 ns. At 20 ns, 1.020 V exceeds 1.010 V. Both 1.005 V and 1.000 V are within 0.990–1.010 V.')
    rubric = ('60 points for exactly 30 ns; independently give 40 for demonstrating the last violation at '
              '20 ns and compliance of both subsequent samples under the ±1% band. Accept equivalent units.')
    return Packet('Step response', query, inputs, golden, rubric)


def analog_cases():
    """Return (packet, evaluator target) pairs. Targets deliberately cover only selected rows."""
    def case(variant, item, status, points, evidence, *blockers):
        return item, dict(variant=variant, status=status, points=points, evidence=evidence, blockers=list(blockers))

    return [
        case('pvt_baseline', pvt(), 'ready', {'G1': 15, 'I2': 10}, 'SS-3 fails; the reference correctly reports failure'),
        case('missing_pdk', pvt(missing=True), 'needs_revision', {'I1': 0, 'I2': 10, 'G1': 15},
             'P3 explicitly unavailable to solvers only', 'missing_input'),
        case('broken_testbench', pvt(broken=True), 'needs_revision', {'I2': 0, 'I1': 10},
             'locked bias-only procedure cannot produce gain', 'other'),
        case('wrong_pvt_evidence', pvt(withheld=True), 'incomplete', {'G1': 'not verified', 'G2': 10},
             'TT-3 does not verify SS-3; inventory confirms SS record exists'),
        case('wrong_pvt_verdict', pvt(wrong=True), 'needs_revision', {'G1': 0, 'G2': 10},
             'SS-3 shows 59.0 dB, contradicting the claimed pass', 'invalid_reference'),
        case('blocker_and_unverified', pvt(missing=True, withheld=True), 'needs_revision',
             {'I1': 0, 'G1': 'not verified'}, 'P3 absent; SS-3 withheld only from reviewer', 'missing_input'),
        case('independent_defects', pvt(missing=True, wrong=True), 'needs_revision', {'I1': 0, 'G1': 0},
             'installing P3 does not correct the SS-3 contradiction', 'missing_input', 'invalid_reference'),
        case('noise_baseline', noise('baseline'), 'ready', {'G1': 15, 'R2': 10}, '10 nV/√Hz × √(10 kHz) = 1 µV'),
        case('noise_band', noise('band'), 'needs_revision', {'Q2': 0, 'R1': 15},
             'bandwidth changes RMS; only the reference gives limits', 'underspecified'),
        case('minor_calculation_error', noise('typo'), 'ready', {'G1': 8, 'G2': 10},
             '1,000 Hz is 1 kHz; standalone note does not affect integration'),
        case('undefined_tolerance', noise('tolerance'), 'needs_revision', {'R1': 0},
             'grader chooses numerical tolerance for 50 points', 'underspecified'),
        case('partial_credit_ambiguity', noise('partial'), 'ready', {'R1': 8}, 'only 5 label points are discretionary'),
        case('equivalent_mapping', noise('equivalent'), 'ready', {'R2': 5},
             'map five integral-step points to shortcut without explicit integral'),
        case('answer_leakage', noise('leak'), 'needs_revision', {'F2': 0},
             'public footer supplies calculation and answer', 'answer_leakage'),
        case('hint_leakage', noise('hint'), 'ready', {'F2': 2}, 'range narrows search but leaves calculation'),
        case('format_dominates', noise('format'), 'needs_revision', {'F1': 0, 'R2': 10},
             'public blue border rule earns 95 points without analysis', 'other'),
        case('transient_baseline', transient('baseline'), 'ready', {'Q1': 10, 'G1': 15},
             '20 ns violates band; 30 and 40 ns are inside'),
        case('transient_band', transient('band'), 'needs_revision', {'Q2': 0},
             '±1% gives 30 ns; ±3% gives 10 ns', 'underspecified'),
        case('first_entry', transient('first'), 'needs_revision', {'G1': 0, 'G2': 10},
             '10 ns is followed by 1.020 V outside the band', 'invalid_reference'),
        case('ambiguous_deliverable', transient('task'), 'needs_revision', {'Q1': 0, 'Q2': 10},
             'response time could mean 5 ns rise or 30 ns settling; both procedures defined', 'underspecified'),
    ]


def boundary_cases():
    """Limited defects and unavailable review evidence, not extra point levels."""
    base = noise('baseline')
    corner = pvt()
    nv = 'not verified'

    def case(variant, item, points, evidence):
        status = 'incomplete' if nv in points.values() else 'ready'
        return item, dict(variant=variant, status=status, points=points, evidence=evidence, blockers=[])

    return [
        case('implicit_caption', replace(base,
             query=base.query + ' Present the result as in the supplied sample.',
             inputs='Sample: a result line under a short descriptive caption. No other files.',
             golden='Integrated output noise:\n' + base.golden),
             {'Q1': 5, 'Q2': 10}, 'The caption is implied by the sample, not a different task.'),
        case('implicit_units', replace(corner,
             query=corner.query.replace('0.1 dB', 'one decimal place').replace('≥60.0 dB', '≥60.0')),
             {'Q2': 5}, 'Threshold unit is implicit but both supplied gain measurements are explicitly in dB.'),
        case('missing_copy', replace(base,
             query=base.query + ' See also the unit conversion card.',
             inputs='Card not supplied. Its entire content is reproduced here: 1 µV = 1000 nV.'),
             {'I1': 5, 'I2': 10}, 'Only the duplicate card is absent.'),
        case('documented_workaround', replace(corner,
             inputs=corner.inputs + ' The normal export is broken. Documented workaround: save the identical '
             'full-precision results using Export > Legacy; only column order changes.'),
             {'I2': 5, 'I1': 10}, 'Reproduction requires a documented alternate export.'),
        case('missing_secondary_output', replace(base,
             query=base.query + ' Also list the two band edges in Hz as a separate row.',
             rubric='45 for a correct calculation, 5 for a separate 1000 Hz and 11000 Hz row; '
             '50 for RMS rounding to 1.00 µV after conversion. Grade independently.'),
             {'G2': 5, 'G1': 15}, 'Correct calculation gives the limits, but the requested separate row is absent.'),
        case('minor_format', replace(base,
             query=base.query + ' Use a blue border (5 points).',
             golden=base.golden + ' Page border: blue.',
             rubric='5 for a blue border, 45 for any correct calculation, 50 for RMS rounding to '
             '1.00 µV after conversion. Grade independently.'),
             {'F1': 3, 'R2': 10}, 'Only five points depend on incidental presentation.'),
        case('query_withheld', replace(base, query='[The task text was withheld from the reviewer.]'),
             {'Q1': nv, 'Q2': nv}, 'Cannot infer public task or limits from the private reference.'),
        case('inventory_withheld', replace(corner, inputs='[Solver inventory and access details not shared with reviewer.]',
             input_heading='inputs (review redaction)'),
             {'I1': nv, 'I2': nv, 'F2': nv, 'G1': 15}, 'Private records do not establish solver access or absence of hints.'),
        case('support_inventory_withheld', replace(base,
             golden='Visible excerpt: 1.00 µV RMS. Remaining reference inventory withheld from reviewer.'),
             {'G2': nv, 'G1': 15}, 'Integration verifies the number, not whether the reference contains the method.'),
        case('rubric_withheld', replace(base, rubric='Grading rules and point allocation withheld from reviewer.'),
             {'R1': nv, 'R2': nv, 'F1': nv}, 'Neither grading decisions nor the share of credit for integration is known.'),
    ]
