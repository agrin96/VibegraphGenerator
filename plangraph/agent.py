import json
from typing import Any
import dspy
from planner import ProjectPlan
from plangraph import ComponentNode
from utils import foundation_models
from utils.tool_building import parse_workspace_tools

from .workspace import PlanGraphWorkspace
from .signatures import ProjectDecomposition, model_functions
    


async def decompose_project_plan(
    plan: ProjectPlan,
    model: dspy.LM | None = None,
) -> ComponentNode:
    '''### Summary
    Decompose the project plan layer by layer into a detailed implementation graph. 
    Each layer has in its context the previous layer and generates only the required
    dependencies. Uses a master agent with a suite of tools.

    ### Returns
    A graph root node contianing the planned implementation layers.'''
    if model is None:
        model = foundation_models.deepseek_worker_model(
            temperature = 0.3,
            max_tokens = 100_000
        )

    print('Initializing workspace.')
    workspace = PlanGraphWorkspace(plan = plan, model_functions = model_functions)
    with dspy.context(lm = model):
        agent = dspy.ReAct(
            signature = ProjectDecomposition,
            tools = parse_workspace_tools(workspace),
            max_iters = 300,
        )
        response = await agent.acall(project_summary = plan)
        if (trajectory := getattr(response, 'trajectory', None)) is not None:
            with open('./generated/planner_trajectory.json', "w+") as file:
                file.write(json.dumps(parse_react_trajectory(trajectory), indent = 2))

        if response.complete:
            print('Expanded graph successfully')
        else:
            print('Failed to complete generation for some reason.')

    if workspace.finalized is None:
        raise RuntimeError('Failed to generate a valid graph. No root node found.')

    assert workspace.root is not None, "Should not be possible for root to be None"
    return workspace.root



def parse_react_trajectory(trajectory: dict[str, Any]) -> list[dict[str, Any]]:
    '''For debugging we can parse our ReAct trajectory and dump it into a sequential
    list.'''
    steps: dict[int, dict[str, Any]] = {}
    for key, value in trajectory.items():
        # key is like "thought_0", "tool_name_3", "observation_12"
        name, idx = key.rsplit("_", 1)
        idx = int(idx)
        steps.setdefault(idx, {})[name] = value
    return [steps[i] for i in sorted(steps)]
