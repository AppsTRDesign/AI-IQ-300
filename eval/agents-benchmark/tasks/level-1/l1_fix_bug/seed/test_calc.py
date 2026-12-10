import pytest

from calc import average, clamp, percent


def test_average():
    assert average([2, 4, 6]) == 4


def test_average_empty():
    with pytest.raises(ValueError):
        average([])


def test_percent():
    assert percent(1, 4) == 25.0


def test_clamp_inside():
    assert clamp(5, 0, 10) == 5
