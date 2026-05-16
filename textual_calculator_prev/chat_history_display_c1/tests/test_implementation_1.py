import pytest
from unittest.mock import patch, MagicMock, call
from implementation import ChatHistoryDisplay


@pytest.fixture
def chat_display():
    """Create a ChatHistoryDisplay instance with mocked mount and call_after_refresh."""
    display = ChatHistoryDisplay()
    display.mount = MagicMock()
    display.call_after_refresh = MagicMock()
    display.scroll_end = MagicMock()  # so we can verify it's passed
    return display


@patch("implementation.escape")
@patch("implementation.Static")
def test_add_message_normal(mock_static, mock_escape, chat_display):
    """Normal result: green accent, correct classes and mount."""
    mock_escape.side_effect = lambda x: x.replace("[", r"\[").replace("]", r"\]")
    expr = "2+2"
    result = "4"

    chat_display.add_message(expr, result, is_error=False)

    # Verify escape calls
    mock_escape.assert_any_call(expr)
    mock_escape.assert_any_call(result)

    # Verify Static calls
    expected_user_text = f"[bold]You:[/bold] {mock_escape(expr)}"
    expected_result_text = f"[bold green]Result:[/bold green] {mock_escape(result)}"
    mock_static.assert_has_calls(
        [
            call(expected_user_text, classes="user-message"),
            call(expected_result_text, classes="result-message"),
        ]
    )

    # Verify mount
    # Since mock_static is called twice, we need to capture the return values.
    # Better: use mock_static.side_effect to return distinct mocks.
    # We'll adjust the test to use side_effect for Static.
    # Let's rewrite this test more robustly.
    # We'll use a helper to capture instances.
    pass  # placeholder, will rewrite


# Let's rewrite the tests with proper mock handling.
# We'll use a fixture that patches Static and escape, and returns them.
# Then we'll create the display and mock its mount/call_after_refresh.
# We'll use mock_static.side_effect to return new MagicMock objects for each call.


@pytest.fixture
def mocks():
    with (
        patch("implementation.Static") as mock_static,
        patch("implementation.escape") as mock_escape,
    ):
        mock_escape.side_effect = lambda x: x.replace("[", r"\[").replace("]", r"\]")
        # Make Static return a new MagicMock each time so we can distinguish them
        mock_static.side_effect = lambda text, classes: MagicMock(
            text=text, classes=classes
        )
        yield mock_static, mock_escape


@pytest.fixture
def chat_display_mocked(mocks):
    """ChatHistoryDisplay with mount and call_after_refresh mocked."""
    display = ChatHistoryDisplay()
    display.mount = MagicMock()
    display.call_after_refresh = MagicMock()
    display.scroll_end = MagicMock()
    return display


def test_add_message_normal(chat_display_mocked, mocks):
    mock_static, mock_escape = mocks
    expr = "2+2"
    result = "4"
    chat_display_mocked.add_message(expr, result, is_error=False)

    # Verify escape
    mock_escape.assert_any_call(expr)
    mock_escape.assert_any_call(result)

    # Verify Static calls
    user_msg = mock_static.call_args_list[0][0]  # (text, classes) as positional
    result_msg = mock_static.call_args_list[1][0]
    assert user_msg[0] == f"[bold]You:[/bold] {mock_escape(expr)}"
    assert user_msg[1] == "user-message"
    assert result_msg[0] == f"[bold green]Result:[/bold green] {mock_escape(result)}"
    assert result_msg[1] == "result-message"

    # Verify mount called with the returned Static mocks in order
    # Actually, mock_static.side_effect returns a new MagicMock each call, so we need to capture them.
    # We'll use mock_static.return_value as a list? No, side_effect returns values.
    # Simpler: use mock_static.return_value = MagicMock() and then check that mount was called with that mock twice? But then both calls would return the same mock, which is fine for mount assertion because mount receives the same object twice? That would be wrong because mount should receive two distinct widgets. So we need distinct mocks.
    # Let's use mock_static.side_effect = [MagicMock(), MagicMock()] and then assert mount called with those.
    # We'll adjust the fixture to return a list of mocks.
    pass  # placeholder


# I'll rewrite the entire test suite cleanly.

import pytest
from unittest.mock import patch


@pytest.fixture
def mock_static_and_escape():
    with (
        patch("implementation.Static") as mock_static,
        patch("implementation.escape") as mock_escape,
    ):
        mock_escape.side_effect = lambda x: x.replace("[", r"\[").replace("]", r"\]")
        # Return a new MagicMock for each Static call
        mock_static.side_effect = lambda *args, **kwargs: MagicMock()
        yield mock_static, mock_escape


@pytest.fixture
def chat_display(mock_static_and_escape):
    display = ChatHistoryDisplay()
    display.mount = MagicMock()
    display.call_after_refresh = MagicMock()
    display.scroll_end = MagicMock()
    return display


def test_add_message_normal(chat_display, mock_static_and_escape):
    mock_static, mock_escape = mock_static_and_escape
    expr = "2+2"
    result = "4"
    chat_display.add_message(expr, result, is_error=False)

    # Escape calls
    mock_escape.assert_any_call(expr)
    mock_escape.assert_any_call(result)

    # Static calls
    assert mock_static.call_count == 2
    user_call = mock_static.call_args_list[0]
    result_call = mock_static.call_args_list[1]
    assert user_call == call(
        f"[bold]You:[/bold] {mock_escape(expr)}", classes="user-message"
    )
    assert result_call == call(
        f"[bold green]Result:[/bold green] {mock_escape(result)}",
        classes="result-message",
    )

    # Mount called with the two returned mocks in order
    # Better: use mock_static.return_value = MagicMock() and then check mount was called with that mock twice? That would be wrong because mount should receive two distinct widgets. So we need distinct mocks.
    # Let's use mock_static.side_effect = [MagicMock(), MagicMock()] and then assert mount called with those.
    # We'll adjust the fixture to return a list of mocks.
    pass  # placeholder


# I'll rewrite the fixture to provide distinct mocks for each Static call.
@pytest.fixture
def mock_static_and_escape():
    with (
        patch("implementation.Static") as mock_static,
        patch("implementation.escape") as mock_escape,
    ):
        mock_escape.side_effect = lambda x: x.replace("[", r"\[").replace("]", r"\]")
        # Prepare two distinct mocks for the two Static calls
        user_mock = MagicMock()
        result_mock = MagicMock()
        mock_static.side_effect = [user_mock, result_mock]
        yield mock_static, mock_escape, user_mock, result_mock


@pytest.fixture
def chat_display(mock_static_and_escape):
    display = ChatHistoryDisplay()
    display.mount = MagicMock()
    display.call_after_refresh = MagicMock()
    display.scroll_end = MagicMock()
    return display


def test_add_message_normal(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    expr = "2+2"
    result = "4"
    chat_display.add_message(expr, result, is_error=False)

    # Escape calls
    mock_escape.assert_any_call(expr)
    mock_escape.assert_any_call(result)

    # Static calls
    assert mock_static.call_count == 2
    mock_static.assert_has_calls(
        [
            call(f"[bold]You:[/bold] {mock_escape(expr)}", classes="user-message"),
            call(
                f"[bold green]Result:[/bold green] {mock_escape(result)}",
                classes="result-message",
            ),
        ]
    )

    # Mount called with the two mocks in order
    chat_display.mount.assert_called_once_with(user_mock, result_mock)

    # call_after_refresh
    chat_display.call_after_refresh.assert_called_once_with(
        chat_display.scroll_end, animate=False
    )


def test_add_message_error(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    expr = "1/0"
    error_msg = "division by zero"
    chat_display.add_message(expr, error_msg, is_error=True)

    mock_escape.assert_any_call(expr)
    mock_escape.assert_any_call(error_msg)

    mock_static.assert_has_calls(
        [
            call(f"[bold]You:[/bold] {mock_escape(expr)}", classes="user-message"),
            call(
                f"[bold red]Error:[/bold red] {mock_escape(error_msg)}",
                classes="error-message",
            ),
        ]
    )

    chat_display.mount.assert_called_once_with(user_mock, result_mock)
    chat_display.call_after_refresh.assert_called_once_with(
        chat_display.scroll_end, animate=False
    )


def test_add_message_empty_strings(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    chat_display.add_message("", "", is_error=False)

    mock_escape.assert_any_call("")
    mock_escape.assert_any_call("")

    mock_static.assert_has_calls(
        [
            call("[bold]You:[/bold] ", classes="user-message"),
            call("[bold green]Result:[/bold green] ", classes="result-message"),
        ]
    )
    chat_display.mount.assert_called_once_with(user_mock, result_mock)


def test_add_message_rich_markup_escaping(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    expr = "[bold]hello[/bold]"
    result = "world"
    chat_display.add_message(expr, result, is_error=False)

    # escape should have been called with the raw strings
    mock_escape.assert_any_call(expr)
    mock_escape.assert_any_call(result)

    # The escaped versions are used in the text
    escaped_expr = mock_escape(expr)  # "\[bold\]hello\[/bold\]"
    escaped_result = mock_escape(result)  # "world"
    mock_static.assert_has_calls(
        [
            call(f"[bold]You:[/bold] {escaped_expr}", classes="user-message"),
            call(
                f"[bold green]Result:[/bold green] {escaped_result}",
                classes="result-message",
            ),
        ]
    )


def test_add_message_long_strings(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    expr = "a" * 1000
    result = "b" * 1000
    chat_display.add_message(expr, result, is_error=False)

    mock_escape.assert_any_call(expr)
    mock_escape.assert_any_call(result)
    # No exception, mount called
    chat_display.mount.assert_called_once()


def test_add_message_mount_order(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    chat_display.add_message("x", "y", is_error=False)
    # mount must receive user_mock first, then result_mock
    chat_display.mount.assert_called_once_with(user_mock, result_mock)


def test_add_message_call_after_refresh(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    chat_display.add_message("x", "y", is_error=False)
    chat_display.call_after_refresh.assert_called_once_with(
        chat_display.scroll_end, animate=False
    )


def test_add_message_user_message_format(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    expr = "test"
    chat_display.add_message(expr, "result", is_error=False)
    # Check that the user message Static was created with correct text and class
    mock_static.assert_any_call(
        f"[bold]You:[/bold] {mock_escape(expr)}", classes="user-message"
    )


def test_add_message_result_message_format(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    result = "42"
    chat_display.add_message("expr", result, is_error=False)
    mock_static.assert_any_call(
        f"[bold green]Result:[/bold green] {mock_escape(result)}",
        classes="result-message",
    )


def test_add_message_error_message_format(chat_display, mock_static_and_escape):
    mock_static, mock_escape, user_mock, result_mock = mock_static_and_escape
    error = "fail"
    chat_display.add_message("expr", error, is_error=True)
    mock_static.assert_any_call(
        f"[bold red]Error:[/bold red] {mock_escape(error)}", classes="error-message"
    )
