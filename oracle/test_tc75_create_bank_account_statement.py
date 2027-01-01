"""qTest TC-75 Create Bank Account Statement (Record to Report, Cash Management).

As the Cash Manager (PHILIP.CAWLEY), create a manual bank statement with one
statement line and a closing balance, then find it in Manage Bank Statements
and open it.

Notes from the demo pod:
- The qTest test data attachment is missing; the test uses bank account
  BofA-2869, the pod's current date, transaction code 195 (Incoming Money
  Transfer), flow indicator Credit and a 10 USD amount, which is also the
  closing booked (CLBD) balance.
- The Statement ID is unique per run (TBXSTMT-<stamp>). Nothing is
  reconciled and nothing is deleted, so each run leaves one unreconciled
  manual statement on the account.
"""

from __future__ import annotations

import datetime
import os

from fusion_common import create_bank_statement, find_bank_statement, open_bank_statement, sign_in

BANK_ACCOUNT = os.environ.get("CASH_BANK_ACCOUNT", "BofA-2869")
AMOUNT = "10"


def test_tc75_create_bank_account_statement(tb) -> None:
    """TC-75 Create Bank Account Statement

    A manual bank statement with one line and balances is created and found again.
    """
    fusion = sign_in(tb, "Cash Manager")
    now = datetime.datetime.now(datetime.timezone.utc)
    statement_id = f"TBXSTMT-{now:%m%d%H%M%S}"
    date = f"{now.month}/{now.day}/{now:%y}"

    lines = create_bank_statement(tb, fusion, BANK_ACCOUNT, statement_id, date, AMOUNT)
    print("Statement lines:", lines)
    assert any("10.00" in r.values() for r in lines), f"Line with amount {AMOUNT} not listed: {lines}"

    row = find_bank_statement(tb, fusion, statement_id)
    print("Manage Bank Statements:", row)
    assert row["parent"] == BANK_ACCOUNT, row
    assert row["Entry Type"] == "Manual", row

    assert open_bank_statement(tb, fusion, statement_id) == statement_id
    assert "Manage Bank Statements" in fusion.page_title()
