from implementation import parse_angle_units


def test_degree_integer():
    result = parse_angle_units("30 degree")
    assert result == "(30 * pi/180)"


def test_degree_decimal():
    result = parse_angle_units("45.5 degree")
    assert result == "(45.5 * pi/180)"


def test_radian_basic():
    result = parse_angle_units("1.57 radian")
    assert result == "1.57"


def test_negative_degree():
    result = parse_angle_units("-30 degree")
    assert result == "(-30 * pi/180)"


def test_scientific_degree():
    result = parse_angle_units("1.23e-4 degree")
    assert result == "(1.23e-4 * pi/180)"


def test_number_starting_with_dot():
    result = parse_angle_units(".5 degree")
    assert result == "(.5 * pi/180)"


def test_multiple_angles_in_expression():
    result = parse_angle_units("sin(30 degree) + cos(0.523 radian)")
    assert result == "sin((30 * pi/180)) + cos(0.523)"


def test_case_insensitivity():
    assert parse_angle_units("30 Degree") == "(30 * pi/180)"
    assert parse_angle_units("30 RADIAN") == "30"


def test_expression_without_suffixes():
    result = parse_angle_units("2 + 3")
    assert result == "2 + 3"


def test_space_after_minus_limitation():
    # Documented limitation: space after minus breaks the negative number bond,
    # but the suffix is still detected. This may lead to unintended syntax,
    # but the current implementation yields an expression that is still valid.
    result = parse_angle_units("- 30 degree")
    assert result == "- (30 * pi/180)"
