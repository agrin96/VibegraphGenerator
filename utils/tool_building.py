import dspy
import inspect
import functools
from typing import Any, Callable



def tool_method[**P, R](func: Callable[P, R]) -> Callable[P, R]:
    setattr(func, "_is_tool", True)
    return func



def bind_class_callable_to_tool[**P, R](method: Callable[P, R]) -> dspy.Tool:
    """Wrap a bound method as a standalone function with correct signature. This allows
    us to take use the signature and doc of a class method without rewriting everything
    for a dspy Tool. The __doc__ becomes the instructions, params without self become 
    the tool args."""
    @functools.wraps(method)
    def wrapper(*args: P.args, **kwargs: P.kwargs):
        return method(*args, **kwargs)
    
    # Remove 'self' from the signature
    signature = inspect.signature(method)
    params = [p for p in signature.parameters.values() if p.name != "self"]
    setattr(wrapper, "__signature__", signature.replace(parameters = params))

    return dspy.Tool(func = wrapper)



def parse_workspace_tools(workspace: Any) -> list[dspy.Tool]:
    """For a given workspace, pulls all of the methods parked as tools with the
    `tool_method` decorator. The methods are bound to a dspy.Tool with signature 
    preservation.

    Returns a list of methods as tools."""
    return [
        bind_class_callable_to_tool(getattr(workspace, name))
        for name, method in inspect.getmembers(workspace, predicate=inspect.ismethod)
        if getattr(method, "_is_tool", False)
    ]
