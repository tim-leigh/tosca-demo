"""qTest TC-24 Receive Purchase Order Items (Standard Receipt) (Procure to Pay, Receiving).

As the Buyer, create and submit a purchase order (2 Laptops at 900) and wait
until it is Open. As the Receiver, receive the full quantity from Expected
Shipment Lines. Back as the Buyer, the order is Closed for Receiving.

Notes from the demo pod:
- Receiving is the Redwood Inventory Management page (Expected Shipment
  Lines); its default Due Date filter is cleared so the new line shows.
"""

from __future__ import annotations

import os

from fusion_common import create_open_order, expected_quantity, receive_po, search_order, sign_in, switch_user

SUPPLIER = os.environ.get("PO_SUPPLIER", "Midtown Computer Supplies")
LINE = {"Category Name": "Laptops", "Quantity": "2", "UOM": "Ea", "Description": "Testing", "Base Price": "900"}


def test_tc24_receive_purchase_order_items(tb) -> None:
    """TC-24 Receive Purchase Order Items (Standard Receipt)

    Receiving the full quantity closes the order for receiving."""
    fusion = sign_in(tb, "Buyer")
    po_number = create_open_order(tb, fusion, SUPPLIER, LINE)

    fusion = switch_user(tb, fusion, "Receiver")
    receive_po(tb, fusion, po_number)
    with tb.group("Check nothing is left to receive"):
        assert expected_quantity(tb, fusion, po_number) == 0

    with tb.group("Check the order as the Buyer"):
        fusion = switch_user(tb, fusion, "Buyer")
        row = search_order(fusion, po_number, SUPPLIER)
        assert row["Status"] == "Closed for Receiving", row
