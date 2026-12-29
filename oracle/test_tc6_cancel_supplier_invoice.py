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

from fusion_common import amount, sign_in

BUSINESS_UNIT = os.environ.get("AP_BUSINESS_UNIT", "US1 Business Unit")
SUPPLIER = os.environ.get("AP_SUPPLIER", "Midtown Computer Supplies")
CHARGE_ACCOUNT = os.environ.get("AP_CHARGE_ACCOUNT", "101.10.60540.120.000.000")


def _status_link(tb, text: str):
    return tb.web.page(title="*").link(text=text, visible=True)


def test_tc6_cancel_supplier_invoice(tb) -> None:
    """TC-6 Cancel Supplier Invoice

    A validated supplier invoice cancelled from Manage Invoices is Canceled with amount 0."""
    number = str(random.randint(10000, 99999))
    invoice_amount = str(random.randint(1000, 9999))
    fusion = sign_in(tb, "AP Specialist")

    with tb.group("Open Create Invoice"):
        fusion.navigate("Payables > Invoices")
        fusion.open_task("Create Invoice")
        assert fusion.page_title().startswith("Create Invoice"), fusion.page_title()

    with tb.group("Enter the invoice header"):
        fusion.select_lov("Business Unit", BUSINESS_UNIT)
        fusion.select_lov("Supplier", SUPPLIER)
        assert fusion.read("Business Unit") == BUSINESS_UNIT
        assert fusion.read("Supplier") == SUPPLIER
        assert fusion.read("Supplier Site"), "Supplier Site did not default"
        fusion.fill("Number", number)
        fusion.fill("Amount", invoice_amount)
        fusion.wait_ready()
        assert fusion.read("Number") == number
        assert amount(fusion.read("Amount")) == float(invoice_amount)

    with tb.group("Enter the line"):
        fusion.expand_section("Lines")
        lines = fusion.table("Lines")
        lines.edit_cell("1", "Amount", invoice_amount)
        fusion.wait_ready()
        lines.edit_cell("1", "Distribution Combination", CHARGE_ACCOUNT)
        fusion.wait_ready()
        assert amount(lines.read_cell("1", "Amount")) == float(invoice_amount)
        assert lines.read_cell("1", "Distribution Combination") == CHARGE_ACCOUNT
        assert not fusion.errors(), fusion.errors()

    with tb.group("Validate, calculate tax and save"):
        fusion.expand_section("Taxes")
        fusion.click_menu("Invoice Actions > Validate")
        fusion.wait_ready()
        assert _status_link(tb, "Validated").count() == 1, "The invoice is not Validated"
        fusion.click_menu("Invoice Actions > Calculate Tax")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()
        assert amount(fusion.read("Totals > Total")) >= float(invoice_amount)
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.page_title().startswith("Create Invoice"), fusion.page_title()

    with tb.group("Find the invoice in Manage Invoices"):
        fusion.open_task("Manage Invoices")
        fusion.fill("Invoice Number", number)
        fusion.click_action("Search")
        fusion.wait_ready()
        row = fusion.table().row_where({"Invoice Number": number}).values
        assert row["Supplier or Party"] == SUPPLIER, row
        assert row["Validation Status"] == "Validated", row
        assert amount(row["Invoice Amount"]) == float(invoice_amount), row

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
