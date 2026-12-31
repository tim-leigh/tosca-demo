"""qTest TC-36 Convert Partner (Lead to Opportunity, Oracle Sales).

As the Channel Operations Manager, create an Active Gold partner in A and M
College (US) with a primary contact, run Assign Territories, save it, and
check that the partner is listed as Active with its address.

Notes from the demo pod:
- Partners opens from the Partners card on the home page (Partner Management).
- Assign Territories shows a Processing dialog that closes by itself when the
  assignment is done; there is no dialog to confirm.
- The qTest test data attachment is not on the case, so the street address is
  made up for each run.
"""

from __future__ import annotations

import random
import time

from fusion_common import assign_partner_territories, create_partner, search_sales_list, sign_in

CITY = "A and M College"


def test_tc36_convert_partner(tb) -> None:
    """TC-36 Convert Partner

    A new partner taken through Assign Territories is listed as Active.
    """
    fusion = sign_in(tb, "Channel Operations Manager")
    stamp = time.strftime("%y%m%d%H%M%S")
    name = f"TBox Partner {stamp}"
    address = f"{random.randint(100, 9999)} Research Parkway"

    create_partner(tb, fusion, name, address, CITY, f"Partner{stamp}")

    with tb.group("Assign territories and save"):
        assign_partner_territories(tb, fusion)
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()

    with tb.group("Find the partner"):
        rows = search_sales_list(tb, fusion, name)
        assert len(rows) == 1 and rows[0]["Status"] == "Active", rows
        assert rows[0]["Primary Address"].startswith(f"{address},{CITY.upper()}"), rows[0]["Primary Address"]
