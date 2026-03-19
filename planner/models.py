from __future__ import annotations
import dspy
from pydantic import BaseModel



class ImplementationFeedback(BaseModel):
    content: str



class ProjectPlan(BaseModel):
    summary: str
    behaviors: list[str]
    constraints: list[str]

    @staticmethod
    def from_prediction(input: dspy.Prediction) -> ProjectPlan:
        return ProjectPlan(
            summary = input.summary,
            behaviors = input.behaviors,
            constraints = input.constraints,
        )

    def __str__(self) -> str:
        output = '\n\n### Implementation Plan\n\n'
        output += self.summary 
        output += '\n---'
        output += '\n#### Behaviors\n'
        output += '\n'.join([
            f'{i+1}. {c}'
            for i,c in enumerate(self.behaviors)
        ])
        output += '\n---'
        output += '\n#### Constraints\n'
        output += '\n'.join([
            f'{i+1}. {c}'
            for i,c in enumerate(self.constraints)
        ])
        output += '\n---\n'
        return output

    def write(self):
        with open('../generated/project-plan.json', 'w+') as file:
            file.write(self.model_dump_json(indent = 2))
