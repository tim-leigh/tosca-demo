"""qTest TC-23 Receive Partial Quantity Against Purchase Order (Procure to Pay, Receiving).

As the Buyer, create and submit a purchase order (2 Laptops at 900) and wait
until it is Open. As the Receiver, receive 1 of the 2 from Expected Shipment
Lines. One is still expected, and as the Buyer the order is still Open.

Notes from the demo pod:
- Receiving is the Redwood Inventory Management page (Expected Shipment
  Lines); the receive quantity is set on the line's Edit drawer.
"""

from __future__ import annotations

import os

from fusion_common import amount, create_open_order, expected_quantity, receive_po, search_order, sign_in, switch_user

SUPPLIER = os.environ.get("PO_SUPPLIER", "Midtown Computer Supplies")
LINE = {"Category Name": "Laptops", "Quantity": "2", "UOM": "Ea", "Description": "Testing", "Base Price": "900"}
RECEIVE_QUANTITY = "1"


def test_tc23_receive_partial_quantity(tb) -> None:
    """TC-23 Receive Partial Quantity Against Purchase Order

    Receiving part of the quantity leaves the rest expected and the order Open."""
    fusion = sign_in(tb, "Buyer")
    po_number = create_open_order(tb, fusion, SUPPLIER, LINE)
    assert amount(search_order(fusion, po_number, SUPPLIER)["Ordered"]) == 1800

    fusion = switch_user(tb, fusion, "Receiver")
    receive_po(tb, fusion, po_number, quantity=RECEIVE_QUANTITY)
    with tb.group("Check the rest is still expected"):
        left = expected_quantity(tb, fusion, po_number)
        assert left == float(LINE["Quantity"]) - float(RECEIVE_QUANTITY), left

    with tb.group("Check the order as the Buyer"):
        fusion = switch_user(tb, fusion, "Buyer")
        row = search_order(fusion, po_number, SUPPLIER)
        assert row["Status"] == "Open", row
