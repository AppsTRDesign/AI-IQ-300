# Invoice totals are wrong, and the invoice page crashes

Reported by the shop team:

> When a customer uses a discount code, the invoice total is higher than what the accountant calculates.
> Example: one item at 100.00, 10% discount, country TR. The accountant gets 108.00, our invoice says 110.00.
>
> Also, opening the invoice of a customer who emptied their cart crashes the page:
>
> ```
> Traceback (most recent call last):
>   File "billing/invoice.py", line 18, in make_invoice
>     per_item = total / len(cart.lines)
> decimal.InvalidOperation: [<class 'decimal.DivisionUndefined'>]
> ```
