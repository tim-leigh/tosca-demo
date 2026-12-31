"""qTest TC-12 Create Contract Purchase Agreement (Procure to Pay, Procurement).

As the Buyer, create a contract purchase agreement (no lines) for Midtown
Computer Supplies, submit it and find it in Manage Agreements.

Notes from the demo pod:
- In a fresh browser the first Submit hits the pod CDN's 403 (see the
  README); the agreement is submitted anyway and Manage Agreements shows it.
"""

from __future__ import annotations

import os

from fusion_common import create_agreement, search_agreement, sign_in, submit

STYLE = "Contract Purchase Agreement"
SUPPLIER = os.environ.get("AGREEMENT_SUPPLIER", "Midtown Computer Supplies")


def test_tc12_create_contract_purchase_agreement(tb) -> None:
    """TC-12 Create Contract Purchase Agreement

    A contract purchase agreement, once submitted, is listed in Manage Agreements."""
    fusion = sign_in(tb, "Buyer")

    with tb.group("Create the agreement"):
        number = create_agreement(fusion, STYLE, SUPPLIER)

    with tb.group("Submit the agreement"):
        submit(tb, fusion, (f"{number} was submitted", "submitted for approval"))

    with tb.group("Find the agreement in Manage Agreements"):
        row = search_agreement(fusion, number, SUPPLIER)
        assert row["Status"] in ("Pending Approval", "Open"), row
