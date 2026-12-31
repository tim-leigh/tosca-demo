"""qTest TC-13 Create Procurement Contract (Procure to Pay, Procurement Contracts).

As the Contract Manager, create a Buy : Agreement Lines contract for Dell
Inc. with one item line, submit it for approval with a note, and find it in
Manage Contracts with Status Pending approval.

Notes from the demo pod:
- The Contract Manager is CALVIN.ROTH; Contracts is under the Contract
  Management navigator group.
"""

from __future__ import annotations

import os

from fusion_common import create_and_submit_contract, sign_in

CONTRACT_TYPE = "Buy : Agreement Lines"
ITEM_MASTER = os.environ.get("CONTRACT_ITEM_MASTER", "Operations")
PRIMARY_PARTY = os.environ.get("CONTRACT_PARTY", "Dell Inc")
ITEM = os.environ.get("CONTRACT_ITEM", "CM2151001")
NOTE = "Testing"


def test_tc13_create_procurement_contract(tb) -> None:
    """TC-13 Create Procurement Contract

    A new contract with an item line, once submitted, is Pending approval in Manage Contracts."""
    fusion = sign_in(tb, "Contract Manager")
    create_and_submit_contract(tb, fusion, CONTRACT_TYPE, ITEM_MASTER, PRIMARY_PARTY, ITEM, NOTE)
