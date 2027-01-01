import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from calibration.prepare import suite
from calibration.dataset import POLICY
from scripts.validate_report import ANCHORS, FIELDS, read_json, semantic_warnings, validate


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / 'examples'
SKILL = ROOT / 'skills/analog-bench-audit'


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.report = read_json(EXAMPLES / 'ready/summary.json')

    def test_complete_examples(self):
        packets = {item.reviewer(): target for records in suite().values() for item, target in records}
        for folder in ('ready', 'needs-revision', 'incomplete', 'engineering'):
            directory = EXAMPLES / folder
            summary = read_json(directory / 'summary.json')
            validate(summary)
            item = (directory / 'item.md').read_text(encoding='utf-8')
            target = packets[item]
            self.assertEqual(target['status'], summary['status'])
            self.assertEqual(target['blockers'], summary['blockers'])
            for row, value in target['points'].items():
                self.assertEqual(summary['scores'][row], value)
            for probe, pair in target.get('probes', {}).items():
                self.assertEqual(summary['probes'][probe], pair)
            report = (directory / 'audit-report.md').read_text(encoding='utf-8')
            rows = re.findall(r'^\| (\w\d) \| (\d+|not verified) \|', report, re.M)
            self.assertEqual(rows, [(key, str(summary['scores'][key])) for key in ANCHORS])
            total = 'withheld' if summary['total'] is None else f"{summary['total']}/100"
            self.assertIn(f"Policy v{summary['policy_version']} · Score: {total} · Status: `{summary['status']}`", report)
            self.assertEqual(report.count('\n## '), 5)
            self.assertIn(f"`{summary['checker']}`", report.split('## Checker recommendation')[1])
            for label in summary['blockers']:
                self.assertIn(f'`{label}`', report)
            probes = report.split('## Rubric probes')[1].split('## Checker')[0]
            self.assertEqual(re.findall(r'`(accept|reject|not run|undetermined)`', probes),
                             summary['probes']['valid_alternative'] + summary['probes']['near_miss'])

    def test_schema_matches_policy(self):
        policy = (SKILL / 'references/audit-item.md').read_text(encoding='utf-8')
        self.assertEqual(POLICY, FIELDS['policy_version']['enum'][-1])
        self.assertIn(f"Scoring policy (v{POLICY})", policy)
        self.assertIn(f'`policy_version`: `"{POLICY}"`', policy)
        rows = re.findall(r'^\| (\w\d) \| (.*)$', policy, re.M)
        self.assertEqual([key for key, _ in rows], list(ANCHORS))
        for key, row in rows:
            values = [int(p) for p in re.findall(r'\*\*(\d+):', row)]
            self.assertEqual(values + ['not verified'], ANCHORS[key]['enum'])
        self.assertEqual(sum(x['enum'][0] for x in ANCHORS.values()), 100)

    def test_invalid_reports(self):
        for field, value in [('scores', {}), ('scores', dict(self.report['scores'], EXTRA=0)),
                             ('total', 80), ('total', 100.0), ('status', 'incomplete'),
                             ('blockers', ['other']), ('checker', 'block'), ('policy_version', '9'),
                             ('probes', {}), ('probes', dict(self.report['probes'], near_miss=['accept']))]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                validate(dict(self.report, **{field: value}))
        for value in [False, 0.0, 8, '10', None, 'unverified']:
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate(dict(self.report, scores=dict(self.report['scores'], Q1=value), total=90))

    def test_semantic_warnings_do_not_change_policy(self):
        report = self.report
        report['scores']['G2'] = 0
        report['total'] = 90
        self.assertEqual(semantic_warnings(report), [])  # Independently verifiable missing derivation.
        report['scores']['G1'] = 0
        report['total'] = 75
        report['probes']['valid_alternative'] = ['accept', 'reject']
        self.assertEqual(len(semantic_warnings(report)), 3)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'summary.json'
            path.write_text(json.dumps(report), encoding='utf-8')
            for flags, code in [([], 0), (['--strict'], 1)]:
                result = subprocess.run([sys.executable, 'scripts/validate_report.py', *flags, str(path)],
                                        cwd=ROOT, text=True, capture_output=True)
                self.assertEqual(result.returncode, code)
                self.assertIn('warning: G1=0', result.stderr)

    def test_blocker_takes_priority_but_score_is_withheld(self):
        report = read_json(EXAMPLES / 'incomplete/summary.json')
        report.update(blockers=['missing_input'], status='needs_revision')
        validate(report)
        for change in [dict(status='incomplete'), dict(total=85), dict(blockers=['other', 'other']),
                       dict(blockers=['checker_absent'])]:
            with self.assertRaises(ValueError):
                validate(dict(report, **change))

    def test_duplicate_score_is_not_silently_overwritten(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'duplicate.json'
            path.write_text(json.dumps(self.report).replace('"Q1":', '"Q1": 0, "Q1":'))
            with self.assertRaisesRegex(ValueError, 'duplicate key: Q1'):
                read_json(path)

    def test_portable_skill_and_local_links(self):
        metadata = (SKILL / 'SKILL.md').read_text(encoding='utf-8').split('---')[1]
        self.assertIn(f'name: {SKILL.name}\n', metadata)
        self.assertRegex(metadata, r'description: .+')
        for base in (ROOT, SKILL, SKILL / 'references', ROOT / 'calibration', EXAMPLES, *EXAMPLES.glob('*/')):
            for path in base.glob('*.md'):
                for link in re.findall(r'\]\(([^)# ]+)', path.read_text(encoding='utf-8')):
                    if '://' not in link:
                        self.assertTrue((path.parent / link).exists(), f'{path}: {link}')
