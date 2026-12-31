"""qTest TC-33 Approve expense (Travel and Expense, Expenses).

As the employee, create a 200 USD Conference expense in India, add it to a
new report and submit it; check the report is routed to the expense approver.
The approver approves it from the worklist, and the employee then sees the
report as Ready for payment.

Notes from the demo pod:
- CASEY.BROWN's expense items have no Project Number or Task Number fields, so
  the report is not charged to project CD2001 / task 1.0 as in qTest.
- Casey's reports go to Anita Kennedy (EXPENSE_APPROVER).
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
EXPECTED_STATUS = os.environ.get("EXPENSE_APPROVED_STATUS", "Ready for payment")


def test_tc33_approve_expense(tb) -> None:
    """TC-33 Approve expense

    An expense report approved by the expense approver is Ready for payment.
    """
    fusion = sign_in(tb, "Employee")
    description = f"India Conference_{random.randint(10000, 99999)}"

    report = create_expense_report(tb, fusion, description, "200")
    submit_expense_report(tb, fusion, report)

    with tb.group("Note the approver"):
        approver = expense_approver(tb, fusion, report)
        assert approver == APPROVER_NAME, f"Routed to {approver!r}, not {APPROVER_NAME!r}"

    with tb.group("Approve as the Expense Approver"):
        fusion = switch_user(tb, fusion, "Expense Approver")
        title = approve_in_worklist(tb, fusion, report)
        assert report in title, title

    with tb.group(f"Check the report is {EXPECTED_STATUS}"):
        fusion = switch_user(tb, fusion, "Employee")
        wait_for_status(f"report {report} {EXPECTED_STATUS}", lambda: expense_report_status(tb, fusion, report), EXPECTED_STATUS)
