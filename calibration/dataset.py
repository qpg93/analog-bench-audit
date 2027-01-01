"""Bind a new run directory to frozen packets BEFORE collecting summaries."""

import argparse
import hashlib
import json
from pathlib import Path


POLICY = '1.9'
IDENTITY = 'dataset.json'
KEY = 'evaluator-key.json'


def fingerprint(root, seed):
    """Hash names as well as bytes: the same packets shuffled differently are not interchangeable."""
    files = {}
    for folder in ('items', 'solver-only', 'bundles'):
        base = root / folder
        if not base.is_dir() or base.is_symlink():
            raise ValueError(f'missing or linked packet directory: {base}')
        for path in base.rglob('*'):
            if path.is_symlink():
                raise ValueError(f'linked packet: {path}')
            if path.is_file():
                files[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    files[KEY] = hashlib.sha256((root / KEY).read_bytes()).hexdigest()
    identity = {'policy_version': POLICY, 'seed': seed}
    content = json.dumps(dict(identity, files=files), sort_keys=True).encode('utf-8')
    return dict(identity, dataset_id=hashlib.sha256(content).hexdigest())


def seal(root, seed):
    identity = fingerprint(root, seed)
    (root / IDENTITY).write_text(json.dumps(identity, indent=2) + '\n', encoding='utf-8')


def verify(key_path):
    if key_path.name != KEY:
        raise ValueError(f'expected {KEY}')
    root = key_path.parent
    identity = json.loads((root / IDENTITY).read_text(encoding='utf-8'))
    if not isinstance(identity, dict) or type(identity.get('seed')) is not int:
        raise ValueError('invalid dataset identity')
    if identity != fingerprint(root, identity['seed']):
        raise ValueError('dataset fingerprint mismatch: regenerate packets and start fresh runs')
    return identity


def start_run(dataset, directory):
    identity = verify(dataset / KEY)
    directory.mkdir(parents=True, exist_ok=False)
    (directory / IDENTITY).write_text(json.dumps(identity, indent=2) + '\n', encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dataset', type=Path)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    try:
        start_run(args.dataset, args.directory)
    except (OSError, ValueError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()
