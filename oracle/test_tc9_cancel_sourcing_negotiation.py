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
import re
import time

from fusion_common import sign_in, submit

TEMPLATE = os.environ.get("NEG_TEMPLATE", "Contracts Standard US1 BPA")
TITLE = "ABC"
CLOSE_AFTER_DAYS = "20"
LINE = {"Description": "Testing", "Category Name": "Laptops", "UOM": "Ea"}
SUPPLIER = os.environ.get("NEG_SUPPLIER", "Midtown Computer Supplies")
SUPPLIER_EMAIL = "test@test.com"
NOTE = "Testing"
ACTIVE_TIMEOUT_S = int(os.environ.get("ORACLE_FUSION_APPROVAL_TIMEOUT_S", "900"))


def _heading(tb) -> str:
    """The headings of the current page (the negotiation train step is one of them)."""
    return tb.web.page(title="*").javascript(
        "return [...document.querySelectorAll('h1')].map(e => e.innerText.trim()).filter(Boolean).join(' | ')"
    )


def _next(tb, fusion, step: str) -> None:
    fusion.click_action("Next")
    fusion.wait_ready()
    assert step in _heading(tb), f"Not on {step}: {_heading(tb)!r}"


def _search(fusion, number: str) -> dict:
    fusion.expand_section("Search")
    fusion.fill("Negotiation", number)
    fusion.click_action("Search")
    fusion.wait_ready()
    return fusion.table("Search Results").row_where({"Negotiation": number}).values


def test_tc9_cancel_sourcing_negotiation(tb) -> None:
    """TC-9 Cancel Sourcing Negotiation

    A published negotiation cancelled from its Actions menu is Canceled."""
    fusion = sign_in(tb, "Category Manager")

    with tb.group("Create the negotiation from the template"):
        fusion.navigate("Procurement > Negotiations")
        fusion.open_task("Create Negotiation")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Create Negotiation", dialog
        fusion.select_lov("Negotiation Template", TEMPLATE)
        assert fusion.read("Negotiation Template") == TEMPLATE
        fusion.click_action("Create")
        fusion.wait_ready()
        match = re.search(r"Edit Negotiation: \w+ (\d+)", fusion.page_title())
        assert match, fusion.page_title()
        number = match.group(1)

    with tb.group("Overview: title and close date"):
        fusion.fill("Title", TITLE)
        tb.web.page(title="*").radio(
            business_params={"AssociatedLabel": "Days after open date"}, visible=True
        ).click()
        fusion.wait_ready()
        fusion.fill("Close Date: Days After Open Date", CLOSE_AFTER_DAYS)
        fusion.wait_ready()
        assert fusion.read("Title") == TITLE
        assert fusion.read("Close Date: Days After Open Date") == CLOSE_AFTER_DAYS
        _next(tb, fusion, "): Lines")

    with tb.group("Lines: add a line"):
        lines = fusion.table("Lines")
        before = lines.row_count()
        fusion.click_menu("Lines > Actions > Add Line")
        fusion.wait_ready()
        assert lines.row_count() == before + 1, lines.rows()
        row = str(before + 1)
        for column, value in LINE.items():
            lines.edit_cell(row, column, value)
            fusion.wait_ready()
        record = lines.record_at(before + 1)
        for column, value in LINE.items():
            assert record[column] == value, (column, record)
        assert not fusion.errors(), fusion.errors()
        _next(tb, fusion, "): Requirements")

    with tb.group("Requirements and Contract Terms"):
        _next(tb, fusion, "): Contract Terms")
        _next(tb, fusion, "): Suppliers")

    with tb.group("Suppliers: add the supplier"):
        suppliers = fusion.table("Suppliers")
        before = suppliers.row_count()
        suppliers.add_row()
        fusion.wait_ready()
        assert suppliers.row_count() == before + 1, suppliers.rows()
        suppliers.edit_cell("1", "Supplier", SUPPLIER)
        fusion.wait_ready()
        suppliers.edit_cell("1", "Additional Email", SUPPLIER_EMAIL)
        fusion.wait_ready()
        record = suppliers.record_at(1)
        assert record["Supplier"] == SUPPLIER and record["Additional Email"] == SUPPLIER_EMAIL, record
        assert record["Supplier Site"], f"Supplier Site did not default: {record}"
        _next(tb, fusion, "): Cover Page")
        _next(tb, fusion, "Review Negotiation")

    with tb.group("Publish"):
        submit(
            tb,
            fusion,
            (f"Negotiation {number} was submitted for approval.", f"Negotiation {number} was published"),
            label="Publish",
        )

    with tb.group("Find the negotiation and wait until it is Active"):
        fusion.navigate("Procurement > Negotiations")
        fusion.open_task("Manage Negotiations")
        fusion.wait_ready()
        deadline = time.monotonic() + ACTIVE_TIMEOUT_S
        row = _search(fusion, number)
        assert row["Negotiation Title"] == TITLE, row
        while row["Status"] != "Active":
            assert row["Status"] == "Approval in process", row
            assert time.monotonic() < deadline, f"Not Active after {ACTIVE_TIMEOUT_S} s: {row}"
            time.sleep(20)
            row = _search(fusion, number)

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
        row = _search(fusion, number)
        assert row["Status"] == "Canceled", row
