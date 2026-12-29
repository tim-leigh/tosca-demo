"""qTest TC-7 Cancel Purchase Order (Procure to Pay, Procurement).

As the Buyer, create a purchase order for Midtown Computer Supplies with one
line, submit it, wait until it is Open, then cancel its only line through a
change order (which cancels the order) and wait until the order is Canceled.

Notes from the demo pod:
- The Lines table has its own Actions menu (a link) next to the header
  Actions button; `click_menu("Actions > ...")` opens the header one, so the
  Lines menu is opened with an SDK locator.
- Cancelling the only active line warns that the whole document is cancelled.
- The change order approves automatically; Status turns Canceled about a
  minute after Submit.
"""

from __future__ import annotations

import os

from fusion_common import (
    amount,
    create_order,
    open_order,
    refresh_until,
    search_order,
    sign_in,
    start_change_order,
    submit,
)

SUPPLIER = os.environ.get("PO_SUPPLIER", "Midtown Computer Supplies")
LINE = {
    "Category Name": os.environ.get("PO_CATEGORY", "Computer Supplies"),
    "Quantity": os.environ.get("PO_QUANTITY", "2"),
    "UOM": os.environ.get("PO_UOM", "Each"),
    "Description": os.environ.get("PO_DESCRIPTION", "TBox regression line"),
    "Base Price": os.environ.get("PO_BASE_PRICE", "100"),
}
REASON = "Testing"


def test_tc7_cancel_purchase_order(tb) -> None:
    """TC-7 Cancel Purchase Order

    Cancelling the only line of an open PO through a change order cancels the PO."""
    fusion = sign_in(tb, "Buyer")

    with tb.group("Create the order with one line"):
        po_number = create_order(fusion, SUPPLIER, LINE)

    with tb.group("Submit the order"):
        submit(tb, fusion, f"The document (Purchase Order) {po_number} was submitted for approval.")

    with tb.group("Find the order in Manage Orders"):
        row = search_order(fusion, po_number, SUPPLIER)
        assert row["Status"] in ("Pending Approval", "Open"), row

    with tb.group("Open the order and wait until it is Open"):
        open_order(fusion, po_number)
        refresh_until(fusion, "Status Open", lambda: fusion.read("Status") == "Open")

    with tb.group("Edit through a change order"):
        start_change_order(fusion, po_number)

    with tb.group("Cancel the line"):
        fusion.table("Lines").click_row("1")
        tb.web.page(title="*").link(text="Actions", tag="A", visible=True).click()
        fusion.click_action("Cancel Line")
        fusion.wait_ready()
        dialog = fusion.dialog()
        assert dialog and "Canceling the line will also cancel the document" in dialog.body_text, dialog
        fusion.confirm_dialog("Yes")
        fusion.wait_ready()
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Cancel Line", dialog
        fusion.fill("Reason", REASON)
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
        line = fusion.table("Lines").record_at(1)
        assert amount(line["Quantity"]) == 0 and amount(line["Ordered"]) == 0, line
        assert line["Change Reason"] == REASON, line

    with tb.group("Submit the change order"):
        fusion.fill("Description", REASON)
        assert fusion.read("Description") == REASON
        confirmed = submit(tb, fusion, f"for document (Purchase Order) {po_number} was submitted for approval.")

    with tb.group("Wait until the order is Canceled"):
        if not confirmed:
            search_order(fusion, po_number, SUPPLIER)
            open_order(fusion, po_number)
        assert fusion.page_title().startswith(f"Purchase Order: {po_number}"), fusion.page_title()
        refresh_until(fusion, "Status Canceled", lambda: fusion.read("Status") == "Canceled")
        line = fusion.table("Lines").record_at(1)
        assert line["Status"] == "Canceled" and amount(line["Quantity"]) == 0, line
