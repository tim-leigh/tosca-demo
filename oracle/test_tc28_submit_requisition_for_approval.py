"""qTest TC-28 Submit Requisition For Approval (Procure to Pay, Self Service Procurement).

As the Requester, submit a catalog requisition that needs approval, open it
and check that View Approvers lists the approver.

Notes from the demo pod:
- The Dell 7440 laptop (1,300 USD, sold by Midtown Computer Supplies) is
  routed to Tiffany Irving. The requisition is left in her worklist.
- The cart is emptied first with Save for Later (never by deleting lines).
"""

from __future__ import annotations

import os

from fusion_common import (
    empty_cart,
    open_requisition,
    open_requisitions,
    requisition_approver,
    requisition_status,
    sign_in,
    submit_catalog_requisition,
)

QUERY = os.environ.get("REQ_SUPPLIER_ITEM_QUERY", "Dell 7440")
ITEM = os.environ.get("REQ_SUPPLIER_ITEM", "Dell 7440 - 32GB RAM / 1T SSD")
APPROVER_NAME = os.environ.get("REQ_APPROVER_NAME", "Tiffany Irving")


def test_tc28_submit_requisition_for_approval(tb) -> None:
    """TC-28 Submit Requisition For Approval

    A requisition that needs approval lists its approver once submitted."""
    fusion = sign_in(tb, "Requester")

    with tb.group("Submit the requisition"):
        open_requisitions(fusion)
        empty_cart(tb, fusion)
        number = submit_catalog_requisition(tb, fusion, QUERY, ITEM)

    with tb.group("Open the requisition"):
        open_requisition(tb, fusion, number)
        assert requisition_status(tb) == "Pending approval", requisition_status(tb)

    with tb.group("Review the approvers"):
        approver = requisition_approver(tb, fusion, number)
        assert approver == APPROVER_NAME, f"Routed to {approver!r}, not {APPROVER_NAME!r}"
