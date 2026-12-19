"""Compare one or more complete sets of v1.7 JSON summaries to a prepared evaluator key."""

import argparse
import json
from collections import Counter
from pathlib import Path

from scripts.validate_report import (
    ANCHORS, expected_status, expected_total, read_json, validate_judgments, validate_structure,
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
    reports = {}
    for packet in key:
        path = directory / Path(packet).with_suffix('.json').name
        try:
            report = read_json(path)
            validate_structure(report)
            if report['policy_version'] != '1.7':
                raise ValueError('expected policy_version 1.7')
        except (OSError, ValueError) as error:
            raise ValueError(f'{path}: {error}') from error
        reports[packet] = report
    return reports


def compare(key, reports):
    matches, counts = Counter(), Counter()
    differences = {}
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
        for name, pair in target.get('probes', {}).items():
            check('probe_pairs', report['probes'][name] == pair, name)
        if errors:
            differences[packet] = errors
    return {'metrics': {name: [matches[name], n] for name, n in counts.items()},
            'differences': differences}


def repeatability(runs):
    stable = 0
    for packet in runs[0]:
        def decision(run):
            r = run[packet]
            return r['status'], sorted(r['blockers']), r['scores'], r['probes']
        stable += all(decision(run) == decision(runs[0]) for run in runs[1:])
    return [stable, len(runs[0])]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('key', type=Path)
    parser.add_argument('runs', nargs='+', type=Path)
    args = parser.parse_args()
    try:
        key = load_key(args.key)
        runs = [load_run(directory, key) for directory in args.runs]
        results = [dict(directory=str(path), **compare(key, run)) for path, run in zip(args.runs, runs)]
    except (OSError, ValueError) as error:
        parser.error(str(error))
    output = {'runs': results}
    if len(runs) > 1:
        output['repeatability'] = repeatability(runs)
    print(json.dumps(output, indent=2))
    return int(any(result['differences'] for result in results))


if __name__ == '__main__':
    raise SystemExit(main())
