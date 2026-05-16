import pytest
from unittest.mock import MagicMock
from textual.app import App, ComposeResult
from textual.widgets import Input

from implementation import InputHandler


class _TestApp(App):
    """Minimal Textual app that composes an InputHandler for testing."""

    def __init__(self, callback, history_container):
        super().__init__()
        self.input_handler = InputHandler(callback, history_container)

    def compose(self) -> ComposeResult:
        yield self.input_handler


@pytest.mark.asyncio
async def test_on_mount_focuses_input():
    """After mounting, the Input widget should have focus."""
    app = _TestApp(MagicMock(), MagicMock())
    async with app.run_test():
        input_widget = app.query_one(Input)
        assert input_widget.has_focus is True


@pytest.mark.asyncio
async def test_submit_empty_input_no_action():
    """Pressing Enter with an empty input must not call callback or scroll."""
    mock_callback = MagicMock()
    mock_history = MagicMock()
    app = _TestApp(mock_callback, mock_history)

    async with app.run_test() as pilot:
        await pilot.press("enter")

        input_widget = app.query_one(Input)
        mock_callback.assert_not_called()
        mock_history.scroll_end.assert_not_called()
        # The input should still have focus after a rejected submission
        assert input_widget.has_focus is True


@pytest.mark.asyncio
async def test_submit_whitespace_only_no_action():
    """Submitting only whitespace must not trigger callback or scroll."""
    mock_callback = MagicMock()
    mock_history = MagicMock()
    app = _TestApp(mock_callback, mock_history)

    async with app.run_test() as pilot:
        await pilot.press("space", "space", "enter")

        mock_callback.assert_not_called()
        mock_history.scroll_end.assert_not_called()
        assert app.query_one(Input).has_focus is True


@pytest.mark.asyncio
async def test_submit_valid_expression():
    """A non‑empty expression (with surrounding whitespace) triggers
    the callback, clears the input, scrolls history, and refocuses."""
    mock_callback = MagicMock()
    mock_history = MagicMock()
    app = _TestApp(mock_callback, mock_history)

    async with app.run_test() as pilot:
        # Type "  hello  " followed by Enter
        await pilot.press(
            "space", "space", "h", "e", "l", "l", "o", "space", "space", "enter"
        )

        input_widget = app.query_one(Input)

        # Expression is stripped before being passed to the callback
        mock_callback.assert_called_once_with("hello")

        # Input is cleared after submission
        assert input_widget.value == ""

        # History container is scrolled to the end without animation
        mock_history.scroll_end.assert_called_once_with(animate=False)

        # The input receives focus again for the next expression
        assert input_widget.has_focus is True
