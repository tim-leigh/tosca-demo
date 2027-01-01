"""qTest TC-57 Create Business Plan without objective (Lead to Opportunity, Oracle Sales).

As the Sales Representative, create a Regional Draft business plan for the
account Orbita with Save and Close, and check that it is listed as Draft.

Notes from the demo pod:
- See TC-48: Business Plans opens from the home page's Business Plans link.
"""

from __future__ import annotations

import time

from fusion_common import create_business_plan, find_business_plans, sign_in

ACCOUNT = "Orbita"


def test_tc57_create_business_plan_without_objective(tb) -> None:
    """TC-57 Create Business Plan without objective

    A Draft business plan saved without objectives is listed.
    """
    fusion = sign_in(tb, "Sales Representative")
    plan = f"TBox Plan {time.strftime('%y%m%d%H%M%S')}"

    with tb.group(f"Create the business plan {plan}"):
        create_business_plan(tb, fusion, plan, ACCOUNT, save="Save and Close")

    with tb.group("Find the plan"):
        rows = find_business_plans(tb, fusion, plan)
        assert [(r["Name"], r["Status"]) for r in rows] == [(plan, "Draft")], rows
