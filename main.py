from __future__ import annotations
import asyncio
import json
import mlflow
from codegenerator.agents.orchestrator import orchestrate_codebase

from planner import ProjectPlan
from plangraph.agent import ComponentNode



# Tell MLflow about the server URI.
mlflow.set_tracking_uri("http://127.0.0.1:5001")
mlflow.set_experiment("AgentCoder")
mlflow.dspy.autolog() #type:ignore False positive on dspy not exported.



async def main():
    plan = ProjectPlan(
        name = 'textual_calculator',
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

    with open('./generated/plan-graph.json', 'r') as file:
        plangraph = ComponentNode(**json.loads(file.read()))

    await orchestrate_codebase(plan = plan, plangraph = plangraph)

    # Interactive feedback loop
    while True:
        print("\n" + "=" * 60)
        print("Generation complete. Test the application and provide feedback.")
        print("Type 'done' to finish, or describe what needs fixing:")
        print("=" * 60)
        
        feedback = input("\n> ").strip()
        
        if feedback.lower() in ('done', 'quit', 'exit', ''):
            print("Finalizing.")
            break

        await orchestrate_codebase(
            plan = plan,
            plangraph = plangraph,
            feedback = feedback
        )

    print("Project generation complete.")


if __name__ == '__main__':
    asyncio.run(main())


