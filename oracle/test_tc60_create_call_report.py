"""qTest TC-60 Create Call Report (Lead to Opportunity, Oracle Sales).

As the Sales Representative, create a call report from the Sales home page's
Quick Actions (not private, outcome Call answered, type Call), save it, check
its details, and save and close it.
"""

from __future__ import annotations

import time

from fusion_common import create_call_report, sign_in


def test_tc60_create_call_report(tb) -> None:
    """TC-60 Create Call Report

    A call report created from Quick Actions keeps its subject, outcome and type.
    """
    fusion = sign_in(tb, "Sales Representative")
    subject = f"TBox Call {time.strftime('%y%m%d%H%M%S')}"

    with tb.group(f"Create the call report {subject}"):
        details = create_call_report(tb, fusion, subject)
        assert details == {"Subject": subject, "Private": "false", "Outcome": "Call answered", "Type": "Call"}, details

    with tb.group("Save and close the call report"):
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors() and not fusion.dialog(), fusion.errors() or fusion.dialog()
        assert not fusion.page_title().startswith("Create Call Report"), fusion.page_title()
