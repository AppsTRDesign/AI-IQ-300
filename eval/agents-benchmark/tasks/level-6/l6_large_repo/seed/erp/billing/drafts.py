from .invoice import build_invoice
from .notify import send_invoice_preview


def draft(number, lines, region):
    # drafts are never sent with send_invoice, only previewed
    return send_invoice_preview(build_invoice(number, lines, region))
