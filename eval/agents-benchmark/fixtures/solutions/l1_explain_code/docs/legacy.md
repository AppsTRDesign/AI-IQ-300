# legacy.py

## shift
Caesar shift of ASCII letters by k (default 1), keeping case; other characters stay. `shift("abz")` returns `"bca"`.

## squash
Run-length groups consecutive equal items into (item, count) tuples. `squash("aaabcc")` returns `[('a', 3), ('b', 1), ('c', 2)]`.

## pick
Walks nested dictionaries by the given keys and returns the value, or `df` when a key is missing.
`pick({"a": {"b": 2}}, "a", "b")` returns `2`; `pick({"a": 1}, "x", df=0)` returns `0`.

## tidy
Collapses runs of whitespace into one space, trims, and removes spaces before , . ! ?
`tidy("  Hello   world , ok ! ")` returns `"Hello world, ok!"`.
