from __future__ import annotations
import json
import dspy
from uuid import uuid4
from typing import Annotated
from pydantic import BaseModel



type NodeId = Annotated[str, 'A UUID4']



class Component(BaseModel):
    id: NodeId = str(uuid4())
    purpose: str
    component_name: str
    expected_inputs: list[str]
    expected_outputs: list[str]
    inline_responsibilities: list[str]
    delegated_responsibilities: list[str]

    @staticmethod
    def from_prediction(prediction: dspy.Prediction) -> Component:
        return Component(
            id = str(uuid4()),
            purpose = prediction.purpose,
            component_name = prediction.component_name,
            expected_inputs = prediction.expected_inputs,
            expected_outputs = prediction.expected_outputs,
            inline_responsibilities = prediction.inline_responsibilities,
            delegated_responsibilities = prediction.delegated_responsibilities,
        )



class ComponentEdge(BaseModel):
    parent_id: NodeId
    child_id: NodeId
    requirement: str



class DelegatedRequirement(BaseModel):
    description: str
    proposing_nodes: set[NodeId]



class NodeLayer(BaseModel):
    index: int
    nodes: list[Component]

    def get_node(self, id: NodeId) -> Component | None:
        for node in self.nodes:
            if node.id == id:
                return node
        return None



class Graph(BaseModel):
    layers: list[NodeLayer] = [NodeLayer(index = 0, nodes = [])]
    edges: list[ComponentEdge] = []

    def add_node(self, node: Component):
        self.layers[-1].nodes.append(node)

    def push_layer(self):
        '''Add a new layer only if the last layer wasnt empty.'''
        if len(self.layers[-1].nodes) == 0:
            return
        self.layers.append(NodeLayer(index = len(self.layers), nodes = []))

    def previous_layer_nodes(self) -> list[Component]:
        return self.layers[-1].nodes

    def finalized_nodes(self) -> list[Component]:
        nodes: list[Component] = []
        for layer in self.layers[:-1]:
            nodes.extend(layer.nodes)
        return nodes

    def get_node(self, id: NodeId) -> Component | None:
        for layer in self.layers:
            if (node := layer.get_node(id)) is not None:
                return node
        return None

    def get_all_nodes(self) -> list[Component]:
        nodes: list[Component] = []
        for layer in self.layers:
            nodes.extend(layer.nodes)
        return nodes

    def get_edge(
        self,
        parent: NodeId | None = None,
        child: NodeId | None = None,
    ) -> ComponentEdge | None:
        for edge in self.edges:
            if edge.parent_id == parent or edge.child_id == child:
                return edge
        return None

    def write_components(self):
        with open('../generated/node-expansions.json', 'w+') as file:
            file.write(json.dumps(
                {'nodes': [n.model_dump() for n in self.get_all_nodes()]},
                indent = 2
            ))

        with open('../generated/edge-expansions.json', 'w+') as file:
            file.write(json.dumps(
                {'edges': [e.model_dump() for e in self.edges]},
                indent = 2
            ))

    def write_graph(self):
        with open('../generated/graph.json', 'w+') as file:
            file.write(json.dumps(
                {
                    'nodes': [n.model_dump() for n in self.get_all_nodes()],
                    'edges': [e.model_dump() for e in self.edges],
                },
                indent = 2
            ))

