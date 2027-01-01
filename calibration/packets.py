"""Render only explicitly public fields for a solver; never parse a reviewer document."""

import json
import re
from dataclasses import dataclass
from typing import Tuple


Files = Tuple[Tuple[str, str], ...]


def _add(files, attachments, allowed):
    for name, body in attachments:
        if (not re.fullmatch(r'[a-z]+/[A-Za-z0-9_-]+\.[a-z]+', name)
                or name.split('/')[0] not in allowed or name in files):
            raise ValueError(f'invalid attachment path or role: {name}')
        files[name] = body.rstrip() + '\n'


@dataclass(frozen=True)
class Packet:
    title: str
    query: str
    inputs: str
    golden: str
    rubric: str
    evidence: str = ''
    input_heading: str = 'inputs (complete inventory)'
    rubric_first: bool = False
    public_files: Files = ()
    private_files: Files = ()

    def __post_init__(self):
        if self.public_files or self.private_files:
            self.bundle(reviewer=True)  # Validate attachment names and roles before either rendering.

    def bundle(self, reviewer=False):
        """The public manifest cannot inventory (or even name) private files."""
        files = {'query.md': f'# {self.title}\n\n{self.query}\n'}
        if self.inputs:
            files['inputs/README.md'] = self.inputs + '\n'
        _add(files, self.public_files, {'inputs'})
        roles = {'solver_visible': list(files)}
        if reviewer:
            files['reference/golden.md'] = self.golden + '\n'
            files['grading/rubric.md'] = self.rubric + '\n'
            if self.evidence:
                files['reference/evidence.md'] = self.evidence + '\n'
            _add(files, self.private_files, {'grading', 'reference'})
            roles['reviewer_only'] = sorted(set(files) - set(roles['solver_visible']))
        files['manifest.json'] = json.dumps(roles, indent=2) + '\n'
        return files

    def solver(self):
        if not self.title.strip() or not self.query.strip():
            raise ValueError('missing public title or query')
        text = f'# {self.title}\n\n## Solver-visible query\n{self.query}\n'
        if self.inputs:
            text += f'\n## Solver-visible {self.input_heading}\n{self.inputs}\n'
        for name, body in self.public_files:
            text += f'\n## Solver-visible file: {name}\n```\n{body.rstrip()}\n```\n'
        return text

    def reviewer(self):
        private = [('golden answer', self.golden), ('submission rubric', self.rubric)]
        if self.rubric_first:
            private.reverse()
        if self.evidence:
            private.append(('evidence', self.evidence))
        text = self.solver() + ''.join(f'\n## Reviewer-only {name}\n{body}\n' for name, body in private)
        for name, body in self.private_files:
            text += f'\n## Reviewer-only file: {name}\n```\n{body.rstrip()}\n```\n'
        return text
