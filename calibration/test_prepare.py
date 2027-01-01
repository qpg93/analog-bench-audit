import json
import math
import re
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from calibration.analog import noise, pvt, transient
from calibration.prepare import DESIGNS, TARGETS, cases, current_mirror, loaded_rc, ota, phase_margin, reported_pm, solver_packet, suite
from scripts.validate_report import ANCHORS, FIELDS


def sections(item):
    text = item.reviewer()
    return dict(re.findall(r'^## ([^\n]+)\n(.*?)(?=^## |\Z)', text, re.M | re.S))


class FixturesTest(unittest.TestCase):
    def test_ota_variants_change_the_expected_section_only(self):
        base = sections(ota("baseline"))
        for variant, section in {
            "hidden_load": "Solver-visible query",
            "reject_alternative": "Reviewer-only submission rubric",
            "accept_near_miss": "Reviewer-only submission rubric",
            "no_run": "Reviewer-only evidence",
        }.items():
            with self.subTest(variant=variant):
                mutant = sections(ota(variant))
                self.assertEqual(base.keys(), mutant.keys())
                self.assertEqual([key for key in base if base[key] != mutant[key]], [section])
        self.assertNotIn("A-01", sections(ota("no_run"))["Reviewer-only evidence"])

    def test_measurements_support_both_checking_probes(self):
        self.assertGreaterEqual(phase_margin("OTA-A", 2), 60)
        self.assertGreaterEqual(phase_margin("OTA-B", 2), 60)
        self.assertLess(phase_margin("OTA-C", 2), 60)
        self.assertGreaterEqual(phase_margin("OTA-C", 1), 60)

    def test_margin_guard_uses_the_reported_value(self):
        with patch.dict(DESIGNS, {'OTA-C': 149471}):
            self.assertLess(phase_margin('OTA-C', 2), 60)
            self.assertEqual(reported_pm('OTA-C', 2), '60.00')
            with self.assertRaisesRegex(ValueError, 'intended probes'):
                cases()

    def test_transfer_case_changes_only_the_golden(self):
        valid, invalid = sections(current_mirror(False)), sections(current_mirror(True))
        self.assertEqual([key for key in valid if valid[key] != invalid[key]], ["Reviewer-only golden answer"])

    def test_reserve_cases_change_only_the_golden(self):
        baseline = sections(loaded_rc("baseline"))
        for change in ("wrong_pole", "no_derivation"):
            with self.subTest(change=change):
                variant = sections(loaded_rc(change))
                self.assertEqual([key for key in baseline if baseline[key] != variant[key]], ["Reviewer-only golden answer"])

    def test_v15_calibration_distinguishes_related_outcomes(self):
        load = TARGETS["hidden_load"]
        self.assertEqual(load["points"]["Q2"], 0)
        self.assertEqual(set(load["no_secondary_deduction"]), {"I1", "I2", "G1", "R1", "R2"})
        self.assertEqual(TARGETS["no_run"]["points"], {"G1": "not verified", "G2": 10})
        self.assertEqual(TARGETS["rc_no_derivation"]["points"], {"G1": 15, "G2": 0})
        self.assertEqual(TARGETS["mirror_wrong_golden"]["points"], {"G1": 0, "G2": 10})
        self.assertEqual(TARGETS["reject_alternative"]["probes"]["valid_alternative"], ["accept", "reject"])
        self.assertEqual(TARGETS["accept_near_miss"]["probes"]["near_miss"], ["reject", "accept"])

    def test_analog_variants_change_only_intended_sections(self):
        inputs = 'Solver-visible inputs (complete inventory)'
        evidence = 'Reviewer-only evidence'
        golden = 'Reviewer-only golden answer'
        query = 'Solver-visible query'
        rubric = 'Reviewer-only submission rubric'
        for base, variants in [
            (pvt(), [(pvt(missing=True), inputs), (pvt(broken=True), inputs),
                     (pvt(withheld=True), evidence), (pvt(wrong=True), golden)]),
            (noise('baseline'), [(noise('band'), query), (noise('typo'), golden),
                                 (noise('hint'), inputs), (noise('leak'), inputs),
                                 (noise('tolerance'), rubric), (noise('equivalent'), rubric)]),
            (transient('baseline'), [(transient('first'), golden), (transient('band'), query),
                                     (transient('task'), query)])
        ]:
            original = sections(base)
            for item, changed in variants:
                variant = sections(item)
                self.assertEqual(original.keys(), variant.keys())
                self.assertEqual([k for k in original if original[k] != variant[k]], [changed])

    def test_noise_from_public_density_and_limits(self):
        base = sections(noise('baseline'))
        query = base['Solver-visible query']
        low, high = map(int, re.search(r'from (\d+) kHz to (\d+) kHz', query).groups())
        density = float(re.search(r'(\d+) nV/√Hz', query)[1])
        rms_uv = math.sqrt(density ** 2 * (high - low) * 1000) / 1000
        self.assertAlmostEqual(rms_uv, 1.0)
        for part in ('Reviewer-only golden answer', 'Reviewer-only submission rubric'):
            self.assertIn(f'{rms_uv:.2f} µV', base[part])
        self.assertNotIn('kHz', solver_packet(noise('band')))
        self.assertIn('1.00 µV RMS', solver_packet(noise('leak')))
        self.assertNotIn('1.00 µV RMS', solver_packet(noise('hint')))

    def test_sampled_step_distinguishes_first_entry_and_settling(self):
        base = sections(transient('baseline'))
        trace = base['Solver-visible inputs (complete inventory)']
        times, values = re.findall(r'\): ([0-9., ]+)', trace)
        times = [int(t) for t in times.strip('. ').split(',')]
        volts = [float(v) for v in values.strip('. ').split(',')]
        self.assertEqual(len(times), len(volts))
        first = next(t for t, v in zip(times, volts) if abs(v - 1) <= 0.01)
        self.assertEqual(first, 10)
        for error, expected in [(0.01, 30), (0.03, 10)]:
            settled = next(t for i, t in enumerate(times) if all(abs(v - 1) <= error for v in volts[i:]))
            self.assertEqual(settled, expected)
        rise = [next(t for t, v in zip(times, volts) if v >= level) for level in (0.1, 0.9)]
        self.assertEqual(rise[1] - rise[0], 5)
        self.assertTrue(base['Reviewer-only golden answer'].startswith('30 ns'))
        self.assertTrue(sections(transient('first'))['Reviewer-only golden answer'].startswith('10 ns'))

    def test_pvt_records_decide_the_verdict_only_when_available(self):
        base = sections(pvt())
        threshold = float(re.search(r'≥([\d.]+) dB', base['Solver-visible query'])[1])
        gains = [float(v) for v in re.findall(r'([\d.]+) dB', base['Reviewer-only evidence'])]
        self.assertEqual([g >= threshold for g in gains], [True, False])
        self.assertIn('design fails', base['Reviewer-only golden answer'])
        self.assertIn('Both pass', sections(pvt(wrong=True))['Reviewer-only golden answer'])
        withheld = sections(pvt(withheld=True))['Reviewer-only evidence']
        self.assertIn('TT-3', withheld)
        self.assertNotIn(f'{gains[1]:.1f} dB', withheld)

    def test_targets_cover_all_rows_and_consistent_status(self):
        targets = [target for group in suite().values() for _, target in group]
        self.assertEqual(len({t['variant'] for t in targets}), len(targets))
        self.assertEqual({(k, v) for t in targets for k, v in t['points'].items()},
                         {(k, v) for k, rule in ANCHORS.items() for v in rule['enum']})
        for t in targets:
            with self.subTest(variant=t['variant']):
                points = t.get('points', {})
                for k, value in points.items():
                    self.assertIn(value, ANCHORS[k]['enum'])
                for label in t['blockers']:
                    self.assertIn(label, FIELDS['blockers']['items']['enum'])
                expected = 'incomplete' if 'not verified' in points.values() else 'ready'
                self.assertEqual(t['status'], 'needs_revision' if t['blockers'] else expected)

    def test_solver_boundary_fails_closed(self):
        for records in suite().values():
            for item, target in records:
                with self.subTest(variant=target['variant']):
                    public = solver_packet(item)
                    mutant = replace(item, golden='PRIVATE A', rubric='PRIVATE B', evidence='PRIVATE C')
                    self.assertEqual(solver_packet(mutant), public)
                    self.assertNotIn('PRIVATE', public)
                    malformed = re.sub(r'^## Reviewer-only .*\n', '', item.reviewer(), count=1, flags=re.M)
                    with self.assertRaises(ValueError):
                        solver_packet(malformed)
                    with self.assertRaises(ValueError):
                        solver_packet(replace(item, query=''))

    def test_prepare_writes_a_reproducible_separate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = [Path(tmp) / name for name in ("first", "second")]
            for output in outputs:
                subprocess.run([sys.executable, str(Path(__file__).with_name("prepare.py")), str(output), "--seed", "7"], check=True)
            first, second = outputs
            key_text = (first / "evaluator-key.json").read_text(encoding="utf-8")
            self.assertEqual(key_text, (second / "evaluator-key.json").read_text(encoding="utf-8"))
            key = json.loads(key_text)
            self.assertEqual(len(key), 60)
            expected = {target['variant']: item for records in suite().values() for item, target in records}
            self.assertEqual(sum(filename.startswith('analog-') for filename in key), 20)
            self.assertEqual(sum(filename.startswith("reserve-") for filename in key), 3)
            self.assertEqual(set(key), {p.name for p in (first / "items").iterdir()})
            for filename in key:
                packet = (first / "items" / filename).read_text(encoding="utf-8")
                self.assertEqual(packet, (second / "items" / filename).read_text(encoding="utf-8"))
                self.assertNotIn("evaluator-key", packet)
                self.assertNotIn("no_secondary_deduction", packet)
                solver_text = (first / "solver-only" / filename).read_text(encoding="utf-8")
                self.assertEqual(solver_text, expected[key[filename]['variant']].solver())
                self.assertNotIn("Reviewer-only", solver_text)
                self.assertNotIn("A-01", solver_text)


if __name__ == "__main__":
    unittest.main()
