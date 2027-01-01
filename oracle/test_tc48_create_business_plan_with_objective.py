"""qTest TC-48 Create Business Plan with objective (Lead to Opportunity, Oracle Sales).

As the Sales Representative, create a Regional Draft business plan for the
account Orbita, add a Marketing Event objective to it, save both, and check
the objective in the plan and the plan in the Business Plans list.

Notes from the demo pod:
- Business Plans opens from the home page's Business Plans app link; the
  plan and its objective open in dialogs on that page.
- The period defaults to the current year.
"""

from __future__ import annotations

import time

from fusion_common import add_plan_objective, create_business_plan, find_business_plans, sign_in

ACCOUNT = "Orbita"
OBJECTIVE_TYPE = "Marketing Event"


def test_tc48_create_business_plan_with_objective(tb) -> None:
    """TC-48 Create Business Plan with objective

    A Draft business plan with a Marketing Event objective is listed.
    """
    fusion = sign_in(tb, "Sales Representative")
    stamp = time.strftime("%y%m%d%H%M%S")
    plan = f"TBox Plan {stamp}"
    objective = f"TBox Objective {stamp}"

    with tb.group(f"Create the business plan {plan}"):
        create_business_plan(tb, fusion, plan, ACCOUNT)

    with tb.group(f"Add the objective {objective}"):
        add_plan_objective(tb, fusion, objective, OBJECTIVE_TYPE)
        objectives = fusion.table("Objectives")
        rows = [objectives.record_at(i) for i in range(1, objectives.row_count() + 1)]
        assert [(r["Name"], r["Type"]) for r in rows] == [(objective, OBJECTIVE_TYPE)], rows

    with tb.group("Save the plan and find it"):
        fusion.confirm_dialog("Save and Close")
        fusion.wait_ready()
        assert not fusion.dialog() and not fusion.errors(), fusion.dialog() or fusion.errors()
        rows = find_business_plans(tb, fusion, plan)
        assert [(r["Name"], r["Status"]) for r in rows] == [(plan, "Draft")], rows
