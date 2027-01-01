"""qTest TC-42 Create , Verify and Delete Task from Lead (Lead to Opportunity, Oracle Sales).

As the Sales Representative, create a qualified lead, add a Meeting task to
it from the Leads list, and check the task in the lead's Activities and in
the task itself.

Notes from the demo pod:
- Uses the same lead data as TC-34 (no test data attachment on the case).
- "Today" is the pod's date, taken from the new lead's Creation Date: the pod
  runs on US Pacific time, which can be a day behind the runner's clock.
- The qTest delete steps (Delete Task, check it is gone) are left out: no
  deletes for now. Each run leaves its lead and task on the pod.
"""

from __future__ import annotations

import os
import time

from fusion_common import (
    create_lead,
    create_lead_task,
    open_lead_activities,
    search_sales_list,
    sign_in,
)

ACCOUNT = os.environ.get("LEAD_ACCOUNT", "Apex Graphics")
PRODUCT_GROUP = os.environ.get("LEAD_PRODUCT_GROUP", "Business Laptops")
CITY = os.environ.get("LEAD_CITY", "San Francisco")


def test_tc42_create_verify_delete_task_from_lead(tb) -> None:
    """TC-42 Create , Verify and Delete Task from Lead

    A task created from a lead shows in its activities with its values.
    """
    fusion = sign_in(tb, "Sales Representative")
    lead = f"TBox Lead {time.strftime('%y%m%d%H%M%S')}"
    subject = f"{lead}Task"

    create_lead(tb, fusion, lead, ACCOUNT, PRODUCT_GROUP, CITY)

    with tb.group("Find the lead"):
        rows = search_sales_list(tb, fusion, lead)
        assert len(rows) == 1 and rows[0]["Existing Account"] == ACCOUNT, rows
        today = rows[0]["Creation Date"].split()[0]  # the pod's date, e.g. 12/31/26

    with tb.group(f"Create the task {subject}"):
        create_lead_task(tb, fusion, lead, subject, today)

    with tb.group("Check the task in the lead's activities"):
        activities = open_lead_activities(tb, fusion, lead)
        task = [a for a in activities if a["Subject"] == subject]
        assert len(task) == 1, activities
        assert (task[0]["Activity"], task[0]["Date"], task[0]["Type"], task[0]["Priority"]) == (
            "Task", today, "Meeting", "Medium"), task[0]
        fusion.click_action(subject)
        fusion.wait_ready()
        for label, value in [("Subject", subject), ("Due Date", today), ("Type", "Meeting"),
                             ("Priority", "Medium"), ("Status", "Not started")]:
            assert fusion.read(label) == value, (label, fusion.read(label))
