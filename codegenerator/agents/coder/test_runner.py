from __future__ import annotations
import os
import ast
import json
import subprocess
from pathlib import Path
from .models import (
    ComponentWorkspace,
    FailedTestCase,
    TestResults,
    CoverageReport,
)



def run_tests(node_paths: ComponentWorkspace, timeout: float = 120) -> TestResults:
    if node_paths.test_results.exists():
        node_paths.test_results.unlink()
    if node_paths.test_coverage.exists():
        node_paths.test_coverage.unlink()

    try:
        result = subprocess.run(
            [
                "python", "-m", "pytest",
                ".",
                "--json-report",
                f"--json-report-file={node_paths.test_results.resolve().as_posix()}",
                "--json-report-indent=2",
                "--json-report-omit=collectors",
                # Run code coverage and write it to a json file.
                f"--cov-report=json:{node_paths.test_coverage.resolve().as_posix()}",
                "--cov-report=term:skip-covered",
                "--cov=implementation",
                "-q",
            ],
            cwd = node_paths.node_directory.resolve().as_posix(),
            timeout = timeout,
            capture_output = True,
            text = True,
            env = {
                **os.environ,
                "HOME": node_paths.node_directory.resolve().as_posix(),
                "PYTHONPATH": ':'.join([
                    node_paths.node_directory.resolve().as_posix(),
                    node_paths.project_path.resolve().as_posix(),
                ]),
                "PYTHONDONTWRITEBYTECODE": "1",
            },
        )
    except subprocess.TimeoutExpired:
        return TestResults(
            passed = False,
            total = 0,
            failures = [],
            runtime_failure = f"Test suite timed out after {timeout}s",
        )

    # This will mean we failed to generate a test output due to an error.
    if not node_paths.test_coverage.exists():
        return TestResults(
            passed = False,
            total = 0,
            failures = [],
            runtime_failure = result.stdout,
        )

    results = json.loads(node_paths.test_results.read_text())
    failed_tests = []

    for test in results.get("tests", []):
        if test.get("outcome") == "passed":
            continue

        # Error could be in setup, call, or teardown
        longrepr = ""
        for phase in ("setup", "call", "teardown"):
            if phase in test and test[phase].get("longrepr"):
                longrepr = test[phase]["longrepr"]
                break

        test_name = test["nodeid"].split("::")[-1]
        failed_tests.append(
            FailedTestCase(
                test=test["nodeid"],
                summary=longrepr or "Unknown failure (no details available)",
                test_source=extract_test_source(
                    node_paths.tests,
                    test_name
                ) or "",
            )
        )

    return TestResults(
        passed = len(failed_tests) == 0,
        total = results['summary']['total'],
        failures = failed_tests
    )



def validate_interface(node_paths: ComponentWorkspace, timeout: float = 60) -> list[str]:
    result = subprocess.run(
        [
            "python", "-m", "mypy.stubtest",
            "implementation",
            "--allowlist", "/dev/null",
        ],
        cwd = node_paths.node_directory.resolve().as_posix(),
        timeout = timeout,
        capture_output = True,
        text = True,
        env = {
            **os.environ,
            "HOME": node_paths.node_directory.resolve().as_posix(),
            "PYTHONPATH": ':'.join([
                node_paths.node_directory.resolve().as_posix(),
                node_paths.project_path.resolve().as_posix(),
            ]),
        },
    )
    
    if result.returncode == 0:
        return []
    
    return [
        line for line in result.stdout.splitlines()
        if line.strip() and not line.startswith("note:")
    ]



def extract_test_source(tests_dir: Path, test_name: str) -> str | None:
    """Extract a test function's source code by name."""
    for test_file in tests_dir.glob("test_*.py"):
        source = test_file.read_text()
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name == test_name:
                    lines = source.splitlines()
                    return "\n".join(lines[node.lineno - 1 : node.end_lineno])
    return None



def extract_coverage_report(node_paths: ComponentWorkspace) -> CoverageReport:
    '''Generate a coverage report for the test code.'''
    source_lines = node_paths.implementation.read_text().splitlines()
    report = json.loads(node_paths.test_coverage.read_text())
    percent = report["totals"]["percent_covered"]
    
    # We will only have one implementation file per node.
    file_key = next(
        (k for k in report["files"] if k.endswith("implementation.py")),
        None
    )
    if file_key is None:
        return CoverageReport(percent = percent, uncovered_source_lines = [])
    missing = report["files"][file_key]["missing_lines"]
    
    return CoverageReport(
        percent = percent,
        uncovered_source_lines = [
            f"L{line}: {source_lines[line - 1]}"
            for line in missing
            if 0 < line <= len(source_lines)
        ]
    )



def run_typecheck(workspace: ComponentWorkspace) -> list[str]:
    result = subprocess.run(
        [
            "basedpyright",
            "--outputjson",
            "--level=error",
            workspace.implementation.resolve().as_posix(),
        ],
        capture_output = True,
        text = True,
        env = {
            **os.environ,
            "HOME": workspace.node_directory.resolve().as_posix(),
            "PYTHONPATH": ':'.join([
                workspace.node_directory.resolve().as_posix(),
                workspace.project_path.resolve().as_posix(),
            ]),
        },
    )

    if result.returncode == 0:
        return []
    try:
        report = json.loads(result.stdout)
    except json.JSONDecodeError:
        return []
    
    errors = []
    for diagnostic in report.get("generalDiagnostics", []):
        if diagnostic.get("severity") == "error":
            start = diagnostic["range"]["start"]["line"] + 1
            end = diagnostic["range"]["end"]["line"] + 1
            message = diagnostic["message"]
            errors.append(f"L{start}-{end}: {message}")
    
    return errors
