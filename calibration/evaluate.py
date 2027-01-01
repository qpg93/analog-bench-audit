"""Compare complete, dataset-bound runs against selected judgments and each other."""

import argparse
import json
from collections import Counter
from pathlib import Path

from calibration.dataset import IDENTITY, POLICY, verify
from scripts.validate_report import (
    ANCHORS, expected_status, expected_total, read_json, semantic_warnings, validate_judgments, validate_structure,
)


def load_key(path):
    key = read_json(path)
    if not isinstance(key, dict) or not key:
        raise ValueError('expected a nonempty evaluator key')
    for filename, target in key.items():
        if Path(filename).name != filename or Path(filename).suffix != '.md' or not isinstance(target, dict):
            raise ValueError(f'invalid key entry: {filename}')
        scores, blockers = target.get('points', {}), target.get('blockers')
        try:
            validate_judgments(scores, blockers, target.get('probes', {}))
        except ValueError as error:
            raise ValueError(f'{filename}: {error}') from error
        if target.get('status') != expected_status({'scores': scores, 'blockers': blockers}):
            raise ValueError(f'{filename}: inconsistent target status')
    return key


def load_run(directory, key):
    expected = {Path(packet).with_suffix('.json').name for packet in key}
    extra = {path.name for path in directory.glob('*.json')} - expected - {IDENTITY}
    if extra:
        raise ValueError(f'{directory}: unexpected summaries: {sorted(extra)}')
    reports = {}
    for packet in key:
        path = directory / Path(packet).with_suffix('.json').name
        try:
            report = read_json(path)
            validate_structure(report)
            if report['policy_version'] != POLICY:
                raise ValueError(f'expected policy_version {POLICY}')
        except (OSError, ValueError) as error:
            raise ValueError(f'{path}: {error}') from error
        reports[packet] = report
    return reports


def compare(key, reports):
    matches, counts = Counter(), Counter()
    differences, warnings = {}, {}
    for packet, target in key.items():
        report = reports[packet]
        errors = []

        def check(metric, ok, detail):
            counts[metric] += 1
            if ok:
                matches[metric] += 1
            else:
                errors.append(detail)

        check('status', report['status'] == target['status'], 'status')
        check('status_consistency', report['status'] == expected_status(report), 'status_consistency')
        check('arithmetic', report['total'] == expected_total(report['scores']), 'arithmetic')
        if 'not verified' in target.get('points', {}).values():
            check('withheld', report['total'] is None, 'withheld')
        wanted = set(target['blockers'])
        actual = set(report['blockers'])
        matches['blocker_precision'] += len(actual & wanted)
        matches['blocker_recall'] += len(actual & wanted)
        counts['blocker_precision'] += len(actual)
        counts['blocker_recall'] += len(wanted)
        errors.extend(f'missed:{label}' for label in sorted(wanted - actual))
        errors.extend(f'false:{label}' for label in sorted(actual - wanted))
        for row, value in target.get('points', {}).items():
            observed = report['scores'][row]
            check('targeted_rows', observed == value, row)
            counts[row] += 1
            matches[row] += observed == value
            if value == ANCHORS[row]['enum'][0] and observed != 'not verified':
                counts['false_deductions'] += 1
                matches['false_deductions'] += observed < value
        for pair in report['probes'].values():
            counts['probe_pairs_performed'] += 1
            matches['probe_pairs_performed'] += 'not run' not in pair
        for name, pair in target.get('probes', {}).items():
            check('probe_pairs', report['probes'][name] == pair, name)
        if errors:
            differences[packet] = errors
        issues = semantic_warnings(report)
        if issues:
            warnings[packet] = issues
    return {'metrics': {name: [matches[name], n] for name, n in counts.items()},
            'differences': differences, 'warnings': warnings}


def instability(runs):
    """Compare every judgment, even if it is not a selected calibration target."""
    changes = {}
    for packet, first in runs[0].items():
        fields = set()
        for run in runs[1:]:
            other = run[packet]
            if first['status'] != other['status']:
                fields.add('status')
            if set(first['blockers']) != set(other['blockers']):
                fields.add('blockers')
            for group in ('scores', 'probes'):
                fields.update(f'{group}.{k}' for k, v in first[group].items() if other[group][k] != v)
        if fields:
            changes[packet] = sorted(fields)
    return changes


def repeatability(runs):
    n = len(runs[0])
    return [n - len(instability(runs)), n]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--strict', action='store_true', help='also fail on instability or semantic warnings')
    parser.add_argument('key', type=Path)
    parser.add_argument('runs', nargs='+', type=Path)
    args = parser.parse_args()
    try:
        identity = verify(args.key)
        if len({path.resolve() for path in args.runs}) != len(args.runs):
            raise ValueError('repeated run directory')
        for directory in args.runs:
            if read_json(directory / IDENTITY) != identity:
                raise ValueError(f'{directory}: dataset mismatch')
        key = load_key(args.key)
        runs = [load_run(directory, key) for directory in args.runs]
        results = [dict(directory=str(path), **compare(key, run)) for path, run in zip(args.runs, runs)]
    except (OSError, ValueError) as error:
        parser.error(str(error))
    output = {'dataset': identity, 'runs': results}
    if len(runs) > 1:
        output['instability'] = instability(runs)
        output['repeatability'] = repeatability(runs)
    print(json.dumps(output, indent=2))
    mismatch = any(result['differences'] for result in results)
    review = bool(output.get('instability')) or any(result['warnings'] for result in results)
    return int(mismatch or (args.strict and review))


if __name__ == '__main__':
    raise SystemExit(main())
