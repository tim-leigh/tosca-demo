"""qTest TC-39 Reject expense (Travel and Expense, Expenses).

As the employee, create a 500 USD Conference expense in India, add it to a
new report and submit it; check the report is routed to the expense approver.
The approver rejects it from the worklist, and the employee then sees the
report as Rejected.

Notes from the demo pod:
- CASEY.BROWN's expense items have no Project Number or Task Number fields, so
  the report is not charged to project CD2001 / task 1.0 as in qTest.
- Casey's reports go to Anita Kennedy (EXPENSE_APPROVER).
- The qTest clean-up step (delete the report and the item) is left out: the
  tests never delete data.
"""

from __future__ import annotations

import os
import random

from fusion_common import (
    approve_in_worklist,
    create_expense_report,
    expense_approver,
    expense_report_status,
    sign_in,
    submit_expense_report,
    switch_user,
    wait_for_status,
)

APPROVER_NAME = os.environ.get("EXPENSE_APPROVER_NAME", "Anita Kennedy")


def test_tc39_reject_expense(tb) -> None:
    """TC-39 Reject expense

    An expense report rejected by the expense approver is Rejected.
    """
    fusion = sign_in(tb, "Employee")
    description = f"India Conference_{random.randint(10000, 99999)}"

    report = create_expense_report(tb, fusion, description, "500")
    submit_expense_report(tb, fusion, report)

    with tb.group("Note the approver"):
        approver = expense_approver(tb, fusion, report)
        assert approver == APPROVER_NAME, f"Routed to {approver!r}, not {APPROVER_NAME!r}"

    with tb.group("Reject as the Expense Approver"):
        fusion = switch_user(tb, fusion, "Expense Approver")
        title = approve_in_worklist(tb, fusion, report, action="Reject")
        assert report in title, title

    with tb.group("Check the report is Rejected"):
        fusion = switch_user(tb, fusion, "Employee")
        wait_for_status(f"report {report} Rejected", lambda: expense_report_status(tb, fusion, report), "Rejected")
