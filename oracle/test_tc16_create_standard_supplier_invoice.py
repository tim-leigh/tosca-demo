"""qTest TC-16 Create Standard Supplier Invoice (Procure to Pay, Payables).

As the AP Specialist, create a standard invoice with one line, calculate tax
(the header Amount becomes line amount + tax), validate it, save it and find
it in Manage Invoices as Validated with that total.

Notes from the demo pod:
- Invoice number and amount are random per run, so Oracle's duplicate
  invoice warning does not appear.
"""

from __future__ import annotations

import os
import random

from fusion_common import amount, create_invoice, search_invoice, sign_in

BUSINESS_UNIT = os.environ.get("AP_BUSINESS_UNIT", "US1 Business Unit")
SUPPLIER = os.environ.get("AP_SUPPLIER", "Midtown Computer Supplies")
CHARGE_ACCOUNT = os.environ.get("AP_CHARGE_ACCOUNT", "101.10.60540.120.000.000")


def test_tc16_create_standard_supplier_invoice(tb) -> None:
    """TC-16 Create Standard Supplier Invoice

    A validated standard invoice is listed in Manage Invoices with its total."""
    number = str(random.randint(10000, 99999))
    invoice_amount = str(random.randint(1000, 9999))
    fusion = sign_in(tb, "AP Specialist")

    total = create_invoice(tb, fusion, BUSINESS_UNIT, SUPPLIER, number, invoice_amount, CHARGE_ACCOUNT)

    with tb.group("Find the invoice in Manage Invoices"):
        row = search_invoice(fusion, number)
        assert row["Supplier or Party"] == SUPPLIER, row
        assert row["Validation Status"] == "Validated", row
        assert amount(row["Invoice Amount"]) == total, row
