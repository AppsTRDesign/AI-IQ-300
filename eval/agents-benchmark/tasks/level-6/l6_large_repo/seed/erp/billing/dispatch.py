from .invoice import build_invoice
from .notify import send_invoice


def finalize_and_send(number, lines, region, email):
    invoice = build_invoice(number, lines, region)
    send_invoice(invoice, email)
    return invoice
