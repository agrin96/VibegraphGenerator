from __future__ import annotations
import dspy
import textwrap

from .models import Component

from project_planner import ProjectPlan



class _CreateComponentDescription(dspy.Signature):
    '''Outline the definition of a component which will implement the given `requirement`
    in the context of the parent_components.'''
    parent_components: list[Component] = dspy.InputField()
    requirement: str = dspy.InputField(
        desc = 'The requirement which must be implemented by this child component.'
    )
    purpose: str = dspy.OutputField(desc = 'Why this component exists')
    component_name: str = dspy.OutputField()
    expected_inputs: list[str] = dspy.OutputField()
    expected_outputs: list[str] = dspy.OutputField()
    inline_responsibilities: list[str] = dspy.OutputField(
        desc = 'What this component implements directly. Most logic should be here.'
    )
    delegated_responsibilities: list[str] = dspy.OutputField(
        desc = textwrap.dedent(
            '''Functions that the component will need to Call out to and cannot be
            trivially implemented in a few lines. Do not list framework features,
            libraries, or testing concerns.'''
        )
    )



class _UpdateComponentDescription(dspy.Signature):
    component: Component = dspy.InputField(
        desc = 'Previously generated component'
    )
    reccomendations: list[str] = dspy.InputField(
        desc = 'Proposed changes to improve the generated component.'
    )

    purpose: str = dspy.OutputField(desc = 'Why this component exists')
    component_name: str = dspy.OutputField()
    expected_inputs: list[str] = dspy.OutputField()
    expected_outputs: list[str] = dspy.OutputField()
    inline_responsibilities: list[str] = dspy.OutputField(
        desc = 'What this component implements directly. Most logic should be here.'
    )
    delegated_responsibilities: list[str] = dspy.OutputField(
        desc = textwrap.dedent(
            '''Functions that the component will need to Call out to and cannot be
            trivially implemented in a few lines. Do not list framework features,
            libraries, or testing concerns.'''
        )
    )



class _GenerateRootNode(dspy.Signature):
    '''Define an entrypoint function for the application described by the `plan`. Do
    not include responsibilities that belong to helper functions, classes, subsystems, 
    or internal components.'''
    plan: ProjectPlan = dspy.InputField(desc = 'High level project implementation plan.')
    purpose: str = dspy.OutputField(desc = 'Why this component exists')
    component_name: str = dspy.OutputField()
    expected_inputs: list[str] = dspy.OutputField()
    expected_outputs: list[str] = dspy.OutputField()
    inline_responsibilities: list[str] = dspy.OutputField(
        desc = 'What this component implements directly. Most logic should be here.'
    )
    delegated_responsibilities: list[str] = dspy.OutputField(
        desc = textwrap.dedent(
            '''Functions that the component will need to Call out to and cannot be
            trivially implemented in a few lines. Do not list framework features,
            libraries, or testing concerns.'''
        )
    )



class _IdentifyOverlappingDelegation(dspy.Signature):
    current_proposals: list[str] = dspy.InputField(desc = 'Current claimed proposals list')
    candidate_proposal: str = dspy.InputField()
    overlapping_index: int = dspy.OutputField(
        desc = textwrap.dedent(
            '''If the candidate overlaps with one of the `current_proposals` return the
            index of the overlapping proposal, otherwise return -1.'''
        )
    )


class _IdentifyExistingImplementation(dspy.Signature):
    existing_implementations: list[Component] = dspy.InputField()
    proposed_requirement: str = dspy.InputField()
    existing_implementation_index: int = dspy.OutputField(
        desc = textwrap.dedent(
            '''If the `proposed_requirement` is already handled in one of the 
            `existing_implementations` return the index of the implementation, 
            otherwise return -1.'''
        )
    )



class _CondenseInlineResponsibilities(dspy.Signature):
    component_purpose: str = dspy.InputField()
    inline_responsibilities: list[str] = dspy.InputField()
    simplified_responsibilities: list[str] = dspy.OutputField(
        desc = textwrap.dedent(
            '''Merged overlapping responsibilities, removed trivial items. Removed 
            framework/library features. Every surviving responsibility must be 
            meaninful. Only inline component-specific pieces remain.'''
        )
    )



class _CondenseDelegatedResponsibilities(dspy.Signature):
    component_purpose: str = dspy.InputField()
    delegated_responsibilities: list[str] = dspy.InputField()
    simplified_responsibilities: list[str] = dspy.OutputField(
        desc = textwrap.dedent(
            '''Merged overlapping responsibilities, removed trivial items. Removed 
            framework/library features. Every surviving responsibility must
            be meaninful. Each responsibility requires a seperate, nontrivial 
            component.'''
        )
    )



class _VerifyDelegations(dspy.Signature):
    '''Determine which delegated responsibilities actually need to be separate components,
    which can be inlined into the parent, and which can be dropped.'''
    component_purpose: str = dspy.InputField()
    inline_responsibilities: list[str] = dspy.InputField()
    delegated_responsibilities: list[str] = dspy.InputField()
    
    keep_delegated: list[str] = dspy.OutputField(
        desc = textwrap.dedent(
            '''Only responsibilities that genuinely require a separate component with 
            its own logic and tests. Must involve >20 lines of non-trivial logic that 
            is conceptually independent.'''
        )
    )
    move_to_inline: list[str] = dspy.OutputField(
        desc = 'Responsibilities better handled as inline implementation.'
    )
    drop: list[str] = dspy.OutputField(
        desc = 'Responsibilities that are framework features, library calls, or unnecessary.'
    )



class _MergeOverlappingDelegation(dspy.Signature):
    first_proposal: str = dspy.InputField()
    second_proposal: str = dspy.InputField()
    merged_proposal: str = dspy.OutputField()



class ModelFunctions:
    root_node_creator = dspy.ChainOfThought(signature = _GenerateRootNode)
    node_creator = dspy.ChainOfThought(signature = _CreateComponentDescription)
    inline_condenser = dspy.ChainOfThought(signature = _CondenseInlineResponsibilities)
    delegated_condenser = dspy.ChainOfThought(signature = _CondenseDelegatedResponsibilities)
    verify_delegations = dspy.ChainOfThought(signature = _VerifyDelegations)
    node_updater = dspy.ChainOfThought(signature = _UpdateComponentDescription)
    has_existing_implementation = dspy.ChainOfThought(signature = _IdentifyExistingImplementation)
    overlap_identifier = dspy.ChainOfThought(signature = _IdentifyOverlappingDelegation)
    overlap_merger = dspy.ChainOfThought(signature = _MergeOverlappingDelegation)



__all__ = ['ModelFunctions']
