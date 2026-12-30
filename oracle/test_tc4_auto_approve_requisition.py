"""qTest TC-4 Auto-Approve Requisition Under Approval Limits (Procure to Pay, Self Service Procurement).

As the Requester, submit a low-value catalog requisition and check that it
is approved without any approver action.

Notes from the demo pod:
- Bounty Paper Towel Extra Strength 12P (about 17 USD with tax) is under the
  approval limits and turns Approved within seconds.
- The cart is emptied first with Save for Later (never by deleting lines).
"""

from __future__ import annotations

import os

from fusion_common import (
    empty_cart,
    open_requisition,
    open_requisitions,
    refresh_requisition_until,
    sign_in,
    submit_catalog_requisition,
)

QUERY = os.environ.get("REQ_LOW_VALUE_QUERY", "paper")
ITEM = os.environ.get("REQ_LOW_VALUE_ITEM", "Bounty Paper Towel Extra Strength 12P")


def test_tc4_auto_approve_requisition(tb) -> None:
    """TC-4 Auto-Approve Requisition Under Approval Limits

    A requisition under the approval limits is Approved with no approver action."""
    fusion = sign_in(tb, "Requester")

    with tb.group("Start with an empty cart"):
        open_requisitions(fusion)
        empty_cart(tb, fusion)

    with tb.group("Add the item to the cart and submit"):
        number = submit_catalog_requisition(tb, fusion, QUERY, ITEM)

    with tb.group("Open the requisition and wait until it is Approved"):
        open_requisition(tb, fusion, number)
        refresh_requisition_until(tb, fusion, number, "Approved")

    with tb.group("Review the requisition"):
        text = tb.web.page(title="*").javascript("return (document.body.innerText || '').replace(/\\s+/g, ' ')")
        assert ITEM in text, f"{ITEM!r} not on the requisition"
        assert f"{number}Approved" in text.replace(" ", "")[:200], text[:200]
