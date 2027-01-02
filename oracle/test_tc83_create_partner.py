"""qTest TC-83 Create Partner (Lead to Opportunity, Oracle Sales).

As the Channel Operations Manager (BILL.CROSS), create an Active Gold
partner of type Certification and compliance provider in A and M College
(US) with a primary contact (Sales Manager, mobile phone with country code
1), save it, and check that it is listed as Active with its address.

Notes from the demo pod:
- Partners opens from the Partners card on the home page (Partner Management).
- The qTest test data attachment is not on the case, so the street address,
  contact name, mobile number (555 area code) and @example.com email are made
  up for each run.
- No deletes: each run leaves its new partner and contact.
"""

from __future__ import annotations

import random
import time

from fusion_common import create_partner, search_sales_list, sign_in

CITY = "A and M College"


def test_tc83_create_partner(tb) -> None:
    """TC-83 Create Partner

    A new Gold partner with a primary contact and address is listed as Active.
    """
    fusion = sign_in(tb, "Channel Operations Manager")
    stamp = time.strftime("%y%m%d%H%M%S")
    name = f"TBox Partner 83 {stamp}"
    address = f"{random.randint(100, 9999)} Research Parkway"
    mobile = ("1", "555", f"{random.randint(100, 199)}{random.randint(1000, 9999)}")

    create_partner(tb, fusion, name, address, CITY, f"Partner{stamp}", mobile=mobile)

    with tb.group("Save and close"):
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()

    with tb.group("Find the partner"):
        rows = search_sales_list(tb, fusion, name)
        assert len(rows) == 1 and rows[0]["Status"] == "Active", rows
        assert rows[0]["Primary Address"].startswith(f"{address},{CITY.upper()}"), rows[0]["Primary Address"]
