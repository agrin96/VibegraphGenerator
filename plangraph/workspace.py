import asyncio
import itertools
from typing import Iterable
from planner import ProjectPlan
from plangraph.models import (
    ComponentId,
    ComponentNode,
    ComponentEdge,
    summarize_plangraph,
    summarize_component,
)
from .signatures import ModelFunctions
from utils.tool_building import tool_method



class PlanGraphWorkspace:
    def __init__(self, plan: ProjectPlan, model_functions: ModelFunctions):
        self._plan = plan
        self._model_functions = model_functions

        self.root: ComponentNode | None = None

        self._nodes: dict[str, ComponentNode] = {}
        self._edges: dict[str, list[ComponentEdge]] = {}

        self._pending_nodes: dict[str, ComponentNode] = {}
        self._pending_edges: dict[str, list[ComponentEdge]] = {}

        self._next_id: int = 0
        self.finalized = False


    def next_id(self) -> str:
        node_id = f"c{self._next_id}"
        self._next_id += 1
        return node_id
    

    def find_node(self, node_id: ComponentId) -> ComponentNode | None:
        '''Based on the node id, find a node in either our accepted nodes or proposed
        nodes.'''
        nodes = itertools.chain(self._nodes.values(), self._pending_nodes.values())
        for node in nodes:
            if node and node.id == node_id:
                return node
        return None


    def find_parent_nodes(self, node_id: ComponentId) -> list[ComponentNode]:
        '''For a given `node_id`, try to find the parent nodes by looking in all the edges
        and seeing which edge.child node has the same id as the requested `node_id`. A
        node can have multiple parents because multiple nodes might require the 
        functionality of the child through delegations.'''
        parent_nodes: list[ComponentNode] = []

        for node, edges in itertools.chain(
            self._edges.items(),
            self._pending_edges.items()
        ):
            for edge in edges:
                if edge.child.id == node_id:
                    if node in self._nodes:
                        parent_nodes.append(self._nodes[node])
                    if node in self._pending_nodes:
                        parent_nodes.append(self._pending_nodes[node])
                    break
        return parent_nodes


    @tool_method
    async def create_graph_root(self) -> str:
        '''### Summary
        Called once at the beginning to initialize the graph with a root component.
        Subsequent calls will be a no-op and simply return the root node summary. The
        root node is the only node that is automatically accepted. If it is 
        unsatisfactory however, it can be regenerated via `recreate_component`.
        
        ### Returns
        The component summary for the generated root node or error string.'''
        if not self.root:
            try:
                response = await self._model_functions.root_creation.acall(plan = self._plan)
                self.root = ComponentNode.from_prediction(response, id = self.next_id())
            except Exception as e:
                return f"Encountered error when creating root component node\n{e}"
            self.root.accepted = True
            self._nodes[self.root.id] = self.root
        return summarize_component(self.root)


    @tool_method
    async def recreate_component(self, node_id: ComponentId, corrections: str) -> str:
        '''### Summary
        If a component previously generated is unsatisfactory or malformed or simply
        must be updated, we can call this method with `corrections` to regenerate the
        component.
        
        ### Parameters
        - `node_id` The node identifier for which we are requesting corrections.
        - `corrections` A set of instructions and/or notes for correcting the component
        given by `node_id`

        ### Returns
        A component summary for the re-created component.'''

        target = self.find_node(node_id = node_id)
        if not target:
            return f"Failed to find a component node for {node_id = }"

        parents = self.find_parent_nodes(node_id)
        requirements: list[str] = []

        for parent in parents:
            for edge in itertools.chain(
                self._edges.get(parent.id, []),
                self._pending_edges.get(parent.id, []),
            ):
                if edge.child.id == node_id:
                    requirements.extend(edge.requirements)
        try:
            response = await self._model_functions.node_correction.acall(
                plan = self._plan,
                current = target.to_dspy_input_component(),
                corrections = corrections,
                parent_components = [p.to_dspy_input_component() for p in parents],
                requirements = requirements,
            )
        except Exception as e:
            return f"Failed to generate corrected node, encountered error\n{e}"

        # This will update the node content inplace without affecting the graph. No 
        # need to chase pointers in _nodes and _edges.
        target.update_from(response)
        return summarize_component(target)


    @tool_method
    def summarize_graph(self):
        '''Create a compact representaiton of the plan graph. Includes only the 
        component names and their depth. Does not include the pending nodes and eges.'''
        if self.root is None:
            return "Graph is Empty"
        return summarize_plangraph(self.root)

    
    @tool_method
    def inspect_component(self, node_id: ComponentId) -> str:
        '''For the given node_id return the component summary if available.'''
        component = self._nodes.get(node_id) or self._pending_nodes.get(node_id)
        if component:
            return summarize_component(component)
        return f"Node with id {node_id} not found."


    @tool_method
    def inspect_pending_components(self) -> list[str]:
        '''### Summary
        Get an overview of all the currently pending nodes.

        ### Returns
        A list of component summaries from the pending list.'''
        return [summarize_component(n) for n in self._pending_nodes.values()]

    
    @tool_method
    async def search_accepted_components(self, query: str) -> list[str]:
        '''### Summary
        Attempt to find matching nodes in our accepted list based on the text query
        provided. Will run a semantic search on all existing accepted nodes to find 
        matches. Because the search is semantic - the results may not be completely
        reflective of the intended purpose so make sure to account for that when 
        analyzing the output.

        ### Parameters
        - `query` A short string describing the component we are looking for based on
        some similarity or behavior. Because the match is semantic - the query can be
        open ended, but the best results will come from a focus on the component
        structure.

        ### Returns
        A list of component descriptions found to be matching the query'''
        return await self.search_nodes(query = query, nodes = self._nodes.values()) 


    @tool_method
    async def search_pending_components(self, query: str) -> list[str]:
        '''### Summary
        Attempt to find matching nodes in our pending list based on the text query
        provided. Will run a semantic search on all existing pending nodes to find 
        matches. Because the search is semantic - the results may not be completely
        reflective of the intended purpose so make sure to account for that when 
        analyzing the output.

        ### Parameters
        - `query` A short string describing the component we are looking for based on
        some similarity or behavior. Because the match is semantic - the query can be
        open ended, but the best results will come from a focus on the component
        structure.

        ### Returns
        A list of component descriptions found to be matching the query'''
        return await self.search_nodes(query = query, nodes = self._pending_nodes.values()) 


    async def search_nodes(self, query: str, nodes: Iterable[ComponentNode]) -> list[str]:
        """Run a semantic search through the list of provided nodes using the provided 
        query. Returns a list of node summaries."""
        responses = await asyncio.gather(*[
            self._model_functions.node_search.acall(
                component = node.to_dspy_input_component(),
                query = query
            )
            for node in nodes
        ])

        outputs: list[str] = []
        for response, node in zip(responses, nodes):
            if response.matches:
                outputs.append(summarize_component(node))
        return outputs

    
    @tool_method
    async def expand_component(self, node_id: ComponentId) -> str:
        '''### Summary
        For a component node with `delegated_responsibilities` we expand each delegation
        into a dedicated child node. The child nodes and edges will be added to the 
        pending lists until they are accepted or rejected explicitly.

        ### Parameters
        - `node_id` The identifier of the previously accepted node we are going to expand.

        ### Returns
        A summarized description of the created component nodes or error information.'''
        node = self._nodes.get(node_id)
        if not node:
            return "Cannot expand a node that is not in the accepted node list."

        if node.is_leaf:
            return "Cannot expand a leaf node. It has no delegated_responsibilities"

        if node_id in self._pending_edges or node_id in self._edges:
            return (
                "This node has already been expanded and has delegated child nodes. To"
                " modify the current node please use the `recreate_component` tool."
                f" See node details below.\n\n{summarize_component(node)}"
            )
        
        try:
            responses = await asyncio.gather(*[
                self._model_functions.node_creation.acall(
                    plan = self._plan,
                    parent_component = node,
                    requirement = r,
                )
                for r in node.delegated_responsibilities
            ])
        except Exception as e:
            return f"Encountered error when expanding component node {node_id = }\n{e}"

        component_summaries: list[str] = []
        for prediction, r in zip(responses, node.delegated_responsibilities):
            component = ComponentNode.from_prediction(
                prediction = prediction,
                id = self.next_id(),
                level = node.level + 1,
            )

            component_summaries.append(summarize_component(component))
            self._pending_nodes[component.id] = component
            self._pending_edges.setdefault(node.id, []).append(
                ComponentEdge(child = component, requirements = [r])
            )
        return f"## Generated Nodes:\n{'\n\n'.join(component_summaries)}"


    @tool_method
    async def accept_component(self, node_id: ComponentId) -> str:
        '''### Summary
        Accept a component node into the graph. This moves relavent node and edges 
        from the pending containers to accepted.
        
        ### Parameters
        - `node_id` The identifier for the node we are accepting. Must be a node in our
        pending nodes list.

        ### Returns
        String describing the result of our operation. 
        '''
        if node_id not in self._pending_nodes and node_id in self._nodes:
            return f"Component with {node_id = } is already accepted."

        if node_id not in self._pending_nodes and node_id not in self._nodes:
            return f"Component with {node_id = } does not exist."

        node = self._pending_nodes.pop(node_id)
        node.accepted = True
        self._nodes[node.id] = node

        parents = self.find_parent_nodes(node_id)
        for parent in parents:
            keep: list[ComponentEdge] = []
            accept: list[ComponentEdge] = []

            for edge in self._pending_edges.get(parent.id, []):
                (accept if edge.child.id == node_id else keep).append(edge)
            
            self._pending_edges[parent.id] = keep
            self._edges.setdefault(parent.id, []).extend(accept)
            parent.delegations.extend(accept)
        return f"Accepted {node_id = } as child of parents: {[p.id for p in parents]}"


    @tool_method
    async def reject_component(self, node_id: ComponentId) -> str:
        '''### Summary
        Reject a component and remove it and any associated edges from our pending lists.
        Use this if you believe the component is useless or is otherwise malformed in 
        some way.
        
        ### Parameters
        - `node_id` The identifier for the node we are rejecting. Must be a node in our
        pending nodes list.

        ### Returns
        String describing the result of our operation. 
        '''
        if node_id not in self._pending_nodes and node_id in self._nodes:
            return f"Component with {node_id = } is already accepted. Cannot reject it."

        if node_id not in self._pending_nodes and node_id not in self._nodes:
            return f"Component with {node_id = } does not exist."

        self._pending_nodes.pop(node_id)

        parents = self.find_parent_nodes(node_id)
        for parent in parents:
            self._pending_edges[parent.id] = [
                edge 
                for edge in self._pending_edges[parent.id] 
                if edge.child.id != node_id
            ]
        return f"Rejected {node_id = } and removed edges from parents: {[p.id for p in parents]}"


    @tool_method
    async def merge_components(self, node_ids: list[ComponentId]) -> str:
        '''### Summary
        In the case that nodes are found to be rather similar or otherwise redundant, 
        we can merge the nodes into a single component node. In such a case the merged
        node will have multiple parents as all the individual nodes will be replaced with
        one.

        This function will merge and replace the input pending list nodes so they will not
        be available afterwards. The pending nodes and edges list will only contain the
        merged node.

        ### Parameters
        - `node_ids` The list of node identifiers which are being merged. Must be at least
        2 elements - otherwise this function makes no sense. The nodes must be form the 
        pending list. We cannot merge accepted nodes.

        ### Returns
        The component summary of the merged component or an error string'''
        if len(node_ids) < 2:
            return "You must provide at least 2 `node_ids` for a merge to occur."

        if not all(n in self._pending_nodes for n in node_ids):
            return "All nodes being merged must be from the pending nodes list."

        nodes = [self._pending_nodes[n] for n in node_ids]
        try:
            response = await self._model_functions.node_merge.acall(
                plan = self._plan,
                overlapping_nodes = [n.to_dspy_input_component() for n in nodes],
            )
            merged_component = ComponentNode.from_prediction(
                prediction = response,
                id = self.next_id(),
                level = nodes[0].level,
            )
        except Exception as e:
            return f"Encountered error when generating merged component. Resetting state. {e}"

        # Point all the parents at the merged_component via the pending edges.
        self._pending_nodes[merged_component.id] = merged_component
        for parent in set(itertools.chain(*[self.find_parent_nodes(n) for n in node_ids])):
            for edge in self._pending_edges[parent.id]:
                if edge.child.id in node_ids:
                    edge.child = merged_component

            # Deduplicate edges to the same child, combining requirements. First group
            # all the edges by child node, then concat the requirements into 1 edge.
            combined: dict[str, list[ComponentEdge]] = {}
            for edge in self._pending_edges[parent.id]:
                combined.setdefault(edge.child.id, []).append(edge)

            self._pending_edges[parent.id] = [
                ComponentEdge(
                    child = edges[0].child,
                    requirements = list(itertools.chain(*[e.requirements for e in edges])),
                )
                for edges in combined.values()
            ]

        # We pop all the merge input nodes because we are removing them after merge.
        for n in node_ids:
            self._pending_nodes.pop(n)
        return summarize_component(merged_component)



    @tool_method
    def list_expandable_nodes(self) -> str:
        '''### Summary
        List all accepted nodes that have delegated responsibilities but have 
        not yet been expanded. These are the nodes that need `expand_component` called 
        on them to continue building the graph.
        
        ### Returns
        String representation of a list of expandable nodes.'''
        expandable = [
            f"{nid}: {node.component_name} ({len(node.delegated_responsibilities)} delegations)"
            for nid, node in self._nodes.items()
            if (
                node.delegated_responsibilities
                and nid not in self._edges
                and nid not in self._pending_edges
            )
        ]

        if not expandable:
            return "No expandable nodes. All accepted nodes are either leaves or already expanded."
        return "\n".join(expandable)



    @tool_method
    def check_graph_integrity(self) -> str:
        '''### Summary 
        Run structural integrity checks on the accepted graph. Returns a list of issues
        found, or confirms the graph is healthy.'''
        issues = self._run_graph_checks()
        if not issues:
            return "Graph integrity check passed. No issues found."
        return "## Issues Found:\n" + "\n".join(f"- {issue}" for issue in issues)


    def _run_graph_checks(self) -> list[str]:
        '''### Summary 
        Run structural integrity checks on the accepted graph. Returns a list of issues
        found, or confirms the graph is healthy.'''
        issues: list[str] = []
        for node_id, node in self._nodes.items():
            if not node.inline_responsibilities and not node.delegated_responsibilities:
                issues.append(f"{node_id}: has no inline or delegated responsibilities")

            if not node.inline_responsibilities and node.delegated_responsibilities:
                issues.append(f"{node_id}: delegates everything, no inline work")

            if node.delegated_responsibilities and node_id not in self._edges:
                issues.append(f"{node_id}: has delegated responsibilities but no children")

        # Dangling edges
        for parent_id, edges in self._edges.items():
            if parent_id not in self._nodes:
                issues.append(f"Edge from unknown parent {parent_id}")
            for edge in edges:
                if edge.child.id not in self._nodes:
                    issues.append(f"{parent_id} → {edge.child.id}: child not in accepted nodes")

        # Duplicate edges
        for parent_id, edges in self._edges.items():
            child_ids = [e.child.id for e in edges]
            duplicates = [c for c in child_ids if child_ids.count(c) > 1]
            if duplicates:
                issues.append(f"{parent_id}: duplicate edges to {set(duplicates)}")

        # Orphan nodes (accepted but unreachable from root)
        reachable: set[str] = set()
        if self.root:
            queue = [self.root.id]
            while queue:
                current = queue.pop()
                reachable.add(current)
                for edge in self._edges.get(current, []):
                    if edge.child.id not in reachable:
                        queue.append(edge.child.id)
        
        for node_id in self._nodes:
            if node_id not in reachable:
                issues.append(f"{node_id}: orphaned, not reachable from root")
        return issues



    @tool_method
    def finalize_graph(self) -> str:
        '''Finalize the graph and end the planning process. This will run integrity 
        checks and only succeed if the graph is healthy. Call this when all nodes 
        have been expanded, reviewed, and accepted.
        
        ### Returns
        Success confirmation or a list of blocking issues that must be resolved first.'''
        if not self.root:
            return "Cannot finalize: no root node exists."

        if self._pending_nodes:
            pending = [f"{nid}" for nid in self._pending_nodes]
            return f"Cannot finalize: {len(pending)} pending nodes remain: {pending}"

        issues = self._run_graph_checks()
        if issues:
            return "Cannot finalize:\n" + "\n".join(f"- {issue}" for issue in issues)

        self.finalized = True
        return "Graph finalized successfully."
