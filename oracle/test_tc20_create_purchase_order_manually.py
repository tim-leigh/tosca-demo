"""qTest TC-20 Create Purchase Order Manually (Procure to Pay, Procurement).

As the Buyer, create a purchase order for Midtown Computer Supplies with one
line, submit it and find it in Manage Orders.

Notes from the demo pod:
- Orders for the Buyer approve automatically within about a minute, so the
  order is listed as Pending Approval or already Open.
"""

from __future__ import annotations

import os

from fusion_common import create_order, search_order, sign_in, submit

SUPPLIER = os.environ.get("PO_SUPPLIER", "Midtown Computer Supplies")
LINE = {
    "Category Name": os.environ.get("PO_CATEGORY", "Computer Supplies"),
    "Quantity": os.environ.get("PO_QUANTITY", "2"),
    "UOM": os.environ.get("PO_UOM", "Each"),
    "Description": os.environ.get("PO_DESCRIPTION", "TBox regression line"),
    "Base Price": os.environ.get("PO_BASE_PRICE", "100"),
}


def test_tc20_create_purchase_order_manually(tb) -> None:
    """TC-20 Create Purchase Order Manually

    A purchase order created and submitted by the Buyer is listed in Manage Orders."""
    fusion = sign_in(tb, "Buyer")

    with tb.group("Create the order with one line"):
        po_number = create_order(fusion, SUPPLIER, LINE)

    with tb.group("Submit the order"):
        submit(tb, fusion, f"The document (Purchase Order) {po_number} was submitted for approval.")

    with tb.group("Find the order in Manage Orders"):
        row = search_order(fusion, po_number, SUPPLIER)
        assert row["Status"] in ("Pending Approval", "Open"), row
        expected = float(LINE["Quantity"]) * float(LINE["Base Price"])
        assert float(row["Ordered"].replace(",", "")) == expected, row
