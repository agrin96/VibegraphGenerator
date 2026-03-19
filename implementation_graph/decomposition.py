from __future__ import annotations
import dspy
import asyncio

from planner import ProjectPlan
from utils import foundation_models

from .signatures import ModelFunctions
from .models import (
    Graph,
    Component,
    ComponentEdge,
    DelegatedRequirement, 
)



async def create_node(
    requirement: str,
    requesting_nodes: list[Component],
    model_functions: ModelFunctions,
) -> Component:
    response = await model_functions.node_creator.aforward(
        parent_components = requesting_nodes,
        requirement = requirement,
    )
    candidate_node = Component.from_prediction(response)
    # Simplify inline responsibilities
    response = await model_functions.inline_condenser.aforward(
        component_purpose = candidate_node.purpose,
        inline_responsibilities = candidate_node.inline_responsibilities,
    )
    candidate_node.inline_responsibilities = response.simplified_responsibilities

    # Simplify delegated responsibilities
    response = await model_functions.delegated_condenser.aforward(
        component_purpose = candidate_node.purpose,
        delegated_responsibilities = candidate_node.inline_responsibilities,
    )
    candidate_node.delegated_responsibilities = response.simplified_responsibilities

    # Verify the delegations since they give us the most trouble.
    response = await model_functions.verify_delegations.aforward(
        component_purpose = candidate_node.purpose,
        inline_responsibilities = candidate_node.inline_responsibilities,
        delegated_responsibilities = candidate_node.delegated_responsibilities,
    )
    candidate_node.inline_responsibilities = [
        *candidate_node.inline_responsibilities,
        *response.move_to_inline,
    ]
    candidate_node.delegated_responsibilities = response.keep_delegated

    # Run another simplify on inline responsibilities after potentially adding new ones.
    response = await model_functions.inline_condenser.aforward(
        component_purpose = candidate_node.purpose,
        inline_responsibilities = candidate_node.inline_responsibilities,
    )

    candidate_node.inline_responsibilities = response.simplified_responsibilities
    return candidate_node



async def materialize_requirements(
    graph: Graph,
    requirement: DelegatedRequirement,
    model_functions: ModelFunctions,
    finalized_nodes: list[Component],
):
    # For each of the pooled responsibilities we need to also check if there is an
    # existing implementation in one of the previous nodes. If there is an existing
    # implementation we simply add a new edge from the proposing nodes to the existing
    # node.
    response = await model_functions.has_existing_implementation.aforward(
        existing_implementations = finalized_nodes,
        proposed_requirement = requirement.description,
    )
    if response.existing_implementation_index == -1:
        # We need to create a new node and connect the requirements.
        requesting_nodes = [graph.get_node(n) for n in requirement.proposing_nodes]
        requesting_nodes = [node for node in requesting_nodes if node is not None]

        # Create a new node based on the request of relavent parent nodes.
        new_node = await create_node(
            requirement = requirement.description,
            requesting_nodes = requesting_nodes,
            model_functions = model_functions
        )
        graph.add_node(new_node)

        # Create an edge for each node that requested this requirement and wire
        # it together.
        for proposing_node in requirement.proposing_nodes:
            graph.edges.append(
                ComponentEdge(
                    parent_id = proposing_node,
                    child_id = new_node.id,
                    requirement = requirement.description,
                )
            )
    else:
        # There is an existing implementation that we can wire up to.
        current = finalized_nodes[response.existing_implementation_index]

        # Even though its a single requirement, multiple nodes may have it. Thus, 
        # we need to point each of the proposing nodes at the existing implementation
        # node.
        for proposing_node in requirement.proposing_nodes:
            graph.edges.append(
                ComponentEdge(
                    parent_id = proposing_node,
                    child_id = current.id,
                    requirement = requirement.description,
                )
            )



async def expand_layer(
    graph: Graph,
    model_functions: ModelFunctions,
    current_layer: list[Component],
    finalized_nodes: list[Component],
):
    total_delegations = sum([len(n.delegated_responsibilities) for n in current_layer]) 
    print(f'Processing {total_delegations} delegations in current layer.')

    # For each node in the current layer, we will take the `delegated_responsibilities`
    # and combine them via an overlap identifier. If there is overlap then we run a 
    # merge operation.
    pooled_responsibilities: list[DelegatedRequirement] = []
    for node in current_layer:
        for description in node.delegated_responsibilities:
            if len(pooled_responsibilities) == 0:
                pooled_responsibilities.append(
                    DelegatedRequirement(
                        proposing_nodes = {node.id,},
                        description = description
                    )
                )
                continue

            response = await model_functions.overlap_identifier.aforward(
                current_proposals = [r.description for r in pooled_responsibilities],
                candidate_proposal = description,
            )
            if response.overlapping_index == -1:
                pooled_responsibilities.append(
                    DelegatedRequirement(
                        proposing_nodes = {node.id,},
                        description = description
                    )
                )
            else:
                idx = response.overlapping_index
                current = pooled_responsibilities[idx]
                response = await model_functions.overlap_merger.aforward(
                    first_proposal = current.description,
                    second_proposal = description,
                )
                pooled_responsibilities[idx] = DelegatedRequirement(
                    proposing_nodes = {node.id, *current.proposing_nodes},
                    description = response.merged_proposal,
                )

    print(f'Prepared {len(pooled_responsibilities)} pooled_responsibilities')
    await asyncio.gather(*[
        materialize_requirements(
            graph = graph,
            requirement = requirement,
            model_functions = model_functions,
            finalized_nodes = finalized_nodes,
        )
        for requirement in pooled_responsibilities
    ])



async def generate_implementation_graph(
    plan: ProjectPlan,
    model: dspy.LM | None = None,
    maximum_layers: int = 3,
) -> Graph:
    if model is None:
        model = foundation_models.qwen_worker_model(
            temperature = 0.3,
            max_tokens = 20_000
        )

    model_functions = ModelFunctions()
    print('Generating Root Node.')
    with dspy.context(lm = model):
        response = await model_functions.root_node_creator.aforward(plan = plan)
        root = Component.from_prediction(response)

        graph = Graph()
        graph.add_node(root)

        for layer in range(maximum_layers):
            print(f'--> Generating layer {layer+1}')
            previous_layer = graph.previous_layer_nodes()
            if len(previous_layer) == 0:
                print('Expansion complete')
                break

            finalized_nodes = graph.finalized_nodes()
            graph.push_layer()
            await expand_layer(
                graph = graph,
                model_functions = model_functions,
                current_layer = previous_layer,
                finalized_nodes = finalized_nodes,
            )
            print(f'--> Layer produced {len(graph.previous_layer_nodes())} Nodes.')
    return graph



if __name__ == '__main__':
    plan = ProjectPlan(
        summary = '''A terminal-based calculator using Textualize framework with chat-style interface that evaluates mathematical expressions via sympy. Supports arithmetic operations, trigonometric functions with degree/radian suffixes, and advanced math functions (log, exp, sqrt, factorial). Features minimalist grayscale UI with color-highlighted results and automatic history reset on exit.''',
        behaviors = [
            'Display calculation history in scrollable chat interface with user input/result pairs',
            'Evaluate mathematical expressions using sympy with automatic syntax validation',
            'Parse degree/radian specifications via "degree"/"radian" suffixes in trigonometric arguments',
            'Support arithmetic operations (+, -, *, /, ^), trigonometric functions (sin, cos, tan), and advanced functions (log, exp, sqrt, factorial)',
            'Show evaluation errors as distinct messages in chat history',
            'Maintain input focus at bottom of interface with auto-scrolling history',
            'Reset all state and history when application exits via Ctrl-C',
        ],
        constraints = [
            'Must use Textualize framework for TUI components',
            'Expression evaluation must be performed using sympy library',
            'Angle units must be specified through "degree"/"radian" suffixes in expressions',
            'UI styling limited to grayscale palette with maximum 2 accent colors',
            'No custom keyboard shortcuts beyond default Textual navigation',
            'Application state must not persist between sessions',
            'Must handle invalid expressions without crashing the application',
        ]
    )
    graph = asyncio.run(generate_implementation_graph(plan = plan))
    graph.write_components()
