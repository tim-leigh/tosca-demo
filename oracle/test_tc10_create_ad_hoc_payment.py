"""qTest TC-10 Create Ad Hoc Payment (Procure to Pay, Cash Management).

As the Cash Manager, create and submit a 1 USD ad hoc payment from BofA-2869
to Advance Research Inc, then find it in Manage Ad Hoc Payments.

Notes from the demo pod:
- Ad hoc payments live in the Cash Management > Cash Balances work area
  (there is no separate Ad Hoc Payments item in the navigator).
- Manage Ad Hoc Payments has no search fields; it lists the recent
  payments, and the test finds its number in that table.
- A new payment shows Status Pending Approval.
"""

from __future__ import annotations

import os
import re

from fusion_common import amount, sign_in

FROM_ACCOUNT = os.environ.get("ADHOC_FROM_ACCOUNT", "BofA-2869")
PAYEE = os.environ.get("ADHOC_PAYEE", "Advance Research Inc")
PAYEE_ACCOUNT = os.environ.get("ADHOC_PAYEE_ACCOUNT", "Advance Research Inc")
PAYMENT_AMOUNT = "1"
BUSINESS_UNIT = os.environ.get("ADHOC_BUSINESS_UNIT", "US1 Business Unit")
PAYMENT_METHOD = "Electronic"
PAYMENT_PROFILE = os.environ.get("ADHOC_PAYMENT_PROFILE", "SWIFT MT100")


def test_tc10_create_ad_hoc_payment(tb) -> None:
    """TC-10 Create Ad Hoc Payment

    A submitted ad hoc payment is listed in Manage Ad Hoc Payments with its payee and amount."""
    fusion = sign_in(tb, "Cash Manager")

    with tb.group("Open Create Ad Hoc Payment"):
        fusion.navigate("nv_itemNode_cash_management_cash_balances")
        assert fusion.page_title().startswith("Cash Balances"), fusion.page_title()
        fusion.open_task("Create Ad Hoc Payment")
        assert fusion.page_title().startswith("Create Ad Hoc Payment"), fusion.page_title()

    with tb.group("Enter the payment"):
        fusion.select_lov("From Account", FROM_ACCOUNT)
        fusion.select_lov("Payee", PAYEE)
        fusion.select_lov("Payee Account", PAYEE_ACCOUNT)
        fusion.fill("Payment Amount", PAYMENT_AMOUNT)
        fusion.select_lov("Business Unit", BUSINESS_UNIT)
        fusion.select_lov("Payment Method", PAYMENT_METHOD)
        fusion.select_lov("Payment Profile", PAYMENT_PROFILE)
        fusion.wait_ready()
        for label, value in [
            ("From Account", FROM_ACCOUNT),
            ("Payee", PAYEE),
            ("Payee Account", PAYEE_ACCOUNT),
            ("Business Unit", BUSINESS_UNIT),
            ("Payment Method", PAYMENT_METHOD),
            ("Payment Profile", PAYMENT_PROFILE),
        ]:
            assert fusion.read(label) == value, (label, fusion.read(label))
        assert amount(fusion.read("Payment Amount")) == float(PAYMENT_AMOUNT)
        assert not fusion.errors(), fusion.errors()

    with tb.group("Submit and confirm"):
        fusion.click_action("Submit")
        dialog = fusion.dialog()
        assert dialog and "An ad hoc payment will be submitted" in dialog.body_text, dialog
        match = re.search(r"Ad Hoc Payment Number (\d+)", dialog.body_text)
        assert match, dialog.body_text
        number = match.group(1)
        assert FROM_ACCOUNT in dialog.body_text and PAYEE_ACCOUNT in dialog.body_text, dialog.body_text
        fusion.confirm_dialog("Yes")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()
        assert fusion.page_title().startswith("Cash Balances"), fusion.page_title()

    with tb.group("Find the payment in Manage Ad Hoc Payments"):
        fusion.open_task("Manage Ad Hoc Payments")
        fusion.wait_ready()
        row = fusion.table("Manage Ad Hoc Payments").row_where({"Ad Hoc Payment Number": number}).values
        assert row["From Account"] == FROM_ACCOUNT, row
        assert row["Payee"] == PAYEE, row
        assert amount(row["Amount"]) == float(PAYMENT_AMOUNT), row
        assert row["Status"] in ("Pending Approval", "Approved", "Submitted"), row

    with tb.group("Done"):
        fusion.click_action("Done")
        fusion.wait_ready()
        assert not fusion.page_title().startswith("Manage Ad Hoc Payments"), fusion.page_title()
