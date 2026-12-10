import pytest

from calc import average, clamp, percent


def test_average_single_value():
    assert average([7]) == 7


def test_average_floats():
    assert average([1.5, 2.5]) == 2.0


def test_percent_rounding():
    assert percent(1, 3) == 33.3
    assert percent(2, 3) == 66.7


def test_percent_zero_whole():
    with pytest.raises(ValueError):
        percent(1, 0)


def test_clamp_high():
    assert clamp(15, 0, 10) == 10


def test_clamp_low():
    assert clamp(-3, 0, 10) == 0
