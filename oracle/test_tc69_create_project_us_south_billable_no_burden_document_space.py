"""qTest TC-69 Create new project with 'US South Billable no Burden - Document Space' template (Project to Close, Project Financial Management).

As the Project Manager, create a project from the "US South Billable no Burden - Document Space" template
(10/1/2025 to 12/31/2025, project manager Marlin, Amy), find it in My
Projects, change its status to Active, and check the status.

Notes from the demo pod:
- The Create Project dialog (Manage Projects > Create) has Save and Continue
  rather than Save and Close; it opens the project's financial plan, which
  the test closes with Save and Close.
- A new project from this template starts as Approved.
"""

from __future__ import annotations

import time

from fusion_common import change_project_status, create_financial_project, my_financial_project, sign_in

TEMPLATE = "US South Billable no Burden - Document Space"
MANAGER = "Marlin, Amy"


def test_tc69_create_project_us_south_billable_no_burden_document_space(tb) -> None:
    """TC-69 Create new project with 'US South Billable no Burden - Document Space' template.

    A project created from the template can be made Active.
    """
    fusion = sign_in(tb, "Project Manager")
    stamp = time.strftime("%y%m%d%H%M%S")
    name = f"TBox Project 69 {stamp}"

    with tb.group(f"Create the project {name} from {TEMPLATE}"):
        create_financial_project(tb, fusion, name, f"TBX69{stamp}", "10/1/25", "12/31/25", TEMPLATE, MANAGER)
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()

    with tb.group("Find the project"):
        row = my_financial_project(fusion, name)
        assert (row["Project Manager"], row["Start Date"], row["Finish Date"]) == (MANAGER, "10/1/25", "12/31/25"), row

    with tb.group("Change the project status to Active"):
        change_project_status(fusion, name, "Active")
        assert my_financial_project(fusion, name)["Project Status"] == "Active"
