import asyncio
import tomli_w
from pathlib import Path
from codegenerator.agents.coder import implement_component
from codegenerator.agents.coder.models import ComponentWorkspace
from planner import ProjectPlan
from plangraph.models import (
    ComponentId,
    ComponentNode,
    collect_nodes_to_list,
    deepest_unimplemented_nodes,
    summarize_plangraph,
    summarize_component,
    find_component_in_graph,
)
from utils.tool_building import tool_method



class CodeOrchestratorWorkspace:
    def __init__(
        self,
        plan: ProjectPlan,
        plangraph: ComponentNode,
        workspace: Path,
    ) -> None:
        self._plan = plan
        self.plangraph = plangraph
        self.workspace = workspace
        self._pyproject = workspace / "pyproject.toml"
        self._readme = workspace / "README.md"


    @tool_method
    def summarize_plangraph(self):
        '''The plan graph is the implementation blueprint for code generation. It 
        describes the project at a high level. Use this as a birds-eye reference when 
        generating implementations of nodes in the plangraph.

        Returns a compact tree-like representation of the plangraph structure with 
        component names, ids, and depths.'''
        return summarize_plangraph(self.plangraph)


    @tool_method
    def inspect_plangraph_component(self, node_id: ComponentId) -> str:
        '''For a given plangraph node_id we can inspect the component to get detailed 
        information. Use this to understand the component is being implemented.

        Returns a formatted summary of the plangraph component.'''
        component = find_component_in_graph(self.plangraph, node_id)
        if component:
            return summarize_component(component)
        return f"Node with id {node_id} not found in plangraph."


    @tool_method
    def next_unimplemented_plangraph_nodes(self) -> str:
        '''Implementation of components goes from the bottom up. This will return all 
        the next currently unimplemented components. It is a list of deepest nodes that
        are ready to be implemented.'''
        components = deepest_unimplemented_nodes(self.plangraph)
        if components:
            return "\n".join(summarize_component(c) for c in components)
        return "No unimplemented plangraph nodes found!"


    @tool_method
    def accept_implementation(self, node_id: ComponentId) -> str:
        '''### Summary
        If we are satisified with the implementation generated for a particular 
        plangraph node compoenent, we can finalize and accept it by calling thie
        method. This will mark the node as implemented and freeze the code.'''
        component = find_component_in_graph(self.plangraph, node_id)
        if not component:
            return f"Failed to find plangraph component for {node_id = }."
        
        component.implemented = True
        return f"Accepted a finalized implementation for {node_id = }."


    @tool_method
    def inspect_component_implementation(self, node_id: ComponentId) -> str:
        '''For a given plangraph component node_id we can look at the current 
        implementation source code using this tool.

        Returns the source code for this plangraph node or an error message string.'''
        component = find_component_in_graph(self.plangraph, node_id)
        if not component:
            return f"Failed to find plangraph component for {node_id = }."

        component_paths = ComponentWorkspace(
            basepath = self.workspace,
            node_name = f'{component.component_name}_{component.id}',
        )
        if not component_paths.implementation.exists():
            return f"Failed to find an implementation for {node_id = }."
        return component_paths.implementation.read_text()


    @tool_method
    def inspect_public_component_interface(self, node_id: ComponentId) -> str:
        '''For a given plangraph component node_id we can look at the current public 
        interface.

        Returns the public interface for this plangraph node or an error message string.'''
        component = find_component_in_graph(self.plangraph, node_id)
        if not component:
            return f"Failed to find plangraph component for {node_id = }."

        component_paths = ComponentWorkspace(
            basepath = self.workspace,
            node_name = f'{component.component_name}_{component.id}',
        )
        if not component_paths.public_interface.exists():
            return f"Failed to find an interface for {node_id = }."
        return component_paths.public_interface.read_text()


    @tool_method
    async def implement_next_components(self) -> str:
        '''Implement all components at the current deepest unimplemented layer.
        These are generated concurrently since they have no dependencies on 
        each other. All child dependencies are already implemented.
        
        Returns a summary of what was generated or an error message.'''
        components = deepest_unimplemented_nodes(self.plangraph)
        if not components:
            return "No unimplemented components remain."

        results = await asyncio.gather(*[
            implement_component(
                plan = self._plan,
                component = component,
                interfaces = self._collect_child_interfaces(component),
            )
            for component in components
        ])

        summary: list[str] = []
        for component, result in zip(components, results):
            summary.append(f"{component.component_name} ({component.id}): {result[:100]}")
        
        return "\n".join(summary)


    @tool_method
    async def regenerate_component(self, node_id: ComponentId, guidance: str) -> str:
        '''Regenerate a component implementation with additional guidance from 
        the orchestrator. Use when a generated implementation is unsatisfactory 
        after inspection — wrong approach, missing integration concerns, or 
        doesn't fit well with sibling components.
        
        - `node_id` The component to regenerate.
        - `guidance` High-level direction for the code generator agent. Should explain
        what needs to be changed or improved.
        
        Returns the regeneration result summary.'''
        component = find_component_in_graph(self.plangraph, node_id)
        if not component:
            return f"Component {node_id} not found."

        result = await implement_component(
            plan = self._plan,
            component = component,
            interfaces = self._collect_child_interfaces(component),
            additional_instructions = guidance,
        )
        return result


    def _collect_child_interfaces(self, component: ComponentNode) -> str:
        '''For a particular component node, find its child nodes and read their public 
        interfaces to use as guidance for further generation.

        Returns a formatted text of all the public interfaces'''
        interfaces: list[str] = []
        for edge in component.delegations:
            child = edge.child
            child_paths = ComponentWorkspace(
                basepath = self.workspace,
                node_name = f'{child.component_name}_{child.id}',
            )
            if child_paths.public_interface.exists():
                interfaces.append(
                    f"# module: {child.component_name}\n"
                    f"# import with: from {child.component_name}_{child.id} import ...\n"
                    f"{child_paths.public_interface.read_text()}"
                )
        return '\n\n'.join(interfaces)


    @tool_method
    def view_progress(self) -> str:
        '''Overview of implementation status across all components.'''
        all_nodes = collect_nodes_to_list(self.plangraph)
        implemented = [n for n in all_nodes if n.implemented]
        remaining = [n for n in all_nodes if not n.implemented]
        
        lines = [f"Implemented: {len(implemented)}/{len(all_nodes)}"]
        if remaining:
            lines.append("Remaining: " + ", ".join(
                f"{n.component_name} ({n.id})" for n in remaining
            ))
        return "\n".join(lines)


    @tool_method
    def finalize_codebase(self) -> str:
        '''Finalize the codebase. All components must be implemented and accepted.'''
        all_nodes = collect_nodes_to_list(self.plangraph)
        unimplemented = [n for n in all_nodes if not n.implemented]
        if unimplemented:
            return (
                f"Cannot finalize: {len(unimplemented)} components not implemented: "
                + ", ".join(f"{n.component_name} ({n.id})" for n in unimplemented)
            )
        self.finalized = True
        return "Codebase finalized successfully."


    @tool_method
    def generate_pyproject_toml(
        self,
        name: str,
        description: str,
        dependencies: list[str],
    ) -> str:
        '''When the codebase has all been implemented - we will generate a 
        pyproject.toml with all the requirements for this project.

        - `name` The project name for the toml.
        - `description` A short project description.
        - `dependencies` Explicit dependencies from the project such as "pandas" or "sympy"
        '''
        all_nodes = collect_nodes_to_list(self.plangraph)
        if not all(node.implemented for node in all_nodes):
            return "Not all nodes have been implemented yet. Cannot generate pyproject."

        content = {
            "project": {
                "name": name,
                "version": "1.0.0",
                "description": description,
                "readme": "README.md",
                "requires-python": ">=3.13",
                "dependencies": dependencies,
            }
        }
        self._pyproject.write_text(tomli_w.dumps(content))
        return f"Project file generated:\n{self._pyproject.read_text()}" 


    @tool_method
    def write_readme(self, content: str) -> str:
        '''Write a detailed markdown formatted README file for the implemented project.
        Describe key details and implementation points.

        - `content` A markdown formatted string for the readme.'''
        self._readme.write_text(content)
        return "success"


