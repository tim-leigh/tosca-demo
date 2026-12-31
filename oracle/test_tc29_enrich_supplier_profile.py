"""qTest TC-29 Enrich Supplier Profile After Registration (Procure to Pay, Supplier Management).

As the Supplier Administrator, register a new prospective supplier, approve
the registration from the worklist, find the new supplier in Manage
Suppliers, rename its address ABC to XYZ and submit the change. The change
is submitted as an internal profile change request.

Notes from the demo pod:
- See TC-30 for the registration (new tab, address lookup, attachment).
- The approval task reaches the worklist a few minutes after Submit, and the
  supplier shows up in Manage Suppliers soon after approval.
"""

from __future__ import annotations

import random
import time

from fusion_common import approve_in_worklist, register_supplier, sign_in, submit

ADDRESS_NAME = "XYZ"


def test_tc29_enrich_supplier_profile(tb) -> None:
    """TC-29 Enrich Supplier Profile After Registration

    An approved supplier's address can be renamed through a profile change request."""
    company = f"TBox Supplier {random.randint(10000, 99999)}"
    fusion = sign_in(tb, "Supplier Administrator")
    request = register_supplier(tb, fusion, company, f"Tbox{random.randint(1000, 9999)}")

    with tb.group("Approve the registration"):
        title = approve_in_worklist(tb, fusion, request)
        assert f"Registration Request {request}" in title, title

    with tb.group("Find the supplier in Manage Suppliers"):
        fusion.go_home()
        fusion.navigate("Procurement > Suppliers")
        fusion.open_task("Manage Suppliers")
        fusion.wait_ready()
        deadline = time.monotonic() + 600
        while True:
            fusion.fill("Keywords", company)
            fusion.click_action("Search")
            fusion.wait_ready()
            if fusion.table().row_count():
                break
            assert time.monotonic() < deadline, f"{company} is not in Manage Suppliers"
            time.sleep(20)
        fusion.table().click_cell(company, "Supplier")
        fusion.wait_ready()

    with tb.group("Edit the supplier"):
        fusion.click_action("Edit")
        fusion.wait_ready()
        assert fusion.page_title().startswith(f"Supplier: {company}"), fusion.page_title()
        assert fusion.read("Supplier") == company  # the name is editable in edit mode

    with tb.group(f"Rename address ABC to {ADDRESS_NAME}"):
        fusion.open_tab("Addresses")
        fusion.wait_ready()
        fusion.table("Addresses").click_row("ABC")  # opens the address for editing
        fusion.wait_ready()
        fusion.fill("Address Name", ADDRESS_NAME)
        assert fusion.read("Address Name") == ADDRESS_NAME
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert fusion.table("Addresses").record_at(1)["Address Name"] == ADDRESS_NAME

    with tb.group("Submit the change"):
        text = submit(tb, fusion, "Internal profile change request", tag=None)
        assert "was submitted" in text, text
