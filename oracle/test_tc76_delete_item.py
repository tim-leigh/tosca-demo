"""qTest TC-76 Delete Item (Design to Release, Product Hub / Product Lifecycle Management).

As the Product Manager (KEVIN.SCHOTT), create an item in organization 000,
find it in Manage Items, choose Actions > Delete and put it in a new delete
group, then check that the group exists. The delete is never submitted.

Notes from the demo pod:
- The qTest delete group REGRESSION does not exist on the pod. Each run
  creates its own group "TBox Delete <stamp>" (Create new delete group)
  holding only that run's new item.
- qTest step 11 (Actions > Submit Delete) is left out on purpose: no group is
  ever submitted, so nothing is deleted. Each run leaves one new item and one
  unsubmitted delete group containing it.
- KEVIN.SCHOTT has no Manage Delete Groups task (neither in Product
  Information Management nor in Product Development), so step 10 is checked
  through the Delete Item dialog instead: Add to existing delete group >
  Search... finds the new group, whose description names the item. Both
  dialogs are then cancelled. This does not list the group's items.
- The test signs in as KEVIN.SCHOTT for the reasons given in TC-45.
"""

from __future__ import annotations

import datetime
import random

from fusion_common import add_item_to_new_delete_group, create_pim_item, find_delete_group, sign_in

ORGANIZATION = "000"


def test_tc76_delete_item(tb) -> None:
    """TC-76 Delete Item

    A new item is put in a new delete group, which is saved but not submitted.
    """
    fusion = sign_in(tb, "Product Manager")
    item = f"WMS_ITEM{random.randint(10000, 99999)}"
    group = f"TBox Delete {datetime.datetime.now(datetime.timezone.utc):%Y%m%d%H%M%S}"

    create_pim_item(tb, fusion, item, "Test WMS Item - Lot & Serial Control", ORGANIZATION, uom="Ea")

    with tb.group(f"Put {item} in the new delete group {group} (not submitted)"):
        add_item_to_new_delete_group(tb, fusion, item, group, description=f"TBox test item {item}; not submitted")

    with tb.group(f"Check that {group} exists"):
        rows = find_delete_group(tb, fusion, item, group)
        print("Delete groups:", rows)
        assert [r["Name"] for r in rows] == [group], rows
        assert item in rows[0]["Description"], rows
