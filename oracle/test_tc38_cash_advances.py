"""qTest TC-38 Cash Advances (Travel and Expense, Expenses).

As the employee, request a Travel cash advance for a trip from yesterday to
today and submit it; check it is routed to the expense approver. The
approver approves it from the worklist, and the employee then sees the
advance as Pending auditor approval.

Notes from the demo pod:
- Casey's cash advances go to Anita Kennedy (EXPENSE_APPROVER).
"""

from __future__ import annotations

import datetime
import os
import random

from fusion_common import (
    approve_in_worklist,
    cash_advance_status,
    expense_approver,
    request_cash_advance,
    sign_in,
    switch_user,
    wait_for_status,
)

APPROVER_NAME = os.environ.get("EXPENSE_APPROVER_NAME", "Anita Kennedy")
AMOUNT = os.environ.get("CASH_ADVANCE_AMOUNT", "150")


def _date(day: datetime.date) -> str:
    return f"{day.month}/{day.day}/{day:%y}"


def test_tc38_cash_advances(tb) -> None:
    """TC-38 Cash Advances

    An approved travel cash advance moves on to Pending auditor approval.
    """
    fusion = sign_in(tb, "Employee")
    today = datetime.date.today()
    purpose = f"TBox travel advance {random.randint(10000, 99999)}"

    advance = request_cash_advance(tb, fusion, AMOUNT, purpose, _date(today - datetime.timedelta(days=1)), _date(today))

    with tb.group("Note the approver"):
        approver = expense_approver(tb, fusion, advance)
        assert approver == APPROVER_NAME, f"Routed to {approver!r}, not {APPROVER_NAME!r}"

    with tb.group("Approve as the Expense Approver"):
        fusion = switch_user(tb, fusion, "Expense Approver")
        title = approve_in_worklist(tb, fusion, advance)
        assert advance in title, title

    with tb.group("Check the advance is Pending auditor approval"):
        fusion = switch_user(tb, fusion, "Employee")
        wait_for_status(f"advance {advance} Pending auditor approval", lambda: cash_advance_status(tb, fusion, advance), "Pending auditor approval")
