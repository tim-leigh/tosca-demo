"""qTest TC-15 Create Requisition From Catalog Item (Procure to Pay, Self Service Procurement).

As the Requester, add a catalog item to the cart, check the cart, submit the
requisition and follow it in My Requisitions until it is Approved.

Notes from the demo pod:
- Bounty Paper Towel Extra Strength 12P (about 17 USD with tax) approves
  without an approver.
- The cart is emptied first with Save for Later (never by deleting lines).
"""

from __future__ import annotations

import os
import re

from fusion_common import (
    _page_text,
    empty_cart,
    open_requisition,
    open_requisitions,
    refresh_requisition_until,
    requisition_status,
    sign_in,
    submit_cart,
)

QUERY = os.environ.get("REQ_LOW_VALUE_QUERY", "paper")
ITEM = os.environ.get("REQ_LOW_VALUE_ITEM", "Bounty Paper Towel Extra Strength 12P")
REQUESTER_NAME = os.environ.get("REQ_REQUESTER_NAME", "Casey Brown")


def test_tc15_create_requisition_from_catalog_item(tb) -> None:
    """TC-15 Create Requisition From Catalog Item

    A requisition for a catalog item is submitted and Approved, with its amount and requester."""
    fusion = sign_in(tb, "Requester")

    with tb.group("Find the catalog item and add it to the cart"):
        open_requisitions(fusion)
        empty_cart(tb, fusion)
        fusion.open_tab("Self Service Procurement")
        fusion.search("Search for items or services", QUERY)
        fusion.wait_ready()
        assert ITEM in _page_text(tb), f"{ITEM!r} not in the search results"
        fusion.click_action(f"{ITEM} > Add to Cart")
        fusion.wait_ready()

    with tb.group("Check the cart"):
        fusion.open_tab("Cart")
        fusion.wait_ready()
        cart = _page_text(tb)
        assert ITEM in cart and f"Requester {REQUESTER_NAME}" in cart, cart[:400]
        approval = re.search(r"Approval Amount (\$[\d,.]+)", cart)
        assert approval, cart[:400]
        approval_amount = approval.group(1)

    with tb.group("Submit the requisition"):
        number = submit_cart(tb, fusion)

    with tb.group("Open the requisition"):
        open_requisition(tb, fusion, number)
        assert requisition_status(tb) in ("Pending approval", "Approved"), requisition_status(tb)
        details = _page_text(tb)
        assert f"Approval Amount {approval_amount}" in details, details[:500]
        assert f"Entered By {REQUESTER_NAME}" in details and ITEM in details, details[:500]

    with tb.group("Wait until the requisition is Approved"):
        refresh_requisition_until(tb, fusion, number, "Approved")
