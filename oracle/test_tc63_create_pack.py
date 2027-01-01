"""qTest TC-63 Create Pack (Product Lifecycle Management, Product Hub).

As the Product Manager, create an item in organization 000 (unit Bx, as in
TC-45), create a pack for it with Tasks > Create Pack, adding the existing
item WMS_ITEM14408 above it, save, and cancel out of the item.

Notes from the demo pod:
- Signs in as KEVIN.SCHOTT (see TC-45).
- The pack hierarchy on the Edit Item page lists WMS_ITEM14408 above the new
  item once the pack item is added; the test checks that after Save.
"""

from __future__ import annotations

import random

from fusion_common import create_pack, create_pim_item, search_pim_items, sign_in

ORGANIZATION = "000"
PACK_ITEM = "WMS_ITEM14408"


def test_tc63_create_pack(tb) -> None:
    """TC-63 Create Pack

    A new item gets a pack with an existing item above it.
    """
    fusion = sign_in(tb, "Product Manager")
    item = f"WMS_ITEM{random.randint(10000, 99999)}"

    create_pim_item(tb, fusion, item, "Test WMS Item - Lot & Serial Control", ORGANIZATION, uom="Bx")

    with tb.group(f"Find {item} in Manage Items"):
        fusion.open_task("Manage Items")
        fusion.wait_ready()
        assert [r["Organization"] for r in search_pim_items(tb, fusion, item)] == [ORGANIZATION]

    with tb.group(f"Create the pack with {PACK_ITEM} above {item}"):
        create_pack(tb, fusion, item, PACK_ITEM, ORGANIZATION)

    with tb.group("Close the item"):
        fusion.click_action("Cancel")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()
        assert f"Edit Item: {item}" not in fusion.page_title(), fusion.page_title()
