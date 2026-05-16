import json
import dspy
from pathlib import Path
from planner import ProjectPlan
from plangraph import ComponentNode
from plangraph.agent import parse_react_trajectory

from utils import foundation_models
from utils.tool_building import parse_workspace_tools

from .workspace import CodeOrchestratorWorkspace
from .signatures import CodebaseOrchestrator



async def orchestrate_codebase(
    plan: ProjectPlan,
    plangraph: ComponentNode,
    feedback: str | None = None,
) -> str:
    workspace = CodeOrchestratorWorkspace(
        plan = plan,
        plangraph = plangraph,
        workspace = Path(f'./{plan.name}/'),
    )

    instructions = ""
    if feedback:
        instructions = (
            "This project has already been generated but has issues reported by "
            "the user. Review the existing implementations and fix the problems "
            "described below. Use `inspect_component_implementation` to review "
            "code and `regenerate_component` to fix issues.\n\n"
            f"User feedback: {feedback}"
        )

    with dspy.context(lm = foundation_models.deepseek_worker_model(0.3, 100_000)):
        agent = dspy.ReAct(
            signature = CodebaseOrchestrator,
            tools = parse_workspace_tools(workspace),
            max_iters = 50,
        )

        response = await agent.acall(
            project_summary = plan,
            user_feedback = instructions,
        )
        if (trajectory := getattr(response, 'trajectory', None)) is not None:
            output_path = Path(f'./{plan.name}/orchestrator_trajectory.json')
            output_path.write_text(
                json.dumps(parse_react_trajectory(trajectory), indent=2)
            )

    if not workspace.finalized:
        return 'Orchestrator failed to finalize the codebase.'
    return 'Codebase generation complete.'
