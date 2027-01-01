"""qTest TC-56 Create Item Structure (Product Lifecycle Management, Product Hub).

As the Product Manager, create an item in organization 000 (as in TC-49),
open it from Manage Items, create a new item structure named Production for
it, save, and check the Structures tab lists Production.

Notes from the demo pod:
- Signs in as KEVIN.SCHOTT (see TC-45).
"""

from __future__ import annotations

import random

from fusion_common import create_item_structure, create_pim_item, open_pim_item, sign_in

ORGANIZATION = "000"
DESCRIPTION = "Test WMS Item - Lot & Serial Control"
STRUCTURE = "Production"


def test_tc56_create_item_structure(tb) -> None:
    """TC-56 Create Item Structure

    A new item gets a Production item structure.
    """
    fusion = sign_in(tb, "Product Manager")
    item = f"WMS_ITEM{random.randint(10000, 99999)}"

    create_pim_item(tb, fusion, item, DESCRIPTION, ORGANIZATION, uom="Ea")

    with tb.group(f"Open {item} from Manage Items"):
        open_pim_item(tb, fusion, item, ORGANIZATION)
        assert (fusion.read("Item"), fusion.read("Description"), fusion.read("User Item Type")) == (
            item, DESCRIPTION, "Finished Good")

    with tb.group(f"Create the {STRUCTURE} item structure"):
        structures = create_item_structure(tb, fusion, item, STRUCTURE, ORGANIZATION)
        assert [s["Name"] for s in structures] == [STRUCTURE], structures
