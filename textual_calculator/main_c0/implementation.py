from typing import cast
from textual.app import App, ComposeResult
from textual.containers import Container

from chat_history_display_c1 import ChatHistoryDisplay
from expression_evaluator_c2 import evaluate_expression
from angle_unit_suffix_parser_c3 import parse_angle_units
from input_handler_c4 import InputHandler

__all__ = ["main"]


class CalculatorApp(App[None]):
    """Textual terminal calculator application.

    Bootstraps the chat history display, angle-aware expression evaluation,
    and input handling. History is not persisted between sessions; all state
    is reset when the application exits.
    """

    def compose(self) -> ComposeResult:
        chat = ChatHistoryDisplay()
        yield chat
        yield InputHandler(
            callback=self.handle_expression,
            history_container=cast(Container, cast(object, chat)),
        )

    def handle_expression(self, expression: str) -> None:
        """Parse, evaluate, and display the user's expression."""
        if expression is None or not expression.strip():
            return

        try:
            transformed = parse_angle_units(expression)
            result = evaluate_expression(transformed)
            is_error = "Error" in result
        except Exception as e:
            result = str(e)
            is_error = True

        self.query_one(ChatHistoryDisplay).add_message(
            expression, result, is_error=is_error
        )

    def on_unmount(self) -> None:
        """Clear chat history to reset state on exit."""
        self.query_one(ChatHistoryDisplay).query("*").remove()


def main() -> None:
    """Start the terminal calculator application."""
    app = CalculatorApp()
    app.run()
