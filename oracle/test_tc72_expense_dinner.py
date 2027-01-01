"""qTest TC-72 Submit expense report against project for Dinner expense (Travel and Expense, Expenses).

As the Project Manager (AMY.MARLIN), create a 35 USD Dinner expense item in
India charged to project CD2001, task 1.0, add it to a new report, submit
it, and check that the report is Pending Approval and which approver it is
routed to.

Notes from the demo pod:
- CASEY.BROWN's expense items have no project fields; Amy's do (Project
  Number and Task Number default to CD2001 / 1.0).
- The expense is itemized as one Dinner Employee Attendee line of 35 USD, and
  the employee attendee's amount is 35 USD, as in qTest.
- Unlike the other project expenses (Karim Williams), this Dinner report is
  routed to Amy's line manager, Donald Gray.
- The qTest clean-up steps (withdraw and delete the report, delete the item)
  are left out: no deletes for now. Each run leaves its submitted report.
- Reports with the same type, date and amount as an earlier run raise a
  Duplicate Expenses dialog, which the test answers with Keep these expenses.
"""

from __future__ import annotations

import datetime
import os
import random

from fusion_common import create_expense_report, expense_approver, sign_in, submit_expense_report

APPROVER_NAME = os.environ.get("PROJECT_EXPENSE_APPROVER_NAME", "Donald Gray")
PROJECT, TASK = "CD2001", "1.0"


def test_tc72_expense_dinner(tb) -> None:
    """TC-72 Submit expense report against project for Dinner expense

    A Dinner expense charged to a project is submitted for approval.
    """
    fusion = sign_in(tb, "Project Manager")
    suffix = random.randint(10000, 99999)
    description = f"Dinner Expense_{suffix}"
    day = datetime.datetime.now(datetime.timezone.utc).date()

    report = create_expense_report(
        tb, fusion, description, "35", "Dinner", "India", date=f"{day.month}/{day.day}/{day:%Y}",
        project=PROJECT, task=TASK, fields={}, attendee_amount="35",
        itemization=[("Dinner Employee Attendee", "35")])
    submit_expense_report(tb, fusion, report)

    with tb.group("Check the approver"):
        approver = expense_approver(tb, fusion, report)
        assert approver == APPROVER_NAME, f"Routed to {approver!r}, not {APPROVER_NAME!r}"
