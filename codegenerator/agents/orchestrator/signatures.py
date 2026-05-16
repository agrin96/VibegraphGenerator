import dspy
from planner import ProjectPlan



class CodebaseOrchestrator(dspy.Signature):
    '''You are orchestrating the implementation of a software project. The plan graph 
    describes the components and their dependencies. Implement components bottom-up 
    by following this workflow:

    1. Review the plan graph structure
    2. Call `implement_next_components` to generate the deepest unimplemented layer
    3. Inspect each generated component's implementation and interface
    4. Accept satisfactory implementations, regenerate unsatisfactory ones
    5. Repeat from step 2 until all components are implemented
    6. Verify all modules import cleanly
    7. Generate a readme and a pyproject.toml for this project. Calling multiple times
    will regenerate the files.
    8. Finalize the codebase

    Components at the same depth have no dependencies on each other and are generated 
    concurrently. Each component is independently tested, typechecked, and audited 
    by a dedicated code generation agent before being returned to you.
    
    If user_feedback is provided, the project has already been generated but has issues.
    Review existing implementations, identify the problem, and use `regenerate_component` 
    to fix the affected components.
    '''

    project_summary: ProjectPlan = dspy.InputField(desc = 'High level project plan.')
    user_feedback: str = dspy.InputField(
        desc='User feedback about issues with the generated project. Empty if first run.'
    )
    complete: bool = dspy.OutputField(desc = 'Indicator that the codebase is complete.')
