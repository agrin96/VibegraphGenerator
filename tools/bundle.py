from typing import Any, Callable
from dataclasses import dataclass

import dspy



@dataclass(slots = True)
class ToolBundle:
    callables: list[Callable[..., Any]]

    def render_tools(self) -> list[dspy.Tool]:
        return [
            dspy.Tool(toolfunc, name = toolfunc.__name__)
            for toolfunc in self.callables
        ]


