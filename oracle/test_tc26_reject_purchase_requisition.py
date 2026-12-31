"""qTest TC-26 Reject Purchase Requisition (Procure to Pay, Self Service Procurement).

As the Requester, submit a catalog requisition that needs approval and note
its approver. As the Requisition Approver, reject it from the worklist.
Back as the Requester, the requisition must be Rejected.

Notes from the demo pod:
- The catalog netbook named by the qTest steps (Midtown Computer Supplies,
  349 USD) is routed to Tiffany Irving (TIFFANY.IRVING).
- The cart is emptied first with Save for Later (never by deleting lines).
"""

from __future__ import annotations

import os

from fusion_common import (
    _page_text,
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

QUERY = "Netbook"
ITEM = "11\u201d Netbook AMD 2.3 GHz, 4 GB Memory, Windows 11 Pro, 64 Gb HD eMMC"
APPROVER_NAME = os.environ.get("REQ_APPROVER_NAME", "Tiffany Irving")


def test_tc26_reject_purchase_requisition(tb) -> None:
    """TC-26 Reject Purchase Requisition

    A requisition rejected from the approver's worklist is Rejected for the requester."""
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

    with tb.group("Reject as the Requisition Approver"):
        fusion = switch_user(tb, fusion, "Requisition Approver")
        title = approve_in_worklist(tb, fusion, number, action="Reject")
        assert number in title, title

    with tb.group("Check the requisition is Rejected"):
        fusion = switch_user(tb, fusion, "Requester")
        open_requisitions(fusion)
        open_requisition(tb, fusion, number)
        refresh_requisition_until(tb, fusion, number, "Rejected")
        assert ITEM in _page_text(tb), "The item is not on the requisition"
