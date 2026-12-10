import re


def shift(s, k=1):
    o = []
    for c in s:
        if c.isalpha() and c.isascii():
            b = 65 if c.isupper() else 97
            o.append(chr((ord(c) - b + k) % 26 + b))
        else:
            o.append(c)
    return "".join(o)


def squash(xs):
    r = []
    for x in xs:
        if not r or r[-1][0] != x:
            r.append([x, 1])
        else:
            r[-1][1] += 1
    return [(a, n) for a, n in r]


def pick(d, *ks, df=None):
    for k in ks:
        if isinstance(d, dict) and k in d:
            d = d[k]
        else:
            return df
    return d


def tidy(t):
    t = re.sub(r"\s+", " ", t.strip())
    return re.sub(r"\s([,.!?])", r"\1", t)
