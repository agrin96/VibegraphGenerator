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
