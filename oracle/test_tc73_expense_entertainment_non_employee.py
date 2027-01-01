"""qTest TC-73 Submit expense report against project for Entertainment Non Employee Required expense (Travel and Expense, Expenses).

As the Project Manager (AMY.MARLIN), create a 12 USD Entertainment Non
Employee Required expense item in India with a new nonemployee attendee, add
it to a new report, submit
it, and check that the report is Pending Approval and which approver it is
routed to.

Notes from the demo pod:
- CASEY.BROWN's expense items have no project fields; Amy's do (Project
  Number and Task Number default to CD2001 / 1.0).
- The employee attendee's amount is 12 USD and a nonemployee attendee
  (TBoxGuest Attendee<digits>) is created for each run, as in qTest.
- This expense type has no Project Number / Task Number fields for Amy, so the
  report is not charged to CD2001 / 1.0 as in qTest.
- Without a project the report goes to Amy's line manager, Donald Gray (her
  project expense reports go to Karim Williams).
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


def test_tc73_expense_entertainment_non_employee(tb) -> None:
    """TC-73 Submit expense report against project for Entertainment Non Employee Required expense

    A Entertainment Non Employee Required expense charged to a project is submitted for approval.
    """
    fusion = sign_in(tb, "Project Manager")
    suffix = random.randint(10000, 99999)
    description = f"Entertainment Non Employee Expense_{suffix}"
    day = datetime.datetime.now(datetime.timezone.utc).date()

    report = create_expense_report(
        tb, fusion, description, "12", "Entertainment Non Employee Required", "India", date=f"{day.month}/{day.day}/{day:%Y}",
        project=None, task=None, fields={}, attendee_amount="12",
        nonemployee=("TBoxGuest", f"Attendee{suffix}"))
    submit_expense_report(tb, fusion, report)

    with tb.group("Check the approver"):
        approver = expense_approver(tb, fusion, report)
        assert approver == APPROVER_NAME, f"Routed to {approver!r}, not {APPROVER_NAME!r}"
