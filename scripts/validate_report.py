#!/usr/bin/env python3
"""Check a JSON audit summary, not the truth of the underlying evidence."""

import argparse
import json
import sys
from pathlib import Path


SCHEMA = Path(__file__).resolve().parents[1] / 'schemas/audit-report.schema.json'
RULES = json.loads(SCHEMA.read_text(encoding='utf-8'))
FIELDS = RULES['properties']
ANCHORS = FIELDS['scores']['properties']
VERDICTS = RULES['$defs']['pair']['items']['enum']


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'duplicate key: {key}')
        obj[key] = value
    return obj


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object)


def check_keys(obj, expected, name):
    if not isinstance(obj, dict):
        raise ValueError(f'{name}: expected an object')
    if set(obj) != set(expected):
        raise ValueError(f'{name}: missing or unexpected keys: {sorted(set(obj) ^ set(expected))}')


def expected_total(scores):
    return None if 'not verified' in scores.values() else sum(scores.values())


def validate_judgments(scores, blockers, probes):
    """Validate supplied judgments, including partial targets in a calibration key."""
    if not isinstance(scores, dict) or not scores.keys() <= ANCHORS.keys():
        raise ValueError('invalid score IDs')
    for key, points in scores.items():
        if type(points) not in (int, str) or points not in ANCHORS[key]['enum']:
            raise ValueError(f'{key}: invalid points {points!r}')
    if not isinstance(blockers, list) or any(b not in FIELDS['blockers']['items']['enum'] for b in blockers):
        raise ValueError('invalid blocker labels')
    if len(set(blockers)) != len(blockers):
        raise ValueError('duplicate blocker label')
    if not isinstance(probes, dict) or not probes.keys() <= FIELDS['probes']['properties'].keys():
        raise ValueError('invalid probe names')
    for name, pair in probes.items():
        if not isinstance(pair, list) or len(pair) != 2 or any(v not in VERDICTS for v in pair):
            raise ValueError(f'{name}: expected two probe verdicts')


def validate_structure(report):
    check_keys(report, FIELDS, 'report')
    for field in ('policy_version', 'status', 'checker'):
        if report[field] not in FIELDS[field]['enum']:
            raise ValueError(f'invalid {field}: {report[field]!r}')
    check_keys(report['scores'], ANCHORS, 'scores')
    check_keys(report['probes'], FIELDS['probes']['required'], 'probes')
    validate_judgments(report['scores'], report['blockers'], report['probes'])
    total = report['total']
    if total is not None and (type(total) is not int or not 0 <= total <= 100):
        raise ValueError('total: expected integer 0..100 or null')


def expected_status(report):
    if report['blockers']:
        return 'needs_revision'
    return 'incomplete' if expected_total(report['scores']) is None else 'ready'


def semantic_warnings(report):
    """Flag conflicting judgments for human review; never infer a new score or blocker."""
    warnings = []
    if report['scores']['G1'] == 0 and not report['blockers']:
        warnings.append('G1=0: material reference error without a blocker')
    for name, pair in report['probes'].items():
        if set(pair) == {'accept', 'reject'}:
            if not report['blockers']:
                warnings.append(f'{name}: grading reversal without a blocker')
            if report['scores']['R2'] == 10:
                warnings.append(f'{name}: grading reversal with full R2; check root cause')
    return warnings


def validate(report):
    validate_structure(report)
    total = expected_total(report['scores'])
    if report['total'] != total:
        raise ValueError(f'total: expected {json.dumps(total)}, got {report["total"]!r}')
    status = expected_status(report)
    if report['status'] != status:
        raise ValueError(f'status: expected {status}, got {report["status"]!r}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--strict', action='store_true', help='fail on semantic warnings')
    parser.add_argument('reports', type=Path, nargs='+')
    args = parser.parse_args()
    for path in args.reports:
        try:
            report = read_json(path)
            validate(report)
            warnings = semantic_warnings(report)
            for warning in warnings:
                print(f'{path}: warning: {warning}', file=sys.stderr)
            if warnings and args.strict:
                parser.exit(1)
        except (OSError, ValueError) as error:
            parser.exit(1, f'{path}: {error}\n')
        print(f'{path}: OK')


if __name__ == '__main__':
    main()
