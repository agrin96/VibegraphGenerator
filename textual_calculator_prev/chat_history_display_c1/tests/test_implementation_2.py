from implementation import ChatHistoryDisplay
from textual.containers import VerticalScroll


def test_inherits_from_vertical_scroll():
    """ChatHistoryDisplay should be a scrollable container."""
    assert issubclass(ChatHistoryDisplay, VerticalScroll)


def test_css_contains_grayscale_tokens():
    """CSS must use grayscale palette tokens."""
    css = ChatHistoryDisplay.CSS
    assert "$panel" in css
    assert "$boost" in css
    assert "$panel-lighten-2" in css


def test_css_contains_only_allowed_accent_colors():
    """CSS must not contain colors other than green and red."""
    css = ChatHistoryDisplay.CSS
    # List of common color names that should NOT appear (excluding green/red)
    forbidden_colors = [
        "blue",
        "yellow",
        "orange",
        "purple",
        "pink",
        "cyan",
        "magenta",
        "white",
        "black",
        "gray",
        "grey",
        "brown",
        "teal",
        "lime",
        "maroon",
        "navy",
        "olive",
        "silver",
        "aqua",
        "fuchsia",
        "violet",
        "indigo",
    ]
    for color in forbidden_colors:
        assert color not in css, f"CSS contains forbidden color: {color}"

    # Ensure the allowed accent colors are present
    assert "green" in css
    assert "red" in css


def test_css_defines_expected_classes():
    """CSS must define the three message classes."""
    css = ChatHistoryDisplay.CSS
    assert ".user-message" in css
    assert ".result-message" in css
    assert ".error-message" in css


def test_instantiation():
    """ChatHistoryDisplay can be instantiated and is a VerticalScroll."""
    display = ChatHistoryDisplay()
    assert isinstance(display, ChatHistoryDisplay)
    assert isinstance(display, VerticalScroll)
