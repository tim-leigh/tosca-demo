"""qTest TC-58 Create new project with 'US Billable with Multilevel PRBS for PEM Integration' template (Project to Close, Project Financial Management).

As the Project Manager, create a project from the "US Billable with Multilevel PRBS for PEM Integration" template
(10/1/2025 to 12/31/2025, project manager Marlin, Amy), find it in My
Projects, change its status to Active, and check the status.

Notes from the demo pod:
- The Create Project dialog (Manage Projects > Create) has Save and Continue
  rather than Save and Close; it opens the project's financial plan, which
  the test closes with Save and Close.
- A new project from this template already starts as Active, so there is no
  status to change (Change Status offers Active_1 and others, not Active);
  the test checks the status is Active.
"""

from __future__ import annotations

import time

from fusion_common import change_project_status, create_financial_project, my_financial_project, sign_in

TEMPLATE = "US Billable with Multilevel PRBS for PEM Integration"
MANAGER = "Marlin, Amy"


def test_tc58_create_project_us_billable_multilevel_prbs_pem(tb) -> None:
    """TC-58 Create new project with 'US Billable with Multilevel PRBS for PEM Integration' template.

    A project created from the template is Active.
    """
    fusion = sign_in(tb, "Project Manager")
    stamp = time.strftime("%y%m%d%H%M%S")
    name = f"TBox Project 58 {stamp}"

    with tb.group(f"Create the project {name} from {TEMPLATE}"):
        create_financial_project(tb, fusion, name, f"TBX58{stamp}", "10/1/25", "12/31/25", TEMPLATE, MANAGER)
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()

    with tb.group("Find the project"):
        row = my_financial_project(fusion, name)
        assert (row["Project Manager"], row["Start Date"], row["Finish Date"]) == (MANAGER, "10/1/25", "12/31/25"), row

    with tb.group("Make sure the project status is Active"):
        change_project_status(fusion, name, "Active")  # no change needed: this template starts Active
        assert my_financial_project(fusion, name)["Project Status"] == "Active"
