"""qTest TC-77 Create Lead (Lead to Opportunity, Oracle Sales).

As the Sales Representative, create a qualified lead for an existing account
with one product group line (quantity 1), and check it is listed for that
account.

Notes from the demo pod:
- Uses the same pod data as TC-34 (no test data attachment on the case).
"""

from __future__ import annotations

import os
import time

from fusion_common import create_lead, search_sales_list, sign_in

ACCOUNT = os.environ.get("LEAD_ACCOUNT", "Apex Graphics")
PRODUCT_GROUP = os.environ.get("LEAD_PRODUCT_GROUP", "Business Laptops")
CITY = os.environ.get("LEAD_CITY", "San Francisco")


def test_tc77_create_lead(tb) -> None:
    """TC-77 Create Lead

    A new qualified lead is listed with its account.
    """
    fusion = sign_in(tb, "Sales Representative")
    name = f"TBox Lead {time.strftime('%y%m%d%H%M%S')}"

    create_lead(tb, fusion, name, ACCOUNT, PRODUCT_GROUP, CITY)

    with tb.group("Find the lead"):
        rows = search_sales_list(tb, fusion, name)
        assert [(r["Lead Name"], r["Existing Account"], r["Status"]) for r in rows] == [(name, ACCOUNT, "Qualified")], rows
