import math

from geometry.shapes import Circle, Rect, largest, parse, total_area


def test_circle_area():
    assert math.isclose(Circle(2).area(), math.pi * 4)


def test_describe():
    assert Circle(1).describe() == "circle"


def test_square():
    assert Rect(3, 3).is_square() is True
    assert Rect(3, 4).is_square() is False


def test_total_area_does_not_leak_between_calls():
    assert total_area([Rect(2, 3)]) == 6
    assert total_area([Rect(1, 1)]) == 1


def test_largest():
    shapes = [Rect(1, 1), Circle(1), Rect(2, 3)]
    assert largest(shapes) is shapes[2]
    assert largest([]) is None


def test_parse_ok_and_bad():
    shapes = parse('[{"kind": "circle", "r": 1}, {"kind": "rect", "w": 2, "h": 5}]')
    assert [type(s).__name__ for s in shapes] == ["Circle", "Rect"]
    assert parse("not json") == []
