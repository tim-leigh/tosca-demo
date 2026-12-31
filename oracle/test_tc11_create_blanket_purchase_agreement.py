"""qTest TC-11 Create Blanket Purchase Agreement (Procure to Pay, Procurement).

As the Buyer, create a blanket purchase agreement for Midtown Computer
Supplies with one line (Testing, Laptops, Ea, price 900), submit it and
find it in Manage Agreements.

Notes from the demo pod:
- In a fresh browser the first Submit hits the pod CDN's 403 (see the
  README); the agreement is submitted anyway and Manage Agreements shows it.
"""

from __future__ import annotations

import os

from fusion_common import amount, create_agreement, search_agreement, sign_in, submit

STYLE = "Blanket Purchase Agreement"
SUPPLIER = os.environ.get("AGREEMENT_SUPPLIER", "Midtown Computer Supplies")
LINE = {"Description": "Testing", "Category Name": "Laptops", "UOM": "Ea", "Price": "900"}


def test_tc11_create_blanket_purchase_agreement(tb) -> None:
    """TC-11 Create Blanket Purchase Agreement

    A blanket purchase agreement with one line, once submitted, is listed in Manage Agreements."""
    fusion = sign_in(tb, "Buyer")

    with tb.group("Create the agreement"):
        number = create_agreement(fusion, STYLE, SUPPLIER)

    with tb.group("Add a line"):
        lines = fusion.table("Lines")
        lines.add_row()
        fusion.wait_ready()
        for column, value in LINE.items():
            lines.edit_cell("1", column, value)
            fusion.wait_ready()
        record = lines.record_at(1)
        assert record["Description"] == LINE["Description"], record
        assert record["Category Name"] == LINE["Category Name"], record
        assert record["UOM"] == LINE["UOM"], record
        assert amount(record["Price"]) == float(LINE["Price"]), record
        assert not fusion.errors(), fusion.errors()

    with tb.group("Submit the agreement"):
        submit(tb, fusion, (f"{number} was submitted", "submitted for approval"))

    with tb.group("Find the agreement in Manage Agreements"):
        row = search_agreement(fusion, number, SUPPLIER)
        assert row["Status"] in ("Pending Approval", "Open"), row
