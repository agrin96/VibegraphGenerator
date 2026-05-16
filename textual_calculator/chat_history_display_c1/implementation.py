from textual.widgets import Static
from textual.containers import VerticalScroll
from rich.markup import escape


class ChatHistoryDisplay(VerticalScroll):
    """A scrollable chat-style display for user expressions and evaluation results.

    Renders messages in pairwise fashion: each user expression is shown as a left-aligned
    grayscale message; the corresponding evaluation result is shown as a right-aligned
    message with a green accent for normal results or a red accent for errors. The view
    automatically scrolls to the bottom when a new message is added.
    """

    CSS = """
    .user-message {
        width: auto;
        background: $panel;
        padding: 0 2;
        margin: 1 0;
        text-align: left;
        border: solid $panel-lighten-2;
    }

    .result-message {
        width: 1fr;
        align: right top;
        background: $boost;
        padding: 0 2;
        margin: 1 0;
        text-align: right;
        border: solid green;
    }

    .error-message {
        width: 1fr;
        align: right top;
        background: $boost;
        padding: 0 2;
        margin: 1 0;
        text-align: right;
        border: solid red;
    }
    """

    def add_message(
        self, expression: str, evaluation_result: str, is_error: bool = False
    ) -> None:
        """Add a user expression and its evaluation result to the chat.

        Args:
            expression: The user's input expression.
            evaluation_result: The result (or error) of evaluating the expression.
            is_error: If True, the result is treated as an error and styled with red accent.
        """
        # User message (grayscale, no accent)
        user_msg = Static(
            f"[bold]You:[/bold] {escape(expression)}", classes="user-message"
        )

        # Determine result styling based on is_error flag
        if is_error:
            result_msg = Static(
                f"[bold red]Error:[/bold red] {escape(evaluation_result)}",
                classes="error-message",
            )
        else:
            result_msg = Static(
                f"[bold green]Result:[/bold green] {escape(evaluation_result)}",
                classes="result-message",
            )

        self.mount(user_msg, result_msg)
        self.call_after_refresh(self.scroll_end, animate=False)
