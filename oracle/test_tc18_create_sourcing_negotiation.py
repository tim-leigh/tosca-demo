"""qTest TC-18 Create Sourcing Negotiation (Procure to Pay, Sourcing).

As the Category Manager, create an auction from the Contracts Standard US1
BPA template with a line and supplier Midtown Computer Supplies, publish
it, and find it in Manage Negotiations.

Notes from the demo pod:
- Publish sends the negotiation for approval; it is listed as Approval in
  process (or Active once approved).
"""

from __future__ import annotations

import os

from fusion_common import create_and_publish_negotiation, open_manage_negotiations, search_negotiation, sign_in

TEMPLATE = os.environ.get("NEG_TEMPLATE", "Contracts Standard US1 BPA")
TITLE = "ABC"
LINE = {"Description": "Testing", "Category Name": "Laptops", "UOM": "Ea"}
SUPPLIER = os.environ.get("NEG_SUPPLIER", "Midtown Computer Supplies")


def test_tc18_create_sourcing_negotiation(tb) -> None:
    """TC-18 Create Sourcing Negotiation

    A negotiation published from the template is listed in Manage Negotiations."""
    fusion = sign_in(tb, "Category Manager")
    number = create_and_publish_negotiation(tb, fusion, TEMPLATE, TITLE, "20", LINE, SUPPLIER, "test@test.com")

    with tb.group("Find the negotiation in Manage Negotiations"):
        open_manage_negotiations(fusion)
        row = search_negotiation(fusion, number)
        assert row["Negotiation Title"] == TITLE, row
        assert row["Status"] in ("Approval in process", "Active"), row
