"""qTest TC-54 Submit expense report against project for Car Rent Fuel expense (Travel and Expense, Expenses).

As the Project Manager (AMY.MARLIN), create a 55 USD Car Rental - Fuel expense item in
India charged to project CD2001, task 1.0, add it to a new report, submit
it, and check that the report is Pending Approval and which approver it is
routed to.

Notes from the demo pod:
- CASEY.BROWN's expense items have no project fields; Amy's do (Project
  Number and Task Number default to CD2001 / 1.0).
- Amy's project expense reports are routed to Karim Williams.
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

APPROVER_NAME = os.environ.get("PROJECT_EXPENSE_APPROVER_NAME", "Karim Williams")
PROJECT, TASK = "CD2001", "1.0"


def test_tc54_expense_car_rent_fuel(tb) -> None:
    """TC-54 Submit expense report against project for Car Rent Fuel expense

    A Car Rental - Fuel expense charged to a project is submitted for approval.
    """
    fusion = sign_in(tb, "Project Manager")
    suffix = random.randint(10000, 99999)
    description = f"Car Rent Fuel Expense_{suffix}"
    day = datetime.datetime.now(datetime.timezone.utc).date()

    report = create_expense_report(
        tb, fusion, description, "55", "Car Rental - Fuel", "India", date=f"{day.month}/{day.day}/{day:%Y}",
        project=PROJECT, task=TASK, fields={"Merchant Name": "Uber"}, attendee_amount=None)
    submit_expense_report(tb, fusion, report)

    with tb.group("Check the approver"):
        approver = expense_approver(tb, fusion, report)
        assert approver == APPROVER_NAME, f"Routed to {approver!r}, not {APPROVER_NAME!r}"
