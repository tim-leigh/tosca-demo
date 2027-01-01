"""qTest TC-47 Create Issue (Project to Close, Project Management).

As the Project Manager, open Manage Issues for Dixon BI Implementation,
create a General, Medium, New issue due today, and check it is found when
searching for its summary.

Notes from the demo pod:
- The Tasks panel on Project Management has Manage Issues (no Create Issue);
  the test creates the issue with its Create button.
- Manage Issues' default "Open action items" filter hides the new issue, so
  the test removes that filter before searching.
- "Today" is the runner's UTC date, which the pod uses for this page.
- The qTest delete steps (delete the issue, search again) are left out: no
  deletes for now. Each run leaves its issue on the pod.
"""

from __future__ import annotations

import datetime
import time

from fusion_common import create_project_issue, find_project_issue, open_project_management_task, sign_in

PROJECT = "Dixon BI Implementation"


def test_tc47_create_issue(tb) -> None:
    """TC-47 Create Issue

    A new project issue is found by its summary.
    """
    fusion = sign_in(tb, "Project Manager")
    summary = f"TBox Issue {time.strftime('%y%m%d%H%M%S')}"
    day = datetime.datetime.now(datetime.timezone.utc).date()
    today = f"{day.month}/{day.day}/{day:%y}"

    with tb.group(f"Open Manage Issues for {PROJECT}"):
        open_project_management_task(tb, fusion, PROJECT, "Manage Issues")

    with tb.group(f"Create the issue {summary}"):
        create_project_issue(tb, fusion, summary, today, f"{summary} created by the TC-47 test")

    with tb.group("Find the issue"):
        row = find_project_issue(tb, fusion, summary)
        assert row.startswith(f"Medium {summary} Status New Owner"), row
        assert "General" in row and row.endswith(f"Due {today}"), row
