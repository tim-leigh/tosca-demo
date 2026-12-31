"""qTest TC-40 Assign resources to project tasks (Project to Close, Project Management).

As the Project Manager, create a project (1/1/26 to 6/30/26), add two tasks
with a labor resource each and two milestones to its plan, save it, and check
that every task and milestone is in the plan and that each task lists its
resource.

Notes from the demo pod:
- Project Management has no Create Project here, and projects created in
  Project Financial Management do not show up in Project Management's list,
  so the test builds the plan in Project Financial Management > Manage
  Financial Project Plan (Create Task > Subtask / Milestone as Peer, and the
  task's Manage Resources dialog) instead of the Project Management Gantt.
- The project comes from the "US East Billable no burden" template, whose
  tasks stay in the plan next to the test's own.
"""

from __future__ import annotations

import os
import time

from fusion_common import (
    _plan_rows,
    add_plan_task,
    assign_task_resource,
    create_financial_project,
    sign_in,
    task_resources,
)

TEMPLATE = os.environ.get("PROJECT_TEMPLATE", "US East Billable no burden")
MANAGER = os.environ.get("PROJECT_MANAGER_NAME", "Marlin, Amy")
RESOURCE = os.environ.get("PROJECT_TASK_RESOURCE", "Amy Marlin")

TASKS = [("10.0", "TBox Design", "1/5/26", "2/27/26"), ("11.0", "TBox Build", "3/2/26", "5/29/26")]
MILESTONES = [("12.0", "TBox Design Complete", "2/27/26"), ("13.0", "TBox Go Live", "6/30/26")]


def test_tc40_assign_resources_to_project_tasks(tb) -> None:
    """TC-40 Assign resources to project tasks

    Tasks with labor resources and milestones are saved in a new project's plan.
    """
    fusion = sign_in(tb, "Project Manager")
    stamp = time.strftime("%y%m%d%H%M%S")
    project = f"TBox Project {stamp}"

    with tb.group(f"Create the project {project}"):
        create_financial_project(tb, fusion, project, f"TBX{stamp}", "1/1/26", "6/30/26", TEMPLATE, MANAGER)

    previous = project
    for number, name, start, finish in TASKS:
        with tb.group(f"Add task {name} with resource {RESOURCE}"):
            add_plan_task(tb, fusion, "Subtask" if previous == project else "Peer Task", previous, number, name, start, finish)
            assign_task_resource(tb, fusion, name, RESOURCE, "40")
            previous = name

    for number, name, finish in MILESTONES:
        with tb.group(f"Add milestone {name}"):
            add_plan_task(tb, fusion, "Milestone as Peer", previous, number, name, finish, finish)
            previous = name

    with tb.group("Save the plan and review it"):
        fusion.click_action("Save")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()
        plan = {r["Task Name"]: r for r in _plan_rows(fusion)}
        for number, name, start, finish in TASKS:
            assert (plan[name]["Task Number"], plan[name]["Planned Start Date"], plan[name]["Planned Finish Date"]) == (number, start, finish), plan[name]
            assert task_resources(tb, fusion, name) == [RESOURCE], name
        for number, name, finish in MILESTONES:
            assert (plan[name]["Task Number"], plan[name]["Planned Start Date"], plan[name]["Planned Finish Date"]) == (number, finish, finish), plan[name]
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()
