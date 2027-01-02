"""qTest TC-81 Update item attributes (Design to Release, Product Hub).

As the Product Manager (KEVIN.SCHOTT), create a new item INV-100<3 digits>
(Mango Juice 1L., Finished Good, unit Ea) in organization 000, open it,
change its description to "Mango Juice 1L – Premium." and check the change
after opening the item again.

Notes from the demo pod:
- Only the test's own new item is edited; no existing item is changed.
- The test signs in as KEVIN.SCHOTT for the reasons given in TC-45.
- With 3 random digits, a clash with an earlier run's item would fail the save.
- No deletes: each run leaves its new item.
"""

from __future__ import annotations

import random

from fusion_common import create_pim_item, open_pim_item, sign_in, update_pim_item_description

ORGANIZATION = "000"
DESCRIPTION = "Mango Juice 1L."
NEW_DESCRIPTION = "Mango Juice 1L \u2013 Premium."


def test_tc81_update_item_attributes(tb) -> None:
    """TC-81 Update item attributes

    The description of a newly created item is changed and saved.
    """
    fusion = sign_in(tb, "Product Manager")
    item = f"INV-100{random.randint(100, 999)}"

    create_pim_item(tb, fusion, item, DESCRIPTION, ORGANIZATION, uom="Ea")

    with tb.group(f"Open {item} and check it"):
        open_pim_item(tb, fusion, item, ORGANIZATION)
        for label, value in [("Item", item), ("Description", DESCRIPTION), ("User Item Type", "Finished Good")]:
            assert fusion.read(label) == value, (label, fusion.read(label))

    with tb.group("Change the description and save"):
        fusion.go_home()
        fusion.wait_ready()
        fusion.navigate("Product Information Management")
        fusion.wait_ready()
        update_pim_item_description(tb, fusion, item, NEW_DESCRIPTION, ORGANIZATION)

    with tb.group("Open the item again and check the description"):
        open_pim_item(tb, fusion, item, ORGANIZATION)
        assert fusion.read("Description") == NEW_DESCRIPTION, fusion.read("Description")
