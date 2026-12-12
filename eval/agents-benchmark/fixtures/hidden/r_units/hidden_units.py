import math

import pytest

from units import convert


def close(a, b):
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


@pytest.mark.parametrize("v,f,t,want", [
    (5, "km", "mi", 5000 / 1609.344), (1, "mi", "ft", 5280.0), (12, "in", "ft", 1.0), (250, "cm", "m", 2.5),
    (3, "mm", "cm", 0.3), (1, "m", "in", 1 / 0.0254)])
def test_length(v, f, t, want):
    assert close(convert(v, f, t), want)


@pytest.mark.parametrize("v,f,t,want", [
    (1, "kg", "lb", 1 / 0.45359237), (16, "oz", "lb", 1.0), (1500, "g", "kg", 1.5), (2, "lb", "g", 907.18474)])
def test_mass(v, f, t, want):
    assert close(convert(v, f, t), want)


@pytest.mark.parametrize("v,f,t,want", [
    (100, "C", "F", 212.0), (32, "F", "C", 0.0), (0, "K", "C", -273.15), (-40, "C", "F", -40.0), (300, "K", "F", 80.33),
    (25, "C", "C", 25.0)])
def test_temperature(v, f, t, want):
    assert abs(convert(v, f, t) - want) < 1e-6


def test_returns_float():
    assert isinstance(convert(1, "km", "m"), float)


@pytest.mark.parametrize("v,f,t", [(1, "km", "kg"), (1, "C", "m"), (1, "furlong", "m"), (1, "m", "parsec"),
                                   (-1, "K", "C"), (-300, "C", "K"), (-500, "F", "C")])
def test_errors(v, f, t):
    with pytest.raises(ValueError):
        convert(v, f, t)
