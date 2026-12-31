"""qTest TC-25 Process Requisition To Purchase Order Using Document Builder (Procure to Pay, Procurement).

As the Requester, submit a catalog requisition and wait until it is
Approved. As the Buyer, find its line in Process Requisitions, add it to the
Document Builder and create a purchase order. On the order set Required
Acknowledgment (14 days), Contract Type GPO-DIST and a Note to Supplier,
validate, save and submit it, and wait until it is Open. Check its
notification names the requisition and the order, and that its PDF
contains the order number.

Notes from the demo pod:
- Bounty Paper Towel Extra Strength 12P is sourced from Lee Supplies
  (agreement 52169), so its line goes to Process Requisitions; it is
  approved without an approver.
- Acknowledge Within Days is enabled only after Required Acknowledgment = Yes
  is saved. Contract Type is a header field on this pod.
- There is no Note to Receiver field on this pod's order pages; that qTest
  input is skipped.
"""

from __future__ import annotations

import os
import time

from fusion_common import (
    _page_text,
    downloaded_file,
    empty_cart,
    open_order,
    open_requisition,
    open_requisitions,
    pdf_contains,
    process_requisition_to_order,
    refresh_requisition_until,
    refresh_until,
    save_order,
    search_order,
    sign_in,
    submit,
    submit_catalog_requisition,
    switch_user,
    validate_order,
)

QUERY = os.environ.get("REQ_LOW_VALUE_QUERY", "paper")
ITEM = os.environ.get("REQ_LOW_VALUE_ITEM", "Bounty Paper Towel Extra Strength 12P")
CONTRACT_TYPE = os.environ.get("PO_CONTRACT_TYPE", "GPO-DIST")
NOTE = "Test"


def test_tc25_process_requisition_document_builder(tb) -> None:
    """TC-25 Process Requisition To Purchase Order Using Document Builder

    An approved requisition becomes a submitted, open purchase order through the Document Builder."""
    fusion = sign_in(tb, "Requester")

    with tb.group("Submit the requisition and wait until it is Approved"):
        open_requisitions(fusion)
        empty_cart(tb, fusion)
        requisition = submit_catalog_requisition(tb, fusion, QUERY, ITEM)
        open_requisition(tb, fusion, requisition)
        refresh_requisition_until(tb, fusion, requisition, "Approved")

    fusion = switch_user(tb, fusion, "Buyer")
    po_number, supplier_site = process_requisition_to_order(tb, fusion, requisition)

    with tb.group("Order header: acknowledgment, shipping method, contract type"):
        assert fusion.read("Supplier Site") == supplier_site, fusion.read("Supplier Site")
        fusion.select("Required Acknowledgment", "Yes")
        save_order(tb, fusion)  # Acknowledge Within Days is enabled once this is saved
        fusion.fill("Acknowledge Within Days", "14")
        if not fusion.read("Shipping Method"):
            fusion.select_lov("Shipping Method", "UPS")
        fusion.select_lov("Contract Type", CONTRACT_TYPE)
        fusion.wait_ready()
        assert fusion.read("Required Acknowledgment") == "Yes"
        assert fusion.read("Acknowledge Within Days") == "14"
        assert fusion.read("Shipping Method"), "Shipping Method is empty"
        assert fusion.read("Contract Type") == CONTRACT_TYPE

    with tb.group("Line: item and note to supplier"):
        line = fusion.table("Lines").record_at(1)
        assert line["Description"] == ITEM, line
        fusion.table("Lines").click_cell("1", "Edit")
        fusion.wait_ready()
        fusion.fill("Note to Supplier", NOTE)
        assert fusion.read("Note to Supplier") == NOTE
        charge_account = fusion.read("PO Charge Account")
        assert charge_account, "No PO Charge Account on the line"
        fusion.click_action("OK")
        fusion.wait_ready()

    with tb.group("Validate, save and submit"):
        validate_order(tb, fusion)
        save_order(tb, fusion)
        confirmed = submit(tb, fusion, f"The document (Purchase Order) {po_number} was submitted for approval.")

    with tb.group("Wait until the order is Open"):
        row = search_order(fusion, po_number)
        assert row["Requisition"] == requisition, row
        open_order(fusion, po_number)
        refresh_until(fusion, "Status Open", lambda: fusion.read("Status") == "Open")
        assert confirmed or fusion.read("Status") == "Open"

    with tb.group("Check the order's notification"):
        fusion.navigate("Worklist")
        fusion.wait_ready()
        deadline = time.monotonic() + 90
        while "Tasklist is loading" in _page_text(tb):
            assert time.monotonic() < deadline, "The worklist did not load"
            time.sleep(3)
        fusion.select("Status", "Any")
        fusion.wait_ready()
        fusion.search("Search", po_number)
        fusion.wait_ready()
        titles = [r[1] for r in fusion.table("Main Task List").rows()]
        assert any(po_number in t and f"Requisition {requisition}" in t for t in titles), titles

    with tb.group("Check the order PDF"):
        search_order(fusion, po_number)
        open_order(fusion, po_number)
        started = time.time()
        fusion.click_action("View PDF")
        pdf = downloaded_file(f"PO_{po_number}_*.pdf", started)
        assert pdf_contains(pdf, po_number), f"{pdf} does not contain {po_number}"
