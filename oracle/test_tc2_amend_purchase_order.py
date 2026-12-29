"""qTest TC-2 Amend Purchase Order (Procure to Pay, Procurement).

As the Buyer, create a purchase order for Midtown Computer Supplies with one
line, submit it, wait until it is Open, then change the line description
through a change order and wait until the approved change order shows the new
description.

Notes from the demo pod:
- Lines for this supplier pick up a source agreement, which makes the line
  Description read-only in the Lines table of a change order; it is edited on
  the line's Edit (details) page instead.
- A change order needs its own (required) Description; it is filled with the
  same amended value.
- On this pod both the order and the change order approve automatically
  within a minute or two; Status stays Open while a change order is pending.
"""

from __future__ import annotations

import os

from fusion_common import (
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
AMENDED_DESCRIPTION = "Testing"


def test_tc2_amend_purchase_order(tb) -> None:
    """TC-2 Amend Purchase Order

    An open PO changed through a change order is Open again with the new line description."""
    fusion = sign_in(tb, "Buyer")

    with tb.group("Create the order with one line"):
        po_number = create_order(fusion, SUPPLIER, LINE)

    with tb.group("Submit the order"):
        submit(tb, fusion, f"The document (Purchase Order) {po_number} was submitted for approval.")

    with tb.group("Find the order in Manage Orders"):
        row = search_order(fusion, po_number, SUPPLIER)
        # qTest expects Pending Approval; on the demo pod approval can already be done.
        assert row["Status"] in ("Pending Approval", "Open"), row

    with tb.group("Open the order and wait until it is Open"):
        open_order(fusion, po_number)
        refresh_until(fusion, "Status Open", lambda: fusion.read("Status") == "Open")

    with tb.group("Edit through a change order"):
        start_change_order(fusion, po_number)

    with tb.group("Amend the line description and submit"):
        fusion.table("Lines").click_cell("1", "Edit")
        fusion.wait_ready()
        fusion.fill("Description", AMENDED_DESCRIPTION)
        assert fusion.read("Description") == AMENDED_DESCRIPTION
        fusion.click_action("OK")
        fusion.wait_ready()
        assert fusion.table("Lines").read_cell("1", "Description") == AMENDED_DESCRIPTION
        # The change order's own required Description.
        fusion.fill("Description", AMENDED_DESCRIPTION)
        assert fusion.read("Description") == AMENDED_DESCRIPTION
        confirmed = submit(tb, fusion, f"for document (Purchase Order) {po_number} was submitted for approval.")

    with tb.group("Wait until the change order is approved"):
        if not confirmed:
            # The amended line below shows whether the change order went through.
            search_order(fusion, po_number, SUPPLIER)
            open_order(fusion, po_number)
        assert fusion.page_title().startswith(f"Purchase Order: {po_number}"), fusion.page_title()
        refresh_until(
            fusion,
            f"Line 1 Description {AMENDED_DESCRIPTION!r}",
            lambda: fusion.table("Lines").read_cell("1", "Description") == AMENDED_DESCRIPTION,
        )
        assert fusion.read("Status") == "Open"
