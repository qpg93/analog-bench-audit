import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from prepare import TARGETS, current_mirror, loaded_rc, ota, phase_margin


def sections(text):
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

    def test_prepare_writes_a_reproducible_separate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = [Path(tmp) / name for name in ("first", "second")]
            for output in outputs:
                subprocess.run([sys.executable, str(Path(__file__).with_name("prepare.py")), str(output), "--seed", "7"], check=True)
            first, second = outputs
            key_text = (first / "evaluator-key.json").read_text(encoding="utf-8")
            self.assertEqual(key_text, (second / "evaluator-key.json").read_text(encoding="utf-8"))
            key = json.loads(key_text)
            self.assertEqual(len(key), 10)
            self.assertEqual(sum(filename.startswith("reserve-") for filename in key), 3)
            self.assertEqual(set(key), {p.name for p in (first / "items").iterdir()})
            for filename in key:
                packet = (first / "items" / filename).read_text(encoding="utf-8")
                self.assertEqual(packet, (second / "items" / filename).read_text(encoding="utf-8"))
                self.assertNotIn("evaluator-key", packet)
                self.assertNotIn("no_secondary_deduction", packet)
                solver_text = (first / "solver-only" / filename).read_text(encoding="utf-8")
                self.assertEqual(solver_text, packet.partition("\n## Reviewer-only ")[0].rstrip() + "\n")
                self.assertNotIn("Reviewer-only", solver_text)
                self.assertNotIn("A-01", solver_text)


if __name__ == "__main__":
    unittest.main()
