"""qTest TC-67 Create Absence (Hire to Retire, Absence Management).

As an employee (self-service), add a Sick absence for today with reason
COVID-19 without a journey, save it, and check it is listed in Existing
Absences.

Notes from the demo pod:
- Signs in as CASEY.BROWN (her Time and Absences has Add Absence).
- Saving fills in the start and end times (8:30 AM to 5:30 PM, 9 hours) and
  the absence is listed as Saved.
- "Today" is the runner's UTC date, which the pod uses.
- The qTest clean-up step (delete the absence) is left out: no deletes for
  now. Each run leaves one saved Sick absence.
"""

from __future__ import annotations

import datetime
import re

from fusion_common import add_absence, existing_absences, sign_in


def test_tc67_create_absence(tb) -> None:
    """TC-67 Create Absence

    A Sick absence for today is listed in Existing Absences.
    """
    fusion = sign_in(tb, "Employee")
    day = datetime.datetime.now(datetime.timezone.utc).date()
    today = f"{day.month}/{day.day}/{day:%y}"

    with tb.group(f"Add a Sick absence for {today}"):
        add_absence(tb, fusion, "Sick", today, "COVID-19")

    with tb.group("Check Existing Absences"):
        text = existing_absences(tb, fusion)
        assert re.search(rf"Sick {re.escape(today)} - {re.escape(today)} \d+ Hours", text), text[:500]
