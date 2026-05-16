import pytest
from unittest.mock import MagicMock, patch
from implementation import CalculatorApp, main
from chat_history_display_c1 import ChatHistoryDisplay


class TestCalculatorApp:
    @pytest.fixture
    def app(self):
        return CalculatorApp()

    def test_compose_yields_chat_history_display_and_input_handler(self, app):
        with patch("implementation.InputHandler") as mock_input_handler:
            mock_input_handler.return_value = MagicMock()
            composed = list(app.compose())
            assert len(composed) == 2
            assert isinstance(composed[0], ChatHistoryDisplay)
            assert composed[1] is mock_input_handler.return_value

    def test_compose_input_handler_callback_and_container(self, app):
        with patch("implementation.InputHandler") as mock_input_handler:
            chat = ChatHistoryDisplay()
            # We need to intercept the actual ChatHistoryDisplay yielded by compose.
            # We'll patch ChatHistoryDisplay to return a known instance.
            with patch("implementation.ChatHistoryDisplay", return_value=chat):
                list(app.compose())
                mock_input_handler.assert_called_once_with(
                    callback=app.handle_expression,
                    history_container=chat,
                )

    def test_on_unmount_removes_all_children(self, app):
        mock_chat = MagicMock(spec=ChatHistoryDisplay)
        mock_query_result = MagicMock()
        mock_chat.query.return_value = mock_query_result
        app.query_one = MagicMock(return_value=mock_chat)

        app.on_unmount()

        app.query_one.assert_called_once_with(ChatHistoryDisplay)
        mock_chat.query.assert_called_once_with("*")
        mock_query_result.remove.assert_called_once()

    def test_handle_expression_empty_does_nothing(self, app):
        app.query_one = MagicMock()
        app.handle_expression("   ")
        app.query_one.assert_not_called()

    def test_handle_expression_valid_evaluates_and_adds_message(self, app):
        mock_chat = MagicMock()
        app.query_one = MagicMock(return_value=mock_chat)

        with (
            patch("implementation.parse_angle_units") as mock_parse,
            patch("implementation.evaluate_expression") as mock_eval,
        ):
            mock_parse.return_value = "2+2"
            mock_eval.return_value = "4"

            app.handle_expression("2+2")

            mock_parse.assert_called_once_with("2+2")
            mock_eval.assert_called_once_with("2+2")
            mock_chat.add_message.assert_called_once_with("2+2", "4", is_error=False)

    def test_handle_expression_error_in_result_sets_is_error_true(self, app):
        mock_chat = MagicMock()
        app.query_one = MagicMock(return_value=mock_chat)

        with (
            patch("implementation.parse_angle_units", return_value="1/0"),
            patch(
                "implementation.evaluate_expression",
                return_value="Error: division by zero",
            ),
        ):
            app.handle_expression("1/0")
            mock_chat.add_message.assert_called_once_with(
                "1/0", "Error: division by zero", is_error=True
            )

    def test_handle_expression_parse_angle_units_exception(self, app):
        mock_chat = MagicMock()
        app.query_one = MagicMock(return_value=mock_chat)

        with patch(
            "implementation.parse_angle_units", side_effect=ValueError("bad angle")
        ):
            app.handle_expression("30 deg")
            mock_chat.add_message.assert_called_once_with(
                "30 deg", "bad angle", is_error=True
            )

    def test_handle_expression_evaluate_expression_exception(self, app):
        mock_chat = MagicMock()
        app.query_one = MagicMock(return_value=mock_chat)

        with (
            patch("implementation.parse_angle_units", return_value="1/0"),
            patch(
                "implementation.evaluate_expression", side_effect=RuntimeError("fail")
            ),
        ):
            app.handle_expression("1/0")
            mock_chat.add_message.assert_called_once_with("1/0", "fail", is_error=True)

    def test_main_creates_app_and_runs(self):
        with patch("implementation.CalculatorApp") as mock_app_class:
            mock_app = MagicMock()
            mock_app_class.return_value = mock_app
            main()
            mock_app_class.assert_called_once()
            mock_app.run.assert_called_once()
