"""qTest TC-1 Amend Procurement Contract (Procure to Pay, Procurement Contracts).

As the Contract Manager, create a Buy : Agreement Lines contract for Dell
Inc. with one item line and submit it for approval. As the Contract
Approver, approve it from the worklist. Back as the Contract Manager, find
the active contract and amend it: it must open as version 2, Under
amendment.

Notes from the demo pod:
- The Contract Manager is CALVIN.ROTH; contract approval is routed to
  KYLE.HUTCHINS. Contracts is under the Contract Management navigator group.
- The approval task opens in a new tab, which closes after Submit.
"""

from __future__ import annotations

import os

from fusion_common import (
    approve_in_worklist,
    create_and_submit_contract,
    open_contracts,
    page_heading,
    search_contract,
    sign_in,
    switch_user,
)

CONTRACT_TYPE = "Buy : Agreement Lines"
ITEM_MASTER = os.environ.get("CONTRACT_ITEM_MASTER", "Operations")
PRIMARY_PARTY = os.environ.get("CONTRACT_PARTY", "Dell Inc")
ITEM = os.environ.get("CONTRACT_ITEM", "CM2151001")
NOTE = "Testing"


def test_tc1_amend_procurement_contract(tb) -> None:
    """TC-1 Amend Procurement Contract

    An approved procurement contract can be amended into a new version."""
    fusion = sign_in(tb, "Contract Manager")

    number = create_and_submit_contract(tb, fusion, CONTRACT_TYPE, ITEM_MASTER, PRIMARY_PARTY, ITEM, NOTE)

    with tb.group("Approve as the Contract Approver"):
        fusion = switch_user(tb, fusion, "Contract Approver")
        title = approve_in_worklist(tb, fusion, number)
        assert f"Contract {number}" in title, title

    with tb.group("Open the approved contract as the Contract Manager"):
        fusion = switch_user(tb, fusion, "Contract Manager")
        open_contracts(fusion)
        row = search_contract(fusion, number)
        assert row["Status"] == "Active", row
        fusion.table().click_cell(number, "Number")
        fusion.wait_ready()
        assert f"Edit Contract: {number}, Version 1" in page_heading(tb), page_heading(tb)

    with tb.group("Amend the contract"):
        fusion.click_menu("Actions > Amend")
        dialog = fusion.dialog()
        assert dialog and "The amendment will be effective after contract approval" in dialog.body_text, dialog
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
        assert f"Edit Contract: {number}, Version 2" in page_heading(tb), page_heading(tb)
        text = tb.web.page(title="*").javascript("return (document.body.innerText || '').replace(/\\s+/g, ' ')")
        assert "Status Under amendment" in text, text[:600]
