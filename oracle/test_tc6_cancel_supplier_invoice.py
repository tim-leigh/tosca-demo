"""qTest TC-6 Cancel Supplier Invoice (Procure to Pay, Payables).

As the AP Specialist, create a standard invoice with one line, validate it
and calculate tax, save it, then find it in Manage Invoices and cancel it.
The invoice must end Canceled with a zero amount.

Notes from the demo pod:
- Invoice number and amount are random per run, so Oracle's duplicate
  invoice warning does not appear.
- Validation status shows as a "Validated" / "Canceled" link next to the
  invoice title, not as a field.
"""

from __future__ import annotations

import os
import random

from fusion_common import _status_link, amount, create_invoice, search_invoice, sign_in

BUSINESS_UNIT = os.environ.get("AP_BUSINESS_UNIT", "US1 Business Unit")
SUPPLIER = os.environ.get("AP_SUPPLIER", "Midtown Computer Supplies")
CHARGE_ACCOUNT = os.environ.get("AP_CHARGE_ACCOUNT", "101.10.60540.120.000.000")


def test_tc6_cancel_supplier_invoice(tb) -> None:
    """TC-6 Cancel Supplier Invoice

    A validated supplier invoice cancelled from Manage Invoices is Canceled with amount 0."""
    number = str(random.randint(10000, 99999))
    invoice_amount = str(random.randint(1000, 9999))
    fusion = sign_in(tb, "AP Specialist")

    total = create_invoice(tb, fusion, BUSINESS_UNIT, SUPPLIER, number, invoice_amount, CHARGE_ACCOUNT)

    with tb.group("Find the invoice in Manage Invoices"):
        row = search_invoice(fusion, number)
        assert row["Supplier or Party"] == SUPPLIER, row
        assert row["Validation Status"] == "Validated", row
        assert amount(row["Invoice Amount"]) == total, row

    with tb.group("Cancel the invoice"):
        fusion.table().click_row(number)
        fusion.click_menu("Actions > Cancel Invoice")
        dialog = fusion.dialog()
        assert dialog and "The invoice will be canceled" in dialog.body_text, dialog
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()
        assert _status_link(tb, "Canceled").count() == 1, "The invoice is not Canceled"
        assert amount(fusion.read("Invoice Amount")) == 0
        assert amount(fusion.read("Unpaid Amount")) == 0
