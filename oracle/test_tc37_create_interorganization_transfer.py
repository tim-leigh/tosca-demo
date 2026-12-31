"""qTest TC-37 Create Interorganization Transfer (Supply Chain, Inventory).

As the inventory user, ship one unit of an item from Seattle to Atlanta as
an intransit shipment with a new shipment number, and check that Seattle's
available quantity drops by one.

Notes from the demo pod:
- The qTest case takes the item from the Completed subinventory, but Completed
  has a negative balance for the item in Seattle; the test uses Stores, which
  has stock (both can be set with TRANSFER_SOURCE_SUBINVENTORY).
- CASEY.BROWN's Inventory Management can only switch to Seattle, so the test
  checks the shipment on the Seattle side (available quantity), not Atlanta's
  expected shipments.
"""

from __future__ import annotations

import os
import time

from fusion_common import (
    _page_text,
    available_quantity,
    open_interorganization_transfer,
    rw_input,
    rw_select,
    sign_in,
    start_transfer_line,
)

SOURCE = os.environ.get("TRANSFER_SOURCE_ORG", "Seattle")
DESTINATION = os.environ.get("TRANSFER_DESTINATION_ORG", "Atlanta")
ITEM = os.environ.get("TRANSFER_ITEM", "CM28287")
SOURCE_SUBINVENTORY = os.environ.get("TRANSFER_SOURCE_SUBINVENTORY", "Stores")
DESTINATION_SUBINVENTORY = os.environ.get("TRANSFER_DESTINATION_SUBINVENTORY", "Stores")


def test_tc37_create_interorganization_transfer(tb) -> None:
    """TC-37 Create Interorganization Transfer

    Ship one unit of an item from Seattle to Atlanta (Intransit Shipment)
    and check Seattle's available quantity drops by one.
    """
    fusion = sign_in(tb, "INVENTORY_MANAGER")
    shipment = "TBX" + time.strftime("%y%m%d%H%M%S")

    with tb.group(f"Start the transfer from {SOURCE} to {DESTINATION}"):
        open_interorganization_transfer(tb, fusion, SOURCE)
        page = tb.web.page(title="*")
        rw_select(page, "Destination Organization", DESTINATION)
        rw_select(page, "Transaction Type", "Intransit Shipment")
        rw_input(page, "Shipment Number", shipment)
        page.button(text="Continue", visible=True).click()
        fusion.wait_ready()

    with tb.group(f"Ship 1 of {ITEM} from {SOURCE_SUBINVENTORY}"):
        before = start_transfer_line(tb, fusion, ITEM, SOURCE_SUBINVENTORY)
        assert before >= 1, f"{ITEM} has {before} available in {SOURCE_SUBINVENTORY}"
        rw_input(page, "Quantity", "1")
        rw_input(page, "Destination Subinventory Barcode", DESTINATION_SUBINVENTORY, then="ENTER")
        fusion.wait_ready()
        page.button(text="Submit", visible=True).click()
        deadline = time.monotonic() + 60
        while "Source Subinventory" in _page_text(tb):
            assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:500]
            time.sleep(1)
        assert not fusion.errors(), fusion.errors()

    with tb.group("Check the available quantity dropped by one"):
        open_interorganization_transfer(tb, fusion, SOURCE)
        rw_select(page, "Destination Organization", DESTINATION)
        rw_select(page, "Transaction Type", "Intransit Shipment")
        rw_input(page, "Shipment Number", shipment + "X")
        page.button(text="Continue", visible=True).click()
        fusion.wait_ready()
        after = start_transfer_line(tb, fusion, ITEM, SOURCE_SUBINVENTORY)
        assert after == before - 1, (before, after)
        assert available_quantity(tb) == after
        page.button(text="Cancel", visible=True).click()
