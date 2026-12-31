"""qTest TC-34 Convert Lead into Opportunity (Lead to Opportunity, Oracle Sales).

As the Sales Representative, create a qualified lead for an existing account
with one product group line, convert it, and check that the new opportunity
is listed for the lead's account.

Notes from the demo pod:
- The qTest test data attachment is not on the case, so the US row uses an
  account, product group and city that exist on the pod (all can be set with
  LEAD_ACCOUNT, LEAD_PRODUCT_GROUP and LEAD_CITY).
- The Sales home page has no navigator; the test opens Leads and
  Opportunities from their app cards.
"""

from __future__ import annotations

import os
import time

from fusion_common import convert_lead, create_lead, open_sales_app, search_sales_list, sign_in

ACCOUNT = os.environ.get("LEAD_ACCOUNT", "Apex Graphics")
PRODUCT_GROUP = os.environ.get("LEAD_PRODUCT_GROUP", "Business Laptops")
CITY = os.environ.get("LEAD_CITY", "San Francisco")


def test_tc34_convert_lead_into_opportunity(tb) -> None:
    """TC-34 Convert Lead into Opportunity

    A converted qualified lead becomes an opportunity for the lead's account.
    """
    fusion = sign_in(tb, "Sales Representative")
    name = f"TBox Lead {time.strftime('%y%m%d%H%M%S')}"

    create_lead(tb, fusion, name, ACCOUNT, PRODUCT_GROUP, CITY)

    with tb.group("Find the lead"):
        rows = search_sales_list(tb, fusion, name)
        assert len(rows) == 1 and rows[0]["Existing Account"] == ACCOUNT, rows
        assert rows[0]["Status"] == "Qualified", rows[0]

    with tb.group("Convert the lead"):
        opportunity = convert_lead(tb, fusion, name)

    with tb.group("Find the opportunity"):
        open_sales_app(tb, fusion, "MOO_OPPTYMGMTOPPORTUNITIES_CRM_CARD_0", "Opportunities")
        rows = search_sales_list(tb, fusion, name)
        assert [(r["Name"], r["Account"]) for r in rows] == [(opportunity, ACCOUNT)], rows
