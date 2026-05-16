import pytest
from implementation import evaluate_expression


def test_addition():
    result = evaluate_expression("2 + 3")
    assert isinstance(result, str)
    assert float(result) == pytest.approx(5.0)


def test_subtraction():
    result = evaluate_expression("10 - 3")
    assert float(result) == pytest.approx(7.0)


def test_multiplication():
    result = evaluate_expression("4 * 5")
    assert float(result) == pytest.approx(20.0)


def test_division():
    result = evaluate_expression("10 / 3")
    assert float(result) == pytest.approx(3.33333333333333, rel=1e-6)


def test_exponentiation():
    result = evaluate_expression("2 ** 3")
    assert float(result) == pytest.approx(8.0)


def test_sin():
    result = evaluate_expression("sin(pi/2)")
    assert float(result) == pytest.approx(1.0)


def test_log_exp():
    result = evaluate_expression("log(exp(1))")
    assert float(result) == pytest.approx(1.0)


def test_sqrt():
    result = evaluate_expression("sqrt(16)")
    assert float(result) == pytest.approx(4.0)


def test_implicit_multiplication():
    result = evaluate_expression("2(3+4)")
    assert float(result) == pytest.approx(14.0)


def test_invalid_expression():
    result = evaluate_expression("2 +")
    assert result.startswith("Error:")


def test_division_by_zero():
    result = evaluate_expression("1/0")
    assert result == "Error: expression did not evaluate to a finite numeric value"
