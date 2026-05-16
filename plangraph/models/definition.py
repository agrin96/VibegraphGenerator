from __future__ import annotations
import json
import dspy
from uuid import uuid4
from typing import Annotated
from pydantic import BaseModel



type NodeId = Annotated[str, 'A UUID4']
type ComponentId = Annotated[str, 'An identifier of the form c123']



class DelegatedRequirement(BaseModel):
    '''Intermediate model for representing a particular delegated requirement requested
    a node.'''
    description: str
    proposing_node: ComponentNode



class ComponentEdge(BaseModel):
    '''Connects a parent node and a child node while noting the requirement that spawned
    this connection.'''
    child: ComponentNode
    requirements: list[str]



class ComponentNodeBase(BaseModel):
    purpose: str
    justification: str
    component_name: str
    expected_inputs: list[str]
    expected_outputs: list[str]
    inline_responsibilities: list[str]
    delegated_responsibilities: list[str]

    def update_from(self, prediction: dspy.Prediction) -> None:
        '''If this component is re-generated, we can quickly update its contents without
        affecting any graph attachments.'''
        self.purpose = prediction.purpose
        self.justification = prediction.justification
        self.component_name = prediction.component_name
        self.expected_inputs = prediction.expected_inputs
        self.expected_outputs = prediction.expected_outputs
        self.inline_responsibilities = prediction.inline_responsibilities
        self.delegated_responsibilities = prediction.delegated_responsibilities




class ComponentNode(ComponentNodeBase):
    '''The model represents our graph of a decomposed project implementation plan. This
    should only be used internally to the system and not exposed to dspy.'''
    internal_id: NodeId = str(uuid4())
    id: ComponentId = "c0"
    level: int
    accepted: bool = False
    implemented: bool = False
    delegations: list[ComponentEdge] = []

    @staticmethod
    def from_prediction(
        prediction: dspy.Prediction,
        id: ComponentId = "c0",
        level: int = 0,
    ) -> ComponentNode:
        return ComponentNode(
            internal_id = str(uuid4()),
            id = id,
            level = level,
            purpose = prediction.purpose,
            justification = prediction.justification,
            component_name = prediction.component_name,
            expected_inputs = prediction.expected_inputs,
            expected_outputs = prediction.expected_outputs,
            inline_responsibilities = prediction.inline_responsibilities,
            delegated_responsibilities = prediction.delegated_responsibilities,
        )


    @property
    def is_leaf(self) -> bool:
        return len(self.delegations) == 0 and len(self.delegated_responsibilities) == 0

    def __hash__(self) -> int:
        return hash(self.internal_id)

    def to_dspy_input_component(self) -> ComponentNodeLLM:
        '''### Returns
        A version of this model that can safely be used in dspy LLM calls.'''
        return ComponentNodeLLM(
            **self.model_dump(exclude = {
                'delegations',
                'level',
                'id',
                'accepted',
                'implementated'
            })
        )

    def dump_component_description(self) -> str:
        '''Returns a non recurisve dump of this model to write to a description file.'''
        node = self.model_dump(exclude = {'delegations'})
        delegations = []
        for edge in self.delegations:
            delegations.append(edge.model_dump(exclude = {'child'}))
        node['delegations'] = delegations
        return json.dumps(node, indent = 2)



class ComponentNodeLLM(ComponentNodeBase):
    '''A version of the ComponentNode model which can be fed into dspy InputFields'''
    pass

