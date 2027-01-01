"""qTest TC-66 Create Project Change Order (Project to Close, Project Management).

As the Project Manager, create a change order for Dixon BI Implementation
with Amy Marlin as assessor, reviewer and approver, submit it for approval,
approve it, and close the change document.

Notes from the demo pod:
- Manage Change Orders opens from Project Management's Tasks panel for the
  project selected in My Projects.
- Submit for Approval warns that skipped steps lose their participants; the
  test answers Yes.
- Ticking Approver also ticks Implementor.
- After Close Change Document the change order leaves the default "Requiring
  attention" list; with Show = Completed it is listed with Stage Close,
  Status Completed. The first change of Show away from the default does not
  refresh the list, so the helper changes it twice.
"""

from __future__ import annotations

import os
import random
import string
import time

from fusion_common import (
    create_project_change_order,
    open_project_change_order,
    open_project_management_task,
    project_change_order_state,
    sign_in,
)

PROJECT = "Dixon BI Implementation"
PARTICIPANT = "Amy Marlin"


def test_tc66_create_project_change_order(tb) -> None:
    """TC-66 Create Project Change Order

    A project change order is submitted, approved and closed.
    """
    fusion = sign_in(tb, "Project Manager")
    name = "CO_" + "".join(random.choice(string.ascii_uppercase + string.digits) for _ in range(8))

    with tb.group(f"Create the change order {name}"):
        open_project_management_task(tb, fusion, PROJECT, "Manage Change Orders")
        create_project_change_order(tb, fusion, name, f"{name} created by the TC-66 test", PARTICIPANT)
        assert project_change_order_state(tb, fusion, name) == ("Create", "Draft")

    with tb.group("Submit it for approval"):
        open_project_change_order(tb, fusion, name)
        fusion.click_menu("Actions > Submit for Approval")
        fusion.wait_ready()
        dialog = fusion.dialog()
        assert dialog and "Yes" in dialog.buttons, dialog
        fusion.confirm_dialog("Yes")
        fusion.wait_ready()
        assert project_change_order_state(tb, fusion, name) == ("Approval", "In Progress")

    with tb.group("Approve it"):
        open_project_change_order(tb, fusion, name)
        fusion.click_action("Approve")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()
        assert project_change_order_state(tb, fusion, name) == ("Approval", "Approved")

    with tb.group("Close the change document"):
        open_project_change_order(tb, fusion, name)
        fusion.click_menu("Actions > Close Change Document")
        fusion.wait_ready()
        assert not fusion.errors() and not fusion.dialog(), fusion.errors() or fusion.dialog()
        # Reopen the list until the closed order shows under Completed (normally the first time).
        deadline = time.monotonic() + int(os.environ.get("ORACLE_FUSION_PROCESS_TIMEOUT_S", "600"))
        while True:
            open_project_management_task(tb, fusion, PROJECT, "Manage Change Orders")
            try:
                state = project_change_order_state(tb, fusion, name, show="Completed", timeout_s=20)
                break
            except AssertionError:
                assert time.monotonic() < deadline, f"{name} is not listed as Completed"
                time.sleep(30)
        assert state == ("Close", "Completed"), state
