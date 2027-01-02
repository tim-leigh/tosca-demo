"""qTest TC-86 Validate item master creation in WMS (Design to Release, Product Hub).

As the Product Manager (KEVIN.SCHOTT), create a stocked, transactable
Finished Good item (unit Ea, no lot or serial control) in organization 000,
find it in Manage Items, open it and check its attributes.

Notes from the demo pod:
- The test signs in as KEVIN.SCHOTT for the reasons given in TC-45.
- The item number is WMS_ITEM plus 4 random digits, as in qTest; a clash
  with an earlier run's item would fail the save.
- No deletes: each run leaves its new item.
"""

from __future__ import annotations

import random

from fusion_common import create_pim_item, open_pim_item, sign_in

ORGANIZATION = "000"
DESCRIPTION = "Test WMS Item - Lot & Serial Control"


def test_tc86_validate_item_master_creation_in_wms(tb) -> None:
    """TC-86 Validate item master creation in WMS

    A new stocked, transactable Finished Good item is found with its attributes.
    """
    fusion = sign_in(tb, "Product Manager")
    item = f"WMS_ITEM{random.randint(1000, 9999)}"

    create_pim_item(tb, fusion, item, DESCRIPTION, ORGANIZATION, uom="Ea")

    with tb.group(f"Find and open {item}"):
        open_pim_item(tb, fusion, item, ORGANIZATION)
        for label, value in [("Item", item), ("Description", DESCRIPTION), ("User Item Type", "Finished Good")]:
            assert fusion.read(label) == value, (label, fusion.read(label))
