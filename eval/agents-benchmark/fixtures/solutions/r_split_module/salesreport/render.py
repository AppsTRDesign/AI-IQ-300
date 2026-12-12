from decimal import Decimal


def render(s):
    lines = ["SALES REPORT", "=" * 32, f"Rows used     : {s['rows']}", f"Days          : {s['days']}",
             f"Total revenue : {s['total'].quantize(Decimal('0.01'))}", f"Average / day : {s['avg_per_day']}",
             f"Best region   : {s['best_region']}", "", "Revenue by region", "-" * 32]
    for region in sorted(s["by_region"]):
        lines.append(f"{region:<12}{s['by_region'][region].quantize(Decimal('0.01')):>20}")
    lines += ["", "Units by product", "-" * 32]
    for product, qty in sorted(s["by_product"].items(), key=lambda kv: (-kv[1], kv[0])):
        lines.append(f"{product:<12}{qty:>20}")
    return "\n".join(lines)
