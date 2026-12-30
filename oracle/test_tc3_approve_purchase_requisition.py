"""qTest TC-3 Approve Purchase Requisition (Procure to Pay, Self Service Procurement).

As the Requester, submit a catalog requisition that needs approval and note
its approver. As the Requisition Approver, approve it from the worklist.
Back as the Requester, the requisition must be Approved.

Notes from the demo pod:
- The Dell 7440 laptop (1,300 USD, sold by Midtown Computer Supplies, not
  internally orderable) needs approval and is routed to Tiffany Irving
  (TIFFANY.IRVING); the test checks that the approver shown is that user.
- The cart is emptied first with Save for Later (never by deleting lines).
"""

from __future__ import annotations

import os

from fusion_common import (
    approve_in_worklist,
    empty_cart,
    open_requisition,
    open_requisitions,
    refresh_requisition_until,
    requisition_approver,
    requisition_status,
    sign_in,
    submit_catalog_requisition,
    switch_user,
)

QUERY = os.environ.get("REQ_SUPPLIER_ITEM_QUERY", "Dell 7440")
ITEM = os.environ.get("REQ_SUPPLIER_ITEM", "Dell 7440 - 32GB RAM / 1T SSD")
APPROVER_NAME = os.environ.get("REQ_APPROVER_NAME", "Tiffany Irving")


def test_tc3_approve_purchase_requisition(tb) -> None:
    """TC-3 Approve Purchase Requisition

    A requisition approved from the approver's worklist is Approved for the requester."""
    fusion = sign_in(tb, "Requester")

    with tb.group("Submit the requisition"):
        open_requisitions(fusion)
        empty_cart(tb, fusion)
        number = submit_catalog_requisition(tb, fusion, QUERY, ITEM)

    with tb.group("Note the approver"):
        open_requisition(tb, fusion, number)
        assert requisition_status(tb) == "Pending approval", requisition_status(tb)
        approver = requisition_approver(tb, fusion, number)
        assert approver == APPROVER_NAME, f"Routed to {approver!r}, not {APPROVER_NAME!r}"

    with tb.group("Approve as the Requisition Approver"):
        fusion = switch_user(tb, fusion, "Requisition Approver")
        title = approve_in_worklist(tb, fusion, number)
        assert number in title, title

    with tb.group("Check the requisition is Approved"):
        fusion = switch_user(tb, fusion, "Requester")
        open_requisitions(fusion)
        open_requisition(tb, fusion, number)
        refresh_requisition_until(tb, fusion, number, "Approved")
