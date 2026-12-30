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
import re

from fusion_common import approve_in_worklist, sign_in, switch_user

CONTRACT_TYPE = "Buy : Agreement Lines"
ITEM_MASTER = os.environ.get("CONTRACT_ITEM_MASTER", "Operations")
PRIMARY_PARTY = os.environ.get("CONTRACT_PARTY", "Dell Inc")
ITEM = os.environ.get("CONTRACT_ITEM", "CM2151001")
NOTE = "Testing"


def _heading(tb) -> str:
    return tb.web.page(title="*").javascript(
        "return [...document.querySelectorAll('h1')].map(e => e.innerText.trim()).filter(Boolean).join(' | ')"
    )


def _open_contracts(fusion) -> None:
    fusion.navigate("nv_itemNode_contract_management_contracts")
    fusion.wait_ready()
    assert fusion.page_title().startswith("Contracts"), fusion.page_title()


def _search_contract(fusion, number: str) -> dict:
    fusion.open_task("Manage Contracts")
    fusion.wait_ready()
    fusion.fill("Number", number)
    fusion.click_action("Search")
    fusion.wait_ready()
    return fusion.table().row_where({"Number": number}).values


def test_tc1_amend_procurement_contract(tb) -> None:
    """TC-1 Amend Procurement Contract

    An approved procurement contract can be amended into a new version."""
    fusion = sign_in(tb, "Contract Manager")

    with tb.group("Create the contract"):
        _open_contracts(fusion)
        fusion.open_task("Create Contract")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Create Contract", dialog
        fusion.select_lov("Type", CONTRACT_TYPE)
        fusion.select_lov("Item Master", ITEM_MASTER)
        fusion.select_lov("Primary Party", PRIMARY_PARTY)
        assert fusion.read("Type") == CONTRACT_TYPE
        assert fusion.read("Item Master") == ITEM_MASTER
        assert fusion.read("Primary Party").startswith(PRIMARY_PARTY), fusion.read("Primary Party")
        fusion.confirm_dialog("Save and Continue")
        fusion.wait_ready()
        match = re.search(r"Edit Contract: (\d+), Version 1", _heading(tb))
        assert match, _heading(tb)
        number = match.group(1)

    with tb.group("Add an item line"):
        fusion.open_tab("Lines")
        fusion.click_action("Create")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Create Line", dialog
        fusion.select("Type", "Item")
        fusion.fill("Name", ITEM)
        assert fusion.read("Name") == ITEM
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
        line = fusion.table("Lines").record_at(1)
        assert line["Type"] == "Item" and line["Name"] == ITEM, line
        assert not fusion.errors(), fusion.errors()

    with tb.group("Submit with a note to the approver"):
        fusion.click_action("Submit")
        fusion.wait_ready()
        fusion.fill("Note to Approver", NOTE)
        assert fusion.read("Note to Approver") == NOTE
        tb.web.page(title="*").button(text="Submit", tag="A", visible=True).click()
        fusion.wait_ready()
        assert fusion.table("Lines").record_at(1)["Status"] == "Pending approval"

    with tb.group("Find the contract in Manage Contracts"):
        fusion.click_action("Cancel")
        fusion.wait_ready()
        row = _search_contract(fusion, number)
        assert row["Status"] == "Pending approval", row
        assert row["Primary Party Name"].startswith(PRIMARY_PARTY), row

    with tb.group("Approve as the Contract Approver"):
        fusion = switch_user(tb, fusion, "Contract Approver")
        title = approve_in_worklist(tb, fusion, number)
        assert f"Contract {number}" in title, title

    with tb.group("Open the approved contract as the Contract Manager"):
        fusion = switch_user(tb, fusion, "Contract Manager")
        _open_contracts(fusion)
        row = _search_contract(fusion, number)
        assert row["Status"] == "Active", row
        fusion.table().click_cell(number, "Number")
        fusion.wait_ready()
        assert f"Edit Contract: {number}, Version 1" in _heading(tb), _heading(tb)

    with tb.group("Amend the contract"):
        fusion.click_menu("Actions > Amend")
        dialog = fusion.dialog()
        assert dialog and "The amendment will be effective after contract approval" in dialog.body_text, dialog
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
        assert f"Edit Contract: {number}, Version 2" in _heading(tb), _heading(tb)
        text = tb.web.page(title="*").javascript("return (document.body.innerText || '').replace(/\\s+/g, ' ')")
        assert "Status Under amendment" in text, text[:600]
