"""qTest TC-32 Supplier Invoice to Payment (Procure to Pay, Payables).

As the AP Specialist, create an invoice for ABC Bank, calculate tax and
validate it, pay it with a Quick payment, create its final accounting, and
check the invoice (Validated, paid, Accounted) and the payment (Negotiable,
for the invoice amount).

Notes from the demo pod:
- Invoice approval is Not required for ABC Bank, so the qTest approval steps
  (Initiate, approve as the Invoice Approver) do not apply; the test checks
  that the Approval Status is Not required.
- This release's Invoice Actions menu calls "Account in Final" Post to Ledger.
"""

from __future__ import annotations

import os
import random

from fusion_common import (
    wait_for_invoice,
    amount,
    create_invoice,
    create_quick_payment,
    post_invoice_to_ledger,
    search_invoice,
    search_payment,
    sign_in,
)

BUSINESS_UNIT = os.environ.get("AP_BUSINESS_UNIT", "US1 Business Unit")
SUPPLIER = os.environ.get("PAY_SUPPLIER", "ABC Bank")
CHARGE_ACCOUNT = os.environ.get("AP_CHARGE_ACCOUNT", "101.10.60540.120.000.000")
BANK_ACCOUNT = os.environ.get("PAY_BANK_ACCOUNT", "BofA-2869")
PAYMENT_METHOD = os.environ.get("PAY_METHOD", "BOFA EFT Payment Method")
PAYMENT_PROFILE = os.environ.get("PAY_PROFILE", "PayPal")


def test_tc32_supplier_invoice_to_payment(tb) -> None:
    """TC-32 Supplier Invoice to Payment

    An invoice is validated, paid and accounted, and its payment is Negotiable."""
    number = f"INV_{random.randint(10000, 99999)}"
    invoice_amount = str(random.randint(1000, 9999))
    fusion = sign_in(tb, "AP Specialist")

    total = create_invoice(tb, fusion, BUSINESS_UNIT, SUPPLIER, number, invoice_amount, CHARGE_ACCOUNT)

    with tb.group("Check approval is not required"):
        row = search_invoice(fusion, number)
        assert row["Approval Status"] == "Not required", row

    payment = create_quick_payment(
        tb, fusion, BUSINESS_UNIT, SUPPLIER, BANK_ACCOUNT, PAYMENT_METHOD, PAYMENT_PROFILE, number
    )

    with tb.group("Create final accounting for the invoice"):
        search_invoice(fusion, number)
        post_invoice_to_ledger(fusion, number)

    with tb.group("Check the invoice"):
        row = wait_for_invoice(fusion, number, {"Validation Status": "Validated", "Approval Status": "Not required",
                                                "Accounting Status": "Accounted"})
        assert amount(row["Invoice Amount"]) == total and amount(row["Unpaid Amount"]) == 0, row
        assert row["Accounting Status"] == "Accounted", row

    with tb.group("Check the payment"):
        row = search_payment(fusion, payment)
        assert row["Payment Status"] == "Negotiable", row
        assert row["Payee"] == SUPPLIER, row
        assert amount(row["Payment Amount"]) == total, row
