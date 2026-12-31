"""qTest TC-14 Create Payment For Supplier Invoice (Procure to Pay, Payables).

As the AP Specialist, create and validate an invoice for ABC Bank, then
create a Quick payment for it (BofA-2869, BOFA EFT Payment Method, PayPal)
and check in Manage Invoices that the invoice is fully paid by that payment.

Notes from the demo pod:
- ABC Bank invoices get tax; the header Amount is set to line + tax.
- Invoice approval is Not required for this supplier.
"""

from __future__ import annotations

import os
import random

from fusion_common import amount, create_invoice, create_quick_payment, invoice_payments, search_invoice, sign_in

BUSINESS_UNIT = os.environ.get("AP_BUSINESS_UNIT", "US1 Business Unit")
SUPPLIER = os.environ.get("PAY_SUPPLIER", "ABC Bank")
CHARGE_ACCOUNT = os.environ.get("AP_CHARGE_ACCOUNT", "101.10.60540.120.000.000")
BANK_ACCOUNT = os.environ.get("PAY_BANK_ACCOUNT", "BofA-2869")
PAYMENT_METHOD = os.environ.get("PAY_METHOD", "BOFA EFT Payment Method")
PAYMENT_PROFILE = os.environ.get("PAY_PROFILE", "PayPal")


def test_tc14_create_payment_for_supplier_invoice(tb) -> None:
    """TC-14 Create Payment For Supplier Invoice

    A Quick payment for a validated invoice pays it in full."""
    number = f"INV_{random.randint(10000, 99999)}"
    invoice_amount = str(random.randint(1000, 9999))
    fusion = sign_in(tb, "AP Specialist")

    total = create_invoice(tb, fusion, BUSINESS_UNIT, SUPPLIER, number, invoice_amount, CHARGE_ACCOUNT)

    payment = create_quick_payment(
        tb, fusion, BUSINESS_UNIT, SUPPLIER, BANK_ACCOUNT, PAYMENT_METHOD, PAYMENT_PROFILE, number
    )

    with tb.group("Check the invoice is paid"):
        row = search_invoice(fusion, number)
        assert amount(row["Invoice Amount"]) == total, row
        assert amount(row["Unpaid Amount"]) == 0, row
        payments = invoice_payments(fusion, number)
        paid = [p for p in payments if p["Number"] == payment]
        assert paid, f"Payment {payment} not on the invoice: {payments}"
        assert amount(paid[0]["Paid Amount"]) == total, paid[0]
