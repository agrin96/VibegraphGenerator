from __future__ import annotations
import json
import textwrap
import dspy
import asyncio
from uuid import uuid4
from typing import Annotated
from pydantic import BaseModel

from planner import ProjectPlan
from utils import foundation_models
from implementation_graph import generate_implementation_graph



def main():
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



if __name__ == '__main__':
    main()


