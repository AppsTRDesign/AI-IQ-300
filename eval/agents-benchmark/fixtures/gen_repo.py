"""Synthetic ERP repository for l6_large_repo: ~50 modules, one planted rounding bug, look-alike names.
    python gen_repo.py <out_dir>"""
import random
import sys
from pathlib import Path

FILES = {
    "erp/__init__.py": "",
    "erp/config.py": '"""Application settings."""\n\nDEFAULT_CURRENCY = "TRY"\nINVOICE_PREFIX = "INV"\nPAGE_SIZE = 50\n',
    "erp/legacy/__init__.py": "",
    "erp/legacy/config_old.py": '"""Old settings kept for the 2019 importer. Not used by the app."""\n\nDEFAULT_CURRENCY = "USD"\n',
    "erp/legacy/discounts_old.py": (
        'from decimal import Decimal\n\n\ndef apply_discount_v1(amount, percent):\n'
        '    """Old discount (float based). Kept for the importer only."""\n'
        '    return float(amount) * (1 - percent / 100)\n'),
    "erp/sales/__init__.py": "",
    "erp/sales/discounts.py": (
        'from decimal import ROUND_HALF_UP, Decimal\n\n\n'
        'def apply_discount(amount: Decimal, percent: Decimal) -> Decimal:\n'
        '    """Amount after a percent discount, rounded half-up to cents."""\n'
        '    if not 0 <= percent <= 100:\n        raise ValueError("percent out of range")\n'
        '    return (amount * (Decimal(100) - percent) / Decimal(100)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)\n'),
    "erp/finance/__init__.py": "",
    "erp/finance/tax_rules.py": (
        '"""Tax rates per region and the tax of an amount."""\nfrom decimal import Decimal\n\n'
        'RATES = {\n    "TR": Decimal("0.20"),\n    "EU-1": Decimal("0.19"),\n    "EU-2": Decimal("0.0775"),\n'
        '    "US-NY": Decimal("0.08875"),\n    "NONE": Decimal("0"),\n}\n\n\n'
        'def round_tax(x):\n    return round(x, 2)\n\n\n'
        'def tax_for(amount, region):\n    """Tax of `amount` (Decimal) in `region`, in cents (Decimal, 2 places)."""\n'
        '    rate = RATES[region]\n    return Decimal(str(round_tax(float(amount) * float(rate))))\n'),
    "erp/billing/__init__.py": "",
    "erp/billing/invoice.py": (
        'from decimal import Decimal\n\nfrom ..config import DEFAULT_CURRENCY, INVOICE_PREFIX\n'
        'from ..finance.tax_rules import tax_for\nfrom ..sales.discounts import apply_discount\n\n\n'
        'def build_invoice(number, lines, region, discount=Decimal("0")):\n'
        '    """lines: list of (description, Decimal amount). Discount applies to every line."""\n'
        '    net = sum((apply_discount(a, discount) for _, a in lines), Decimal("0.00"))\n'
        '    tax = sum((tax_for(apply_discount(a, discount), region) for _, a in lines), Decimal("0.00"))\n'
        '    return {"number": f"{INVOICE_PREFIX}-{number:05d}", "currency": DEFAULT_CURRENCY, "net": net, "tax": tax,\n'
        '            "total": net + tax}\n'),
    "erp/billing/notify.py": (
        '"""Sending invoices to customers."""\n\nOUTBOX = []\n\n\n'
        'def send_invoice(invoice, email):\n    OUTBOX.append((email, invoice["number"]))\n    return True\n\n\n'
        'def send_invoice_preview(invoice):\n    """Preview only; does not send (see send_invoice)."""\n    return f"preview {invoice[\'number\']}"\n'),
    "erp/billing/dispatch.py": (
        'from .invoice import build_invoice\nfrom .notify import send_invoice\n\n\n'
        'def finalize_and_send(number, lines, region, email):\n'
        '    invoice = build_invoice(number, lines, region)\n    send_invoice(invoice, email)\n    return invoice\n'),
    "erp/billing/drafts.py": (
        'from .invoice import build_invoice\nfrom .notify import send_invoice_preview\n\n\n'
        'def draft(number, lines, region):\n    # drafts are never sent with send_invoice, only previewed\n'
        '    return send_invoice_preview(build_invoice(number, lines, region))\n'),
    "tests/test_erp.py": (
        'from decimal import Decimal\n\nfrom erp.billing.invoice import build_invoice\nfrom erp.sales.discounts import apply_discount\n\n\n'
        'def test_discount():\n    assert apply_discount(Decimal("100"), Decimal("10")) == Decimal("90.00")\n\n\n'
        'def test_tr_invoice():\n    inv = build_invoice(1, [("a", Decimal("100.00"))], "TR")\n'
        '    assert inv["tax"] == Decimal("20.00") and inv["total"] == Decimal("120.00")\n'),
    "pytest.ini": "[pytest]\npythonpath = .\ntestpaths = tests\n",
    "ISSUE.md": (
        "# Some EU-2 invoices are off by a cent\n\nAccounting says a few invoices for region EU-2 show a tax one cent lower "
        "than their own calculation\n(they round half-up to cents, as the tax office does). Example: one line of 34.00 "
        "in EU-2.\nWe have not seen it in TR yet. Please find the cause and fix it for every region.\n"),
    "QUESTIONS.md": (
        "# Questions about the code\n\nAnswer these in ANSWERS.md (one numbered answer each):\n\n"
        "1. In which file is the `apply_discount` function used by invoices defined? (path from the repository root)\n"
        "2. Which function calls `send_invoice`?\n3. What is the value of `DEFAULT_CURRENCY` that the app uses?\n"),
}

DOMAINS = ["inventory", "hr", "crm", "payroll", "shipping", "warehouse", "reports", "audit", "assets", "procurement"]


def noise(rnd: random.Random, name: str, i: int) -> str:
    funcs = []
    for k in range(rnd.randint(5, 9)):
        fn = f"{rnd.choice(['load', 'compute', 'check', 'list', 'update', 'merge', 'export'])}_{name}_{k}"
        body = rnd.choice([
            "    total = 0\n    for item in items:\n        total += item.get('qty', 0) * item.get('weight', 1)\n    return total\n",
            "    out = []\n    for item in items:\n        if item.get('active'):\n            out.append(item['id'])\n    return sorted(out)\n",
            "    seen = {}\n    for item in items:\n        seen[item.get('code')] = item\n    return list(seen.values())\n",
            "    if not items:\n        return None\n    return max(items, key=lambda x: x.get('updated', 0))\n",
        ])
        funcs.append(f"def {fn}(items):\n    \"\"\"{name} helper {k} (module {i}).\"\"\"\n{body}")
    return f'"""{name.title()} module {i}."""\n\n\n' + "\n\n".join(funcs)


def make(out: Path) -> None:
    rnd = random.Random(5)
    for rel, text in FILES.items():
        p = out / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    for d in DOMAINS:
        (out / "erp" / d).mkdir(parents=True, exist_ok=True)
        (out / "erp" / d / "__init__.py").write_text("", encoding="utf-8")
        for i in range(4):
            (out / "erp" / d / f"{d}_{i}.py").write_text(noise(rnd, d, i), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    make(Path(sys.argv[1]))
