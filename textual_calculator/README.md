# Textual Calculator

A terminal-based calculator with a chat-style interface, powered by the [Textualize](https://textual.textualize.io/) framework and mathematical evaluation via [sympy](https://www.sympy.org/).

## Features

- **Chat-style history**: Each expression you enter appears as a message, with the result displayed in an aligned response.
- **Comprehensive math support**: Evaluate arithmetic, trigonometric functions (`sin`, `cos`, `tan`), logarithms, exponentials, square roots, factorials, and more.
- **Angle unit suffixes**: Specify angle units directly in your expression using `degree` or `radian` (e.g., `sin(30 degree)` or `cos(pi radian)`). The parser automatically converts degrees to radians for evaluation.
- **Error handling**: Invalid expressions or evaluation errors are shown as distinct error messages in the chat.
- **Automatic focus and scrolling**: The input stays focused, and the chat view scrolls to the latest message as you submit expressions.
- **No state persistence**: All history is cleared when the application exits, ensuring a clean slate on each launch.

## Installation

1. Ensure you have Python 3.13 or later installed.
2. Clone the repository and navigate to the project directory.
3. Install dependencies using `pip`:

   ```bash
   pip install .
   ```

4. Or install from PyPI (once published):

   ```bash
   pip install textual_calculator
   ```

## Usage

Run the calculator from the command line:

```bash
python -m textual_calculator
```

Type your mathematical expression in the input box at the bottom and press **Enter** to see the result. Examples:

```
2 + 3 * 4
sin(45 degree)
log(100, 10)
factorial(5)
```

Press **Ctrl+C** to exit; the session history will be discarded.

## Architecture

The application is composed of five modular components:

- **ChatHistoryDisplay**: A `VerticalScroll` widget that renders user/result pairs with grayscale styling and color accents for results and errors.
- **ExpressionEvaluator**: Wraps sympy's `parse_expr` and `evalf` to compute numeric results.
- **AngleUnitSuffixParser**: Transforms expressions containing `degree` or `radian` suffixes into sympy‑compatible radian forms.
- **InputHandler**: Manages an `Input` widget, calling back with the submitted expression and scrolling the history container.
- **Main App**: Bootstraps the Textual app, wires the components together, and clears state on unmount.

## License

MIT License
