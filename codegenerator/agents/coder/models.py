import os
import shutil
from pathlib import Path
from pydantic import BaseModel



class ComponentWorkspace:
    def __init__(
        self,
        basepath: Path,
        node_name: str,
        clean: bool = False,
    ) -> None:
        self.project_path = basepath

        self.node_directory = self.project_path / node_name
        if self.node_directory.exists() and clean:
            shutil.rmtree(self.node_directory)
        self.node_directory.mkdir(parents = True, exist_ok = True)

        self.implementation = self.node_directory / 'implementation.py'

        # Where we will store all of our test files
        self.tests = self.node_directory / 'tests'
        if self.tests.exists() and clean:
            shutil.rmtree(self.tests)
        self.tests.mkdir(exist_ok = True)

        self.test_results = self.tests / 'test_results.json'
        self.test_coverage = self.tests / "coverage.json"

        self.public_interface = self.node_directory / 'implementation.pyi'
        self.module = self.node_directory / '__init__.py'
        self.component_description = self.node_directory / 'internal_component_description.json'

        self.trajectory_path = self.node_directory / 'trajectory.json'


    @property
    def internal_components(self) -> set[str]:
        return {d for d in os.listdir(self.project_path)}

    def __str__(self) -> str:
        output = "--- Node Workspace ---\n"
        output += f'Basepath = "{self.project_path}"\n'
        output += f'Node Directory = "{self.node_directory.as_posix()}"\n'
        output += f'implementation = "{self.implementation.as_posix()}"\n'
        output += f'Tests = "{self.tests.as_posix()}"\n'
        return output



class SecurityIssue(BaseModel):
    concern: str
    proposed_action: str

    def model_dump_markdown(self) -> str:
        output = "### Security Issue\n"
        output += f"{self.concern}\nProposal: {self.proposed_action}"
        return output


class SemanticIssue(BaseModel):
    problem_description: str
    proposed_action: str

    def model_dump_markdown(self) -> str:
        output = "### Semantic Issue\n"
        output += f"{self.problem_description}\nProposal: {self.proposed_action}"
        return output


class FailedTestCase(BaseModel):
    test: str
    summary: str
    test_source: str

    def model_dump_markdown(self) -> str:
        output = f'### Failed test\n{self.test}\n### Summary\n{self.summary}\n'
        output += f'### Test source ```python\n{self.test_source}\n```'
        return output



class TestResults(BaseModel):
    passed: bool
    total: int
    failures: list[FailedTestCase]
    runtime_failure: str | None = None



class CoverageReport(BaseModel):
    percent: float
    uncovered_source_lines: list[str]



class TestFile(BaseModel):
    location: Path
    id: str
    focus: str

    def model_dump_markdown(self) -> str:
        output = f"## Test file {self.id}"
        output += f'\n### Focus\n{self.focus}'
        output += f'\n ### Source\n{self.location.read_text()}'
        return output

    def summary(self) -> str:
        return f"### Test file {self.id}\n### Focus\n{self.focus}"
