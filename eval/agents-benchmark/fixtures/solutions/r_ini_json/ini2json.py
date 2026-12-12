import configparser
import json
import re
import sys

BOOLS = {"true": True, "yes": True, "on": True, "false": False, "no": False, "off": False}


def typed(v):
    v = v.strip()
    if v == "":
        return None
    if "," in v:
        return [typed(x) for x in v.split(",")]
    if v.lower() in BOOLS:
        return BOOLS[v.lower()]
    if re.fullmatch(r"[+-]?\d+", v):
        return int(v)
    if re.fullmatch(r"[+-]?(\d+\.\d*|\.\d+)", v):
        return float(v)
    return v


def main(src="config.ini", dst="config.json"):
    cp = configparser.ConfigParser(interpolation=None)
    cp.read(src, encoding="utf-8")
    out = {s: {k: typed(v) for k, v in cp.items(s)} for s in cp.sections()}
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main(*sys.argv[1:3])
