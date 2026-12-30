"""qTest TC-8 Cancel Requisition Before Approval (Procure to Pay, Self Service Procurement).

As the Requester, submit a catalog requisition that needs approval, open it
while it is Pending approval and cancel it with a reason. The requisition
must end Canceled.

Notes from the demo pod:
- The Dell 5440 laptop (about 780 USD) is routed for approval; cheap items
  such as paper towels approve at once and cannot be cancelled before
  approval.
- The cart is emptied first with Save for Later (never by deleting lines).
"""

from __future__ import annotations

import os
import time

from fusion_common import (
    empty_cart,
    open_requisition,
    open_requisitions,
    refresh_requisition_until,
    requisition_status,
    sign_in,
    submit_catalog_requisition,
)

QUERY = os.environ.get("REQ_APPROVAL_QUERY", "Dell 5440")
ITEM = os.environ.get("REQ_APPROVAL_ITEM", "Dell 5440 - 16GB RAM / 512GB SSD")
REASON = "Testing"


def test_tc8_cancel_requisition_before_approval(tb) -> None:
    """TC-8 Cancel Requisition Before Approval

    A requisition cancelled while Pending approval is Canceled."""
    fusion = sign_in(tb, "Requester")

    with tb.group("Start with an empty cart"):
        open_requisitions(fusion)
        empty_cart(tb, fusion)

    with tb.group("Add the item to the cart and submit"):
        number = submit_catalog_requisition(tb, fusion, QUERY, ITEM)

    with tb.group("Open the requisition"):
        open_requisition(tb, fusion, number)
        assert requisition_status(tb) == "Pending approval", requisition_status(tb)

    with tb.group("Cancel the requisition"):
        page = tb.web.page(title="*")
        # qTest: repeat if the status does not change. Right after Submit, while
        # Fusion starts the approval, Cancel Requisition is accepted but ignored.
        for attempt in range(4):
            fusion.click_action("More Actions")
            page.element(css="[role=menuitem]", text="Cancel", visible=True).click()
            fusion.wait_ready()
            dialog = fusion.dialog()
            assert dialog and f"If you cancel requisition {number}" in dialog.body_text, dialog
            fusion.fill("Cancellation Reason", REASON)
            assert fusion.read("Cancellation Reason") == REASON
            fusion.confirm_dialog("Cancel Requisition")
            fusion.wait_ready()
            time.sleep(3)
            if requisition_status(tb) == "Canceled":
                break
            assert requisition_status(tb) == "Pending approval", requisition_status(tb)
            time.sleep(30)
            page.javascript("location.reload(); return 1")
            time.sleep(3)
            fusion.wait_ready()

    with tb.group("Check the requisition is Canceled"):
        refresh_requisition_until(tb, fusion, number, "Canceled", timeout_s=120)
