"""Render only explicitly public fields for a solver; never parse a reviewer document."""

from dataclasses import dataclass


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

    def solver(self):
        if not self.title.strip() or not self.query.strip():
            raise ValueError('missing public title or query')
        text = f'# {self.title}\n\n## Solver-visible query\n{self.query}\n'
        if self.inputs:
            text += f'\n## Solver-visible {self.input_heading}\n{self.inputs}\n'
        return text

    def reviewer(self):
        private = [('golden answer', self.golden), ('submission rubric', self.rubric)]
        if self.rubric_first:
            private.reverse()
        if self.evidence:
            private.append(('evidence', self.evidence))
        return self.solver() + ''.join(f'\n## Reviewer-only {name}\n{body}\n' for name, body in private)
