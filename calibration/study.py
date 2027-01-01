"""Coordinate a private, independently labeled study. No model calls or automatic sign-off."""

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from calibration.dataset import POLICY
from calibration.evaluate import compare, instability, load_run
from calibration.prepare import suite
from scripts.validate_report import ANCHORS, check_keys, expected_status, read_json, validate_judgments


REFERENCES = Path(__file__).resolve().parents[1] / 'skills/analog-bench-audit/references'
PROMPT = ('Audit exactly the supplied item using the supplied policy and checklist. Return the five '
          'report sections and append the optional JSON summary. Do not use tools.\n')


def digest(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True, allow_nan=False).encode()).hexdigest()


def write_json(path, data):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.write('\n')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def text(value):
    return isinstance(value, str) and bool(value.strip())


def validate_plan(plan):
    check_keys(plan, ['independent_items', 'engineers', 'adjudicator', 'models', 'repeats'], 'plan')
    require(plan['independent_items'] is True, 'independent items must be confirmed by the coordinator')
    engineers = plan['engineers']
    require(isinstance(engineers, list) and len(engineers) == 2, 'expected two engineers')
    people = engineers + [plan['adjudicator']]
    require(all(map(text, people)) and len({s.strip().casefold() for s in people}) == 3,
            'two distinct engineers and a separate adjudicator required')
    models = plan['models']
    require(isinstance(models, dict) and len(models) >= 2 and all(map(text, models))
            and len({m.strip().casefold() for m in models}) == len(models) and all(map(text, models.values())),
            'expected at least two distinct model IDs with settings')
    require(type(plan['repeats']) is int and plan['repeats'] >= 3, 'at least three repetitions required')


def label_template(identity, reviewer, names):
    return dict(identity=identity, reviewer=reviewer, items={
        name: dict(scores=dict.fromkeys(ANCHORS), blockers=None, basis='') for name in names})


def prepare(root, source, plan_path):
    plan = read_json(plan_path)
    validate_plan(plan)
    packets = sorted(source.iterdir())
    require(len(packets) >= 2, 'need both blocked and non-blocked holdout packets')
    seen = {' '.join(item.reviewer().split()) for records in suite().values() for item, _ in records}
    materials = {name: (REFERENCES / name).read_text(encoding='utf-8')
                 for name in ('audit-item.md', 'analog-checklist.md')}
    materials['prompt.txt'] = PROMPT
    names = []
    for i, path in enumerate(packets, 1):
        require(not path.is_symlink() and path.is_file() and path.suffix == '.md',
                'use a flat directory of self-contained Markdown packets only')
        body = path.read_text(encoding='utf-8')
        normalized = ' '.join(body.split())
        require(normalized and normalized not in seen, 'empty, duplicate or public calibration packet')
        seen.add(normalized)
        names.append(f'case-{i:04d}.md')
        materials[names[-1]] = body
    identity = digest([POLICY, plan, materials])
    root.mkdir(parents=True, exist_ok=False)
    (root / 'materials').mkdir()
    for name, body in materials.items():
        (root / 'materials' / name).write_text(body, encoding='utf-8')
    write_json(root / 'study.json', dict(plan=plan, identity=identity, packets=names))
    for index, person in enumerate(plan['engineers'], 1):
        write_json(root / f'labels-{index}.json', label_template(identity, person, names))


def read_labels(path, identity, person, names):
    sheet = read_json(path)
    check_keys(sheet, ['identity', 'reviewer', 'items'], path.name)
    require(sheet['identity'] == identity and sheet['reviewer'] == person, f'{path.name}: wrong label sheet')
    check_keys(sheet['items'], names, path.name)
    for name, entry in sheet['items'].items():
        check_keys(entry, ['scores', 'blockers', 'basis'], name)
        check_keys(entry['scores'], ANCHORS, name)
        validate_judgments(entry['scores'], entry['blockers'], {})
        require(text(entry['basis']), f'{name}: record the evidence and reasoning')
        require(entry['scores']['G1'] != 0 or entry['blockers'], f'{name}: unresolved material G1 error')
        entry['blockers'].sort()
    return sheet['items']


def panel(root, disputes_only=False):
    study = read_json(root / 'study.json')
    check_keys(study, ['plan', 'identity', 'packets'], 'study')
    plan, names = study['plan'], study['packets']
    validate_plan(plan)
    require(isinstance(names, list) and names == [f'case-{i+1:04d}.md' for i in range(len(names))],
            'invalid packet list')
    materials = {p.name: p.read_text(encoding='utf-8') for p in (root / 'materials').iterdir()}
    check_keys(materials, names + ['prompt.txt', 'audit-item.md', 'analog-checklist.md'], 'materials')
    identity = digest([POLICY, plan, materials])
    require(study['identity'] == identity, 'study, prompt or packet changed')
    left, right = [read_labels(root / f'labels-{i}.json', identity, person, names)
                   for i, person in enumerate(plan['engineers'], 1)]
    disagreements = [name for name in names if any(left[name][k] != right[name][k] for k in ('scores', 'blockers'))]
    panel_id = digest([identity, left, right])
    path = root / 'adjudication.json'
    if disputes_only:
        write_json(path, label_template(panel_id, plan['adjudicator'], disagreements))
        return
    decisions = read_labels(path, panel_id, plan['adjudicator'], disagreements)
    key = {}
    for name in names:
        entry = decisions.get(name, left[name])
        key[name] = dict(points=entry['scores'], blockers=entry['blockers'], status=expected_status(entry))
    require({bool(t['blockers']) for t in key.values()} == {True, False},
            'study must include blocked and non-blocked items')
    agreement = {
        'rows': [sum(left[n]['scores'][k] == right[n]['scores'][k] for n in names for k in ANCHORS),
                 len(names) * len(ANCHORS)],
        'blocker_sets': [sum(left[n]['blockers'] == right[n]['blockers'] for n in names), len(names)],
        'status': [sum(expected_status(left[n]) == expected_status(right[n]) for n in names), len(names)],
    }
    return plan, key, dict(identity=identity, panel_id=digest([panel_id, decisions]),
                           adjudicated=len(disagreements), packets=len(names), policy_version=POLICY,
                           pre_adjudication_agreement=agreement)


def run_specs(plan, panel_id):
    for i, model in enumerate(sorted(plan['models']), 1):
        for repeat in range(1, plan['repeats'] + 1):
            name = f'model-{i:02d}-run-{repeat:02d}'
            yield name, dict(panel_id=panel_id, model=model, settings=plan['models'][model], repeat=repeat)


def lock(root):
    plan, key, frozen = panel(root)
    require(not (root / 'runs').exists(), 'cannot lock a study with existing trials')
    write_json(root / 'lock.json', frozen)
    for name, spec in run_specs(plan, frozen['panel_id']):
        run = root / 'runs' / name
        (run / 'summaries').mkdir(parents=True)
        (run / 'reports').mkdir()
        write_json(run / 'run.json', dict(spec, sessions=dict.fromkeys(key, '')))


def load_trials(root, plan, key, frozen):
    require(read_json(root / 'lock.json') == frozen, 'panel has changed since lock')
    runs = root / 'runs'
    specs = dict(run_specs(plan, frozen['panel_id']))
    require(set(specs) == {p.name for p in runs.iterdir()}, 'unexpected or missing run')
    sessions = set()
    for name, spec in specs.items():
        run = runs / name
        record = read_json(run / 'run.json')
        check_keys(record, [*spec, 'sessions'], name)
        ids = record.pop('sessions')
        require(digest(record) == digest(spec), f'{name}: run metadata mismatch')
        check_keys(ids, key, name)
        for token in ids.values():
            require(text(token) and token.strip() not in sessions, f'{name}: missing or repeated session ID')
            sessions.add(token.strip())
        require(set(key) == {p.name for p in (run / 'reports').iterdir()}, f'{name}: prose reports incomplete')
        reports = load_run(run / 'summaries', key)
        yield run, spec, ids, reports


def review_files(root, run, name):
    return {'item.md': root / 'materials' / name, 'report.md': run / 'reports' / name,
            'summary.json': run / 'summaries' / Path(name).with_suffix('.json')}


def review_id(spec, session, name):
    return digest([spec, session, name])[:24]


def review(root):
    """Stage neutral evidence-review packets only after all model sessions are recorded."""
    plan, key, frozen = panel(root)
    trials = list(load_trials(root, plan, key, frozen))
    staged = []
    for run, spec, ids, reports in trials:
        for name, report in reports.items():
            files = {k: p.read_bytes() for k, p in review_files(root, run, name).items()}
            require(files['report.md'].strip(), f'{run.name}/{name}: empty prose')
            scored = [k for k, v in report['scores'].items() if v != 'not verified']
            template = dict(reviewer='', supported=dict.fromkeys(scored), duplicate_deductions=None, notes='')
            staged.append((review_id(spec, ids[name], name), files, template))
    base = root / 'review'
    base.mkdir()
    for token, files, template in sorted(staged):
        directory = base / token
        directory.mkdir()
        for filename, content in files.items():
            (directory / filename).write_bytes(content)
        write_json(directory / 'review.json', template)


def manual_counts(root, run, spec, session, name, report):
    directory = root / 'review' / review_id(spec, session, name)
    for filename, path in review_files(root, run, name).items():
        require((directory / filename).read_bytes() == path.read_bytes(), f'{name}: changed since review')
    sheet = read_json(directory / 'review.json')
    check_keys(sheet, ['reviewer', 'supported', 'duplicate_deductions', 'notes'], name)
    require(text(sheet['reviewer']) and text(sheet['notes']), f'{name}: missing manual review or notes')
    scored = {k: v for k, v in report['scores'].items() if v != 'not verified'}
    deductions = {k for k, v in scored.items() if v < ANCHORS[k]['enum'][0]}
    checks = sheet['supported']
    check_keys(checks, scored, name)
    require(all(type(v) is bool for v in checks.values()), f'{name}: assess every scored row')
    duplicates = sheet['duplicate_deductions']
    require(isinstance(duplicates, list) and all(isinstance(k, str) and k in deductions for k in duplicates)
            and len(set(duplicates)) == len(duplicates) and (not duplicates or len(duplicates) < len(deductions)),
            f'{name}: invalid duplicate deduction list')
    return {'citation_support': [sum(checks.values()), len(scored)],
            'duplicate_deductions': [len(duplicates), len(deductions)]}


def add_counts(total, metrics):
    for metric, (n, d) in metrics.items():
        count = total.setdefault(metric, [0, 0])
        count[0] += n
        count[1] += d


def report(root):
    plan, key, frozen = panel(root)
    by_model = defaultdict(list)
    results = {}
    for run, spec, ids, reports in load_trials(root, plan, key, frozen):
        model = spec['model']
        by_model[model].append(reports)
        result = results.setdefault(model, dict(settings=spec['settings'], metrics={}, trials=[]))
        comparison = compare(key, reports)
        metrics = comparison['metrics']
        for name, target in key.items():
            actual = reports[name]
            add_counts(metrics, manual_counts(root, run, spec, ids[name], name, actual))
            if target['blockers']:
                add_counts(metrics, {'missed_blocked_packets': [int(not actual['blockers']), 1]})
            else:
                add_counts(metrics, {'false_blocked_packets': [int(bool(actual['blockers'])), 1]})
        for metric, source in [('missed_labels', 'blocker_recall'), ('spurious_labels', 'blocker_precision')]:
            correct, count = metrics[source]
            metrics[metric] = [count - correct, count]
        result['trials'].append(dict(repeat=spec['repeat'], metrics=metrics,
                                     warnings=len(comparison['warnings'])))
        add_counts(result['metrics'], metrics)
    for model, trials in by_model.items():
        changes = instability(trials)
        changed_rows = sum(field.startswith('scores.') for fields in changes.values() for field in fields)
        rows = len(key) * len(ANCHORS)
        results[model]['repeatability'] = [len(key) - len(changes), len(key)]
        results[model]['row_repeatability'] = [rows - changed_rows, rows]
    return dict(study=frozen, repeats=plan['repeats'], models=results)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    for action in ['prepare', 'disputes', 'lock', 'review', 'report']:
        sub = commands.add_parser(action)
        sub.add_argument('root', type=Path)
        if action == 'prepare':
            sub.add_argument('source', type=Path)
            sub.add_argument('plan', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'prepare':
            prepare(args.root, args.source, args.plan)
        elif args.command == 'disputes':
            panel(args.root, disputes_only=True)
        elif args.command == 'report':
            print(json.dumps(report(args.root), indent=2, ensure_ascii=False))
        else:
            {'lock': lock, 'review': review}[args.command](args.root)
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
