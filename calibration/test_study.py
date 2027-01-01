"""Temporary artificial controls for the study workflow, not evidence of independent audits."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from calibration import study
from calibration.dataset import POLICY
from calibration.prepare import current_mirror
from scripts.validate_report import ANCHORS, expected_status, expected_total, read_json


def save(path, data):
    path.write_text(json.dumps(data), encoding='utf-8')


def judgment(wrong=False):
    scores = {k: v['enum'][0] for k, v in ANCHORS.items()}
    if wrong:
        scores['G1'] = 0
    return dict(scores=scores, blockers=['invalid_reference'] if wrong else [], basis='Test control only')


class StudyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / 'study'
        self.source = base / 'controls'
        self.source.mkdir()
        for name in ('A', 'B'):
            (self.source / f'{name}.md').write_text(f'Artificial control {name}', encoding='utf-8')
        self.plan = base / 'plan.json'
        save(self.plan, dict(independent_items=True, engineers=['one', 'two'], adjudicator='three',
                             models={'control-X': 'test only', 'control-Y': 'test only'}, repeats=3))

    def prepare(self):
        study.prepare(self.root, self.source, self.plan)

    def label(self):
        self.prepare()
        for index in (1, 2):
            path = self.root / f'labels-{index}.json'
            sheet = read_json(path)
            sheet['items'] = {'case-0001.md': judgment(), 'case-0002.md': judgment(index == 1)}
            save(path, sheet)
        study.panel(self.root, disputes_only=True)
        path = self.root / 'adjudication.json'
        sheet = read_json(path)
        self.assertEqual(list(sheet['items']), ['case-0002.md'])
        sheet['items']['case-0002.md'] = judgment(True)
        save(path, sheet)

    def collect(self):
        self.label()
        study.lock(self.root)
        for run in (self.root / 'runs').iterdir():
            metadata = read_json(run / 'run.json')
            for name in metadata['sessions']:
                metadata['sessions'][name] = run.name + name
                bad_run = metadata['model'] == 'control-X' and metadata['repeat'] == 1
                item = judgment(name == 'case-0002.md' and not bad_run)
                if bad_run and name == 'case-0001.md':
                    item['scores'].update(R2=0, I2=0)
                    item['blockers'] = ['grader_false_reject']
                report = dict(policy_version=POLICY, scores=item['scores'], blockers=item['blockers'],
                              total=expected_total(item['scores']), status=expected_status(item), checker='defer',
                              probes=dict(valid_alternative=['accept', 'accept'], near_miss=['reject', 'reject']))
                save(run / 'summaries' / Path(name).with_suffix('.json'), report)
                (run / 'reports' / name).write_text('Private prose control', encoding='utf-8')
            save(run / 'run.json', metadata)

    def inspect(self):
        self.collect()
        study.review(self.root)
        folders = list((self.root / 'review').iterdir())
        self.assertEqual(len(folders), 12)
        for folder in folders:
            self.assertEqual({p.name for p in folder.iterdir()}, {'review.json', 'item.md', 'summary.json', 'report.md'})
            sheet = read_json(folder / 'review.json')
            self.assertNotIn('control-X', str(sheet))
            extra = read_json(folder / 'summary.json')['scores']['I2'] == 0
            sheet.update(reviewer='reader', notes='Private notes', duplicate_deductions=['I2'] if extra else [])
            sheet['supported'] = {k: not (extra and k == 'R2') for k in sheet['supported']}
            save(folder / 'review.json', sheet)

    def test_metrics_and_privacy(self):
        self.inspect()
        process = subprocess.run([sys.executable, '-m', 'calibration.study', 'report', str(self.root)],
                                 text=True, capture_output=True, check=True)
        result = json.loads(process.stdout)
        self.assertNotIn('Private', process.stdout)
        self.assertNotIn('case-000', process.stdout)
        self.assertNotIn('Test control only', process.stdout)
        self.assertEqual(result['study']['adjudicated'], 1)
        self.assertEqual(result['study']['pre_adjudication_agreement']['rows'], [19, 20])
        x, y = [result['models'][model] for model in ('control-X', 'control-Y')]
        self.assertEqual(x['metrics']['status'], [4, 6])
        self.assertEqual(x['metrics']['targeted_rows'], [57, 60])
        for metric in ('missed_labels', 'spurious_labels', 'missed_blocked_packets', 'false_blocked_packets'):
            self.assertEqual(x['metrics'][metric], [1, 3])
        self.assertEqual(x['metrics']['citation_support'], [59, 60])
        self.assertEqual(x['metrics']['duplicate_deductions'], [1, 4])
        self.assertEqual(x['repeatability'], [0, 2])
        self.assertEqual(x['row_repeatability'], [17, 20])
        self.assertEqual(y['repeatability'], [2, 2])
        self.assertEqual(y['metrics']['status'], [6, 6])

    def test_plan_and_holdout_requirements(self):
        plan = read_json(self.plan)
        for change in [dict(independent_items=False), dict(engineers=['one', 'One']), dict(adjudicator='two'),
                       dict(repeats=2), dict(models={'only': 'test'})]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                study.validate_plan(dict(plan, **change))
        (self.source / 'A.md').write_text(current_mirror(False).reviewer(), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'public calibration'):
            self.prepare()
        self.assertFalse(self.root.exists())

    def test_incomplete_adjudication_and_changed_material(self):
        self.label()
        path = self.root / 'adjudication.json'
        sheet = read_json(path)
        sheet['items'].clear()
        save(path, sheet)
        with self.assertRaisesRegex(ValueError, 'missing'):
            study.lock(self.root)
        self.assertFalse((self.root / 'runs').exists())
        (self.root / 'materials/prompt.txt').write_text('changed', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'changed'):
            study.lock(self.root)

    def test_session_reuse_and_metadata_drift(self):
        self.collect()
        path = self.root / 'runs/model-01-run-02/run.json'
        record = read_json(path)
        save(path, dict(record, settings='changed'))
        with self.assertRaisesRegex(ValueError, 'metadata mismatch'):
            study.review(self.root)
        record['sessions']['case-0001.md'] = 'model-01-run-01case-0001.md'
        save(path, record)
        with self.assertRaisesRegex(ValueError, 'repeated session'):
            study.review(self.root)
        self.assertFalse((self.root / 'review').exists())

    def test_manual_checks_and_changed_reports(self):
        self.inspect()
        folder = next((self.root / 'review').iterdir())
        path = folder / 'review.json'
        sheet = read_json(path)
        for change in [dict(duplicate_deductions=['Q2']), dict(supported={}), dict(notes='')]:
            save(path, dict(sheet, **change))
            with self.assertRaises(ValueError):
                study.report(self.root)
        save(path, sheet)
        (folder / 'report.md').write_text('changed after review', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'changed since review'):
            study.report(self.root)
