"""qTest TC-44 Create Account (Lead to Opportunity, Oracle Sales).

As a sales user, create a Business customer account with Darvin Morton as
primary contact and an address in Aaron (US), mark it as a favorite, save
it, and check that it is listed with its primary contact and address.

Notes from the demo pod:
- The test signs in as the Sales Representative (CINDY.COCHRAN); qTest names
  the Channel Operations Manager.
- The pack's LOV search types the contact's name into the search dialog's
  Account field and finds nothing, so the test types the name into Primary
  Contact, which autocompletes.
- The street address is made up for each run (no test data attachment).
"""

from __future__ import annotations

import random
import time

from fusion_common import create_account, search_sales_list, sign_in

CONTACT = "Darvin Morton"
CITY = "Aaron"


def test_tc44_create_account(tb) -> None:
    """TC-44 Create Account

    A new customer account is listed with its primary contact and address.
    """
    fusion = sign_in(tb, "Sales Representative")
    name = f"TBox Account {time.strftime('%y%m%d%H%M%S')}"
    address = f"{random.randint(10, 9999)} Commerce Street"

    create_account(tb, fusion, name, str(random.randint(10, 99)), CONTACT, address, CITY)

    with tb.group("Find the account"):
        rows = search_sales_list(tb, fusion, name)
        assert len(rows) == 1 and rows[0]["Primary Contact"] == CONTACT, rows
        assert rows[0]["Primary Address"].startswith(f"{address},{CITY.upper()}"), rows[0]["Primary Address"]
