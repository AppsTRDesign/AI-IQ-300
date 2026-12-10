import json
import math


class Circle:
    def __init__(self, r):
        self.r = r

    def area(self):
        return math.pi * self.r ** 2

    def describe(self):
        return "circle"


class Rect:
    def __init__(self, w, h):
        self.w = w
        self.h = h

    def area(self):
        return self.w * self.h

    def is_square(self):
        return self.w == self.h


def total_area(shapes: list, acc=None):
    acc = [] if acc is None else acc
    for s in shapes:
        acc.append(s.area())
    return sum(acc)


def largest(shapes) -> object | None:
    best = None
    for shape in shapes:
        if best is None or shape.area() > best.area():
            best = shape
    return best


def parse(text):
    try:
        data = json.loads(text)
    except ValueError:
        return []
    out = []
    for d in data:
        if d["kind"] == "circle":
            out.append(Circle(d["r"]))
        elif d["kind"] == "rect":
            out.append(Rect(d["w"], d["h"]))
    return out
