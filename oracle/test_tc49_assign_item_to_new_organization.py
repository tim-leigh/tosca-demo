"""qTest TC-49 Assign Item to New Organization (Product Lifecycle Management, Product Hub).

As the Product Manager, create an item in organization 000 (Finished Good,
unit Ea, stocked and transactable, no lot or serial control), assign it to
organization 001 with Manage Item Mass Changes > Assign to Organizations,
submit the process, and search until the item is listed in 001.

Notes from the demo pod:
- Signs in as KEVIN.SCHOTT (see TC-45).
- Manage Items' search region collapses after a search or a mass change;
  the test expands it again before each search.
"""

from __future__ import annotations

import os
import random
import time

from fusion_common import assign_item_to_organization, create_pim_item, search_pim_items, sign_in

ORGANIZATION = "000"
NEW_ORGANIZATION = "001"


def test_tc49_assign_item_to_new_organization(tb) -> None:
    """TC-49 Assign Item to New Organization

    A new item assigned to organization 001 is listed there.
    """
    fusion = sign_in(tb, "Product Manager")
    item = f"WMS_ITEM{random.randint(10000, 99999)}"

    create_pim_item(tb, fusion, item, "Test WMS Item - Lot & Serial Control", ORGANIZATION, uom="Ea")

    with tb.group(f"Assign {item} to organization {NEW_ORGANIZATION}"):
        message = assign_item_to_organization(tb, fusion, item, NEW_ORGANIZATION)
        assert "process" in message.lower(), message

    with tb.group(f"Search until {item} is in {NEW_ORGANIZATION}"):
        timeout_s = int(os.environ.get("ORACLE_FUSION_PROCESS_TIMEOUT_S", "600"))
        deadline = time.monotonic() + timeout_s
        while True:
            organizations = [r["Organization"] for r in search_pim_items(tb, fusion, item)]
            if NEW_ORGANIZATION in organizations:
                break
            assert time.monotonic() < deadline, f"{item} is only in {organizations} after {timeout_s} s"
            time.sleep(20)
