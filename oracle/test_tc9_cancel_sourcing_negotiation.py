"""qTest TC-9 Cancel Sourcing Negotiation (Procure to Pay, Sourcing).

As the Category Manager, create an auction from the Contracts Standard US1
BPA template with a new line and supplier Midtown Computer Supplies, publish
it, wait until it is Active, then cancel it with a note to suppliers. The
negotiation must end Canceled.

Notes from the demo pod:
- The template already brings one line and four suppliers; the test adds its
  own line and supplier as the qTest steps say.
- Publish sends the negotiation for approval; on the pod it turns Active by
  itself after about four minutes.
- The "Days after open date" close date option is a radio button found by
  its label.
"""

from __future__ import annotations

import os
import time

from fusion_common import create_and_publish_negotiation, open_manage_negotiations, search_negotiation, sign_in

TEMPLATE = os.environ.get("NEG_TEMPLATE", "Contracts Standard US1 BPA")
TITLE = "ABC"
CLOSE_AFTER_DAYS = "20"
LINE = {"Description": "Testing", "Category Name": "Laptops", "UOM": "Ea"}
SUPPLIER = os.environ.get("NEG_SUPPLIER", "Midtown Computer Supplies")
SUPPLIER_EMAIL = "test@test.com"
NOTE = "Testing"
ACTIVE_TIMEOUT_S = int(os.environ.get("ORACLE_FUSION_APPROVAL_TIMEOUT_S", "900"))


def test_tc9_cancel_sourcing_negotiation(tb) -> None:
    """TC-9 Cancel Sourcing Negotiation

    A published negotiation cancelled from its Actions menu is Canceled."""
    fusion = sign_in(tb, "Category Manager")

    number = create_and_publish_negotiation(
        tb, fusion, TEMPLATE, TITLE, CLOSE_AFTER_DAYS, LINE, SUPPLIER, SUPPLIER_EMAIL
    )

    with tb.group("Find the negotiation and wait until it is Active"):
        open_manage_negotiations(fusion)
        deadline = time.monotonic() + ACTIVE_TIMEOUT_S
        row = search_negotiation(fusion, number)
        assert row["Negotiation Title"] == TITLE, row
        while row["Status"] != "Active":
            assert row["Status"] == "Approval in process", row
            assert time.monotonic() < deadline, f"Not Active after {ACTIVE_TIMEOUT_S} s: {row}"
            time.sleep(20)
            row = search_negotiation(fusion, number)

    with tb.group("Cancel the negotiation"):
        fusion.table("Search Results").click_cell(number, "Negotiation")
        fusion.wait_ready()
        assert fusion.page_title().startswith(f"Auction: {number}"), fusion.page_title()
        fusion.click_menu("Actions > Manage > Cancel")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Cancel Negotiation", dialog
        fusion.fill("Note to Suppliers", NOTE)
        assert fusion.read("Note to Suppliers") == NOTE
        fusion.confirm_dialog("Submit")
        dialog = fusion.dialog()
        assert dialog and "Canceling a negotiation is a final action" in dialog.body_text, dialog
        fusion.confirm_dialog("Yes")
        dialog = fusion.dialog()
        assert dialog and f"Negotiation {number} was canceled" in dialog.body_text, dialog
        fusion.confirm_dialog("OK")
        fusion.wait_ready()

    with tb.group("Check the negotiation is Canceled"):
        fusion.click_action("Done")
        fusion.wait_ready()
        row = search_negotiation(fusion, number)
        assert row["Status"] == "Canceled", row
