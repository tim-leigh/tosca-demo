"""qTest TC-45 Add To Change Order (Product Lifecycle Management, Product Hub).

As the Product Manager, create an item in organization 000 (Finished Good,
unit Bx, stocked and transactable, no lot or serial control), find it in
Manage Items, add it to the existing change order HCPROD100002, and check the
change order (organization 000, status Open) before saving and closing it.

Notes from the demo pod:
- CASEY.BROWN can open Product Information Management but sees no item
  classes, and LINDA.WILLIAMS and KAREN.CURTIS are inactive, so the test
  signs in as KEVIN.SCHOTT.
- Create Item asks for an Item Class (Root Item Class by default) and warns
  that changed item classes must be redeployed; the test answers Yes.
- Each run adds one line for its own new item to HCPROD100002.
"""

from __future__ import annotations

import random

from fusion_common import add_item_to_change_order, create_pim_item, sign_in

CHANGE_ORDER = "HCPROD100002"
ORGANIZATION = "000"


def test_tc45_add_to_change_order(tb) -> None:
    """TC-45 Add To Change Order

    A new item is added to an existing open change order.
    """
    fusion = sign_in(tb, "Product Manager")
    item = f"WMS_ITEM{random.randint(10000, 99999)}"

    create_pim_item(tb, fusion, item, "Test WMS Item - Lot & Serial Control", ORGANIZATION)

    with tb.group(f"Add {item} to change order {CHANGE_ORDER}"):
        text = add_item_to_change_order(tb, fusion, item, CHANGE_ORDER, ORGANIZATION)
        assert f"Number {CHANGE_ORDER}" in text and f"({ORGANIZATION})" in text, text[:500]
        assert "Status Open" in text, text[:800]

    with tb.group("Save and close the change order"):
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors() and not fusion.dialog(), fusion.errors() or fusion.dialog()
        assert not fusion.page_title().startswith("Change Order"), fusion.page_title()
