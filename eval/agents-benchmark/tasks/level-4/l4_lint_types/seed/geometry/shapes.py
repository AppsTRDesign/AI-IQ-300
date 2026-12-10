import os, sys
from typing import List, Optional
import json


class Circle:
    def __init__(self, r):
        self.r = r

    def area(self):
        return math.pi * self.r ** 2

    def describe(self):
        return f"circle"


class Rect:
    def __init__(self, w, h):
        self.w = w
        self.h = h

    def area(self):
        return self.w * self.h

    def is_square(self):
        if self.w == self.h:
            return True
        else:
            return False


def total_area(shapes: List, acc=[]):
    for s in shapes:
        acc.append(s.area())
    return sum(acc)


def largest(shapes) -> Optional[object]:
    best = None
    for l in shapes:
        if best == None or l.area() > best.area():
            best = l
    return best


def parse(text):
    try:
        data = json.loads(text)
    except:
        return []
    out = []
    for d in data:
        if d["kind"] == "circle":
            out.append(Circle(d["r"]))
        elif d["kind"] == "rect":
            out.append(Rect(d["w"], d["h"]))
    return out
