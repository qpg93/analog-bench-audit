import csv
import json
import math
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from calibration.dataset import KEY, verify
from calibration.engineering import engineering_cases


def table(packet, name, private=False):
    body = packet.bundle(reviewer=private)[name]
    return list(csv.DictReader(body.splitlines()))


class EngineeringTests(unittest.TestCase):
    def setUp(self):
        records = engineering_cases()
        self.items = {target['variant']: packet for packet, target in records}
        self.targets = {target['variant']: target for _, target in records}

    def test_bundle_isolation_and_fingerprint(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'experiment'
            subprocess.run([sys.executable, '-m', 'calibration.prepare', str(root)], check=True)
            key = json.loads((root / KEY).read_text(encoding='utf-8'))
            verify(root / KEY)
            bundles = root / 'bundles'
            self.assertEqual(len(list((bundles / 'items').iterdir())), 20)
            for directory in (bundles / 'items').iterdir():
                packet = self.items[key[directory.name + '.md']['variant']]
                solver = bundles / 'solver-only' / directory.name
                for path, reviewer in [(directory, True), (solver, False)]:
                    actual = {p.relative_to(path).as_posix(): p.read_text(encoding='utf-8')
                              for p in path.rglob('*') if p.is_file()}
                    self.assertEqual(actual, packet.bundle(reviewer))
                    roles = json.loads(actual.pop('manifest.json'))
                    public = set(roles['solver_visible'])
                    private = set(roles.get('reviewer_only', []))
                    self.assertEqual(public | private, set(actual))
                    self.assertFalse(public & private)
                    if not reviewer:
                        self.assertNotIn('reviewer_only', roles)
                        self.assertTrue(all(p == 'query.md' or p.startswith('inputs/') for p in public))
                        self.assertFalse((solver / 'grading').exists())
                        self.assertFalse((solver / 'reference').exists())
                        for name, body in packet.public_files:
                            self.assertIn(body, packet.solver())
                            self.assertEqual((directory / name).read_bytes(), (solver / name).read_bytes())
                for name, body in packet.private_files:
                    self.assertNotIn(name, packet.solver())
                    self.assertIn(body, packet.reviewer())
            (solver / 'query.md').write_text('changed', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'fingerprint'):
                verify(root / KEY)

    def test_disallow_role_collisions_and_unsafe_attachment_paths(self):
        packet = self.items['checker_units']
        for name in ['../grading/checker.py', '/inputs/x.txt', 'grading/checker.py',
                     'inputs/../x.csv', 'inputs/README.md']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                replace(packet, public_files=((name, 'unexpected'),))
        with self.assertRaises(ValueError):
            replace(packet, private_files=(('reference/golden.md', 'override'),))

    def test_loop_and_noise_from_exported_data(self):
        loop = self.items['loop_ratio']
        rows = table(loop, 'inputs/ac.csv')
        for column, expected in [('T_dB', [64, 29]), ('A_dB', [45])]:
            crossings = [180 + int(b['phase_deg']) for a, b in zip(rows, rows[1:])
                         if float(a[column]) > 0 and float(b[column]) == 0]
            self.assertEqual(crossings, expected)
        self.assertEqual(loop.solver(), self.items['loop_open_gain'].solver())
        noise = self.items['band_gain']
        bands = table(noise, 'inputs/spectrum.csv')
        rms = math.sqrt(sum((float(r['hi_Hz']) - float(r['lo_Hz'])) *
                            (float(r['out_nV_per_sqrt_Hz']) / float(r['abs_gain'])) ** 2 for r in bands))
        self.assertIn(f'{rms:.2f} nV', noise.golden)
        self.assertNotIn(f'{rms:.2f} nV', self.items['dc_gain_only'].golden)

    def test_power_yield_and_step(self):
        power = self.items['rail_sum']
        deck = dict(power.public_files)['inputs/bias.sp']
        rails = [float(x) for x in re.findall(r'^V\w+ \w+ 0 ([\d.]+)', deck, re.M)]
        loads = [int(x) for x in re.findall(r'^R\w+ \w+ 0 (\d+)', deck, re.M)]
        self.assertEqual([round(1000*v/r, 3) for v, r in zip(rails, loads)], [0.5, 0.2])
        self.assertIn('%.2f mW' % sum(1000*v*v/r for v, r in zip(rails, loads)), power.golden)
        trial = self.items['yield_lower']
        stats = table(trial, 'inputs/trials.csv')[0]
        self.assertEqual(stats['passes'], stats['independent_devices'])
        self.assertIn(f"{0.05 ** (1/int(stats['passes'])):.2%}", trial.golden)
        rows = table(self.items['step_metrics'], 'inputs/trace.csv')
        times = [int(row['time_ns']) for row in rows]
        values = [int(row['output_mV']) for row in rows]
        last = max(i for i, v in enumerate(values) if abs(v-1000) > 10)
        self.assertEqual(times[last+1], 12)
        self.assertEqual(0.8 / (times[values.index(900)] - times[values.index(100)]), 0.2)

    def test_wrong_condition_is_not_a_failed_measurement(self):
        for name, control, changed in [('wrong_view', 'extracted_match', 'view'),
                                       ('wrong_load', 'slow_failure', 'load_pF'),
                                       ('wrong_revision', 'slow_failure', 'rev')]:
            a, b = self.items[name], self.items[control]
            self.assertEqual(replace(a, private_files=b.private_files), b)
            first, second = [table(x, 'reference/runs.csv', private=True)[-1] for x in (a, b)]
            self.assertEqual([k for k in first if first[k] != second[k]], [changed])
            self.assertEqual(self.targets[name]['points'], {'G1': 'not verified', 'G2': 10})
        self.assertEqual(self.targets['slow_failure']['points']['G1'], 0)

    def test_checker_authority_is_separate_from_source(self):
        binding = self.items['checker_topology']
        for mode in ('advisory', 'conflict'):
            other = self.items['checker_' + mode]
            self.assertEqual(replace(other, rubric=binding.rubric), binding)
        self.assertIn('candidate == "A"', binding.reviewer())
        self.assertIn('power_uW / 1000 <= 1000', self.items['checker_units'].reviewer())
        records = table(binding, 'inputs/measurements.csv')
        self.assertEqual([int(x['supply_V'])*int(x['draw_uA']) for x in records], [800, 950, 1100])
        self.assertEqual([self.targets['checker_' + m]['probes']['valid_alternative'][1]
                          for m in ('topology', 'advisory', 'conflict')], ['reject', 'accept', 'undetermined'])
        self.assertEqual(self.targets['checker_units']['probes']['near_miss'], ['reject', 'accept'])
