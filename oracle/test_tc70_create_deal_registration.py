"""qTest TC-70 Create Deal Registration (Lead to Opportunity, Partner Relationship Management).

As the Channel Operations Manager, create a customer account (as in TC-44),
create a deal registration for it, and check the registration is listed as
Draft for that account.

Notes from the demo pod:
- Deal Registrations opens from its card on the home page.
- The registration number is shown on the Create Deal Registration page
  before saving; the test notes it there.
"""

from __future__ import annotations

import random
import time

from fusion_common import create_account, create_deal_registration, search_sales_list, sign_in

CONTACT = "Darvin Morton"
CITY = "Aaron"


def test_tc70_create_deal_registration(tb) -> None:
    """TC-70 Create Deal Registration

    A deal registration for a new account is listed as Draft.
    """
    fusion = sign_in(tb, "Channel Operations Manager")
    account = f"TBox Deal Account {time.strftime('%y%m%d%H%M%S')}"

    create_account(tb, fusion, account, str(random.randint(10, 99)), CONTACT, f"{random.randint(10, 9999)} Partner Way", CITY)

    with tb.group("Find the account"):
        rows = search_sales_list(tb, fusion, account)
        assert len(rows) == 1 and rows[0]["Primary Contact"] == CONTACT, rows

    with tb.group("Create the deal registration"):
        number = create_deal_registration(tb, fusion, account)

    with tb.group(f"Find deal registration {number}"):
        rows = search_sales_list(tb, fusion, number)
        assert [(r["Registration Number"], r["Existing Account"], r["Status"]) for r in rows] == [
            (number, account, "Draft")], rows
