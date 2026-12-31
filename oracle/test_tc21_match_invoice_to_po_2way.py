"""qTest TC-21 Match Supplier Invoice To Purchase Order (2-Way) (Procure to Pay, Payables).

As the Buyer, create a purchase order (buyer Clark, Ava) with one Laptops
line whose schedule has today's delivery dates and Match Approval Level
2 Way, and wait until it is Open. As the AP Specialist, create an invoice
with that order as Identifying PO, match the invoice line to the order's
schedule, calculate tax, validate and save. The invoice must be Validated
with no holds.

Notes from the demo pod:
- The order shows up in the invoice's Identifying PO search a few minutes
  after it is Open; the test repeats the search.
- The schedule fields are on the line's Edit page.
"""

from __future__ import annotations

import datetime
import os
import random

from fusion_common import (
    amount,
    create_order,
    finish_invoice,
    match_invoice_to_po,
    open_order,
    refresh_until,
    search_invoice,
    search_order,
    sign_in,
    start_po_matched_invoice,
    submit,
    switch_user,
)

SUPPLIER = os.environ.get("PO_SUPPLIER", "Midtown Computer Supplies")
BUYER = os.environ.get("MATCH_PO_BUYER", "Clark, Ava")
BUSINESS_UNIT = os.environ.get("AP_BUSINESS_UNIT", "US1 Business Unit")


def test_tc21_match_invoice_to_po_2way(tb) -> None:
    """TC-21 Match Supplier Invoice To Purchase Order (2-Way)

    An invoice matched to an open purchase order validates with no holds."""
    price = str(random.randint(1000, 9999))
    line = {"Category Name": "Laptops", "Quantity": "1", "UOM": "Ea", "Description": "Testing", "Base Price": price}
    today = datetime.date.today().strftime("%m/%d/%Y")
    fusion = sign_in(tb, "Buyer")

    with tb.group("Create the order"):
        po_number = create_order(fusion, SUPPLIER, line, buyer=BUYER)

    with tb.group("Schedule: delivery dates and 2-way match"):
        fusion.table("Lines").click_cell("1", "Edit")
        fusion.wait_ready()
        fusion.set_date("Requested Delivery Date", today)
        fusion.set_date("Promised Delivery Date", today)
        fusion.select("Match Approval Level", "2 Way")
        assert fusion.read("Requested Delivery Date") and fusion.read("Promised Delivery Date")
        assert fusion.read("Match Approval Level") == "2 Way"
        fusion.click_action("OK")
        fusion.wait_ready()
        assert fusion.page_title().startswith(f"Edit Document (Purchase Order): {po_number}"), fusion.page_title()

    with tb.group("Submit the order"):
        submit(tb, fusion, f"The document (Purchase Order) {po_number} was submitted for approval.")

    with tb.group("Find the order and wait until it is Open"):
        row = search_order(fusion, po_number, SUPPLIER, BUYER)
        assert row["Status"] in ("Pending Approval", "Open"), row
        open_order(fusion, po_number)
        refresh_until(fusion, "Status Open", lambda: fusion.read("Status") == "Open")

    with tb.group("Create the invoice for the order as the AP Specialist"):
        fusion = switch_user(tb, fusion, "AP Specialist")
        fusion.navigate("Payables > Invoices")
        fusion.open_task("Create Invoice")
        start_po_matched_invoice(fusion, po_number)
        assert fusion.read("Business Unit") == BUSINESS_UNIT
        assert fusion.read("Supplier") == SUPPLIER and fusion.read("Supplier Site")
        number = str(random.randint(10000, 99999))
        fusion.fill("Number", number)
        fusion.fill("Amount", price)
        fusion.wait_ready()
        assert fusion.read("Number") == number and amount(fusion.read("Amount")) == float(price)

    with tb.group("Match the invoice line to the order"):
        matched = match_invoice_to_po(tb, fusion, po_number)
        assert amount(matched["Amount"]) == float(price), matched

    total = finish_invoice(tb, fusion, float(price))

    with tb.group("Check the invoice validated with no holds"):
        row = search_invoice(fusion, number)
        assert row["Validation Status"] == "Validated", row
        assert row["Holds"] == "0", row
        assert amount(row["Invoice Amount"]) == total, row
