from .definition import ComponentId, ComponentNode, ComponentNodeBase, ComponentNodeLLM, NodeId



def component_graph_depth(node: ComponentNode) -> int:
    '''### Summary
    Returns the depth of the deepest node in the tree. This must match the level 
    property of the deepest node.'''
    if node.is_leaf:
        return 0

    depths: list[int] = []
    for delegation in node.delegations:
        child_depth = 1 + component_graph_depth(delegation.child)
        depths.append(child_depth)
    return max(depths)
        


def get_nodes_at_depth(node: ComponentNode, depth: int) -> list[ComponentNode]:
    '''### Summary
    Return all the nodes who's level correspond to the requested depth.'''
    if node.level == depth:
        return [node]
    if node.level > depth:
        return []
    if node.is_leaf:
        return []

    output: list[ComponentNode] = []
    for delegation in node.delegations:
        output.extend(get_nodes_at_depth(delegation.child, depth = depth))
    return output 
        


def previous_layer_nodes(node: ComponentNode) -> list[ComponentNode]:
    '''### Summary
    We build our graph layer by layer - with each layer having multiple connections like
    a feed forward ANN. This helper returns the last layer of nodes that was generated 
    which corresponds to the current depth of the graph.'''
    maximum_depth = component_graph_depth(node = node) 
    return get_nodes_at_depth(node = node, depth = maximum_depth)



def max_component_id(node: ComponentNode) -> int:
    '''Returns the highest numeric component id currently in the graph.'''
    current = int(node.id[1:])
    if node.is_leaf:
        return current 

    nested_max = max(max_component_id(n.child) for n in node.delegations)
    return max(current, nested_max)



def find_component_in_graph(
    node: ComponentNode,
    node_id: ComponentId | NodeId,
) -> ComponentNode | None:
    '''Search for a node in our plangrpah using either the component id or the 
    internal node id.'''
    if node.id == node_id or node.internal_id == node_id:
        return node

    for edge in node.delegations:
        if (result := find_component_in_graph(edge.child, node_id)):
            return result

    return None



def summarize_component(node: ComponentNode | ComponentNodeBase | ComponentNodeLLM) -> str:
    '''Markdown formatted summary of the component fields.'''
    match node:
        case ComponentNode():
            output = f"## Component {node.id}: {node.component_name}\n"
        case ComponentNodeLLM():
            output = f"## Component {node.component_name}\n"
        case ComponentNodeBase():
            # Debug, the base should not be called directly.
            output = f"## Debug Component {node.component_name}\n"

    output += f"purpose: {node.purpose}\n\n"
    output += f"project justification: {node.justification}\n\n"

    output += "### Expected Inputs\n"
    output += "\n".join([f"- {i}" for i in node.expected_inputs])
    output += "\n### Expected Outputs\n"
    output += "\n".join([f"- {i}" for i in node.expected_outputs])

    output += "\n### Inline Responsibilities\n"
    output += "\n".join([f"- {i}" for i in node.inline_responsibilities])
    output += "\n### Delegated Responsibilities\n"
    output += "\n".join([f"- {i}" for i in node.delegated_responsibilities])
    return output



def summarize_plangraph(root: ComponentNode):
    '''Given a root node, print a compact representaiton of the plan graph represented 
    by the root node. Includes only the component names and their depth.'''
    def _rec_summarize_plangraph(node: ComponentNode, _level: int = 0):
        if node.is_leaf:
            return '  '*_level + f'- id={node.id}: {node.component_name} (L{node.level})'

        output = '  '*_level + f'- id={node.id}: {node.component_name} (L{node.level})\n'
        delegations = []
        for delegated_edge in node.delegations:
            result = _rec_summarize_plangraph(delegated_edge.child, _level + 1)
            delegations.append(result)

        output += '\n'.join(delegations)
        return output

    return _rec_summarize_plangraph(root)



def deepest_unimplemented_nodes(node: ComponentNode) -> list[ComponentNode]:
    '''Returns a list of the currently deepest compoenents which have yet to be 
    implemented.'''
    # Everything at this node and below it is already implemented
    if node.implemented:
        return []

    # Unimplemented leaf so we return it.
    if node.is_leaf:
        return [node]

    # For interior nodes — check the children first
    children = []
    for edge in node.delegations:
        children.extend(deepest_unimplemented_nodes(edge.child))

    # All children are implemented, so this node is next
    if not children:
        return [node]

    # Children still need work — they go first
    return children
    
    

def collect_nodes_to_list(node: ComponentNode) -> list[ComponentNode]:
    '''Flattens all nodes in a tree and returns them as a simple list.'''
    output: list[ComponentNode] = [node]
    for edge in node.delegations:
        output.extend(collect_nodes_to_list(edge.child))
    return output

