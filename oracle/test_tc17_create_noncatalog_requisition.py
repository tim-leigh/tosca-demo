"""qTest TC-17 Create Noncatalog Requisition (Procure to Pay, Self Service Procurement).

As the Requester, enter a noncatalog line (a netbook, category Laptops,
Midtown Computer Supplies, 1 Ea at 100 USD), submit the requisition and
check it in My Requisitions.

Notes from the demo pod:
- The qTest steps use More Actions > Enter Requisition Line; this pod's
  Redwood page has Create Noncatalog Request instead, with the same fields.
- The cart is emptied first with Save for Later (never by deleting lines).
"""

from __future__ import annotations

import os

from fusion_common import (
    _page_text,
    add_noncatalog_request,
    empty_cart,
    open_requisition,
    open_requisitions,
    requisition_status,
    sign_in,
    submit_cart,
)

DESCRIPTION = "11\u201d Netbook AMD 2.3 GHz, 4 GB Memory, Windows 11 Pro, 64 Gb HD eMMC"
CATEGORY = "Laptops"
SUPPLIER = os.environ.get("REQ_NONCATALOG_SUPPLIER", "Midtown Computer Supplies")
REQUESTER_NAME = os.environ.get("REQ_REQUESTER_NAME", "Casey Brown")


def test_tc17_create_noncatalog_requisition(tb) -> None:
    """TC-17 Create Noncatalog Requisition

    A noncatalog requisition line for 100 USD is submitted and shown in My Requisitions."""
    fusion = sign_in(tb, "Requester")

    with tb.group("Enter the noncatalog line"):
        open_requisitions(fusion)
        empty_cart(tb, fusion)
        add_noncatalog_request(tb, fusion, DESCRIPTION, CATEGORY, "1", "Each", "100", SUPPLIER)
        cart = _page_text(tb)
        assert "Approval Amount $100.00" in cart and f"Requester {REQUESTER_NAME}" in cart, cart[:400]

    with tb.group("Submit the requisition"):
        number = submit_cart(tb, fusion)

    with tb.group("Check the requisition in My Requisitions"):
        open_requisition(tb, fusion, number)
        assert requisition_status(tb) in ("Pending approval", "Approved"), requisition_status(tb)
        details = _page_text(tb)
        assert DESCRIPTION in details, details[:500]
        assert "Approval Amount $100.00" in details, details[:500]
        assert f"Entered By {REQUESTER_NAME}" in details, details[:500]
