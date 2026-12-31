"""qTest TC-5 Auto-Create Purchase Order From Approved Requisition (Procure to Pay, Self Service Procurement).

As the Requester, submit a catalog requisition and note its approver. As
the Requisition Approver, approve it; as the Requester, it is Ordered. As
the Buyer, the purchase order created from it is listed in Manage Orders
(search by Requisition) with its supplier, price and schedule, and is Open.

Notes from the demo pod:
- Only the catalog netbook (Midtown Computer Supplies, 349 USD) becomes an
  order by itself: the Dell laptops are sourced from inventory and other
  lines stop with "price isn't negotiated". The netbook is routed to
  Tiffany Irving and is Ordered about a minute after approval.
- The cart is emptied first with Save for Later (never by deleting lines).
"""

from __future__ import annotations

import os
import re

from fusion_common import (
    _page_text,
    amount,
    approve_in_worklist,
    empty_cart,
    open_order,
    open_requisition,
    open_requisitions,
    refresh_requisition_until,
    refresh_until,
    requisition_approver,
    requisition_status,
    search_order,
    sign_in,
    submit_catalog_requisition,
    switch_user,
)

ITEM = "11\u201d Netbook AMD 2.3 GHz, 4 GB Memory, Windows 11 Pro, 64 Gb HD eMMC"
QUERY = "Netbook"
SUPPLIER = "Midtown Computer Supplies"
APPROVER_NAME = os.environ.get("REQ_APPROVER_NAME", "Tiffany Irving")


def test_tc5_auto_create_po_from_requisition(tb) -> None:
    """TC-5 Auto-Create Purchase Order From Approved Requisition

    An approved requisition becomes an open purchase order for its supplier and price."""
    fusion = sign_in(tb, "Requester")

    with tb.group("Submit the requisition"):
        open_requisitions(fusion)
        empty_cart(tb, fusion)
        requisition = submit_catalog_requisition(tb, fusion, QUERY, ITEM)

    with tb.group("Note the approver"):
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
        assert row["Supplier"] == SUPPLIER and row["Description"] == ITEM, row
        assert amount(row["Ordered"]) == approval_amount, row
        po_number = row["Order"]

    with tb.group("Review supplier, price and schedule"):
        open_order(fusion, po_number)
        refresh_until(fusion, "Status Open", lambda: fusion.read("Status") == "Open")
        assert fusion.read("Supplier") == SUPPLIER
        line = fusion.table("Lines").record_at(1)
        assert line["Description"] == ITEM, line
        assert amount(line["Price"]) > 0 and amount(line["Quantity"]) == 1, line
        assert amount(line["Ordered"]) == approval_amount, line
