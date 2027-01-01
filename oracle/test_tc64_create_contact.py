"""qTest TC-64 Create Contact (Lead to Opportunity, Oracle Sales).

As the Sales Representative, create a contact for the account Astil
Electronique in A and M College (US) from the Sales home page's Quick
Actions, save it, check its name and email, and save and close it.

Notes from the demo pod:
- The email uses @example.com instead of qTest's @test.com (test data
  rule: no real-looking mail domains).
"""

from __future__ import annotations

import time

from fusion_common import create_contact, sign_in

ACCOUNT = "Astil Electronique"
CITY = "A and M College"


def test_tc64_create_contact(tb) -> None:
    """TC-64 Create Contact

    A contact created from Quick Actions keeps its name and email.
    """
    fusion = sign_in(tb, "Sales Representative")
    stamp = time.strftime("%y%m%d%H%M%S")
    first, last = f"TBox{stamp}", "Contact"
    email = f"{first.lower()}@example.com"

    with tb.group(f"Create the contact {first} {last}"):
        saved = create_contact(tb, fusion, first, last, ACCOUNT, CITY, email)
        assert saved == {"First Name": first, "Last Name": last, "Email": email}, saved

    with tb.group("Save and close the contact"):
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors() and not fusion.dialog(), fusion.errors() or fusion.dialog()
