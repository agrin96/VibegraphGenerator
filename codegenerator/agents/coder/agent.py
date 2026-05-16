import json
import dspy
from pathlib import Path
from planner import ProjectPlan
from plangraph import ComponentNode
from plangraph.agent import parse_react_trajectory
from utils import foundation_models
from utils.tool_building import parse_workspace_tools

from .workspace import CodeGeneratorWorkspace
from .signatures import ComponentImplementer, ModelFunctions


async def implement_component(
    plan: ProjectPlan,
    component: ComponentNode,
    interfaces: str,
    additional_instructions: str | None = None,
) -> str:
    model_functions = ModelFunctions()
    basepath = Path(f'./{plan.name}/')
    workspace = CodeGeneratorWorkspace(
        plan = plan,
        component = component,
        interfaces = interfaces,
        component_basepath = basepath,
        model_functions = model_functions,
    )
    
    with dspy.context(lm = foundation_models.deepseek_worker_model(0.3, 100_000)):
        agent = dspy.ReAct(
            signature = ComponentImplementer,
            tools = parse_workspace_tools(workspace),
            max_iters = 50,
        )

        instructions = ""
        if additional_instructions:
            instructions = (
                "An implementation already exists but was deemed unsatisfactory."
                " Start by viewing the current source with `view_implementation_source`,"
                " then use `recreate_implementation` to address the following concerns:"
                f"\n\n{additional_instructions}"
            )

        response = await agent.acall(
            project_summary = plan,
            component = component.to_dspy_input_component(),
            added_instructions = instructions,
        )

        if (trajectory := getattr(response, 'trajectory', None)) is not None:
            debug = json.dumps(parse_react_trajectory(trajectory), indent = 2)
            workspace._component_paths.trajectory_path.write_text(debug)

    if response.complete:
        print(f'Component {component.component_name} generated successfully')
    else:
        print(f'Failed to complete generation for {component.component_name}')

    if not workspace.finalized:
        return f'Failed to produce a finalized component for {component.component_name}.'

    return (
        "Public interface for generated component:\n"
        + workspace._component_paths.public_interface.read_text()
    )
