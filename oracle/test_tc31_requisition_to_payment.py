"""qTest TC-31 Requisition to Payment (Procure to Pay, end to end).

As the Requester, submit a catalog requisition for the 11" netbook and note
its approver; as the Requisition Approver, approve it; as the Requester, it
is Ordered. As the Buyer, find the purchase order created from it (Open,
for the approval amount). As the Receiver, receive it. As the AP
Specialist, create an invoice matched to the order, validate it and pay it
with a Quick payment. The invoice is paid by that payment and the order
ends Closed.

Notes from the demo pod:
- The netbook (Midtown Computer Supplies, 349 USD) is routed to Tiffany
  Irving and, once approved, becomes an order by itself within a minute.
- The cart is emptied first with Save for Later (never by deleting lines).
"""

from __future__ import annotations

import os
import random
import re
import time

from fusion_common import (
    _page_text,
    amount,
    approve_in_worklist,
    create_quick_payment,
    empty_cart,
    finish_invoice,
    invoice_payments,
    match_invoice_to_po,
    open_order,
    open_requisition,
    open_requisitions,
    receive_po,
    refresh_requisition_until,
    refresh_until,
    requisition_approver,
    requisition_status,
    search_invoice,
    search_order,
    sign_in,
    start_po_matched_invoice,
    submit_catalog_requisition,
    switch_user,
)

ITEM = "11\u201d Netbook AMD 2.3 GHz, 4 GB Memory, Windows 11 Pro, 64 Gb HD eMMC"
QUERY = "Netbook"
SUPPLIER = "Midtown Computer Supplies"
APPROVER_NAME = os.environ.get("REQ_APPROVER_NAME", "Tiffany Irving")
BUSINESS_UNIT = os.environ.get("AP_BUSINESS_UNIT", "US1 Business Unit")
BANK_ACCOUNT = os.environ.get("PAY_BANK_ACCOUNT", "BofA-2869")
PAYMENT_METHOD = os.environ.get("PAY_METHOD", "BOFA EFT Payment Method")
PAYMENT_PROFILE = os.environ.get("PAY_PROFILE", "PayPal")


def test_tc31_requisition_to_payment(tb) -> None:
    """TC-31 Requisition to Payment

    A requisition is approved, ordered, received, invoiced and paid, and its order ends Closed."""
    fusion = sign_in(tb, "Requester")

    with tb.group("Submit the requisition"):
        open_requisitions(fusion)
        empty_cart(tb, fusion)
        requisition = submit_catalog_requisition(tb, fusion, QUERY, ITEM)
        open_requisition(tb, fusion, requisition)
        assert requisition_status(tb) == "Pending approval", requisition_status(tb)
        approval = re.search(r"Approval Amount \$([\d,.]+)", _page_text(tb))
        assert approval, _page_text(tb)[:400]
        approval_amount = amount(approval.group(1))
        approver = requisition_approver(tb, fusion, requisition)
        assert approver == APPROVER_NAME, f"Routed to {approver!r}, not {APPROVER_NAME!r}"

    with tb.group("Approve as the Requisition Approver"):
        fusion = switch_user(tb, fusion, "Requisition Approver")
        approve_in_worklist(tb, fusion, requisition)

    with tb.group("Check the requisition is Ordered"):
        fusion = switch_user(tb, fusion, "Requester")
        open_requisitions(fusion)
        open_requisition(tb, fusion, requisition)
        refresh_requisition_until(tb, fusion, requisition, "Ordered")

    with tb.group("Find the order as the Buyer"):
        fusion = switch_user(tb, fusion, "Buyer")
        row = search_order(fusion, requisition=requisition)
        assert row["Description"] == ITEM, row
        assert row["Supplier"] == SUPPLIER, row
        assert amount(row["Ordered"]) == approval_amount, row
        po_number = row["Order"]
        open_order(fusion, po_number)
        refresh_until(fusion, "Status Open", lambda: fusion.read("Status") == "Open")

    fusion = switch_user(tb, fusion, "Receiver")
    receipt = receive_po(tb, fusion, po_number)
    assert receipt, "No receipt number in the confirmation"

    with tb.group("Create the invoice for the order as the AP Specialist"):
        fusion = switch_user(tb, fusion, "AP Specialist")
        fusion.navigate("Payables > Invoices")
        fusion.open_task("Create Invoice")
        start_po_matched_invoice(fusion, po_number)
        assert fusion.read("Business Unit") == BUSINESS_UNIT
        assert fusion.read("Supplier") == SUPPLIER and fusion.read("Supplier Site")
        number = f"INV-{int(time.time())}-{random.randint(10, 99)}"
        fusion.fill("Number", number)
        fusion.fill("Amount", f"{approval_amount:.2f}")
        fusion.wait_ready()
        matched = match_invoice_to_po(tb, fusion, po_number, receipt=receipt)
        assert amount(matched["Amount"]) == approval_amount, matched

    total = finish_invoice(tb, fusion, approval_amount)

    with tb.group("Check the invoice validated with no holds"):
        row = search_invoice(fusion, number)
        assert row["Validation Status"] == "Validated" and row["Holds"] == "0", row

    payment = create_quick_payment(
        tb, fusion, BUSINESS_UNIT, SUPPLIER, BANK_ACCOUNT, PAYMENT_METHOD, PAYMENT_PROFILE, number
    )

    with tb.group("Check the invoice is paid by the payment"):
        row = search_invoice(fusion, number)
        assert amount(row["Invoice Amount"]) == total and amount(row["Unpaid Amount"]) == 0, row
        paid = [p for p in invoice_payments(fusion, number) if p["Number"] == payment]
        assert paid and amount(paid[0]["Paid Amount"]) == total, paid

    with tb.group("Check the order is Closed"):
        fusion = switch_user(tb, fusion, "Buyer")
        # Manage Orders leaves closed orders out unless asked to include them.
        row = search_order(fusion, po_number, include_closed=True)
        assert row["Status"] == "Closed", row
