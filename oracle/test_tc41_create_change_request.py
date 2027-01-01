"""qTest TC-41 Create Change Request (Project to Close, Project Management).

As the Project Manager, open Manage Change Requests for Dixon BI
Implementation, create a Medium change request with reason Technical Issue,
save it, and check it is listed when searching for its name.

Notes from the demo pod:
- The Tasks panel (right-hand icon on Project Management) opens Manage
  Change Requests in a new tab, for the project selected in My Projects.
- The qTest delete steps (delete the change request, search again) are left
  out: no deletes for now. Each run leaves its change request on the pod.
"""

from __future__ import annotations

import time

from fusion_common import create_change_request, open_project_management_task, redwood_rows, sign_in

PROJECT = "Dixon BI Implementation"


def test_tc41_create_change_request(tb) -> None:
    """TC-41 Create Change Request

    A new change request is listed for the project.
    """
    fusion = sign_in(tb, "Project Manager")
    stamp = time.strftime("%y%m%d%H%M%S")
    name = f"TBox CR {stamp}"
    number = f"TBXCR{stamp}"

    with tb.group(f"Open Manage Change Requests for {PROJECT}"):
        open_project_management_task(tb, fusion, PROJECT, "Manage Change Requests")

    with tb.group(f"Create the change request {name}"):
        create_change_request(tb, fusion, name, number, f"{name} created by the TC-41 test")

    with tb.group("Find the change request"):
        fusion.search("Try a name, number, or status", name)
        fusion.wait_ready()
        deadline = time.monotonic() + 60
        while not [r for r in redwood_rows(tb) if name in r]:
            assert time.monotonic() < deadline, redwood_rows(tb)
            time.sleep(3)
        first = redwood_rows(tb)[0]
        assert name in first and number in first and "Medium" in first, first
