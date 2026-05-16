from collections.abc import Callable
from textual.app import ComposeResult
from textual.containers import Container
from textual.widgets import Input


class InputHandler(Container):
    """A widget that captures user input.

    When the user presses Enter, the input is cleared and the provided callback
    is invoked with the entered text. The history container is scrolled to the end.
    """

    def __init__(
        self, callback: Callable[[str], None], history_container: Container
    ) -> None:
        """Initialize the input handler.

        Args:
            callback: A callable that receives the submitted expression string.
            history_container: A Container widget to scroll to the end after submission.
        """
        super().__init__()
        self.callback = callback
        self.history_container = history_container

    def compose(self) -> ComposeResult:
        yield Input(placeholder="Type your expression and press Enter...")

    def on_mount(self) -> None:
        """Focus the input field."""
        self.query_one(Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle the submission of an expression."""
        expression = event.value.strip()
        event.input.clear()
        if expression:
            self.callback(expression)
            self.history_container.scroll_end(animate=False)
        self.query_one(Input).focus()
