"""qTest TC-2 Amend Purchase Order (Procure to Pay, Procurement).

As the Buyer, create a purchase order for Midtown Computer Supplies with one
line, submit it, wait until it is Open, then change the line description
through a change order and wait until the approved change order shows the new
description.

Notes from the demo pod:
- Lines for this supplier pick up a source agreement, which makes the line
  Description read-only in the Lines table of a change order; it is edited on
  the line's Edit (details) page instead.
- A change order needs its own (required) Description; it is filled with the
  same amended value.
- The pack reads Fusion's "Confirmation" message dialog after Submit as an
  error, so Submit is clicked with an SDK locator and the dialog text is
  checked here.
- On this pod both the order and the change order approve automatically
  within a minute or two; Status stays Open while a change order is pending.
"""

from __future__ import annotations

import os
import re
import time

from tricentis_automation import TBoxError

from fusion_common import guard_native_alerts, guarded_alerts, sign_in

SUPPLIER = os.environ.get("PO_SUPPLIER", "Midtown Computer Supplies")
CATEGORY = os.environ.get("PO_CATEGORY", "Computer Supplies")
QUANTITY = os.environ.get("PO_QUANTITY", "2")
UOM = os.environ.get("PO_UOM", "Each")
DESCRIPTION = os.environ.get("PO_DESCRIPTION", "TBox regression line")
BASE_PRICE = os.environ.get("PO_BASE_PRICE", "100")
AMENDED_DESCRIPTION = "Testing"
APPROVAL_TIMEOUT_S = int(os.environ.get("PO_APPROVAL_TIMEOUT_S", "600"))


def _amount(text: str) -> float:
    return float(re.sub(r"[^0-9.\-]", "", text))


def _submit(tb, fusion, expected: str) -> bool:
    """Click Submit and check the confirmation names `expected`, then close it.

    Returns False when the pod's CDN (Akamai) refused the page refresh that
    follows the save ("A connection to the server has failed. (status=403)").
    Fusion has saved and submitted the document by then but shows no
    confirmation, so the caller must check the outcome in the next step.
    """
    guard_native_alerts(tb)
    tb.web.page(title="*").button(text="Submit", tag="A", visible=True).click()
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        time.sleep(2)
        try:
            dialog = fusion.dialog()
            alerts = guarded_alerts(tb)
        except TBoxError:  # the page is reloading
            continue
        if dialog:
            assert expected in dialog.body_text, f"Unexpected confirmation: {dialog.body_text!r}"
            fusion.confirm_dialog("OK")
            fusion.wait_ready()
            return True
        if any("status=403" in a for a in alerts):
            print("The CDN refused the refresh after Submit; checking the result in the next step:", alerts)
            # The refused request leaves the page busy; load Fusion afresh.
            fusion.go_home()
            fusion.wait_ready()
            return False
    raise AssertionError(f"No confirmation within 60 s of Submit; recorded alerts: {guarded_alerts(tb)}")


def _search_order(fusion, po_number: str) -> dict:
    """Search Manage Orders for the order and return its result row."""
    fusion.navigate("Procurement > Purchase Orders")
    fusion.open_task("Manage Orders")
    fusion.wait_ready()
    fusion.expand_section("Search")
    fusion.fill("Order", po_number)
    fusion.select_lov("Supplier", SUPPLIER)
    fusion.click_action("Search > Search")
    fusion.wait_ready()
    row = fusion.table("Headers: Search Results").row_where({"Order": po_number}).values
    assert row["Supplier"] == SUPPLIER, row
    return row


def _open_order(fusion, po_number: str) -> None:
    """Open the order from the Manage Orders results."""
    fusion.table("Headers: Search Results").click_cell(po_number, "Order")
    fusion.wait_ready()
    assert fusion.page_title().startswith(f"Purchase Order: {po_number}"), fusion.page_title()


def _refresh_until(fusion, what: str, done) -> None:
    """Click Refresh on the open purchase order until `done()` is true."""
    deadline = time.monotonic() + APPROVAL_TIMEOUT_S
    while not done():
        if time.monotonic() > deadline:
            raise AssertionError(f"{what} not reached after {APPROVAL_TIMEOUT_S} s")
        time.sleep(10)
        fusion.click_action("Refresh")
        fusion.wait_ready()


def test_tc2_amend_purchase_order(tb) -> None:
    """TC-2: an open PO changed through a change order is Open again with the new line description."""
    fusion = sign_in(tb, "Buyer")

    with tb.group("Open Create Order"):
        fusion.navigate("Procurement > Purchase Orders")
        assert fusion.page_title().startswith("Overview - Purchase Orders"), fusion.page_title()
        fusion.open_task("Create Order")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Create Order", dialog

    with tb.group("Create the order header"):
        fusion.select_lov("Supplier", SUPPLIER)
        assert fusion.read("Supplier") == SUPPLIER
        assert fusion.read("Supplier Site"), "Supplier Site did not default"
        fusion.click_action("Create")
        fusion.wait_ready()
        title = fusion.page_title()
        match = re.search(r"Edit Document \(Purchase Order\): (\S+)", title)
        assert match, f"Unexpected page title {title!r}"
        po_number = match.group(1)
        assert fusion.read("Supplier") == SUPPLIER

    with tb.group("Add a line"):
        lines = fusion.table("Lines")
        lines.add_row()
        fusion.wait_ready()
        for column, value in [
            ("Category Name", CATEGORY),
            ("Quantity", QUANTITY),
            ("UOM", UOM),
            ("Description", DESCRIPTION),
            ("Base Price", BASE_PRICE),
        ]:
            lines.edit_cell("1", column, value)
            fusion.wait_ready()
        line = lines.record_at(1)
        assert line["Category Name"] == CATEGORY, line
        assert line["UOM"] == UOM, line
        assert line["Description"] == DESCRIPTION, line
        assert _amount(line["Base Price"]) == float(BASE_PRICE), line
        assert _amount(line["Ordered"]) == float(QUANTITY) * float(BASE_PRICE), line
        assert not fusion.errors(), fusion.errors()

    with tb.group("Submit the order"):
        _submit(tb, fusion, f"The document (Purchase Order) {po_number} was submitted for approval.")

    with tb.group("Find the order in Manage Orders"):
        row = _search_order(fusion, po_number)
        # qTest expects Pending Approval; on the demo pod approval can already be done.
        assert row["Status"] in ("Pending Approval", "Open"), row

    with tb.group("Open the order and wait until it is Open"):
        _open_order(fusion, po_number)
        _refresh_until(fusion, "Status Open", lambda: fusion.read("Status") == "Open")

    with tb.group("Edit through a change order"):
        fusion.click_menu("Actions > Edit")
        dialog = fusion.dialog()
        assert dialog and "create a change order" in dialog.body_text, dialog
        fusion.confirm_dialog("Yes")
        fusion.wait_ready()
        assert fusion.page_title().startswith(f"Edit Document (Purchase Order): {po_number}"), fusion.page_title()

    with tb.group("Amend the line description and submit"):
        fusion.table("Lines").click_cell("1", "Edit")
        fusion.wait_ready()
        fusion.fill("Description", AMENDED_DESCRIPTION)
        assert fusion.read("Description") == AMENDED_DESCRIPTION
        fusion.click_action("OK")
        fusion.wait_ready()
        assert fusion.table("Lines").read_cell("1", "Description") == AMENDED_DESCRIPTION
        # The change order's own required Description.
        fusion.fill("Description", AMENDED_DESCRIPTION)
        assert fusion.read("Description") == AMENDED_DESCRIPTION
        confirmed = _submit(tb, fusion, f"for document (Purchase Order) {po_number} was submitted for approval.")

    with tb.group("Wait until the change order is approved"):
        if not confirmed:
            # The amended line below shows whether the change order went through.
            _search_order(fusion, po_number)
            _open_order(fusion, po_number)
        assert fusion.page_title().startswith(f"Purchase Order: {po_number}"), fusion.page_title()
        _refresh_until(
            fusion,
            f"Line 1 Description {AMENDED_DESCRIPTION!r}",
            lambda: fusion.table("Lines").read_cell("1", "Description") == AMENDED_DESCRIPTION,
        )
        assert fusion.read("Status") == "Open"
