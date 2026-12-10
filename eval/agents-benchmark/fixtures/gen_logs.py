"""Deterministic access/error log for l2_log_parser (seed and the validator's second, different log).
    python gen_logs.py <out> <seed> <lines>"""
import random
import sys


def make(seed: int, n: int) -> str:
    rnd = random.Random(seed)
    ips = [f"10.0.{rnd.randint(0, 3)}.{rnd.randint(1, 40)}" for _ in range(14)] + ["192.168.1.10", "192.168.1.11"]
    paths = ["/api/items", "/api/items/7", "/api/pay", "/login", "/api/search", "/static/app.js"]
    errors = ["payment gateway timeout", "db connection reset", "invalid token", "disk quota exceeded"]
    lines = []
    h, m, s = 8, 0, 0
    for i in range(n):
        s += rnd.randint(5, 140)
        m, s = m + s // 60, s % 60
        h, m = h + m // 60, m % 60
        ts = f"2026-11-30 {h % 24:02d}:{m:02d}:{s:02d}"
        r = rnd.random()
        if r < 0.03:
            lines.append(rnd.choice(["--- log rotated ---", "", "garbage line without fields", f"{ts} [INFO]"]))
            continue
        ip = rnd.choice(ips if rnd.random() < 0.7 else ips[-2:])
        path = rnd.choice(paths)
        ms = rnd.randint(2, 900)
        if r < 0.12:
            lines.append(f'{ts} [ERROR] {ip} POST {path} 500 {ms}ms msg="{rnd.choice(errors)}"')
        elif r < 0.25:
            lines.append(f"{ts} [WARN] {ip} GET {path} 429 {ms}ms")
        else:
            lines.append(f"{ts} [INFO] {ip} GET {path} 200 {ms}ms")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    out, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(make(seed, n))
