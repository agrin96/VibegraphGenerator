import dspy
import textwrap
from planner import ProjectPlan
from plangraph import ComponentNodeLLM



plan_description = textwrap.dedent(
"""The project scope. Use ONLY to reject responsibilities that fall outside it. Do not 
try to fulfill the plan — only ensure this component does not exceed it."""
)

inline_responsibilities = textwrap.dedent(
"""What this component implements directly. This is the component's reason 
to exist — if this list is empty, the component is unnecessary. Must include 
the core logic that the requirement asks for. A component that only delegates 
is not a valid component."""
)

delegated_responsibilities = textwrap.dedent(
"""Functions that the component cannot implement itself because they require 
a genuinely different domain of logic. Must not restate or subset the 
component's own purpose. Do not list framework features, libraries, or testing 
concerns."""
)



class ProjectDecomposition(dspy.Signature):
    """You are a software architect building a dependency graph for a project. 
    You have tools to create, expand, inspect, and refine component nodes.

    Workflow:
    1. Call create_graph_root to initialize the graph.
    2. Call expand_component on nodes that have delegated responsibilities.
    3. After expansion, review pending components for overlap and quality.
    4. Accept, reject, merge, or recreate components as needed.
    5. Call list_expandable_nodes to find what to expand next.
    6. Run check_graph_integrity periodically.
    7. Call finalize_graph when all nodes are leaves or fully expanded.

    Keep the graph minimal. Reject or merge components that:
    - duplicate existing nodes 
    - restate their parent's purpose
    - represent framework features rather than application logic
    - are trivial implementations
    - have a weak justification for existance."""

    project_summary: ProjectPlan = dspy.InputField(desc = 'High level project plan.')
    complete: bool = dspy.OutputField(desc = 'Inidicator that the work is complete.')



class _NodeSearch(dspy.Signature):
    component: ComponentNodeLLM = dspy.InputField()
    query: str = dspy.InputField()
    matches: bool = dspy.OutputField(
        desc = textwrap.dedent("""
            True only if the component's core purpose directly overlaps with the query. 
            Tangential or partial relevance is not a match.
        """)
    )



class _CreateComponent(dspy.Signature):
    """Outline a component definition which implements the given `requirement` in the
    context of the parent_components and the master plan."""

    plan: ProjectPlan = dspy.InputField(desc = plan_description)
    parent_component: ComponentNodeLLM = dspy.InputField(
        desc="The parent component which requested this functionality."
    )
    requirement: str = dspy.InputField(
        desc="The requirement which must be implemented by this child component."
    )

    purpose: str = dspy.OutputField(desc="What this component does.")
    justification: str = dspy.OutputField(
        desc="In the context of the project plan, why does this component exist."
    )
    component_name: str = dspy.OutputField(
        desc = 'Unique and descriptive snake_case component name'
    )
    expected_inputs: list[str] = dspy.OutputField()
    expected_outputs: list[str] = dspy.OutputField()
    inline_responsibilities: list[str] = dspy.OutputField(desc = inline_responsibilities)
    delegated_responsibilities: list[str] = dspy.OutputField(desc = delegated_responsibilities)



class _RecreateComponent(dspy.Signature):
    """Regenerate a component definition based on the provided corrections while 
    preserving its role in the larger plan."""

    plan: ProjectPlan = dspy.InputField(desc = plan_description)
    current: ComponentNodeLLM = dspy.InputField(
        desc = 'Previously generated component that needs to be corrected.'
    )
    corrections: str = dspy.InputField(
        desc = 'What must be changed in the `current` component definition'
    )
    parent_components: list[ComponentNodeLLM] = dspy.InputField(
        desc="The parent components which delegated to his component node."
    )
    requirements: list[str] = dspy.InputField(
        desc="The requirements put forward by the parent components for this component to implement"
    )

    purpose: str = dspy.OutputField(desc="What this component does.")
    justification: str = dspy.OutputField(
        desc="In the context of the project plan, why does this component exist."
    )
    component_name: str = dspy.OutputField()
    expected_inputs: list[str] = dspy.OutputField()
    expected_outputs: list[str] = dspy.OutputField()
    inline_responsibilities: list[str] = dspy.OutputField(desc = inline_responsibilities)
    delegated_responsibilities: list[str] = dspy.OutputField(desc=delegated_responsibilities)



class _CreateRootComponent(dspy.Signature):
    """Define an entrypoint function for the application described by the `plan`. Do
    not include responsibilities that belong to helper functions, classes, subsystems,
    or internal components."""

    plan: ProjectPlan = dspy.InputField(desc = plan_description)
    purpose: str = dspy.OutputField(desc="What this component does.")
    justification: str = dspy.OutputField(
        desc="In the context of the project plan, why does this component exist."
    )
    component_name: str = dspy.OutputField()
    expected_inputs: list[str] = dspy.OutputField()
    expected_outputs: list[str] = dspy.OutputField()
    inline_responsibilities: list[str] = dspy.OutputField(desc = inline_responsibilities)
    delegated_responsibilities: list[str] = dspy.OutputField(desc = delegated_responsibilities)



class _MergeOverlappingComponents(dspy.Signature):
    plan: ProjectPlan = dspy.InputField(desc= plan_description)
    overlapping_nodes: list[ComponentNodeLLM] = dspy.InputField(
        desc = "Previously defined nodes with overlapping functionality/responsibility"
    )
    parent_requirements: list[str] = dspy.InputField(
        desc = "The requirements from parent components that this merged node must satisfy."
    )

    purpose: str = dspy.OutputField(desc="What the merged component does.")
    justification: str = dspy.OutputField(
        desc="In the context of the project plan, why does this merged component exist."
    )
    component_name: str = dspy.OutputField(desc = "merged component name.")
    expected_inputs: list[str] = dspy.OutputField(desc = "merged component inputs")
    expected_outputs: list[str] = dspy.OutputField(desc = "merged component outputs")
    inline_responsibilities: list[str] = dspy.OutputField(desc = inline_responsibilities)
    delegated_responsibilities: list[str] = dspy.OutputField(desc = delegated_responsibilities)



class ModelFunctions:
    node_search = dspy.ChainOfThought(_NodeSearch)
    node_creation = dspy.ChainOfThought(_CreateComponent)
    root_creation = dspy.ChainOfThought(_CreateRootComponent)
    node_correction = dspy.ChainOfThought(_RecreateComponent)
    node_merge = dspy.ChainOfThought(_MergeOverlappingComponents)



model_functions = ModelFunctions()
__all__ = ["ProjectDecomposition", "model_functions"]

