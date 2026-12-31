"""qTest TC-30 Submit Supplier Registration Request (Procure to Pay, Supplier Management).

As the Supplier Administrator, register a new prospective supplier (company,
contact, address ABC) and check that its approval notification is pending
in the worklist.

Notes from the demo pod:
- Registration is a Redwood guided process in a new tab; its final button
  is Submit. Addresses are looked up through api.addressy.com, which this
  environment's network must allow.
- The questionnaire's compliance answer needs an attachment; a URL is
  attached. The contact email is an @example.com address.
- The approval task reaches the worklist a few minutes after Submit.
"""

from __future__ import annotations

import random

from fusion_common import register_supplier, sign_in, wait_for_worklist_task


def test_tc30_submit_supplier_registration(tb) -> None:
    """TC-30 Submit Supplier Registration Request

    A submitted supplier registration waits for approval in the worklist."""
    company = f"TBox Supplier {random.randint(10000, 99999)}"
    fusion = sign_in(tb, "Supplier Administrator")
    request = register_supplier(tb, fusion, company, f"Tbox{random.randint(1000, 9999)}")

    with tb.group("Find the approval notification"):
        title = wait_for_worklist_task(tb, fusion, request)
        assert f"Supplier Registration Request {request} for {company}" in title, title
