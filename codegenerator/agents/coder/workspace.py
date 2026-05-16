import asyncio
import itertools
import os
import subprocess
from typing import cast
from pathlib import Path

from planner import ProjectPlan
from plangraph.models import ComponentNode, summarize_component

from utils.tool_building import tool_method
from utils import lint_and_format_python, validate_generated_code

from .models import ComponentWorkspace, CoverageReport, SemanticIssue, SecurityIssue, TestFile
from .signatures import ModelFunctions
from .test_runner import extract_coverage_report, run_tests, run_typecheck



class CodeGeneratorWorkspace:
    def __init__(
        self,
        plan: ProjectPlan,
        component: ComponentNode,
        interfaces: str,
        component_basepath: Path,
        model_functions: ModelFunctions,
    ) -> None:
        self._plan = plan
        self._model_functions = model_functions
        self.finalized = False

        self.interfaces = interfaces
        self.component = component

        self._next_test_file = 0
        self._test_files: dict[str, TestFile] = {}

        self._installed_packages: set[str] = set() 
        self._component_paths = ComponentWorkspace(
            basepath = component_basepath,
            node_name = f'{component.component_name}_{component.id}',
        )

        if self._component_paths.tests.exists():
            for file in os.listdir(self._component_paths.tests):
                if not file.startswith('test_implementation_') or not file.endswith('.py'):
                    continue
                    
                fileid = int(file.replace('.py', '').rsplit('_', 1)[-1])
                if fileid >= self._next_test_file:
                    self._next_test_file = fileid + 1

                self._test_files[f"t{fileid}"] = TestFile(
                    location=self._component_paths.tests / file,
                    id=f"t{fileid}",
                    focus="Previously generated tests",
                )


    @tool_method
    async def create_implementation(self) -> str:
        '''Generate an initial implementation for the component and return it.'''
        if self._component_paths.implementation.exists():
            return "Implementation already exists. Use `recreate_implementation` to modify it."

        try:
            response = await self._model_functions.code_generator.acall(
                implementation_guide = self.component.to_dspy_input_component(),
                available_dependencies = self.interfaces,
            )
        except Exception as e:
            return f"Failed to generate implementation\n{e}"

        try:
            source = validate_generated_code(response.code)
        except Exception as e:
            return f"Failed to validate generated implementation code: {e}"

        self._component_paths.implementation.write_text(source)
        lint_and_format_python(self._component_paths.implementation)
        return self._component_paths.implementation.read_text()


    @tool_method
    async def recreate_implementation(self, corrections: str) -> str:
        '''If our component implementation is unsatisfactory for any reason, we will
        regenerate it with the provided corrections. The corrections should be as 
        specific as possible while conveying practical and needed edits to the
        source code.

        Returns the re-created source code.'''
        if not self._component_paths.implementation.exists():
            return "The initial implementation has not been created yet."

        source = self._component_paths.implementation.read_text()
        try:
            response = await self._model_functions.code_regenerator.acall(
                implementation_guide = self.component.to_dspy_input_component(),
                current_implementation = source,
                corrections = corrections,
                available_dependencies = self.interfaces,
            )
        except Exception as e:
            return f"Failed to regenerate implementation\n{e}"

        try:
            source = validate_generated_code(response.code)
        except Exception as e:
            return f"Failed to validate generated implementation code: {e}"
        self._component_paths.implementation.write_text(source)
        lint_and_format_python(self._component_paths.implementation)
        return self._component_paths.implementation.read_text()


    @tool_method
    async def normalize_implementation(self) -> str:
        '''Simplify and clean up the implementation without changing behavior.
        Run tests after to verify nothing broke.'''
        if not self._component_paths.implementation.exists():
            return "The initial implementation has not been created yet."

        source = self._component_paths.implementation.read_text()
        try:
            response = await self._model_functions.code_normalizer.acall(
                original_code = source,
            )
        except Exception as e:
            return (
                f"Failed to normalize implementation. Original implementation unaffected\n{e}"
            )

        try:
            source = validate_generated_code(response.cleaned_code)
        except Exception as e:
            return (
                "Failed to validate regenerated implementation code. Original"
                f" implementation unaffected: {e}"
            )

        self._component_paths.implementation.write_text(source)
        lint_and_format_python(self._component_paths.implementation)
        return self._component_paths.implementation.read_text()


    @tool_method
    async def create_external_interface(self) -> str:
        '''Generate a public interface for this component by creating a stub file. This
        is important for other components to be aware of. The public interface will
        declare what this component is capable of. Calling this tool twice will result
        in the interface being overwritten which may be desirable if outdated.

        Returns the created public interface file.'''
        if not self._component_paths.implementation.exists():
            return "The implementation has not been created yet. Nothing to do."

        source = self._component_paths.implementation.read_text()
        try:
            response = await self._model_functions.interface_extractor.acall(
                implementation_guide = self.component.to_dspy_input_component(),
                code = source
            )
        except Exception as e:
            return f"Failed to create external interface. Implementation unaffected\n{e}"

        try:
            source = validate_generated_code(response.public_interface)
        except Exception as e:
            return f"Failed to validate generated interface: {e}"

        self._component_paths.public_interface.write_text(source)
        lint_and_format_python(self._component_paths.public_interface)
        return self._component_paths.public_interface.read_text()


    @tool_method
    async def create_module_definition(self) -> str:
        '''For simplicity our component implementations will expose their public methods
        via a __init__.py module level export. After generating a public interface we 
        should use this tool to create a public module file. Calling this tool twice will 
        result in the module being overwritten which may be desirable if outdated.

        Returns the created module file.'''
        if not self._component_paths.implementation.exists():
            return "The implementation has not been created yet. Nothing to do."
        if not self._component_paths.public_interface.exists():
            return (
                "The public interface stub file has not been created yet. Call"
                "`create_external_interface` first"
            )

        interface = self._component_paths.public_interface.read_text()
        try:
            response = await self._model_functions.module_generator.acall(
                public_interface = interface
            )
        except Exception as e:
            return f"Failed to generate module definition\n{e}"

        try:
            source = validate_generated_code(response.module_interface)
        except Exception as e:
            return f"Failed to validate generated module file: {e}"

        self._component_paths.module.write_text(source)
        lint_and_format_python(self._component_paths.module)
        return self._component_paths.module.read_text()


    @tool_method
    async def audit_implementation(self) -> str:
        '''Runs a security and semantic audit of the generated implementation. The goal 
        is to make sure there are no issues in either category before accepting the 
        implementation. 

        Returns a success string indicating no issues are found - or a detailed list of 
        issues in each category that must be fixed.'''
        if not self._component_paths.implementation.exists():
            return "The implementation has not been created yet. Nothing to audit."

        source = self._component_paths.implementation.read_text()
        try:
            semantic_response, security_response = await asyncio.gather(
                self._model_functions.semantic_auditor.acall(
                    implementation_guide = self.component.to_dspy_input_component(),
                    code = source,
                ),
                self._model_functions.security_auditor.acall(
                    implementation_guide = self.component.to_dspy_input_component(),
                    code = source,
                ),
            )
        except Exception as e:
            return f"Failed to run implementation audit\n{e}"

        semantic_issues = cast(list[SemanticIssue], semantic_response.recommendations)
        security_issues = cast(list[SecurityIssue], security_response.security_recommendations)

        if len(semantic_issues) == 0 and len(security_issues) == 0:
            return "Success: No semantic or security issues found in implementation."

        return "\n\n".join(
            f"- Issue {i+1}\n{issue.model_dump_markdown()}" 
            for i, issue in 
            enumerate(itertools.chain(semantic_issues, security_issues))
        )

    
    @tool_method
    def typecheck_implementation(self) -> str:
        '''Run a static typechecking routine on the generated implementation. We should 
        strive to eliminate all type errors as they are generally indiciations of a poor
        implementation.

        Returns a success string when there ar no errors or a list of typechecking 
        failures.'''
        if not self._component_paths.implementation.exists():
            return "The implementation has not been created yet. Nothing to typecheck."

        results = run_typecheck(self._component_paths)
        if len(results) == 0:
            return "Success: No typing issues were found in the implementation"

        return "\n".join(
            f"{i + 1}. {type_error}"
            for i, type_error in enumerate(results)
        )


    @tool_method
    async def verify_specification_compliance(self) -> str:
        '''Check whether the current implementation fulfills all the 
        inline_responsibilities defined in the component spec without overstepping
        component boundaries. 

        Returns a success message if nothing is wrong or a set of issues to address.'''
        if not self._component_paths.implementation.exists():
            return "The implementation has not been created yet. Nothing to verify."

        source = self._component_paths.implementation.read_text()
        try:
            response = await self._model_functions.spec_verification.acall(
                specification=self.component.to_dspy_input_component(),
                implementation=source,
            )
            if response.compliant:
                return "Implementation is compliant with the component specification."
            return f"Specification compliance issues:\n{response.issues}"
        except Exception as e:
            return f"Failed to run specification verification\n{e}"


    @tool_method
    async def create_test_file(self, focus: str) -> str:
        '''Generate a test file for our implementation with a particular focus. We can 
        have as many test files as needed and they are each created with a unique 
        `file_id` used to reference them in the future. Use this to increase test coverage 
        and make the implementation more robust.

        - `focus` Specify instructions and focus areas for generating additional tests.
        This is important because code coverage does not tell the full story and we want
        to explicitly focus on under-tested or otherwise problematic functionality.

        Returns the newly generated tests'''
        if not self._component_paths.implementation.exists():
            return "The implementation has not been created yet. Nothing to verify."

        if len(self._test_files) == 0:
            coverage = CoverageReport(percent = 0.0, uncovered_source_lines = [])
        else:
            test_results = run_tests(node_paths = self._component_paths)
            if test_results.runtime_failure:
                # There can be cases where our test doesn't even run so we need to fix the
                # implementation.
                return (
                    'Failed to run test-suite. Encountered error in implementation source.'
                    ' Cannot obtain coverage information for additional test generation.\n'
                    f'{test_results.runtime_failure}'
                )
            coverage = extract_coverage_report(self._component_paths)

        current_tests = self.view_all_tests()
        sourcecode = self._component_paths.implementation.read_text()
        try:
            response = await self._model_functions.test_generator.acall(
                implementation_guide = self.component.to_dspy_input_component(),
                code = sourcecode,
                existing_tests = current_tests,
                coverage_report = coverage,
                focus = focus,
            )
        except Exception as e:
            return f"Failed to create test file. Other tests unaffected\n{e}"

        try:
            source = validate_generated_code(response.unit_testing_code)
        except Exception as e:
            return f"Failed to validate generated test code: {e}"

        test_file_id = f't{self._next_test_file}'
        test_file = TestFile(
            location = (
                self._component_paths.tests / f"test_implementation_{self._next_test_file}.py"
            ),
            id = test_file_id,
            focus = focus,
        )
        self._test_files[test_file_id] = test_file

        self._next_test_file += 1
        test_file.location.write_text(source)
        lint_and_format_python(test_file.location)
        return test_file.location.read_text()
        

    @tool_method
    async def verify_specification_test_coverage(self) -> str:
        '''Run a verification on the test suite to determine if it adequately tests all
        required behavior for the component. This catches gaps where code coverage may
        not. Must be called before a component is finalized to ensure adequate testing.

        Returns a list of uncovered component behaviors or a success message.'''
        if len(self._test_files) == 0:
            return (
                "No test files generated for this component yet. Call `create_test_file` first"
            )

        current_tests = self.view_all_tests()
        try:
            response = await self._model_functions.test_verifier.acall(
                specification = self.component.to_dspy_input_component(),
                test_code = current_tests,
            )
            if not response.uncovered_behaviors:
                return "The test suite satisfies the component specification."
            return response.uncovered_behaviors
        except Exception as e:
            return f"Failed during verification of test coverage {e}"


    @tool_method
    def run_tests(self) -> str:
        '''Run the test suite and return pass/fail counts with failure details.'''
        if not self._component_paths.tests.exists():
            return "No tests exist yet."
        
        results = run_tests(node_paths=self._component_paths)
        if results.passed:
            return f"Success. All {results.total} tests passed."
        
        return (
            f"#{len(results.failures)}/{results.total} tests failed\n\n"
            + "\n\n".join(f.model_dump_markdown() for f in results.failures)
        )


    @tool_method
    def remove_test_file(self, file_id: str) -> str:
        '''Remove a test file that is testing incorrect behavior or is otherwise 
        problematic or outdated. Combined with `create_test_file` can be used to
        regenerate a particular set of tests.'''
        test_file = self._test_files.pop(file_id, None)
        if not test_file:
            return f"No test files exist for {file_id = }"

        test_file.location.unlink()
        return f"Removed test file {file_id}. {len(self._test_files)} test files remain."

    
    @tool_method
    def check_test_coverage(self) -> str:
        '''Get information on the current code coverage of unit tests generated for this 
        implementation. We should strive for >80% coverage but only if it makes sense.
        Some lines are not worth testing or dont matter.

        Returns information about the current test coverage including an exact percent
        derived deterministically.'''
        if not self._component_paths.implementation.exists():
            return "The implementation has not been created yet. Nothing to check."
        if not self._component_paths.tests.exists():
            return "No test implementation yet so coverage is 0.0%"

        test_results = run_tests(node_paths = self._component_paths)
        if test_results.runtime_failure:
            # There can be cases where our test doesn't even run so we need to fix the
            # implementation.
            return (
                'Failed to run test-suite. Encountered error in implementation source.'
                f' Cannot obtain coverage.\n{test_results.runtime_failure}'
            )
        coverage = extract_coverage_report(self._component_paths)
        return f"The current unit-test code coverage is {coverage.percent:.1f}%"


    @tool_method
    def view_implementation_source(self) -> str:
        '''View current implementation source if available.'''
        if not self._component_paths.implementation.exists():
            return "The implementation has not been created yet. Nothing to see."
        return self._component_paths.implementation.read_text()


    @tool_method
    def view_all_tests(self) -> str:
        '''Get a concatenated view of all of our tests across all test files. Each file
        is dilineated by a header showing the file id in the form of "t123".'''
        if not self._test_files:
            return "There are no tests for this implementation yet."
        
        return "\n\n".join(
            test_file.model_dump_markdown()
            for test_file in self._test_files.values()
        )


    @tool_method
    def view_test_file(self, file_id: str) -> str:
        '''For a particular `file_id`, view the test file along with its focus.'''
        test_file = self._test_files.get(file_id)
        if not test_file:
            return f"No test files exist for the specified {file_id = }."
        return test_file.model_dump_markdown()


    @tool_method
    def list_test_files(self) -> str:
        '''Get a compact view into the currently created test files. Use this to get 
        an understanding of the current testing landscape to then further explore the
        file contents in detail.'''
        if len(self._test_files) == 0:
            return "There are currently no test files."

        return "\n\n".join(
            test_file.summary()
            for test_file in self._test_files.values()
        )


    @tool_method
    def view_component_spec(self) -> str:
        '''View the plangraph spec for the component we are implementing. This is the 
        guide for the entire process.'''
        return summarize_component(self.component)


    @tool_method
    def view_dependency_interfaces(self) -> str:
        '''View the interfaces of dependencies available to this component. These are 
        previously generated components in the larger system that can be imported and 
        used.'''
        return self.interfaces


    @tool_method
    async def lookup_library_docs(self, library: str, question: str) -> str:
        '''Search for current documentation on a specific library or API.
        Use this when generation or test failures indicate outdated API usage,
        or proactively before generating code that uses an unfamiliar library.
        
        - `library` The library name (e.g., "textual", "sympy")
        - `question` What you need to know (e.g., "how to create a scrollable container")
        
        Returns relevant documentation information.'''
        try:
            response = await self._model_functions.documentation_search.acall(
                query=f"Python {library} - {question} documentation"
            )
        except Exception as e:
            return f"Search failed with\n{e}"
        return response.output


    @tool_method
    def install_dependency(self, package_name: str) -> str:
        '''Install a Python package dependency. Use when tests fail with 
        ModuleNotFoundError or ImportError. Use `lookup_library_docs` if unsure of the
        correct package name.'''
        result = subprocess.run(
            ["uv", "add", "--group", "automatic", package_name],
            capture_output = True,
            text = True,
            timeout = 60,
        )
        if result.returncode == 0:
            self._installed_packages.add(package_name)
            return f"Installed {package_name} successfully."
        return f"Failed to install {package_name}:\n{result.stderr}"


    @tool_method
    def list_installed_dependencies(self) -> str:
        '''View all packages installed during this component's generation.'''
        if not self._installed_packages:
            return "No additional packages were installed."
        return "\n".join(self._installed_packages)


    @tool_method
    async def finalize_implementation(self) -> str:
        '''Finalize the implementation. Requires all tests passing and minimum coverage 
        threshold met.'''
        if not self._component_paths.implementation.exists():
            return "No implementation exists."

        if not self._component_paths.public_interface.exists():
            return "Implementation must have public interface stubs."

        if not self._component_paths.module.exists():
            return "Implementation must have module file."

        results = run_typecheck(self._component_paths)
        if len(results) > 0:
            return "Cannot finalize. Typechecking failed with errors\n" + "\n".join(
                f"{i + 1}. {type_error}"
                for i, type_error in enumerate(results)
            )

        results = run_tests(node_paths=self._component_paths)
        if not results.passed:
            return f"Cannot finalize: {len(results.failures)}/{results.total} tests failing."

        coverage = extract_coverage_report(self._component_paths)
        if coverage.percent < 80.0:
            return f"Cannot finalize: coverage is {coverage.percent:.1f}%, need 80%."

        try:
            response = await self._model_functions.spec_verification.acall(
                specification=self.component.to_dspy_input_component(),
                implementation=self._component_paths.implementation.read_text(),
            )
            if not response.compliant:
                return f"Cannot finalize: specification compliance issues:\n{response.issues}"
        except Exception as e:
            return f"Cannot finalize: spec verification failed\n{e}"

        current_tests = self.view_all_tests()
        try:
            response = await self._model_functions.test_verifier.acall(
                specification=self.component.to_dspy_input_component(),
                test_code=current_tests,
            )
            if response.uncovered_behaviors:
                return f"Cannot finalize: untested behaviors:\n{response.uncovered_behaviors}"
        except Exception as e:
            return f"Cannot finalize: spec test verification failed\n{e}"

        self.finalized = True
        return "Implementation finalized successfully."
