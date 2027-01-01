"""qTest TC-80 Create Bank Account Transfer (Record to Report, Cash Management).

As the Cash Manager (PHILIP.CAWLEY), submit a 1 USD transfer between two
internal bank accounts and find it with the right amount in Manage Bank
Account Transfers.

Notes from the demo pod:
- The qTest test data attachment is missing; the test uses BofA-2869 to
  Bofa-2870 (both USD, Bank of America), US1 Business Unit, payment method
  Electronic and payment profile BOFA ISO20022 CGI, and 1 USD.
- Business Unit becomes required once both accounts are set.
- The test stops where qTest does (Submit, Yes, search, Done). The transfer
  shows Pending Approval and then, without any action, Settlement in Process
  with "Pending action to address payment validation errors". The test does
  not take action on it, so no payment file is created. Each run leaves one
  such transfer.
"""

from __future__ import annotations

import os

from fusion_common import create_bank_account_transfer, find_bank_account_transfer, sign_in

FROM_ACCOUNT = os.environ.get("CASH_TRANSFER_FROM_ACCOUNT", "BofA-2869")
TO_ACCOUNT = os.environ.get("CASH_TRANSFER_TO_ACCOUNT", "Bofa-2870")
BUSINESS_UNIT = "US1 Business Unit"
PAYMENT_METHOD = "Electronic"
PAYMENT_PROFILE = "BOFA ISO20022 CGI"
AMOUNT = "1"


def test_tc80_create_bank_account_transfer(tb) -> None:
    """TC-80 Create Bank Account Transfer

    A transfer between two internal bank accounts is submitted and found with its amount.
    """
    fusion = sign_in(tb, "Cash Manager")
    number = create_bank_account_transfer(
        tb, fusion, FROM_ACCOUNT, TO_ACCOUNT, AMOUNT, BUSINESS_UNIT, PAYMENT_METHOD, PAYMENT_PROFILE
    )
    print("Transfer number:", number)

    row = find_bank_account_transfer(tb, fusion, number)
    print("Manage Bank Account Transfers:", row)
    assert (row["From Account"], row["To Account"], row["Amount"], row["Currency"]) == (
        FROM_ACCOUNT, TO_ACCOUNT, "1.00", "USD"
    ), row
    assert row["Status"], row

    fusion.click_action("Done")
    fusion.wait_ready()
    assert fusion.page_title().startswith("Cash Balances"), fusion.page_title()
