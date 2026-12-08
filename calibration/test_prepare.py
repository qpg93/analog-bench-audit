import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from prepare import current_mirror, ota, phase_margin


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

    def test_prepare_writes_a_reproducible_separate_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            outputs = [Path(tmp) / name for name in ("first", "second")]
            for output in outputs:
                subprocess.run([sys.executable, str(Path(__file__).with_name("prepare.py")), str(output), "--seed", "7"], check=True)
            first, second = outputs
            key_text = (first / "evaluator-key.json").read_text(encoding="utf-8")
            self.assertEqual(key_text, (second / "evaluator-key.json").read_text(encoding="utf-8"))
            key = json.loads(key_text)
            self.assertEqual(len(key), 7)
            self.assertEqual(set(key), {p.name for p in (first / "items").iterdir()})
            for filename in key:
                packet = (first / "items" / filename).read_text(encoding="utf-8")
                self.assertEqual(packet, (second / "items" / filename).read_text(encoding="utf-8"))
                self.assertNotIn("evaluator-key", packet)
                solver_text = (first / "solver-only" / filename).read_text(encoding="utf-8")
                self.assertEqual(solver_text, packet.partition("\n## Reviewer-only ")[0].rstrip() + "\n")
                self.assertNotIn("Reviewer-only", solver_text)
                self.assertNotIn("A-01", solver_text)


if __name__ == "__main__":
    unittest.main()
