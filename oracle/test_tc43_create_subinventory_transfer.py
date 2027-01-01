"""qTest TC-43 Create Subinventory Transfer (Supply Chain, Inventory).

As the inventory user, move one unit of an item from one subinventory to
Staging in Seattle (reason Damaged Goods), and check that the source's
available quantity drops by one and Staging's rises by one.

Notes from the demo pod:
- The qTest case moves the item from Completed, but Completed has a negative
  balance for CM2151001 in Seattle; the test uses Stores, which has stock
  (TRANSFER_SOURCE_SUBINVENTORY sets it).
- The line drawer's Submit posts the transfer without a confirmation
  message (as in TC-37), so the test checks the available quantities.
"""

from __future__ import annotations

import os
import time

from fusion_common import _page_text, open_subinventory_transfer, rw_input, sign_in, start_transfer_line

ORGANIZATION = os.environ.get("TRANSFER_SOURCE_ORG", "Seattle")
ITEM = os.environ.get("SUBINVENTORY_TRANSFER_ITEM", "CM2151001")
SOURCE = os.environ.get("TRANSFER_SOURCE_SUBINVENTORY", "Stores")
DESTINATION = os.environ.get("SUBINVENTORY_TRANSFER_DESTINATION", "Staging")
REASON = "Damaged Goods"


def _available(tb, fusion, subinventory: str) -> float:
    open_subinventory_transfer(tb, fusion, ORGANIZATION, REASON)
    available = start_transfer_line(tb, fusion, ITEM, subinventory)
    tb.web.page(title="*").button(text="Cancel", visible=True).click()
    fusion.wait_ready()
    return available


def test_tc43_create_subinventory_transfer(tb) -> None:
    """TC-43 Create Subinventory Transfer

    Move one unit of an item to Staging and check both available quantities.
    """
    fusion = sign_in(tb, "Inventory Manager")

    with tb.group(f"Note the available quantity in {DESTINATION}"):
        destination_before = _available(tb, fusion, DESTINATION)

    with tb.group(f"Transfer 1 of {ITEM} from {SOURCE} to {DESTINATION}"):
        open_subinventory_transfer(tb, fusion, ORGANIZATION, REASON)
        page = tb.web.page(title="*")
        source_before = start_transfer_line(tb, fusion, ITEM, SOURCE)
        assert source_before >= 1, f"{ITEM} has {source_before} available in {SOURCE}"
        rw_input(page, "Quantity", "1")
        rw_input(page, "Destination Subinventory Barcode", DESTINATION, then="ENTER")
        fusion.wait_ready()
        page.button(text="Submit", visible=True).click()
        deadline = time.monotonic() + 60
        while "Source Subinventory" in _page_text(tb):
            assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:500]
            time.sleep(1)

    with tb.group("Check the available quantities"):
        assert _available(tb, fusion, SOURCE) == source_before - 1
        assert _available(tb, fusion, DESTINATION) == destination_before + 1
