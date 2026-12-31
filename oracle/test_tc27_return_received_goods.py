"""qTest TC-27 Return Received Goods To Supplier (Procure to Pay, Receiving).

As the Buyer, create a purchase order (1 Laptop at 900) and wait until it is
Open. As the Receiver, receive it; as the Buyer, it is Closed for Receiving.
As the Receiver, return the received unit to the supplier. Back as the
Buyer, the order is Open again and the unit is expected again.

Notes from the demo pod:
- Returns are on the Redwood Inventory Management page (View all actions >
  Returns > Create Return, type Supplier), found by receipt number.
"""

from __future__ import annotations

import os

from fusion_common import (
    create_open_order,
    expected_quantity,
    receive_po,
    return_receipt,
    search_order,
    sign_in,
    switch_user,
)

SUPPLIER = os.environ.get("PO_SUPPLIER", "Midtown Computer Supplies")
SUPPLIER_SITE = os.environ.get("PO_SUPPLIER_SITE", "MCS US1")
LINE = {"Category Name": "Laptops", "Quantity": "1", "UOM": "Ea", "Description": "Testing", "Base Price": "900"}


def test_tc27_return_received_goods(tb) -> None:
    """TC-27 Return Received Goods To Supplier

    Returning a received unit opens the order for receiving again."""
    fusion = sign_in(tb, "Buyer")
    po_number = create_open_order(tb, fusion, SUPPLIER, LINE)

    fusion = switch_user(tb, fusion, "Receiver")
    receipt = receive_po(tb, fusion, po_number)
    assert receipt, "No receipt number in the confirmation"

    with tb.group("Check the order is Closed for Receiving"):
        fusion = switch_user(tb, fusion, "Buyer")
        assert search_order(fusion, po_number, SUPPLIER)["Status"] == "Closed for Receiving"

    fusion = switch_user(tb, fusion, "Receiver")
    return_receipt(tb, fusion, receipt, SUPPLIER, SUPPLIER_SITE, "1")
    with tb.group("Check the unit is expected again"):
        assert expected_quantity(tb, fusion, po_number) == 1

    with tb.group("Check the order is Open again"):
        fusion = switch_user(tb, fusion, "Buyer")
        assert search_order(fusion, po_number, SUPPLIER)["Status"] == "Open"
