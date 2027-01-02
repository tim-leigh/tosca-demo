"""qTest TC-87 Create Bank Statement Report (Record to Report, Cash Management).

As the Cash Manager (PHILIP.CAWLEY), submit the Bank Statement Report for
bank account BofA-2869, then find the process in Scheduled Processes, wait
for it to succeed and open its details.

Notes from the demo pod:
- The qTest test data attachment is missing; the test uses BofA-2869 (where
  TC-75 creates its statements) and moves From Statement End Date back 7 days
  from today so those statements are in range.
- The report is a BI Publisher job that ESS runs asynchronously. On this pod
  the process reaches Succeeded with a log (ESS_L_<id>) but the Output
  section stays empty (External Job Status NA), so qTest step 6 "view its
  output" cannot be checked; the test prints what the Output section shows
  and checks the log attachment instead.
"""

from __future__ import annotations

import datetime
import os

from fusion_common import scheduled_process_details, sign_in, submit_bank_statement_report, wait_for_scheduled_process

BANK_ACCOUNT = os.environ.get("CASH_BANK_ACCOUNT", "BofA-2869")


def test_tc87_create_bank_statement_report(tb) -> None:
    """TC-87 Create Bank Statement Report

    The Bank Statement Report is submitted for a bank account and succeeds.
    """
    fusion = sign_in(tb, "Cash Manager")
    start = datetime.datetime.now(datetime.timezone.utc).date() - datetime.timedelta(days=7)

    with tb.group(f"Submit the Bank Statement Report for {BANK_ACCOUNT}"):
        process_id = submit_bank_statement_report(tb, fusion, BANK_ACCOUNT, f"{start.month}/{start.day}/{start:%y}")
        print("Process ID:", process_id)

    with tb.group(f"Wait for process {process_id} in Scheduled Processes"):
        row = wait_for_scheduled_process(tb, fusion, process_id)
        print("Scheduled process:", row)
        assert row["Name"] == "Bank Statement Report" and row["Status"] == "Succeeded", row

    with tb.group("Open the process details"):
        details = scheduled_process_details(tb, process_id)
        print("Process details:", details["text"][:400])
        print("Output section:", repr(details["output"]))
        assert f"Bank Statement Report, {process_id}" in details["text"], details["text"][:400]
        assert details["log"] == f"ESS_L_{process_id}", details["log"]
