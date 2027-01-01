import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from shutil import copytree

from calibration.dataset import POLICY, start_run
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
        start_run(run, self.directory)
        # Construct controls from the key to test the evaluator, not the auditor.
        self.files = {}
        for name, target in self.key.items():
            self.files[target['variant']] = name
            scores = {k: rule['enum'][0] for k, rule in ANCHORS.items()}
            scores.update(target.get('points', {}))
            probes = dict(valid_alternative=['accept', 'accept'], near_miss=['reject', 'reject'])
            probes.update(target.get('probes', {}))
            report = dict(policy_version=POLICY, scores=scores, probes=probes, checker='defer',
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
        other = copytree(self.directory, self.directory.parent / 'repeat')
        result = self.cli('--strict', self.directory, other)
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output['repeatability'], [60, 60])
        self.assertEqual(output['instability'], {})
        metrics = output['runs'][0]['metrics']
        for metric, n in [('status', 60), ('targeted_rows', 120), ('probe_pairs', 16),
                          ('blocker_recall', 28), ('blocker_precision', 28), ('withheld', 10)]:
            self.assertEqual(metrics[metric], [n, n])
        self.assertEqual(metrics['false_deductions'][0], 0)

    def test_dataset_and_run_identity(self):
        self.assertEqual(self.cli(self.directory, self.directory).returncode, 2)
        alias = self.directory.parent / 'alias'
        alias.symlink_to(self.directory, target_is_directory=True)
        self.assertEqual(self.cli(self.directory, alias).returncode, 2)
        other = self.directory.parent / 'seed1'
        subprocess.run([sys.executable, 'calibration/prepare.py', str(other), '--seed', '1'], cwd=ROOT, check=True)
        start_run(other, other / 'new')
        self.assertIn('dataset mismatch', self.cli(other / 'new').stderr)
        packet = self.key_path.parent / 'items' / self.files['baseline']
        packet.write_text('changed', encoding='utf-8')
        self.assertIn('fingerprint mismatch', self.cli(self.directory).stderr)

    def test_strict_and_exploratory_runs(self):
        other = copytree(self.directory, self.directory.parent / 'repeat')
        name = self.files['baseline']
        report = self.controls[name]
        report['scores']['I1'] = 5
        report['total'] -= 5
        self.save(name, report)
        result = self.cli(other, self.directory)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['instability'], {name: ['scores.I1']})
        self.assertEqual(self.cli('--strict', other, self.directory).returncode, 1)
        report['scores']['G1'] = 0
        report['total'] -= 15
        self.save(name, report)
        self.assertEqual(self.cli('--strict', self.directory).returncode, 1)
        self.assertIn(name, json.loads(self.cli(self.directory).stdout)['runs'][0]['warnings'])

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
        self.assertEqual(metrics['status'], [59, 60])
        self.assertEqual(metrics['status_consistency'], [59, 60])
        self.assertEqual(metrics['arithmetic'], [58, 60])
        self.assertEqual(metrics['withheld'], [9, 10])
        self.assertEqual(metrics['probe_pairs'], [15, 16])
        self.assertEqual(metrics['false_deductions'][0], 1)
        self.assertEqual(metrics['targeted_rows'], [119, 120])
        self.assertEqual(repeatability([self.controls, altered]), [57, 60])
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
