import ast
import subprocess
from pathlib import Path



def lint_and_format_python(file_path: Path, target_version: str = "py313"):
    '''Use ruff to lint and format the python code.'''
    subprocess.run(
        [
            "ruff",
            "check",
            "--fix",
            "--unsafe-fixes",
            "--target-version",
            target_version,
            "--select",
            "UP",
            file_path.as_posix(),
        ],
        capture_output = True,
        text = True
    )
    subprocess.run(
        [
            "ruff",
            "check",
            "--fix",
            "--unsafe-fixes",
            "--target-version",
            target_version,
            file_path.as_posix(),
        ],
        capture_output = True,
        text = True
    )
    subprocess.run(
        [
            "ruff",
            "format",
            "--target-version",
            target_version,
            file_path,
        ],
        capture_output = True,
        text = True
    )



def validate_generated_code(code: str) -> str:
    """Remove LLM output artifacts from the start/end of generated code."""
    code = code.strip()
    
    # Strip markdown fences
    if code.startswith("```python"):
        code = code[len("```python"):]
    if code.startswith("```"):
        code = code[3:]
    if code.endswith("```"):
        code = code[:-3]
    
    code = code.strip()
    
    # Validate by attempting to parse
    try:
        ast.parse(code)
    except SyntaxError as e:
        # Only strip the first line if it's the source of the error
        # and the file parses without it
        if e.lineno == 1:
            lines = code.splitlines()
            try:
                ast.parse("\n".join(lines[1:]))
                code = "\n".join(lines[1:])
            except SyntaxError:
                raise
    return code.strip()

