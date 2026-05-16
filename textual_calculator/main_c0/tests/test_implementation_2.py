from unittest.mock import MagicMock, patch

from implementation import CalculatorApp, main


class TestCalculatorApp:
    """Unit tests for the CalculatorApp textual terminal calculator."""

    @patch("implementation.InputHandler")
    def test_compose_yields_chat_display_and_input_handler(self, mock_input_handler):
        """compose should yield a ChatHistoryDisplay and an InputHandler with
        the correct callback and history_container."""
        app = CalculatorApp()
        widgets = list(app.compose())

        # First widget should be a ChatHistoryDisplay instance
        from chat_history_display_c1 import ChatHistoryDisplay

        assert len(widgets) == 2
        assert isinstance(widgets[0], ChatHistoryDisplay)

        # InputHandler must have been called with the callback and the chat instance
        mock_input_handler.assert_called_once_with(
            callback=app.handle_expression,
            history_container=widgets[0],
        )
        assert widgets[1] is mock_input_handler.return_value

    @patch("implementation.evaluate_expression")
    @patch("implementation.parse_angle_units")
    def test_handle_expression_valid(self, mock_parse, mock_eval):
        """A valid expression should parse, evaluate, and add a non-error message."""
        app = CalculatorApp()
        # Mock query_one to return a fake ChatHistoryDisplay
        chat_mock = MagicMock()
        with patch.object(app, "query_one", return_value=chat_mock):
            mock_parse.return_value = "transformed_expr"
            mock_eval.return_value = "42"

            app.handle_expression("5+5")

        mock_parse.assert_called_once_with("5+5")
        mock_eval.assert_called_once_with("transformed_expr")
        chat_mock.add_message.assert_called_once_with("5+5", "42", is_error=False)

    @patch("implementation.evaluate_expression")
    @patch("implementation.parse_angle_units")
    def test_handle_expression_evaluate_raises_exception(self, mock_parse, mock_eval):
        """When evaluate_expression raises an exception, the error is caught and
        the message is marked as error."""
        app = CalculatorApp()
        chat_mock = MagicMock()
        with patch.object(app, "query_one", return_value=chat_mock):
            mock_parse.return_value = "expr"
            mock_eval.side_effect = ValueError("math error")

            app.handle_expression("1/0")

        chat_mock.add_message.assert_called_once_with(
            "1/0", "math error", is_error=True
        )

    def test_handle_expression_empty_string(self):
        """Empty string should be ignored (no call to parse or evaluate)."""
        app = CalculatorApp()
        with (
            patch("implementation.parse_angle_units") as mock_parse,
            patch.object(app, "query_one") as mock_query_one,
        ):
            app.handle_expression("   ")

        mock_parse.assert_not_called()
        # query_one is not called because the method returns early
        mock_query_one.assert_not_called()

    def test_handle_expression_none_input(self):
        """None input should be ignored without any calls."""
        app = CalculatorApp()
        with (
            patch("implementation.parse_angle_units") as mock_parse,
            patch.object(app, "query_one") as mock_query_one,
        ):
            app.handle_expression(None)

        mock_parse.assert_not_called()
        mock_query_one.assert_not_called()

    @patch("implementation.evaluate_expression")
    @patch("implementation.parse_angle_units")
    def test_handle_expression_error_in_result_string(self, mock_parse, mock_eval):
        """If evaluate returns a string containing 'Error', mark as error."""
        app = CalculatorApp()
        chat_mock = MagicMock()
        with patch.object(app, "query_one", return_value=chat_mock):
            mock_parse.return_value = "expr"
            mock_eval.return_value = "Error: division by zero"

            app.handle_expression("x/y")

        chat_mock.add_message.assert_called_once_with(
            "x/y", "Error: division by zero", is_error=True
        )

    def test_on_unmount_removes_all_widgets_from_chat(self):
        """on_unmount should call query_one(ChatHistoryDisplay).query("*").remove()"""
        app = CalculatorApp()
        chat_mock = MagicMock()
        # query_one returns the chat widget, on which query returns a mock whose
        # remove can be asserted.
        with patch.object(app, "query_one", return_value=chat_mock) as mock_query_one:
            app.on_unmount()

        mock_query_one.assert_called_once()
        # Check that chat_mock.query was called with "*"
        chat_mock.query.assert_called_once_with("*")
        # And that .remove() was called on the result of query
        chat_mock.query.return_value.remove.assert_called_once()

    @patch("implementation.CalculatorApp")
    def test_main_instantiates_and_runs_app(self, mock_app_class):
        """main should create CalculatorApp and call app.run()."""
        main()

        mock_app_class.assert_called_once()
        mock_app_class.return_value.run.assert_called_once()
