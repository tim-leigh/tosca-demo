"""qTest TC-2 Amend Purchase Order (Procure to Pay, Procurement).

As the Buyer, create a purchase order for Midtown Computer Supplies with one
line, submit it, wait until it is Open, then edit it through a change order
(new line description) and wait until it is Open again with the new value.

DRAFT: written from the qTest steps; the labels still have to be checked on
the demo pod. The line data defaults below are guesses (the qTest test data
attachment was not available); override them with the PO_* variables.
"""

from __future__ import annotations

import os
import re
import time

from fusion_common import sign_in

SUPPLIER = os.environ.get("PO_SUPPLIER", "Midtown Computer Supplies")
CATEGORY = os.environ.get("PO_CATEGORY", "Computer Supplies")
QUANTITY = os.environ.get("PO_QUANTITY", "2")
UOM = os.environ.get("PO_UOM", "Each")
DESCRIPTION = os.environ.get("PO_DESCRIPTION", "TBox regression line")
BASE_PRICE = os.environ.get("PO_BASE_PRICE", "100")
AMENDED_DESCRIPTION = "Testing"
APPROVAL_TIMEOUT_S = int(os.environ.get("PO_APPROVAL_TIMEOUT_S", "300"))


def _wait_for_status(fusion, status: str) -> None:
    """Refresh the open purchase order until its Status reads `status`."""
    deadline = time.monotonic() + APPROVAL_TIMEOUT_S
    while True:
        current = fusion.read("Status")
        if current.strip().lower() == status.lower():
            return
        if time.monotonic() > deadline:
            raise AssertionError(f"Status is {current!r}, not {status!r}, after {APPROVAL_TIMEOUT_S} s")
        time.sleep(10)
        fusion.click_action("Refresh")
        fusion.wait_ready()


def test_tc2_amend_purchase_order(tb) -> None:
    """TC-2: an open PO changed through a change order returns to Open with the new value."""
    fusion = sign_in(tb, "Buyer")

    with tb.group("Open Create Order"):
        fusion.navigate("Procurement > Purchase Orders")
        fusion.open_task("Create Order")

    with tb.group("Create the order header"):
        fusion.select_lov("Supplier", SUPPLIER)
        fusion.click_action("Create")
        fusion.wait_ready()
        title = fusion.page_title()
        match = re.search(r"Edit Document \(Purchase Order\):\s*(\S+)", title)
        assert match, f"Unexpected page title {title!r}"
        po_number = match.group(1)
        assert fusion.read("Supplier") == SUPPLIER

    with tb.group("Add a line"):
        lines = fusion.table("Lines")
        lines.add_row()
        lines.edit_cell("1", "Category Name", CATEGORY)
        lines.edit_cell("1", "Quantity", QUANTITY)
        lines.edit_cell("1", "UOM", UOM)
        lines.edit_cell("1", "Description", DESCRIPTION)
        lines.edit_cell("1", "Price", BASE_PRICE)
        fusion.wait_ready()

    with tb.group("Submit the order"):
        fusion.click_action("Submit")
        dialog = fusion.dialog()
        assert dialog and po_number in dialog.body_text and "submitted for approval" in dialog.body_text
        fusion.confirm_dialog("OK")

    with tb.group("Find the order in Manage Orders"):
        fusion.open_task("Manage Orders")
        fusion.fill("Order", po_number)
        fusion.click_action("Search")
        fusion.wait_ready()
        results = fusion.table()
        assert results.find(po_number), f"{po_number} not in the search results"
        results.click_cell(po_number, "Order")
        fusion.wait_ready()

    with tb.group("Wait until the order is Open"):
        _wait_for_status(fusion, "Open")

    with tb.group("Edit through a change order"):
        fusion.click_menu("Actions > Edit")
        fusion.confirm_dialog("Yes")
        fusion.wait_ready()
        fusion.table("Lines").edit_cell("1", "Description", AMENDED_DESCRIPTION)
        fusion.click_action("Submit")
        fusion.confirm_dialog("OK")

    with tb.group("Wait until the change order is approved"):
        _wait_for_status(fusion, "Open")
        line = fusion.table("Lines").record_at(1)
        assert AMENDED_DESCRIPTION in str(line), f"Line 1 does not show {AMENDED_DESCRIPTION!r}: {line}"
