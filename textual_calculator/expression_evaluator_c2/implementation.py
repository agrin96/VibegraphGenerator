from sympy.parsing.sympy_parser import (
    parse_expr,
    standard_transformations,
    implicit_multiplication_application,
)


def evaluate_expression(expression_string: str) -> str:
    """
    Evaluates a mathematical expression string using sympy and returns the computed result as a string.
    If evaluation fails, returns an error message describing the issue.
    """
    try:
        expr = parse_expr(
            expression_string,
            transformations=standard_transformations
            + (implicit_multiplication_application,),
        )
        result = expr.evalf()
        if not (result.is_number and result.is_finite):
            return "Error: expression did not evaluate to a finite numeric value"
        return str(result)
    except Exception as e:
        return f"Error: {str(e)}"
