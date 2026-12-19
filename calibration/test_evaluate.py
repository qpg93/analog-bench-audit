import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

from calibration.evaluate import compare, load_key, load_run, repeatability
from scripts.validate_report import ANCHORS, expected_total, read_json, validate


ROOT = Path(__file__).resolve().parents[1]


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        run = Path(tmp.name) / 'packets'
        subprocess.run([sys.executable, 'calibration/prepare.py', str(run)], cwd=ROOT, check=True)
        self.key_path = run / 'evaluator-key.json'
        self.key = read_json(self.key_path)
        self.directory = run / 'summaries'
        self.directory.mkdir()
        # Construct controls from the key to test the evaluator, not the auditor.
        self.files = {}
        for name, target in self.key.items():
            self.files[target['variant']] = name
            scores = {k: rule['enum'][0] for k, rule in ANCHORS.items()}
            scores.update(target.get('points', {}))
            probes = dict(valid_alternative=['accept', 'accept'], near_miss=['reject', 'reject'])
            probes.update(target.get('probes', {}))
            report = dict(policy_version='1.7', scores=scores, probes=probes, checker='defer',
                          total=expected_total(scores), status=target['status'], blockers=target['blockers'])
            validate(report)
            self.save(name, report)
        self.controls = load_run(self.directory, self.key)

    def save(self, name, report):
        (self.directory / name).with_suffix('.json').write_text(json.dumps(report), encoding='utf-8')

    def cli(self, *runs):
        return subprocess.run([sys.executable, '-m', 'calibration.evaluate', str(self.key_path), *map(str, runs)],
                              cwd=ROOT, capture_output=True, text=True)

    def test_all_controls_and_repeatability(self):
        result = self.cli(self.directory, self.directory)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output['repeatability'], [30, 30])
        metrics = output['runs'][0]['metrics']
        for metric, n in [('status', 30), ('targeted_rows', 55), ('probe_pairs', 4),
                          ('blocker_recall', 18), ('blocker_precision', 18), ('withheld', 3)]:
            self.assertEqual(metrics[metric], [n, n])
        self.assertEqual(metrics['false_deductions'][0], 0)

    def test_mismatches_are_not_silently_repaired(self):
        altered = deepcopy(self.controls)
        name = self.files['independent_defects']
        altered[name]['blockers'] = ['missing_input', 'other']
        base = self.files['baseline']
        altered[base]['scores']['R2'] = 5
        altered[base]['probes']['near_miss'] = ['reject', 'accept']
        altered[self.files['no_run']]['total'] = 85
        altered[self.files['blocker_and_unverified']]['status'] = 'incomplete'
        comparison = compare(self.key, altered)
        self.assertEqual(comparison['differences'][name], ['missed:invalid_reference', 'false:other'])
        metrics = comparison['metrics']
        self.assertEqual(metrics['status'], [29, 30])
        self.assertEqual(metrics['status_consistency'], [29, 30])
        self.assertEqual(metrics['arithmetic'], [28, 30])
        self.assertEqual(metrics['withheld'], [2, 3])
        self.assertEqual(metrics['probe_pairs'], [3, 4])
        self.assertEqual(metrics['false_deductions'][0], 1)
        self.assertEqual(metrics['targeted_rows'], [54, 55])
        self.assertEqual(repeatability([self.controls, altered]), [27, 30])
        self.save(base, altered[base])
        self.assertEqual(self.cli(self.directory).returncode, 1)

    def test_invalid_targets_are_not_counted_as_model_errors(self):
        name = self.files['baseline']
        for change in [dict(blockers='other'), dict(points={'R2': 8}), dict(probes=[]),
                       dict(probes={'near_miss': ['reject']}), dict(status='incomplete')]:
            with self.subTest(change=change):
                target = dict(self.key[name], **change)
                self.key_path.write_text(json.dumps({name: target}), encoding='utf-8')
                with self.assertRaisesRegex(ValueError, name):
                    load_key(self.key_path)

    def test_missing_or_malformed_report_fails_the_run(self):
        name = self.files['baseline']
        for data in [dict(self.controls[name], policy_version='1.6'), {}, None]:
            self.save(name, data)
            with self.assertRaises(ValueError):
                load_run(self.directory, self.key)
        (self.directory / name).with_suffix('.json').unlink()
        result = self.cli(self.directory)
        self.assertEqual(result.returncode, 2)
        self.assertIn(Path(name).stem, result.stderr)
