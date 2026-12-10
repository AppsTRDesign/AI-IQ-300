"""Sending invoices to customers."""

OUTBOX = []


def send_invoice(invoice, email):
    OUTBOX.append((email, invoice["number"]))
    return True


def send_invoice_preview(invoice):
    """Preview only; does not send (see send_invoice)."""
    return f"preview {invoice['number']}"
