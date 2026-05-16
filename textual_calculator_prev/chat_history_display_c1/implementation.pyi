from textual.containers import VerticalScroll

class ChatHistoryDisplay(VerticalScroll):
    """A scrollable chat-style display for user expressions and evaluation results.

    Renders messages in pairwise fashion: each user expression is shown as a left-aligned
    grayscale message; the corresponding evaluation result is shown as a right-aligned
    message with a green accent for normal results or a red accent for errors. The view
    automatically scrolls to the bottom when a new message is added.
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
