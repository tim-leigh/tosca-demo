"""qTest TC-62 Assign Employee To Department and Location (Hire to Retire, Global HR).

As the HR Specialist, hire a new employee in US1 Legal Entity (New York
address, work phone and email, US1 Annual Salary), find the new hire in
Person Management, change the assignment to department HCM US and location
Chicago, and check the person's row shows them.

Notes from the demo pod:
- The test hires its own employee on every run, so no existing person is
  changed.
- The qTest National Identifier (Social Security number) row is optional and
  left out: the test does not generate identity numbers.
- The department is named "HCM US" on the pod (qTest says HCM).
- A new hire shows in Person Management after a minute or so; the test
  searches until it does.
- The work email uses @example.com.
"""

from __future__ import annotations

import datetime
import time

from fusion_common import change_assignment, find_person, hire_employee, sign_in

DEPARTMENT = "HCM US"
LOCATION = "Chicago"


def test_tc62_assign_employee_to_department_and_location(tb) -> None:
    """TC-62 Assign Employee To Department and Location

    A new hire's assignment moves to department HCM US in Chicago.
    """
    fusion = sign_in(tb, "HR Specialist")
    stamp = time.strftime("%y%m%d%H%M%S")
    first, last = "TBoxHire", f"Tbox{stamp}"
    email = f"tbox{stamp}@example.com"
    day = datetime.datetime.now(datetime.timezone.utc).date()
    birth = f"{day.month}/{day.day if (day.month, day.day) != (2, 29) else 28}/{(day.year - 20) % 100:02d}"

    with tb.group(f"Hire {first} {last}"):
        hire_employee(tb, fusion, first, last, birth, email, "50000")

    with tb.group("Find the new hire"):
        row = find_person(tb, fusion, last)
        assert row["Name"] == f"{last}, {first}", row
        assert "1234567" in row["Primary Phone"] and row["Primary Email"] == email, row

    with tb.group(f"Move the assignment to {DEPARTMENT} in {LOCATION}"):
        change_assignment(tb, fusion, row["Name"], DEPARTMENT, LOCATION)

    with tb.group("Check the department and location"):
        deadline = time.monotonic() + 300
        while True:
            row = find_person(tb, fusion, last)
            if (row["Department"], row["Location"]) == (DEPARTMENT, LOCATION):
                break
            assert time.monotonic() < deadline, row
            time.sleep(20)
