import re


def parse_angle_units(expression: str) -> str:
    """
    Convert user-provided mathematical expressions containing 'degree' or 'radian'
    suffixes into a sympy-compatible expression with angles expressed in radians.

    The function detects numeric values (including negative and scientific notation)
    followed by optional whitespace and the case-insensitive suffix 'degree' or 'radian'.
    It replaces each 'X degree' with '(X * pi/180)' and each 'X radian' with 'X'.
    All other parts of the expression remain unchanged.

    Parameters:
        expression (str): The input string containing angle-suffixed numbers.

    Returns:
        str: The transformed string suitable for sympy evaluation.
    """
    number_pattern = r"(-?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)"
    expr = re.sub(
        number_pattern + r"\s*degree\b",
        r"(\1 * pi/180)",
        expression,
        flags=re.IGNORECASE,
    )
    expr = re.sub(number_pattern + r"\s*radian\b", r"\1", expr, flags=re.IGNORECASE)
    return expr
