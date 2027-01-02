"""Shared helpers for the Oracle Fusion regression tests.

The tests come from the qTest project "Oracle Fusion - Regression Testing"
(158634). Each test file names its qTest case (TC-n) in its docstring.

Configuration, all from the environment:

| Variable | Default | Meaning |
|---|---|---|
| `ORACLE_FUSION_APP_URL` | the saasfademo1 dev46 demo pod | Fusion URL the tests open |
| `ORACLE_FUSION_PASSWORD` | (none) | Password shared by the demo users |
| `ORACLE_FUSION_<ROLE>_PASSWORD` | (none) | Password for one role; wins over the shared one |
| `ORACLE_FUSION_<ROLE>_USER` | see `DEFAULT_USERS` | Username for one role |

Never put a password in this repo.
"""

from __future__ import annotations

import json
import os
import re
import time

from tricentis_automation import Secret
from tricentis_automation.oracle_fusion import OracleFusion

DEFAULT_APP_URL = (
    "https://fa-esll-dev46-saasfademo1.ds-fa.oraclepdemos.com"
    "/fscmUI/faces/FuseWelcome?fndThemeName=Vision_Default"
)

# Role (as the qTest steps name it) -> demo-pod username. On the demo pod
# CASEY.BROWN holds most roles (CASEY.TULANE is locked as inactive).
DEFAULT_USERS = {
    role: "CASEY.BROWN"
    for role in (
        "BUYER",
        "REQUESTER",
        "AP_SPECIALIST",
        "CATEGORY_MANAGER",
        "RECEIVER",
        "SUPPLIER_ADMINISTRATOR",
        "BI_AUTHOR",
        "INVENTORY_MANAGER",
        "EMPLOYEE",
    )
}
DEFAULT_USERS.update(
    {
        "CASH_MANAGER": "PHILIP.CAWLEY",  # alternate: TAD.BAILEY
        "CONTRACT_MANAGER": "CALVIN.ROTH",  # Procurement Manager; alternate: LAURA.PETROVA
        "CONTRACT_APPROVER": "KYLE.HUTCHINS",  # contract approvals are routed to him
        "REQUISITION_APPROVER": "TIFFANY.IRVING",  # requisitions over the limit are routed to her
        "EXPENSE_APPROVER": "ANITA.KENNEDY",  # Casey's expense reports and cash advances are routed to her
        "SALES_REPRESENTATIVE": "CINDY.COCHRAN",  # alternates: LISA.JONES, ALAN.REED
        "CHANNEL_OPERATIONS_MANAGER": "BILL.CROSS",  # alternates: ROBIN.MARLOW, PORTER.ADAMS
        "PROJECT_MANAGER": "AMY.MARLIN",  # alternates: ALAN.JAMES, MARY.WHITAKER
        "LINE_MANAGER": "DONALD.GRAY",  # Amy Marlin's manager; approves her time cards
        "GENERAL_ACCOUNTANT": "ART.RATCLIFFE",  # GL Accountant; KERRY.LANE is inactive; alternate: HANNAH.BROWN
        "HR_SPECIALIST": "LINDA.CAIRNS",  # alternates: BETTY.ANDERSON, PAUL.CARLSON
        "PRODUCT_MANAGER": "KEVIN.SCHOTT",  # CASEY.BROWN sees no item classes; LINDA.WILLIAMS and KAREN.CURTIS are inactive
        "SALES_ADMINISTRATOR": "BURT.LEE",  # AMY.FENG is inactive
        "RECRUITER": "CONRAD.HAGAN",  # sign-in fails (invalid username or password); HELEN.MATTHEWS, JAMES.MILLER,
        # MARK.WINTERLING, SHERIDAN.ROWE and JACK.FISHER are inactive
    }
)


def app_url() -> str:
    return os.environ.get("ORACLE_FUSION_APP_URL", DEFAULT_APP_URL)


def _role_key(role: str) -> str:
    return role.upper().replace(" ", "_")


def user_for(role: str) -> str:
    key = _role_key(role)
    user = os.environ.get(f"ORACLE_FUSION_{key}_USER") or DEFAULT_USERS.get(key)
    if not user:
        raise KeyError(
            f"No user for role {role!r}: set ORACLE_FUSION_{key}_USER or add it to DEFAULT_USERS"
        )
    return user


def password_for(role: str) -> Secret:
    key = _role_key(role)
    for var in (f"ORACLE_FUSION_{key}_PASSWORD", "ORACLE_FUSION_PASSWORD"):
        if os.environ.get(var):
            return Secret.from_env(var)
    raise KeyError(f"Set ORACLE_FUSION_{key}_PASSWORD or ORACLE_FUSION_PASSWORD")


# The user signed in to each tb session, so switch_user can skip a switch to the same user.
_SIGNED_IN: dict[int, str] = {}


def _wait_for_url(page, done, what: str, timeout_s: int = 90) -> None:
    deadline = time.monotonic() + timeout_s
    while not done(page.url()):
        assert time.monotonic() < deadline, f"{what}: still at {page.url()}"
        time.sleep(1)


def sign_in(tb, role: str) -> OracleFusion:
    """Open Fusion and sign in as the test user for `role` (e.g. "Buyer")."""
    user = user_for(role)
    with tb.group(f"Sign in as {role}"):
        tb.open(app_url(), timeout=90000)
        page = tb.web.page(title="*")
        # Let the redirect to the sign-in page finish before typing into it.
        _wait_for_url(page, lambda url: "/signin" in url, "No sign-in page")
        fusion = OracleFusion(tb)
        fusion.login(user, password_for(role))  # one attempt: a rejected sign-in is never retried
        # Wait for the browser to leave the sign-in page before probing the new page.
        _wait_for_url(page, lambda url: "/signin" not in url, f"{user} was not signed in")
        fusion.wait_ready()
        _SIGNED_IN[id(tb)] = user
        return fusion


def sign_out(tb, fusion) -> None:
    """Sign out from the Settings and Actions (user) menu and wait for the sign-in page."""
    with tb.group("Sign out"):
        fusion.go_home()
        fusion.wait_ready()
        page = tb.web.page(title="*")
        page.link(id="*_UIScmil3u", tag="A", visible=True).click()  # Settings and Actions
        page.link(text="Sign Out", tag="A", visible=True).click()
        _wait_for_url(page, lambda url: "/ui/v1/signin" in url, "Not signed out", timeout_s=60)
        _SIGNED_IN.pop(id(tb), None)
        time.sleep(2)  # the sign-in page finishes loading after the redirect


def switch_user(tb, fusion, role: str) -> OracleFusion:
    """Sign in as the test user for `role`; if that user is already signed in, just go home."""
    if _SIGNED_IN.get(id(tb)) == user_for(role):
        with tb.group(f"Continue as {role} ({user_for(role)} is signed in)"):
            fusion.go_home()
            fusion.wait_ready()
            return fusion
    sign_out(tb, fusion)
    return sign_in(tb, role)


def approve_in_worklist(tb, fusion, search: str, timeout_s: int | None = None, action: str = "Approve") -> str:
    """Approve (or `action`, e.g. "Reject") the signed-in user's worklist task matching `search`; return its title.

    Opens Worklist, searches until the task is assigned (repeating, as the
    notification can take a while), opens it (a new tab), clicks the action
    and Submit, and checks that the task has left the Assigned list.
    """
    timeout_s = timeout_s or int(os.environ.get("ORACLE_FUSION_APPROVAL_TIMEOUT_S", "600"))
    fusion.navigate("Worklist")
    fusion.wait_ready()
    loaded = time.monotonic() + 90
    while "Tasklist is loading" in _page_text(tb):  # the task list loads after the page
        assert time.monotonic() < loaded, "The worklist did not load"
        time.sleep(3)
    deadline = time.monotonic() + timeout_s
    while True:
        fusion.search("Search", search)
        fusion.wait_ready()
        tasks = fusion.table("Main Task List")
        if tasks.row_count():
            break
        assert time.monotonic() < deadline, f"No worklist task for {search!r} after {timeout_s} s"
        time.sleep(20)
        fusion.click_action("Refresh")
        fusion.wait_ready()
    hit = tasks.find(search)
    title = hit.cells[1]
    tasks.click_cell(str(hit.row), "Title")
    task_page = tb.web.page(title=title[:40] + "*")
    fusion.wait_ready()
    fusion.click_action(action)
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and action in dialog.body_text, dialog
    task_page.button(text="Submit", visible=True).click()  # closes the task tab
    time.sleep(3)
    tb.web.page(title="Worklist*")
    fusion.click_action("Refresh")
    fusion.wait_ready()
    fusion.search("Search", search)
    fusion.wait_ready()
    assert fusion.table("Main Task List").row_count() == 0, f"{title!r} is still assigned"
    return title


# Fusion (ADF) reports a failed background request with a native alert such as
# "A connection to the server has failed. (status=403)". TBox cannot answer
# native alerts on Linux, so one alert blocks every later step. This script
# records alerts and failed requests in sessionStorage instead; the test still
# checks the outcome of its step and can show the record when that fails.
_ALERT_GUARD_JS = r"""
(function () {
  sessionStorage.removeItem('__txAlertGuard');
  if (window.__txAlertGuard) { return 'already'; }
  window.__txAlertGuard = true;
  function rec(s) {
    try {
      var a = JSON.parse(sessionStorage.getItem('__txAlertGuard') || '[]');
      a.push(new Date().toISOString() + ' ' + s);
      sessionStorage.setItem('__txAlertGuard', JSON.stringify(a.slice(-30)));
    } catch (e) {}
  }
  window.alert = function (m) { rec('alert: ' + m); };
  var open = XMLHttpRequest.prototype.open, send = XMLHttpRequest.prototype.send;
  XMLHttpRequest.prototype.open = function (m, u) { this.__txUrl = m + ' ' + u; return open.apply(this, arguments); };
  XMLHttpRequest.prototype.send = function () {
    var x = this;
    x.addEventListener('loadend', function () {
      if (x.status >= 400 || x.status === 0) { rec('xhr ' + x.status + ' ' + String(x.__txUrl).slice(0, 300)); }
    });
    return send.apply(this, arguments);
  };
  return 'installed';
})()
"""


def guard_native_alerts(tb) -> None:
    """Record Fusion's native alerts on the current page instead of letting them block TBox.

    Each call also clears what an earlier call recorded."""
    result = tb.web.page(title="*").javascript("return " + _ALERT_GUARD_JS.strip())
    assert result in ("installed", "already"), f"Alert guard not installed: {result!r}"


def guarded_alerts(tb) -> list[str]:
    """Alerts and failed requests recorded by `guard_native_alerts` in this tab."""
    raw = tb.web.page(title="*").javascript("return sessionStorage.getItem('__txAlertGuard') || '[]'")
    return json.loads(raw)


def amount(text: str) -> float:
    """A number shown by Fusion, such as "1,200.00USD"."""
    return float(re.sub(r"[^0-9.\-]", "", text))


def submit(tb, fusion, expected: str | tuple[str, ...], label: str = "Submit", tag: str | None = "A") -> str:
    """Click Submit (or `label`) and check the confirmation contains `expected`, then close it.

    `expected` can be a tuple of texts, any one of which must be in the confirmation.

    Returns the confirmation text, or "" when the pod's CDN (Akamai) refused the page refresh that
    follows the save ("A connection to the server has failed. (status=403)").
    Fusion has saved and submitted the document by then but shows no
    confirmation; this reloads Fusion and the caller must check the outcome.
    """
    guard_native_alerts(tb)
    button = (
        tb.web.page(title="*").button(text=label, tag=tag, visible=True)
        if tag
        else tb.web.page(title="*").button(text=label, visible=True)
    )
    button.click()
    deadline = time.monotonic() + 60
    page = tb.web.page(title="*")
    while time.monotonic() < deadline:
        time.sleep(2)
        # Counting does not fail when nothing matches, so a passed run shows no failed steps.
        dialog = fusion.dialog() if page.element(css='[id$="::msgDlg"]', visible=True).count() else None
        alerts = guarded_alerts(tb)
        if dialog:
            texts = (expected,) if isinstance(expected, str) else expected
            assert any(t in dialog.body_text for t in texts), f"Unexpected confirmation: {dialog.body_text!r}"
            text = dialog.body_text
            fusion.confirm_dialog("OK")
            fusion.wait_ready()
            return text
        if any("status=403" in a for a in alerts):
            print(f"The CDN refused the refresh after {label}; checking the result in the next step:", alerts)
            # The refused request leaves the page busy; load Fusion afresh.
            fusion.go_home()
            fusion.wait_ready()
            return ""
    raise AssertionError(f"No confirmation within 60 s of {label}; recorded alerts: {guarded_alerts(tb)}")


def refresh_until(fusion, what: str, done, timeout_s: int | None = None) -> None:
    """Click Refresh on the open document until `done()` is true."""
    timeout_s = timeout_s or int(os.environ.get("ORACLE_FUSION_APPROVAL_TIMEOUT_S", "600"))
    deadline = time.monotonic() + timeout_s
    while not done():
        if time.monotonic() > deadline:
            raise AssertionError(f"{what} not reached after {timeout_s} s")
        time.sleep(10)
        fusion.click_action("Refresh")
        fusion.wait_ready()


def wait_for_status(what: str, read, expected: str, timeout_s: int | None = None, every_s: int = 20) -> None:
    """Call `read()` until it returns `expected`; fail with the last status seen."""
    timeout_s = timeout_s or int(os.environ.get("ORACLE_FUSION_APPROVAL_TIMEOUT_S", "600"))
    deadline = time.monotonic() + timeout_s
    while True:
        status = read()
        if status == expected:
            return
        assert time.monotonic() < deadline, f"{what} is {status!r}, not {expected!r}, after {timeout_s} s"
        time.sleep(every_s)


# Purchase orders (Procurement > Purchase Orders)


def search_order(
    fusion,
    po_number: str = "",
    supplier: str | None = None,
    buyer: str | None = None,
    requisition: str | None = None,
    include_closed: bool = False,
) -> dict:
    """Search Manage Orders for an order and return its result row.

    The search defaults Buyer to the signed-in user; it is set to `buyer`, or
    cleared, so orders for another buyer are found too.
    """
    fusion.navigate("Procurement > Purchase Orders")
    fusion.open_task("Manage Orders")
    fusion.wait_ready()
    fusion.expand_section("Search")
    fusion.fill("Order", po_number)
    fusion.fill("Requisition", requisition or "")
    fusion.select("Include Closed Documents", "Yes" if include_closed else "No")
    if buyer:
        fusion.select_lov("Buyer", buyer)
    else:
        fusion.fill("Buyer", "")
    if supplier:
        fusion.select_lov("Supplier", supplier)
    fusion.click_action("Search > Search")
    fusion.wait_ready()
    where = {"Order": po_number} if po_number else {"Requisition": requisition}
    row = fusion.table("Headers: Search Results").row_where(where).values
    if supplier:
        assert row["Supplier"] == supplier, row
    return row


def open_order(fusion, po_number: str) -> None:
    """Open an order from the Manage Orders results."""
    fusion.table("Headers: Search Results").click_cell(po_number, "Order")
    fusion.wait_ready()
    assert fusion.page_title().startswith(f"Purchase Order: {po_number}"), fusion.page_title()


def create_order(fusion, supplier: str, line: dict, buyer: str | None = None) -> str:
    """Create a purchase order with one line from Create Order; return its number.

    `line` maps Lines columns (Category Name, Quantity, UOM, Description,
    Base Price) to values. Leaves the order open in Edit Document, not submitted.
    """
    fusion.navigate("Procurement > Purchase Orders")
    assert fusion.page_title().startswith("Overview - Purchase Orders"), fusion.page_title()
    fusion.open_task("Create Order")
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Create Order", dialog
    fusion.select_lov("Supplier", supplier)
    assert fusion.read("Supplier") == supplier
    assert fusion.read("Supplier Site"), "Supplier Site did not default"
    if buyer:
        fusion.select_lov("Buyer", buyer)
        assert fusion.read("Buyer") == buyer
    fusion.click_action("Create")
    fusion.wait_ready()
    title = fusion.page_title()
    match = re.search(r"Edit Document \(Purchase Order\): (\S+)", title)
    assert match, f"Unexpected page title {title!r}"
    assert fusion.read("Supplier") == supplier

    lines = fusion.table("Lines")
    lines.add_row()
    fusion.wait_ready()
    for column, value in line.items():
        lines.edit_cell("1", column, value)
        fusion.wait_ready()
    row = lines.record_at(1)
    for column, value in line.items():
        if column in ("Quantity", "Base Price"):
            assert amount(row[column]) == float(value), (column, row)
        else:
            assert row[column] == value, (column, row)
    if "Quantity" in line and "Base Price" in line:
        assert amount(row["Ordered"]) == float(line["Quantity"]) * float(line["Base Price"]), row
    assert not fusion.errors(), fusion.errors()
    return match.group(1)


def start_change_order(fusion, po_number: str) -> None:
    """On an open purchase order, click Actions > Edit and confirm the change order."""
    fusion.click_menu("Actions > Edit")
    dialog = fusion.dialog()
    assert dialog and "create a change order" in dialog.body_text, dialog
    fusion.confirm_dialog("Yes")
    fusion.wait_ready()
    assert fusion.page_title().startswith(f"Edit Document (Purchase Order): {po_number}"), fusion.page_title()


# Purchase requisitions (Procurement > Purchase Requisitions, Redwood)


def _page_text(tb) -> str:
    return tb.web.page(title="*").javascript("return (document.body.innerText || '').replace(/\\s+/g, ' ')")


def open_requisitions(fusion) -> None:
    """Open Self Service Procurement (the requisition catalog home)."""
    fusion.navigate("Procurement > Purchase Requisitions")
    fusion.wait_ready()
    assert fusion.page_title().startswith("Self Service Procurement"), fusion.page_title()


def empty_cart(tb, fusion) -> None:
    """Make sure the cart is empty before a test adds to it.

    The tests never delete cart lines: a cart left by someone else is moved
    out with More Actions > Save for Later, which keeps it as a Draft
    requisition.
    """
    fusion.open_tab("Cart")
    fusion.wait_ready()
    if "Your cart is empty" not in _page_text(tb):
        fusion.click_menu("More Actions > Save for Later")
        dialog = fusion.dialog()
        assert dialog and "Your shopping cart will be cleared" in dialog.body_text, dialog
        fusion.confirm_dialog("Save for Later")
        fusion.wait_ready()
        fusion.open_tab("Cart")
        fusion.wait_ready()
    assert "Your cart is empty" in _page_text(tb), "The cart is not empty"


def submit_catalog_requisition(tb, fusion, query: str, item: str) -> str:
    """Search the catalog, add `item` to the (empty) cart, submit it; return the requisition number."""
    fusion.open_tab("Self Service Procurement")
    fusion.wait_ready()
    fusion.search("Search for items or services", query)
    fusion.wait_ready()
    fusion.click_action(f"{item} > Add to Cart")
    fusion.wait_ready()
    fusion.open_tab("Cart")
    fusion.wait_ready()
    text = _page_text(tb)
    match = re.search(r"Requisition (\d+)", text)
    assert match and item in text, f"{item!r} is not in the cart: {text[:300]!r}"
    number = match.group(1)
    guard_native_alerts(tb)
    fusion.click_action("Submit")
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while not re.search(rf"(Pending approval|Approved) Requisition {number}", _page_text(tb)):
        assert time.monotonic() < deadline, f"Requisition {number} not submitted; alerts {guarded_alerts(tb)}"
        time.sleep(2)
    return number


def open_requisition(tb, fusion, number: str) -> None:
    """Open a requisition from My recent requisitions on the Self Service Procurement home."""
    fusion.open_tab("Self Service Procurement")
    fusion.wait_ready()
    tb.web.page(title="*").element(
        css='li[role="gridcell"]', text=f"*Requisition {number}*", visible=True
    ).click()
    fusion.wait_ready()
    assert fusion.page_title().startswith("Requisition Details"), fusion.page_title()
    assert requisition_status(tb) and number in _page_text(tb)[:200], _page_text(tb)[:200]


def requisition_status(tb) -> str:
    """The status badge of the open requisition (Pending approval, Approved, Canceled...)."""
    return tb.web.page(title="*").element(
        css="span.oj-sp-header-general-overview-badge-text", visible=True
    ).read()


def refresh_requisition_until(tb, fusion, number: str, status: str, timeout_s: int | None = None) -> None:
    """Reload the open requisition until its status is `status`."""
    timeout_s = timeout_s or int(os.environ.get("ORACLE_FUSION_APPROVAL_TIMEOUT_S", "600"))
    deadline = time.monotonic() + timeout_s
    while requisition_status(tb) != status:
        assert time.monotonic() < deadline, f"Requisition {number} is {requisition_status(tb)!r}, not {status!r}"
        time.sleep(15)
        tb.web.page(title="*").javascript("location.reload(); return 1")
        time.sleep(3)
        fusion.wait_ready()


def requisition_approver(tb, fusion, number: str, timeout_s: int = 300) -> str:
    """Name of the approver the open requisition waits for (More Actions > View Approvers).

    Reloads until Fusion shows one, then returns to the requisition details.
    """
    page = tb.web.page(title="*")
    deadline = time.monotonic() + timeout_s
    while True:
        fusion.click_action("More Actions")
        time.sleep(2)  # the menu opens after the click returns
        page.element(css="[role=menuitem]", text="View Approvers", visible=True).click()
        fusion.wait_ready()
        time.sleep(2)
        match = re.search(r"Pending approval by ([A-Z][\w'.-]+(?: [A-Z][\w'.-]+)+?) (?:Header|Line|Stage)", _page_text(tb))
        fusion.click_action("Go back")
        fusion.wait_ready()
        if match:
            return match.group(1)
        assert time.monotonic() < deadline, f"No approver shown for requisition {number}"
        time.sleep(15)
        page.javascript("location.reload(); return 1")
        time.sleep(3)
        fusion.wait_ready()


def page_heading(tb) -> str:
    """The h1 headings of the current page, joined (ADF trains show the step here)."""
    return tb.web.page(title="*").javascript(
        "return [...document.querySelectorAll('h1')].map(e => e.innerText.trim()).filter(Boolean).join(' | ')"
    )


# Sourcing negotiations (Procurement > Negotiations)


def _negotiation_next(tb, fusion, step: str) -> None:
    fusion.click_action("Next")
    fusion.wait_ready()
    assert step in page_heading(tb), f"Not on {step}: {page_heading(tb)!r}"


def create_and_publish_negotiation(
    tb, fusion, template: str, title: str, close_after_days: str, line: dict, supplier: str, supplier_email: str
) -> str:
    """Create a negotiation from `template`, add a line and a supplier, publish it; return its number."""
    with tb.group("Create the negotiation from the template"):
        fusion.navigate("Procurement > Negotiations")
        fusion.open_task("Create Negotiation")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Create Negotiation", dialog
        fusion.select_lov("Negotiation Template", template)
        assert fusion.read("Negotiation Template") == template
        fusion.click_action("Create")
        fusion.wait_ready()
        match = re.search(r"Edit Negotiation: \w+ (\d+)", fusion.page_title())
        assert match, fusion.page_title()
        number = match.group(1)

    with tb.group("Overview: title and close date"):
        fusion.fill("Title", title)
        tb.web.page(title="*").radio(
            business_params={"AssociatedLabel": "Days after open date"}, visible=True
        ).click()
        fusion.wait_ready()
        fusion.fill("Close Date: Days After Open Date", close_after_days)
        fusion.wait_ready()
        assert fusion.read("Title") == title
        assert fusion.read("Close Date: Days After Open Date") == close_after_days
        _negotiation_next(tb, fusion, "): Lines")

    with tb.group("Lines: add a line"):
        lines = fusion.table("Lines")
        before = lines.row_count()
        fusion.click_menu("Lines > Actions > Add Line")
        fusion.wait_ready()
        assert lines.row_count() == before + 1, lines.rows()
        row = str(before + 1)
        for column, value in line.items():
            lines.edit_cell(row, column, value)
            fusion.wait_ready()
        record = lines.record_at(before + 1)
        for column, value in line.items():
            assert record[column] == value, (column, record)
        assert not fusion.errors(), fusion.errors()
        _negotiation_next(tb, fusion, "): Requirements")

    with tb.group("Requirements and Contract Terms"):
        _negotiation_next(tb, fusion, "): Contract Terms")
        _negotiation_next(tb, fusion, "): Suppliers")

    with tb.group("Suppliers: add the supplier"):
        suppliers = fusion.table("Suppliers")
        before = suppliers.row_count()
        suppliers.add_row()
        fusion.wait_ready()
        assert suppliers.row_count() == before + 1, suppliers.rows()
        suppliers.edit_cell("1", "Supplier", supplier)
        fusion.wait_ready()
        suppliers.edit_cell("1", "Additional Email", supplier_email)
        fusion.wait_ready()
        record = suppliers.record_at(1)
        assert record["Supplier"] == supplier and record["Additional Email"] == supplier_email, record
        assert record["Supplier Site"], f"Supplier Site did not default: {record}"
        _negotiation_next(tb, fusion, "): Cover Page")
        _negotiation_next(tb, fusion, "Review Negotiation")
        assert title in _page_text(tb), f"Review does not show Title {title!r}"

    with tb.group("Publish"):
        submit(
            tb,
            fusion,
            (f"Negotiation {number} was submitted for approval.", f"Negotiation {number} was published"),
            label="Publish",
        )
    return number


def search_negotiation(fusion, number: str) -> dict:
    """Search Manage Negotiations (already open) for the negotiation; return its row."""
    fusion.expand_section("Search")
    fusion.fill("Negotiation", number)
    fusion.click_action("Search")
    fusion.wait_ready()
    return fusion.table("Search Results").row_where({"Negotiation": number}).values


def open_manage_negotiations(fusion) -> None:
    fusion.navigate("Procurement > Negotiations")
    fusion.open_task("Manage Negotiations")
    fusion.wait_ready()


# Procurement contracts (Contract Management > Contracts)


def open_contracts(fusion) -> None:
    fusion.navigate("nv_itemNode_contract_management_contracts")
    fusion.wait_ready()
    assert fusion.page_title().startswith("Contracts"), fusion.page_title()


def search_contract(fusion, number: str) -> dict:
    """Search Manage Contracts for the contract; return its row."""
    fusion.open_task("Manage Contracts")
    fusion.wait_ready()
    fusion.fill("Number", number)
    fusion.click_action("Search")
    fusion.wait_ready()
    return fusion.table().row_where({"Number": number}).values


def create_and_submit_contract(
    tb, fusion, contract_type: str, item_master: str, party: str, item: str, note: str
) -> str:
    """Create a contract with one item line and submit it for approval; return its number.

    Ends in Manage Contracts with the contract found and Pending approval.
    """
    with tb.group("Create the contract"):
        open_contracts(fusion)
        fusion.open_task("Create Contract")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Create Contract", dialog
        fusion.select_lov("Type", contract_type)
        fusion.select_lov("Item Master", item_master)
        fusion.select_lov("Primary Party", party)
        assert fusion.read("Type") == contract_type
        assert fusion.read("Item Master") == item_master
        assert fusion.read("Primary Party").startswith(party), fusion.read("Primary Party")
        assert fusion.read("Business Unit"), "Business Unit is empty"
        fusion.confirm_dialog("Save and Continue")
        fusion.wait_ready()
        match = re.search(r"Edit Contract: (\d+), Version 1", page_heading(tb))
        assert match, page_heading(tb)
        number = match.group(1)

    with tb.group("Add an item line"):
        fusion.open_tab("Lines")
        fusion.click_action("Create")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Create Line", dialog
        fusion.select("Type", "Item")
        fusion.fill("Name", item)
        assert fusion.read("Name") == item
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
        record = fusion.table("Lines").record_at(1)
        assert record["Type"] == "Item" and record["Name"] == item, record
        assert not fusion.errors(), fusion.errors()

    with tb.group("Submit with a note to the approver"):
        fusion.click_action("Submit")
        fusion.wait_ready()
        fusion.fill("Note to Approver", note)
        assert fusion.read("Note to Approver") == note
        tb.web.page(title="*").button(text="Submit", tag="A", visible=True).click()
        fusion.wait_ready()
        assert fusion.table("Lines").record_at(1)["Status"] == "Pending approval"

    with tb.group("Find the contract in Manage Contracts"):
        fusion.click_action("Cancel")
        fusion.wait_ready()
        row = search_contract(fusion, number)
        assert row["Status"] == "Pending approval", row
        assert row["Primary Party Name"].startswith(party), row
    return number


# Purchase agreements (Procurement > Purchase Agreements)


def create_agreement(fusion, style: str, supplier: str) -> str:
    """Create an agreement of `style` for `supplier` from Create Agreement; return its number."""
    fusion.navigate("Procurement > Purchase Agreements")
    assert fusion.page_title().startswith("Overview - Purchase Agreements"), fusion.page_title()
    fusion.open_task("Create Agreement")
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Create Agreement", dialog
    fusion.select_lov("Style", style)
    fusion.select_lov("Supplier", supplier)
    assert fusion.read("Style") == style
    assert fusion.read("Supplier") == supplier
    assert fusion.read("Supplier Site"), "Supplier Site did not default"
    fusion.click_action("Create")
    fusion.wait_ready()
    match = re.search(rf"Edit Document \({re.escape(style)}\): (\d+)", fusion.page_title())
    assert match, fusion.page_title()
    assert fusion.read("Supplier") == supplier
    return match.group(1)


def search_agreement(fusion, number: str, supplier: str) -> dict:
    """Search Manage Agreements by supplier and number; return the result row."""
    fusion.navigate("Procurement > Purchase Agreements")
    fusion.open_task("Manage Agreements")
    fusion.wait_ready()
    fusion.expand_section("Search")
    fusion.select_lov("Supplier", supplier)
    fusion.fill("Agreement", number)
    fusion.click_action("Search > Search")
    fusion.wait_ready()
    row = fusion.table("Headers: Search Results").row_where({"Agreement": number}).values
    assert row["Supplier"] == supplier, row
    return row


def submit_cart(tb, fusion) -> str:
    """Submit the cart's requisition and wait until it is listed on the home page; return its number."""
    fusion.open_tab("Cart")
    fusion.wait_ready()
    text = _page_text(tb)
    match = re.search(r"Requisition (\d+)", text)
    assert match, f"No requisition in the cart: {text[:300]!r}"
    number = match.group(1)
    guard_native_alerts(tb)
    fusion.click_action("Submit")
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while not re.search(rf"(Pending approval|Approved) Requisition {number}", _page_text(tb)):
        assert time.monotonic() < deadline, f"Requisition {number} not submitted; alerts {guarded_alerts(tb)}"
        time.sleep(2)
    return number


def add_noncatalog_request(tb, fusion, description: str, category: str, quantity: str, uom: str, price: str, supplier: str) -> None:
    """Fill Create Noncatalog Request and add the line to the cart."""
    fusion.open_tab("Self Service Procurement")
    fusion.wait_ready()
    fusion.click_action("Create Noncatalog Request")
    fusion.wait_ready()
    assert fusion.page_title().startswith("Noncatalog Request"), fusion.page_title()
    fusion.fill("Item Description", description)
    fusion.select("Category", category)
    fusion.fill("Quantity", quantity)
    fusion.select("UOM", uom)
    fusion.fill("Price", price)
    fusion.select("Supplier", supplier)
    fusion.wait_ready()
    assert fusion.read("Item Description") == description, fusion.read("Item Description")
    # The Redwood list can show a code before the name ("204.54 Laptops").
    assert fusion.read("Category").endswith(category), fusion.read("Category")
    assert fusion.read("Supplier") == supplier, fusion.read("Supplier")
    assert fusion.read("Supplier Site"), "Supplier Site did not default"
    assert amount(fusion.read("Price")) == float(price)
    fusion.click_action("Add to Cart")
    fusion.wait_ready()
    fusion.open_tab("Cart")
    fusion.wait_ready()
    assert description in _page_text(tb), "The line is not in the cart"


# Payables invoices (Payables > Invoices)


def _status_link(tb, text: str):
    """The validation status link beside the invoice title (Validated, Canceled...)."""
    return tb.web.page(title="*").link(text=text, visible=True)


def create_invoice(
    tb, fusion, business_unit: str, supplier: str, number: str, invoice_amount: str, charge_account: str
) -> float:
    """Create, validate and save a one-line standard invoice; return its total (line + tax).

    The header Amount is set to line amount + tax when Calculate Tax finds any.
    Ends back in the Invoices work area.
    """
    with tb.group("Open Create Invoice"):
        fusion.navigate("Payables > Invoices")
        fusion.open_task("Create Invoice")
        assert fusion.page_title().startswith("Create Invoice"), fusion.page_title()

    with tb.group("Enter the invoice header"):
        fusion.select_lov("Business Unit", business_unit)
        fusion.select_lov("Supplier", supplier)
        assert fusion.read("Business Unit") == business_unit
        assert fusion.read("Supplier") == supplier
        assert fusion.read("Supplier Site"), "Supplier Site did not default"
        fusion.fill("Number", number)
        fusion.fill("Amount", invoice_amount)
        fusion.wait_ready()
        assert fusion.read("Number") == number
        assert amount(fusion.read("Amount")) == float(invoice_amount)
        accounting_date = os.environ.get("AP_ACCOUNTING_DATE")  # e.g. 12/31/26 while the new month's period is closed
        if accounting_date:
            more = tb.web.page(title="*").link(text="Show More", visible=True)
            if more.count():  # the header tabs (General, Accounting...) show with Show More
                more.click()
                fusion.wait_ready()
            fusion.open_tab("Accounting")
            fusion.wait_ready()
            fusion.set_date("Accounting Date", accounting_date)
            fusion.wait_ready()
            assert fusion.read("Accounting Date") == accounting_date, fusion.read("Accounting Date")
            fusion.open_tab("General")  # Amount and the other header fields are on General
            fusion.wait_ready()

    with tb.group("Enter the line"):
        fusion.expand_section("Lines")
        lines = fusion.table("Lines")
        lines.edit_cell("1", "Amount", invoice_amount)
        fusion.wait_ready()
        lines.edit_cell("1", "Distribution Combination", charge_account)
        fusion.wait_ready()
        assert amount(lines.read_cell("1", "Amount")) == float(invoice_amount)
        assert lines.read_cell("1", "Distribution Combination") == charge_account
        assert not fusion.errors(), fusion.errors()

    return finish_invoice(tb, fusion, float(invoice_amount))


def _accept_duplicate_warning(fusion) -> None:
    """Continue past Oracle's duplicate invoice warning; fail on any other open dialog.

    The warning means another invoice has the same supplier, date and amount
    (an earlier run's, when the amount comes from an order); this run's number is new.
    """
    fusion.wait_ready()
    dialog = fusion.dialog()
    if dialog and "Verify that it isn't a duplicate" in dialog.body_text:
        fusion.confirm_dialog("Continue")
        fusion.wait_ready()
        dialog = fusion.dialog()
    assert not dialog, f"A dialog is open: {dialog.title}: {dialog.body_text[:300]}"


def finish_invoice(tb, fusion, line_amount: float) -> float:
    """Calculate tax, set the header Amount to line + tax, validate and save; return the total."""
    with tb.group("Calculate tax, validate and save"):
        _accept_duplicate_warning(fusion)
        fusion.expand_section("Taxes")
        _accept_duplicate_warning(fusion)  # shown once the Amount field loses focus
        fusion.click_menu("Invoice Actions > Calculate Tax")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()
        tax = amount(fusion.read("Totals > Tax"))
        total = round(line_amount + tax, 2)
        if amount(fusion.read("Amount")) != total:
            fusion.fill("Amount", f"{total:.2f}")
            fusion.wait_ready()
        assert amount(fusion.read("Amount")) == total, (fusion.read("Amount"), total)
        fusion.click_menu("Invoice Actions > Validate")
        fusion.wait_ready()
        deadline = time.monotonic() + int(os.environ.get("ORACLE_FUSION_VALIDATION_TIMEOUT_S", "180"))
        while _status_link(tb, "Validated").count() != 1:  # validation can take a while on a busy pod
            assert time.monotonic() < deadline, f"The invoice is not Validated: {invoice_state(tb, fusion)}"
            time.sleep(3)
        assert amount(fusion.read("Totals > Total")) == total, fusion.read("Totals > Total")
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.page_title().startswith("Create Invoice"), fusion.page_title()
    return total


def invoice_state(tb, fusion) -> str:
    """What the open invoice page shows (title, status links, holds, messages), for failure messages."""
    text = _page_text(tb)
    statuses = [s for s in ("Validated", "Not validated", "Needs revalidation", "Canceled", "Holds")
                if s.lower() in text.lower()]
    holds = re.findall(r"Holds? \d+|\d+ Holds?", text)
    return (f"page={fusion.page_title()!r} statuses={statuses} holds={holds} "
            f"messages={fusion.messages()} errors={fusion.errors()}")


def search_invoice(fusion, number: str, timeout_s: int = 90) -> dict:
    """Search Manage Invoices for an invoice number; return the result row (waits for it to appear)."""
    fusion.navigate("Payables > Invoices")
    fusion.open_task("Manage Invoices")
    fusion.wait_ready()
    deadline = time.monotonic() + timeout_s
    while True:
        fusion.fill("Invoice Number", number)
        fusion.click_action("Search")
        fusion.wait_ready()
        results = fusion.table()
        rows = [results.record_at(i) for i in range(1, results.row_count() + 1)]
        found = [r for r in rows if r.get("Invoice Number") == number]
        if found:
            return found[0]
        assert time.monotonic() < deadline, (
            f"Invoice {number} not in Manage Invoices after {timeout_s} s: page={fusion.page_title()!r} "
            f"rows={rows[:3]} messages={fusion.messages()} errors={fusion.errors()}")
        time.sleep(10)


def wait_for_invoice(fusion, number: str, expected: dict, timeout_s: int | None = None) -> dict:
    """Search the invoice until its row shows every `expected` column value; return the row.

    Validation, holds and accounting are updated by background processes that
    can lag on a busy pod, so a single search may still show the old values.
    """
    timeout_s = timeout_s or int(os.environ.get("ORACLE_FUSION_VALIDATION_TIMEOUT_S", "300"))
    deadline = time.monotonic() + timeout_s
    while True:
        row = search_invoice(fusion, number)
        wrong = {k: row.get(k) for k, v in expected.items() if row.get(k) != v}
        if not wrong:
            return row
        assert time.monotonic() < deadline, (
            f"Invoice {number} after {timeout_s} s: expected {expected}, but {wrong}; row={row}")
        time.sleep(20)


# Payables payments (Payables > Payments)


def create_quick_payment(
    tb, fusion, business_unit: str, party: str, bank_account: str, method: str, profile: str, invoice_number: str
) -> str:
    """Create a Quick payment for one invoice from Create Payment; return the payment number."""
    with tb.group("Open Create Payment"):
        fusion.navigate("Payables > Payments")
        fusion.open_task("Create Payment")
        fusion.wait_ready()
        assert fusion.page_title().startswith("Create Payment"), fusion.page_title()

    with tb.group("Enter the payment"):
        fusion.select_lov("Business Unit", business_unit)
        fusion.select_lov("Supplier or Party", party)
        fusion.select("Type", "Quick")
        fusion.select_lov("Disbursement Bank Account", bank_account)
        fusion.select_lov("Payment Method", method)
        fusion.select_lov("Payment Process Profile", profile)
        fusion.wait_ready()
        for label, value in [
            ("Business Unit", business_unit),
            ("Supplier or Party", party),
            ("Type", "Quick"),
            ("Disbursement Bank Account", bank_account),
            ("Payment Method", method),
            ("Payment Process Profile", profile),
        ]:
            assert fusion.read(label) == value, (label, fusion.read(label))
        assert fusion.read("Payment Date"), "Payment Date is empty"

    with tb.group("Add the invoice"):
        fusion.click_action("Select and Add")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Select and Add: Invoices to Pay", dialog
        fusion.fill("Invoice Number", invoice_number)
        fusion.click_action("Search")
        fusion.wait_ready()
        fusion.table("Search Results").click_row(invoice_number)
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
        row = fusion.table("Invoices to Pay").row_where({"Number": invoice_number}).values
        assert amount(row["Amount"]) == amount(row["Unpaid"]) > 0, row

    with tb.group("Save the payment"):
        text = submit(tb, fusion, "has been created", label="Save and Close", tag=None)
        match = re.search(r"Payment (\d+) for", text)
        assert match, text
    return match.group(1)


def invoice_payments(fusion, invoice_number: str) -> list[dict]:
    """Open the invoice from Manage Invoices (already searched) and return its Payments rows."""
    fusion.table().click_cell(invoice_number, "Invoice Number")
    fusion.wait_ready()
    fusion.open_tab("Payments")
    fusion.wait_ready()
    payments = fusion.table("Payments")
    return [payments.record_at(i) for i in range(1, payments.row_count() + 1)]


def post_invoice_to_ledger(fusion, invoice_number: str) -> None:
    """Create final accounting for an invoice (Invoice Actions > Post to Ledger).

    This release calls the qTest step's "Account in Final" Post to Ledger.
    Starts in Manage Invoices with the invoice in the results.
    """
    fusion.table().click_cell(invoice_number, "Invoice Number")
    fusion.wait_ready()
    fusion.click_menu("Actions > Edit")
    fusion.wait_ready()
    fusion.click_menu("Invoice Actions > Post to Ledger")
    deadline = time.monotonic() + int(os.environ.get("ORACLE_FUSION_VALIDATION_TIMEOUT_S", "180"))
    dialog = fusion.dialog()
    while not dialog:  # accounting runs before the confirmation opens
        assert time.monotonic() < deadline, (
            f"No Post to Ledger confirmation: page={fusion.page_title()!r} "
            f"messages={fusion.messages()} errors={fusion.errors()}")
        time.sleep(3)
        dialog = fusion.dialog()
    if "The accounting has been completed" not in dialog.body_text:
        details = ""
        if "View Accounting" in dialog.buttons:  # the error names the cause only in View Accounting
            fusion.confirm_dialog("View Accounting")
            fusion.wait_ready()
            time.sleep(3)
            shown = fusion.dialog()
            details = shown.body_text[:1500] if shown else f"page={fusion.page_title()!r} messages={fusion.messages()}"
        raise AssertionError(f"Post to Ledger failed: {dialog.body_text} | View Accounting: {details}")
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    fusion.click_action("Save and Close")
    fusion.wait_ready()


def search_payment(fusion, payment_number: str) -> dict:
    """Search Manage Payments for a payment number; return the result row."""
    fusion.navigate("Payables > Payments")
    fusion.open_task("Manage Payments")
    fusion.wait_ready()
    fusion.fill("Payment Number", payment_number)
    fusion.click_action("Search")
    fusion.wait_ready()
    return fusion.table().row_where({"Payment Number": payment_number}).values


def start_po_matched_invoice(fusion, po_number: str, timeout_s: int = 900) -> None:
    """In Create Invoice, pick `po_number` as Identifying PO.

    A newly approved order shows up in the Identifying PO search a few
    minutes after it is Open, so the search is repeated until it does.
    """
    fusion.click_action("Search: Identifying PO")
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Search and Select: Identifying PO", dialog
    fusion.fill("Purchase Order", po_number)
    deadline = time.monotonic() + timeout_s
    while True:
        fusion.click_action("Search")
        fusion.wait_ready()
        if fusion.table().row_count():
            break
        assert time.monotonic() < deadline, f"{po_number} not offered as Identifying PO after {timeout_s} s"
        time.sleep(30)
    fusion.table().click_row(po_number)
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    assert fusion.read("Identifying PO") == po_number


def match_invoice_to_po(tb, fusion, po_number: str, receipt: str | None = None) -> dict:
    """Lines > Match Invoice Lines: match the order's first schedule; return the matched invoice line.

    With `receipt`, the schedule must show a received quantity (3-way match).
    """
    fusion.expand_section("Lines")
    assert fusion.read("Action") == "Match Invoice Lines", fusion.read("Action")
    fusion.click_action("Go")
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Match Invoice Lines", dialog
    # The Match checkbox column has no header the pack can name.
    tb.web.page(title="*").checkbox(id="*:_ATp:ta1:0:sb1::content", visible=True).click()
    fusion.wait_ready()
    schedule = fusion.table().record_at(1)
    assert schedule["Purchase Order > Number"] == po_number and amount(schedule["Amount"]) > 0, schedule
    if receipt:
        # The schedules match by Order, so the receipt number column stays
        # empty; the schedule details show the received quantity instead.
        details = fusion.dialog().body_text
        received = re.search(r"Received ([\d.,]+)", details)
        assert received and amount(received.group(1)) > 0, f"No received quantity on the schedule: {details[-300:]!r}"
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    line = fusion.table("Lines").record_at(1)
    assert line["Purchase Order > Number"] == po_number, line
    assert amount(line["Amount"]) == amount(schedule["Amount"]), (line, schedule)
    return line


# Receiving (Inventory Management, Redwood: Expected Shipment Lines)


def open_inventory_management(fusion) -> None:
    """Open the Redwood Inventory Management page (from Home: Redwood pages have their own navigator)."""
    fusion.go_home()
    fusion.wait_ready()
    fusion.navigate("nv_itemNode_groupnode_supply_chain_execution_InventoryManagement_Redwood")
    fusion.wait_ready()


def _select_first_row(tb) -> None:
    """Tick the selector box of the first oj-table row (unless it is ticked already)."""
    page = tb.web.page(title="*")
    state = page.javascript(
        "var c = document.querySelector('oj-table tbody tr input.oj-selectorbox');"
        " return c ? c.getAttribute('aria-checked') : 'none'"
    )
    assert state != "none", "No row to select"
    if state != "true":
        page.element(css="oj-table tbody tr input.oj-selectorbox", visible=True, index=1).click()
        time.sleep(1)


def find_expected_shipment_line(tb, fusion, po_number: str) -> dict:
    """Open Expected Shipment Lines for `po_number` with no other filters; return its line."""
    open_inventory_management(fusion)
    fusion.search("Expected Shipment Lines", po_number)
    fusion.wait_ready()
    match = re.search(r"Clear \(\d+\)", _page_text(tb))
    if match:  # a default Due Date filter hides new lines
        fusion.click_action(match.group(0))
        fusion.wait_ready()
        fusion.search("Try a document number, shipment, or item", po_number)
        fusion.wait_ready()
    lines = fusion.table()
    row = lines.row_where({"Document Number": po_number}).values
    assert row["Document Type"] == "Purchase order", row
    return row


def receive_po(tb, fusion, po_number: str, quantity: str | None = None) -> str:
    """Receive `quantity` (default: all that is expected) of the order's first line and submit the receipt.

    Returns the receipt number from the confirmation, or "" if the
    confirmation was gone before it could be read.
    """
    with tb.group("Find the expected shipment line"):
        expected = find_expected_shipment_line(tb, fusion, po_number)
        _select_first_row(tb)
        fusion.click_action("Receive")
        fusion.wait_ready()
        assert "Receive Lines" in _page_text(tb)[:200], _page_text(tb)[:200]

    if quantity is not None:
        with tb.group(f"Set the receive quantity to {quantity}"):
            page = tb.web.page(title="*")
            page.element(css='oj-table tbody tr button[aria-label="Edit"]', visible=True, index=1).click()
            fusion.wait_ready()
            dialog = fusion.dialog()
            assert dialog and dialog.title == "Receive line", dialog
            fusion.fill("Quantity", quantity)
            assert amount(fusion.read("Quantity")) == float(quantity)
            fusion.confirm_dialog("Done")
            fusion.wait_ready()
            deadline = time.monotonic() + 30
            while fusion.dialog():  # the line drawer closes once the quantity is accepted
                if time.monotonic() > deadline:
                    dialog = fusion.dialog()
                    raise AssertionError(
                        f"The Receive line drawer did not close after Done: {dialog and dialog.title!r} "
                        f"buttons={dialog and dialog.buttons} errors={fusion.errors()} messages={fusion.messages()} "
                        f"quantity={fusion.read('Quantity')!r}")
                time.sleep(2)

    with tb.group("Create and submit the receipt"):
        assert po_number in _page_text(tb), f"The order is not on Receive Lines: {_page_text(tb)[:300]}"
        assert not fusion.dialog(), f"A dialog is still open: {fusion.dialog()}"
        _select_first_row(tb)
        fusion.click_action("Create Receipt")
        fusion.wait_ready()
        text = _page_text(tb)
        assert "New Receipt" in text[:200] and po_number in text, text[:300]
        fusion.click_action("Submit")
        receipt = ""
        deadline = time.monotonic() + 60
        while not receipt:
            # The confirmation ("Receipt 1234 created") is a short-lived toast.
            found = re.search(r"Receipt (\d+)\D{0,20}created", f"{fusion.toast()} {_page_text(tb)}")
            if found:
                receipt = found.group(1)
            elif "New Receipt" not in _page_text(tb)[:200]:
                break
            assert time.monotonic() < deadline, f"The receipt was not submitted: {fusion.messages()}"
            time.sleep(0.5)
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()
    return receipt


def expected_quantity(tb, fusion, po_number: str) -> float:
    """Quantity still expected for the order in Expected Shipment Lines (0 when none is left)."""
    open_inventory_management(fusion)
    fusion.search("Expected Shipment Lines", po_number)
    fusion.wait_ready()
    match = re.search(r"Clear \(\d+\)", _page_text(tb))
    if match:
        fusion.click_action(match.group(0))
        fusion.wait_ready()
        fusion.search("Try a document number, shipment, or item", po_number)
        fusion.wait_ready()
    if po_number not in _page_text(tb):
        return 0.0
    return amount(fusion.table().row_where({"Document Number": po_number}).values["Quantity"])


def create_open_order(tb, fusion, supplier: str, line: dict, buyer: str | None = None) -> str:
    """Create and submit a one-line purchase order and wait until it is Open; return its number."""
    with tb.group("Create the order"):
        po_number = create_order(fusion, supplier, line, buyer=buyer)
    with tb.group("Submit the order"):
        submit(tb, fusion, f"The document (Purchase Order) {po_number} was submitted for approval.")
    with tb.group("Find the order and wait until it is Open"):
        row = search_order(fusion, po_number, supplier, buyer)
        assert row["Status"] in ("Pending Approval", "Open"), row
        open_order(fusion, po_number)
        refresh_until(fusion, "Status Open", lambda: fusion.read("Status") == "Open")
    return po_number


def return_receipt(tb, fusion, receipt: str, supplier: str, supplier_site: str, quantity: str) -> None:
    """Return `quantity` of a receipt's line to the supplier (Inventory Management > Returns)."""
    with tb.group("Create a supplier return"):
        open_inventory_management(fusion)
        fusion.click_action("View all actions")
        fusion.wait_ready()
        fusion.click_action("Returns")
        fusion.wait_ready()
        fusion.click_action("Create Return")
        fusion.wait_ready()
        assert "New Return" in _page_text(tb)[:200], _page_text(tb)[:200]
        time.sleep(2)  # the Return Type list does not open until the page has settled
        fusion.select("Return Type", "Supplier")
        fusion.wait_ready()
        fusion.select("Supplier", supplier)
        fusion.wait_ready()
        fusion.select("Supplier Site", supplier_site)
        fusion.wait_ready()
        assert fusion.read("Return Type") == "Supplier"
        assert fusion.read("Supplier") == supplier and fusion.read("Supplier Site") == supplier_site

    with tb.group(f"Add the line of receipt {receipt}"):
        fusion.click_action("Add")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Select lines to return", dialog
        fusion.search("Search by receipt number", receipt)
        fusion.wait_ready()
        row = fusion.table("Results").row_where({"Receipt": receipt}).values
        assert row["Line Status"] == "Delivered", row
        tb.web.page(title="*").element(css="tr input.oj-checkbox", visible=True, index=1).click()
        fusion.confirm_dialog("Add")
        fusion.wait_ready()
        assert receipt in _page_text(tb), "The receipt line was not added"

    with tb.group(f"Return {quantity} and submit"):
        tb.web.page(title="*").element(css='tr button[aria-label="Edit"]', visible=True, index=1).click()
        fusion.wait_ready()
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Return line", dialog
        fusion.fill("Quantity", quantity)
        assert amount(fusion.read("Quantity")) == float(quantity)
        fusion.confirm_dialog("Update")
        fusion.wait_ready()
        fusion.click_action("Submit")
        deadline = time.monotonic() + 60
        while "New Return" in _page_text(tb)[:200]:
            assert time.monotonic() < deadline, f"The return was not submitted: {fusion.messages()}"
            time.sleep(1)
        assert not fusion.errors(), fusion.errors()


def set_schedule(fusion, po_number: str, match_level: str) -> None:
    """On a new order's first line (Edit page): delivery dates today and the Match Approval Level."""
    import datetime

    today = datetime.date.today().strftime("%m/%d/%Y")
    fusion.table("Lines").click_cell("1", "Edit")
    fusion.wait_ready()
    fusion.set_date("Requested Delivery Date", today)
    fusion.set_date("Promised Delivery Date", today)
    fusion.select("Match Approval Level", match_level)
    assert fusion.read("Requested Delivery Date") and fusion.read("Promised Delivery Date")
    assert fusion.read("Match Approval Level") == match_level
    fusion.click_action("OK")
    fusion.wait_ready()
    assert fusion.page_title().startswith(f"Edit Document (Purchase Order): {po_number}"), fusion.page_title()


def validate_order(tb, fusion) -> None:
    """Header Actions > Validate on an order being edited; the confirmation must report no errors."""
    page = tb.web.page(title="*")
    page.button(text="Actions", tag="A", visible=True).click()  # the header Actions menu
    page.element(css='[role="menuitem"]', text="Validate", visible=True).click()
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and "No errors or warnings were found" in dialog.body_text, dialog
    fusion.confirm_dialog("OK")
    fusion.wait_ready()


def save_order(tb, fusion) -> None:
    """Click Save on an order being edited."""
    tb.web.page(title="*").button(text="Save", tag="A", visible=True).click()
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()


def process_requisition_to_order(tb, fusion, requisition: str) -> tuple[str, str]:
    """Process Requisitions: add the requisition's line to the Document Builder and create an order.

    Returns (order number, supplier site shown by the Document Builder).
    Ends on the new order's Edit Document page.
    """
    with tb.group("Find the requisition line in Process Requisitions"):
        fusion.navigate("Procurement > Purchase Orders")
        fusion.open_task("Process Requisitions")
        fusion.wait_ready()
        fusion.fill("Buyer", "")  # the line's buyer may be anyone
        fusion.fill("Requisition", requisition)
        fusion.click_action("Search")
        fusion.wait_ready()
        lines = fusion.table()
        row = lines.row_where({"Requisition": requisition}).values
        lines.click_cell(requisition, "Quantity")  # selects the line
        fusion.wait_ready()

    with tb.group("Add the line to the Document Builder"):
        fusion.click_action("Add to Document Builder")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Add to Document Builder", dialog
        assert fusion.read("Type") == "New Order", fusion.read("Type")
        site = fusion.read("Supplier Site")
        assert site, "No Supplier Site in the Document Builder"
        fusion.confirm_dialog("OK")
        fusion.wait_ready()

    with tb.group("Create the order"):
        if "Your Document Builder contains" not in _page_text(tb):  # the panel may already be open
            fusion.click_action("Document Builder")
            fusion.wait_ready()
        assert "Your Document Builder contains" in _page_text(tb), "The Document Builder is empty"
        tb.web.page(title="*").button(text="Create", visible=True).click()
        fusion.wait_ready()
        dialog = fusion.dialog()
        match = dialog and re.search(r"The document \(Purchase Order\) (\S+) was created", dialog.body_text)
        assert match, dialog
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
        po_number = match.group(1)
        assert fusion.page_title().startswith(f"Edit Document (Purchase Order): {po_number}"), fusion.page_title()
    assert row["Line Description"], row
    return po_number, site


def downloaded_file(pattern: str, since: float, timeout_s: int = 60) -> str:
    """Path of a file matching `pattern` downloaded after `since` (time.time()) into a tx run folder."""
    import glob

    roots = [os.environ.get("TX_STEPS_DIR"), os.path.join(os.environ.get("TX_HOME", ""), "steps") if os.environ.get("TX_HOME") else None,
             os.path.expanduser("~/.local/state/tx/steps")]
    deadline = time.monotonic() + timeout_s
    while True:
        for root in filter(None, roots):
            files = [f for f in glob.glob(os.path.join(root, "**", "downloads", pattern), recursive=True) if os.path.getmtime(f) >= since]
            if files:
                return max(files, key=os.path.getmtime)
        assert time.monotonic() < deadline, f"No download matching {pattern!r}"
        time.sleep(2)


def pdf_contains(path: str, text: str) -> bool:
    """Whether a PDF's (Flate-compressed or plain) content streams contain `text`."""
    import zlib

    data = open(path, "rb").read()
    assert data.startswith(b"%PDF"), f"{path} is not a PDF"
    needle = text.encode()
    if needle in data:
        return True
    for match in re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S):
        try:
            if needle in zlib.decompress(match.group(1)):
                return True
        except zlib.error:
            continue
    return False


# Expenses (Me > Expenses)

def open_expenses(tb, fusion) -> None:
    """Open the Travel and Expenses work area."""
    fusion.go_home()
    fusion.wait_ready()
    fusion.navigate("Me > Expenses")
    fusion.wait_ready()
    # The work area reopens the panel used last; sdi1 is the Expenses overview.
    tb.web.page(title="*").element(css='a[id$=":sdi1::disAcr"]', visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while "Available Expense Items" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(2)


def create_expense_report(tb, fusion, description: str, amount_usd: str, expense_type: str = "Conference",
                          location: str = "India", date: str | None = None, project: str | None = None,
                          task: str | None = None, fields: dict | None = None,
                          attendee_amount: str | None = None,
                          itemization: list[tuple[str, str]] | None = None,
                          nonemployee: tuple[str, str] | None = None) -> str:
    """Create an expense item, add it to a new report (Purpose = description), save; return the report number.

    `project` / `task` charge the item to a project (the fields exist only for
    users set up for project expenses); `fields` fills type-specific text
    fields (Merchant Name, Ticket Number...); `attendee_amount` is the employee
    attendee's amount (meal expenses).
    """
    page = tb.web.page(title="*")
    with tb.group(f"Create the {expense_type} expense item {description}"):
        open_expenses(tb, fusion)
        fusion.click_action("Create Item")
        fusion.wait_ready()
        if date:
            fusion.set_date("Date", date)
        fusion.select("Type", expense_type)
        fusion.wait_ready()
        fusion.select_lov("Expense Location", location)
        fusion.fill("Amount", amount_usd)
        fusion.wait_ready()
        fusion.fill("Description", description)
        fusion.wait_ready()
        for label, value in (fields or {}).items():
            fusion.fill(label, value)
        if project:
            if fusion.read("Project Number") != project:
                fusion.fill("Project Number", project)  # autocompletes on Tab
                fusion.wait_ready()
            if fusion.read("Task Number") != task:
                fusion.fill("Task Number", task)
                fusion.wait_ready()
            assert (fusion.read("Project Number"), fusion.read("Task Number")) == (project, task), (
                fusion.read("Project Number"), fusion.read("Task Number"))
        for row, (line_type, line_amount) in enumerate(itemization or [], start=1):
            if row > 1:
                fusion.click_action("Create Itemization")
                fusion.wait_ready()
            # The pack reads this select's option id, not its label, so pick and check it directly.
            page.element(css='select[id$="ChildExpenseTypeId::content"]', visible=True, index=row).select(line_type)
            fusion.wait_ready()
            chosen = page.javascript(
                "const s = Array.from(document.querySelectorAll('select[id$=\"ChildExpenseTypeId::content\"]'))"
                f".filter(e => e.offsetParent)[{row - 1}]; return s.options[s.selectedIndex].text;")
            assert chosen == line_type, (line_type, chosen)
            fusion.table("Itemized Expense Lines").edit_cell(str(row), "Amount (USD)", line_amount)
            fusion.wait_ready()
        if itemization:
            balance = re.search(r"Remaining Balance ([\d.,-]+)", _page_text(tb))
            assert balance and amount(balance.group(1)) == 0, f"Itemization does not add up: {balance and balance.group(0)}"
        if nonemployee:  # (first, last): creates a nonemployee attendee record
            found = page.javascript(
                "const e = Array.from(document.querySelectorAll('[title=\"Add nonemployee attendees\"]'))"
                ".find(x => x.offsetParent); if (!e) return ''; (e.querySelector('a') || e).setAttribute('data-tbx', 'add-ne');"
                "return 'ok';")
            assert found, "No Add nonemployee attendees button"
            page.element(css='[data-tbx="add-ne"]').click()
            fusion.wait_ready()
            deadline = time.monotonic() + 30
            while not (dialog := fusion.dialog()):  # the dialog opens after a server round trip
                assert time.monotonic() < deadline, "The Create Nonemployee dialog did not open"
                time.sleep(1)
            assert dialog.title == "Create Nonemployee", dialog
            fusion.fill("First Name", nonemployee[0])
            fusion.fill("Last Name", nonemployee[1])
            fusion.wait_ready()
            fusion.confirm_dialog("OK")
            fusion.wait_ready()
            attendees = fusion.table("Nonemployees")
            names = [attendees.record_at(i)["Name"] for i in range(1, attendees.row_count() + 1)]
            assert f"{nonemployee[0]} {nonemployee[1]}" in names, names
        # After the nonemployee: an open amount editor would swallow the Add nonemployee click.
        if attendee_amount:
            fusion.table("Employees").edit_cell("1", "Amount", attendee_amount)
            fusion.wait_ready()
        assert fusion.read("Type") == expense_type and fusion.read("Expense Location") == location
        assert amount(fusion.read("Amount")) == float(amount_usd), fusion.read("Amount")
        assert "USD" in fusion.read("Currency"), fusion.read("Currency")
        for label, value in (fields or {}).items():
            assert fusion.read(label) == value, (label, fusion.read(label))
        assert not fusion.errors(), fusion.errors()

    with tb.group("Add the item to a new expense report and save it"):
        page.button(text="Add to Report", visible=True, index=1).click()
        fusion.wait_ready()
        dialog = fusion.dialog()
        if dialog and "Duplicate Expenses" in dialog.body_text:  # same type, date and amount as an earlier run
            fusion.confirm_dialog("Keep these expenses")
            fusion.wait_ready()
        fusion.fill("Purpose", description)
        fusion.wait_ready()
        page.button(text="Save", visible=True, index=1).click()
        fusion.wait_ready()
        deadline = time.monotonic() + 60
        while True:
            found = re.search(r"Expense Report: (\d+)", _page_text(tb))
            if found:
                break
            assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:300]
            time.sleep(1)
        assert fusion.read("Purpose") == description, fusion.read("Purpose")
        return found.group(1)


def submit_expense_report(tb, fusion, report: str) -> None:
    """Accept the expense policy on the open report and submit it; check it is Pending Approval."""
    page = tb.web.page(title="*")
    with tb.group(f"Submit expense report {report}"):
        assert f"Expense Report: {report}" in _page_text(tb)
        page.element(css='input[id$=":sbc1::content"]', visible=True).click()  # "I have read and accept the ... policies"
        fusion.wait_ready()
        page.button(text="Submit", visible=True, index=1).click()
        fusion.wait_ready()
        deadline = time.monotonic() + 60
        while not re.search(rf"Pending Approval {report}", _page_text(tb)):
            assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:500]
            time.sleep(2)


def expense_approver(tb, fusion, number: str, timeout_s: int = 300) -> str:
    """The approver an expense report or cash advance is assigned to (Worklist > Initiated Tasks > View Approvals)."""
    fusion.navigate("Worklist")
    fusion.wait_ready()
    if fusion.dialog():  # "You have not saved your changes" from a read-only report page
        fusion.confirm_dialog("Yes")
        fusion.wait_ready()
    loaded = time.monotonic() + 90
    while "Tasklist is loading" in _page_text(tb):
        assert time.monotonic() < loaded, "The worklist did not load"
        time.sleep(3)
    page = tb.web.page(title="*")
    page.element(css='a[id$="tldc:ctb1::popEl"]', visible=True).click()  # the view switcher next to "My Tasks"
    time.sleep(1)
    views = 'div[id$="tldc:ctb1::popup"] tr'
    for i in range(1, page.element(css=views, visible=True).count() + 1):
        if page.element(css=views, visible=True, index=i).read().strip() == "Initiated Tasks":
            page.element(css=views, visible=True, index=i).click()
            break
    fusion.wait_ready()
    fusion.select("Status", "Any")
    fusion.wait_ready()
    deadline = time.monotonic() + timeout_s
    while True:
        fusion.search("Search", number)
        fusion.wait_ready()
        tasks = fusion.table("Main Task List")
        if tasks.row_count():
            break
        assert time.monotonic() < deadline, f"No approval task for {number} after {timeout_s} s"
        time.sleep(15)
    hit = tasks.find(number)
    title = hit.cells[1]
    tasks.click_cell(str(hit.row), "Title")
    task_page = tb.web.page(title=title[:40] + "*")
    fusion.wait_ready()
    if title.startswith("Expense Report"):
        fusion.click_action("View Approvals")
    else:  # cash advance tasks keep it in the Actions menu
        fusion.click_menu("Actions > View Approvals")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog, "No approvals dialog"
    fusion.confirm_dialog("OK")
    task_page.close_tab()
    tb.web.page(title="Worklist*")
    found = re.search(r"Assigned to (.+?) \d+/\d+/\d+", dialog.body_text)
    assert found, dialog.body_text
    return found.group(1)


def expense_report_status(tb, fusion, report: str) -> str:
    """Report Status of `report` on Manage Expense Reports (Expenses > Expense Reports > See All)."""
    open_expenses(tb, fusion)
    tb.web.page(title="*").link(text="See All", visible=True).click()
    fusion.wait_ready()
    results = fusion.table("Search Results")
    row = results.row_where({"Report Number": report}).values
    fusion.click_action("Done")
    fusion.wait_ready()
    return row["Report Status"]


def request_cash_advance(tb, fusion, amount_usd: str, purpose: str, start: str, end: str) -> str:
    """Request and submit a Travel cash advance; return its number (ADV...)."""
    page = tb.web.page(title="*")
    with tb.group(f"Request a {amount_usd} USD travel cash advance"):
        open_expenses(tb, fusion)
        page.element(css='a[id$=":sdi2::disAcr"]', visible=True).click()  # the Cash Advances panel
        fusion.wait_ready()
        fusion.click_action("Request Cash Advance")
        fusion.wait_ready()
        fusion.fill("Advance Amount", amount_usd)
        fusion.fill("Purpose", purpose)
        fusion.select("Advance Type", "Travel")
        fusion.set_date("Trip Start Date", start)
        fusion.set_date("Trip End Date", end)
        fusion.wait_ready()
        assert amount(fusion.read("Advance Amount")) == float(amount_usd)
        assert (fusion.read("Trip Start Date"), fusion.read("Trip End Date")) == (start, end)
        assert not fusion.errors(), fusion.errors()

    with tb.group("Submit the cash advance"):
        page.button(text="Submit", visible=True, index=1).click()
        fusion.wait_ready()
        deadline = time.monotonic() + 60
        while True:
            found = re.search(rf"(ADV\d+) - {re.escape(purpose)}", _page_text(tb))
            if found:
                return found.group(1)
            assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:500]
            time.sleep(2)


def cash_advance_status(tb, fusion, advance: str) -> str:
    """Status of cash advance `advance` (Expenses > Cash Advances > See All)."""
    page = tb.web.page(title="*")
    open_expenses(tb, fusion)
    page.element(css='a[id$=":sdi2::disAcr"]', visible=True).click()
    fusion.wait_ready()
    page.link(text="See All", visible=True).click()
    fusion.wait_ready()
    fusion.fill("Advance Number", advance)
    fusion.select("Status", "")  # the default saved search shows Overdue advances only
    fusion.wait_ready()
    page.button(text="Search", visible=True, index=1).click()
    fusion.wait_ready()
    row = fusion.table("Search Results").row_where({"Advance Number": advance}).values
    return row["Status"]


# Sales (the Sales home page's app cards; Leads and Opportunities lists)

def open_sales_app(tb, fusion, card: str, title: str, tab: str | None = None) -> None:
    """Open an app from its card on the home page (e.g. "MKL_LEADS_CARD_0" for Leads).

    `tab` is the home page tab that holds the card, when it is not the first one.
    """
    fusion.go_home()
    fusion.wait_ready()
    page = tb.web.page(title="*")
    if tab:
        page.link(text=tab, visible=True).click()
        deadline = time.monotonic() + 30
        while not page.link(id=card, visible=True).count():
            assert time.monotonic() < deadline, f"No {card} card on the {tab} tab"
            time.sleep(1)
    page.link(id=card).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while not fusion.page_title().startswith(title):
        assert time.monotonic() < deadline, fusion.page_title()
        time.sleep(2)


def search_sales_list(tb, fusion, text: str) -> list[dict]:
    """Clear the list's filters, search `text` and return the Results rows."""
    page = tb.web.page(title="*")
    while page.link(name="Delete Filter", visible=True).count():
        page.link(name="Delete Filter", visible=True, index=1).click()
        fusion.wait_ready()
    page.element(css='input[id$=":ssf:itfindbox::content"]', visible=True).input(text, then="ENTER")
    fusion.wait_ready()
    deadline = time.monotonic() + 30
    while True:
        results = fusion.table("Results")
        rows = [results.record_at(i) for i in range(1, results.row_count() + 1)]
        if rows or time.monotonic() > deadline:
            return rows
        time.sleep(2)


def create_lead(tb, fusion, name: str, account: str, product_group: str, city: str) -> None:
    """Create a qualified lead with one product group line (quantity 1)."""
    with tb.group(f"Create the lead {name}"):
        open_sales_app(tb, fusion, "MKL_LEADS_CARD_0", "Leads")
        fusion.click_action("Create Lead")
        fusion.wait_ready()
        fusion.fill("Lead Name", name)
        fusion.select_lov("Existing Account", account)
        fusion.wait_ready()
        assert fusion.read("Product Type") == "Group", fusion.read("Product Type")
        fusion.fill("Product Group", product_group)  # autocompletes on Tab
        fusion.wait_ready()
        fusion.fill("City", city)  # fills State and County from the geography
        fusion.wait_ready()
        assert fusion.read("Existing Account") == account and fusion.read("Product Group") == product_group
        assert fusion.read("City") == city and fusion.read("Country") == "United States"
        fusion.click_action("Qualify")
        fusion.wait_ready()
        assert "Status Qualified" in _page_text(tb), "The lead is not Qualified"
        fusion.click_action("Save and Continue")
        fusion.wait_ready()
        assert f"Edit Lead: {name}" in _page_text(tb), fusion.errors() or _page_text(tb)[:300]

    with tb.group("Set the product quantity and save"):
        products = fusion.table("Products")
        assert products.record_at(1)["Name"] == product_group, products.record_at(1)
        products.edit_cell("1", "Quantity", "1")
        fusion.wait_ready()
        assert fusion.table("Products").record_at(1)["Quantity"] == "1"
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()


def convert_lead(tb, fusion, name: str) -> str:
    """Convert the listed lead `name` (Actions > Convert > Submit); return the opportunity name."""
    rows = search_sales_list(tb, fusion, name)
    assert [r["Lead Name"] for r in rows] == [name], rows
    fusion.table("Results").click_cell("1", "Actions")
    time.sleep(1)
    page = tb.web.page(title="*")
    items = '[role="menuitem"]'
    for i in range(1, page.element(css=items, visible=True).count() + 1):
        if page.element(css=items, visible=True, index=i).read().strip() == "Convert":
            page.element(css=items, visible=True, index=i).click()
            break
    else:
        raise AssertionError("No Convert action for the lead")
    fusion.wait_ready()
    opportunity = fusion.read("Opportunity Name")
    assert opportunity, "The Opportunity Name is not prefilled"
    fusion.click_action("Submit")
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while "Opportunity Name" in _page_text(tb):  # the Convert Lead panel is still open
        assert time.monotonic() < deadline, fusion.errors() or "The Convert Lead panel did not close"
        time.sleep(2)
    assert not fusion.errors(), fusion.errors()
    return opportunity


def _click_menu_item(tb, label: str) -> None:
    """Click the visible menu item `label` of an open ADF menu."""
    page = tb.web.page(title="*")
    items = '[role="menuitem"]'
    texts = [page.element(css=items, visible=True, index=i).read().strip()
             for i in range(1, page.element(css=items, visible=True).count() + 1)]
    assert label in texts, f"No menu item {label!r} in {texts}"
    page.element(css=items, visible=True, index=texts.index(label) + 1).click()


def create_lead_task(tb, fusion, lead: str, subject: str, due: str) -> None:
    """From the Leads list, run the lead's Actions > Create Task; save a Meeting task due on `due`."""
    rows = search_sales_list(tb, fusion, lead)
    assert [r["Lead Name"] for r in rows] == [lead], rows
    fusion.table("Results").click_cell("1", "Actions")
    time.sleep(1)
    _click_menu_item(tb, "Create Task")
    fusion.wait_ready()
    fusion.fill("Subject", subject)
    fusion.set_date("Due Date", due)
    fusion.select("Type", "Meeting")
    fusion.select("Priority", "Medium")
    fusion.select("Status", "Not started")
    fusion.wait_ready()
    for label, value in [("Subject", subject), ("Due Date", due), ("Type", "Meeting"),
                         ("Priority", "Medium"), ("Status", "Not started")]:
        assert fusion.read(label) == value, (label, fusion.read(label))
    fusion.click_action("Save and Close")
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()


def open_lead_activities(tb, fusion, lead: str) -> list[dict]:
    """Open the listed lead `lead`, show its Activities and return their rows."""
    page = tb.web.page(title="*")
    if f"Edit Lead: {lead}" not in _page_text(tb):
        page.link(text=lead, visible=True).click()
        fusion.wait_ready()
    page.link(text="Activities", visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 30
    while f"Edit Lead: {lead} : Activities" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(1)
    activities = fusion.table("Summary")
    return [activities.record_at(i) for i in range(1, activities.row_count() + 1)]


def open_quick_action(tb, fusion, action: str) -> None:
    """Open a Quick Action link (Create Contact, Create Call Report...) on the Sales home page."""
    fusion.go_home()
    fusion.wait_ready()
    tb.web.page(title="*").link(text=action, visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while not fusion.page_title().startswith(action):
        assert time.monotonic() < deadline, fusion.page_title()
        time.sleep(2)


def _checkbox_checked(tb, label: str) -> bool:
    """Whether the visible checkbox whose row reads `label` is checked."""
    return tb.web.page(title="*").javascript(
        "const c = Array.from(document.querySelectorAll('input[type=checkbox]')).find(e => e.offsetParent &&"
        f" (e.closest('tr,div') || {{}}).textContent.trim() === {json.dumps(label)}); return c ? String(c.checked) : 'missing';")


def create_call_report(tb, fusion, subject: str) -> dict:
    """Quick Actions > Create Call Report (Call answered, Call); Save and Continue; return the Details values."""
    open_quick_action(tb, fusion, "Create Call Report")
    fusion.fill("Subject", subject)
    fusion.select("Outcome", "Call answered")
    fusion.select("Type", "Call")
    fusion.wait_ready()
    assert _checkbox_checked(tb, "Private") == "false", "Private is checked"
    fusion.click_action("Save and Continue")
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while f"Edit Call Report: {subject}: Details" not in _page_text(tb):
        assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:300]
        time.sleep(2)
    return {"Subject": fusion.read("Subject"), "Private": _checkbox_checked(tb, "Private"),
            "Outcome": fusion.read("Outcome"), "Type": fusion.read("Type")}


def create_contact(tb, fusion, first: str, last: str, account: str, city: str, email: str) -> dict:
    """Quick Actions > Create Contact; Save and Continue; return the saved First Name, Last Name and Email."""
    open_quick_action(tb, fusion, "Create Contact")
    fusion.fill("First Name", first)
    fusion.fill("Last Name", last)
    fusion.fill("Account", account)  # autocompletes on Tab
    fusion.wait_ready()
    assert fusion.read("Country") == "United States", fusion.read("Country")
    fusion.fill("City", city)
    fusion.fill("Email", email)
    fusion.wait_ready()
    for label, value in [("First Name", first), ("Last Name", last), ("Account", account), ("City", city),
                         ("Email", email)]:
        assert fusion.read(label) == value, (label, fusion.read(label))
    fusion.click_action("Save and Continue")
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while "Edit Contact:" not in _page_text(tb):
        assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:300]
        time.sleep(2)
    return {"First Name": fusion.read("First Name"), "Last Name": fusion.read("Last Name"), "Email": fusion.read("Email")}


# Accounts (Sales > Accounts)

def create_account(tb, fusion, name: str, employees: str, contact: str, address: str, city: str) -> None:
    """Create a Business customer account with a primary contact and address, marked as a favorite."""
    with tb.group(f"Create the account {name}"):
        open_sales_app(tb, fusion, "ZCM_CUSTOMERCTRINFRA360_CUSTOMERS_CRM_CARD_0", "Accounts")
        fusion.click_action("Create Account")
        fusion.wait_ready()
        fusion.fill("Name", name)
        fusion.select("Type", "Customer")
        fusion.fill("Number of Employees", employees)
        # select_lov would type the name into the search dialog's Account field; the field autocompletes on Tab.
        fusion.fill("Primary Contact", contact)
        fusion.wait_ready()
        fusion.select("Customer Type", "Business")
        fusion.wait_ready()
        assert fusion.read("Country") == "United States", fusion.read("Country")
        fusion.fill("Address Line 1", address)
        fusion.fill("City", city)  # fills State and County from the geography
        fusion.wait_ready()
        for label, value in [("Name", name), ("Type", "Customer"), ("Number of Employees", employees),
                             ("Primary Contact", contact), ("Customer Type", "Business"), ("City", city)]:
            assert fusion.read(label) == value, (label, fusion.read(label))
        fusion.click_action("Add to Favorites")
        fusion.wait_ready()

    with tb.group("Save the account"):
        fusion.click_action("Save and Continue")
        fusion.wait_ready()
        assert f"Edit Account: {name}" in _page_text(tb), fusion.errors() or _page_text(tb)[:300]
        tb.web.page(title="*").link(text="Overview", visible=True).click()
        fusion.wait_ready()
        fusion.click_action("Save and Close")
        fusion.wait_ready()
        assert not fusion.errors(), fusion.errors()


# Business plans (Sales > Business Plans)

def open_business_plans(tb, fusion) -> None:
    fusion.go_home()
    fusion.wait_ready()
    tb.web.page(title="*").link(id="itemNode_SalesBusinessPlans_0").click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while "Create Business Plan" not in _page_text(tb):
        assert time.monotonic() < deadline, fusion.page_title()
        time.sleep(2)


def create_business_plan(tb, fusion, name: str, account: str, plan_type: str = "Regional",
                         save: str = "Save and Continue") -> None:
    """Create a Draft business plan; with Save and Continue it stays open in the Edit Business Plan dialog."""
    open_business_plans(tb, fusion)
    fusion.click_action("Create Business Plan")
    fusion.wait_ready()
    fusion.fill("Name", name)
    fusion.fill("Account", account)  # autocompletes on Tab
    fusion.wait_ready()
    fusion.fill("Description", name)
    fusion.select("Type", plan_type)
    fusion.select("Status", "Draft")
    fusion.wait_ready()
    for label, value in [("Name", name), ("Account", account), ("Type", plan_type), ("Status", "Draft")]:
        assert fusion.read(label) == value, (label, fusion.read(label))
    fusion.confirm_dialog(save)
    fusion.wait_ready()
    dialog = fusion.dialog()
    if save == "Save and Close":
        assert not dialog and not fusion.errors(), dialog or fusion.errors()
    else:
        assert dialog and f"Edit Business Plan: {name}" in dialog.body_text, dialog or fusion.errors()


def add_plan_objective(tb, fusion, name: str, objective_type: str) -> None:
    """Create an objective on the open business plan, save it and return to the plan."""
    fusion.confirm_dialog("Create Objective")
    fusion.wait_ready()
    fusion.fill("Name", name)
    fusion.fill("Description", name)
    fusion.select("Type", objective_type)
    fusion.wait_ready()
    assert fusion.read("Type") == objective_type, fusion.read("Type")
    fusion.confirm_dialog("Save and Continue")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and f"Edit Objective:{name}" in dialog.body_text.replace(": ", ":"), dialog or fusion.errors()
    fusion.confirm_dialog("Save")
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()
    fusion.confirm_dialog("Save and Close")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and "Edit Business Plan:" in dialog.body_text, dialog


def find_business_plans(tb, fusion, name: str) -> list[dict]:
    """Search the Business Plans list for `name`; return the rows."""
    page = tb.web.page(title="*")
    page.element(css='input[id$=":searchf:srchit::content"]', visible=True).input(name, then="ENTER")
    fusion.wait_ready()
    plans = fusion.table("Business Plans")
    return [plans.record_at(i) for i in range(1, plans.row_count() + 1)]


def create_deal_registration(tb, fusion, account: str) -> str:
    """Deal Registrations > Create Deal Registration for `account`; Save and Close; return the registration number."""
    open_sales_app(tb, fusion, "MKL_DEALREGS_CARD_0", "Deal Registrations")
    fusion.click_action("Create Deal Registration")
    fusion.wait_ready()
    found = re.search(r"Registration Number (\d+)", _page_text(tb))
    assert found, _page_text(tb)[:300]
    fusion.fill("Existing Account", account)  # autocompletes on Tab
    fusion.wait_ready()
    assert fusion.read("Existing Account") == account, fusion.read("Existing Account")
    fusion.click_action("Save and Close")
    fusion.wait_ready()
    assert not fusion.errors() and not fusion.dialog(), fusion.errors() or fusion.dialog()
    return found.group(1)


# Partners (Partner Management > Partners)

def create_partner(
    tb, fusion, name: str, address: str, city: str, contact_last_name: str, mobile: tuple[str, str, str] | None = None
) -> None:
    """Create an Active Gold partner with an address and a primary contact; leave it open in Edit Partner.

    `mobile` is (country code, area code, number) for the contact's Mobile Phone.
    """
    with tb.group(f"Create the partner {name}"):
        open_sales_app(tb, fusion, "ZPM_PARTNERS_CARD_0", "Partners", tab="Partner Management")
        fusion.click_action("Create Partner")
        fusion.wait_ready()
        fusion.fill("Name", name)
        for label, value in [("Type", "Certification and compliance provider"), ("Tier", "Gold"), ("Status", "Active")]:
            fusion.select(label, value)
            fusion.wait_ready()
            assert fusion.read(label) == value, (label, fusion.read(label))
        assert fusion.read("Country") == "United States", fusion.read("Country")
        fusion.fill("Address Line 1", address)
        fusion.fill("City", city)  # fills State and County from the geography
        fusion.wait_ready()
        assert fusion.read("City") == city, fusion.read("City")

    with tb.group("Add the primary contact and save"):
        fusion.fill("First Name", "Test")
        fusion.fill("Last Name", contact_last_name)
        fusion.fill("Job Title", "Sales Manager")
        if mobile:
            for label, value in zip(("Mobile Phone", "Mobile Area Code", "Mobile"), mobile):
                fusion.fill(label, value)
                fusion.wait_ready()
                assert fusion.read(label) == value, (label, fusion.read(label))
        fusion.fill("Email", f"{contact_last_name.lower()}@example.com")
        fusion.wait_ready()
        fusion.click_action("Save and Continue")
        fusion.wait_ready()
        assert f"Edit Partner: {name}" in _page_text(tb), fusion.errors() or _page_text(tb)[:300]


def assign_partner_territories(tb, fusion) -> None:
    """Run Actions > Assign Territories on the open partner and wait for its Processing dialog to close."""
    page = tb.web.page(title="*")
    page.button(text="Actions", visible=True, index=1).click()
    time.sleep(1)
    item = page.element(css='[role="menuitem"][id$=":object-subtitle:cmi1"]', visible=True)
    assert item.read().strip() == "Assign Territories", item.read()
    item.click()
    deadline = time.monotonic() + 120
    time.sleep(2)
    while True:
        dialog = fusion.dialog()
        if not dialog:
            break
        assert dialog.title == "Processing" and not dialog.is_error, dialog
        assert time.monotonic() < deadline, "The territory assignment did not finish"
        time.sleep(2)
    assert not fusion.errors(), fusion.errors()


# Time cards (Me > Time and Absences; the Redwood time card grid)

_TIMECARD_CELL_JS = """
const grid = document.getElementById('timecard-datagrid');
const norm = s => s.replace(/\\s+/g, ' ').replace(/ \\*$/, '').trim();
const leaves = Array.from(grid.querySelectorAll('*')).filter(e => e.offsetParent && e.children.length === 0);
const head = leaves.find(e => norm(e.textContent) === COLUMN);
const rowHead = leaves.find(e => norm(e.textContent) === String(ROW) && e.getBoundingClientRect().left < 30);
if (!head || !rowHead) return '';
const h = head.getBoundingClientRect(), r = rowHead.getBoundingClientRect();
const el = document.elementFromPoint(h.left + h.width / 2, r.top + r.height / 2);
const cell = el && el.closest('.oj-datagrid-cell');
return cell ? cell.id : '';
"""
_TIMECARD_EDITOR_JS = """
document.querySelectorAll('[data-tbx="tc-edit"]').forEach(e => e.removeAttribute('data-tbx'));
const input = Array.from(document.querySelectorAll('#timecard-datagrid input')).find(
  e => e.offsetParent && !e.id.startsWith('oj-searchselect-filter'));
if (!input) return '';
const editor = input.closest('oj-select-single') || input;
editor.setAttribute('data-tbx', 'tc-edit');
return editor.tagName;
"""


def timecard_cell(tb, column: str, row: int = 1) -> str:
    """Text of a time card grid cell, by column header (e.g. "Project", "Monday, January 05")."""
    page = tb.web.page(title="*")
    cell = page.javascript(f"const COLUMN={json.dumps(column)}, ROW={row};" + _TIMECARD_CELL_JS)
    assert cell, f"No time card cell {column!r} in row {row}"
    return page.javascript(f"return document.getElementById({json.dumps(cell)}).textContent.trim()")


def timecard_enter(tb, column: str, value: str, row: int = 1, search: str | None = None) -> None:
    """Enter `value` in a time card grid cell; list cells search `search` (default: value) and pick value."""
    page = tb.web.page(title="*")
    cell = page.javascript(f"const COLUMN={json.dumps(column)}, ROW={row};" + _TIMECARD_CELL_JS)
    assert cell, f"No time card cell {column!r} in row {row}"
    page.element(css=f"#{cell}").double_click()
    time.sleep(1)
    editor = page.javascript(_TIMECARD_EDITOR_JS)
    assert editor, f"{column}: no editor opened"
    if editor != "OJ-SELECT-SINGLE":
        page.element(css='[data-tbx="tc-edit"]', visible=True).input(value, then="TAB")
        time.sleep(1)
        return
    page.element(css='[data-tbx="tc-edit"] input', visible=True, index=1).input(search or value)
    deadline = time.monotonic() + 30
    while True:
        options = page.element(css=_RW_OPTION, visible=True)
        texts = [page.element(css=_RW_OPTION, visible=True, index=i).read().strip() for i in range(1, options.count() + 1)]
        if value in texts:
            page.element(css=_RW_OPTION, visible=True, index=texts.index(value) + 1).click()
            time.sleep(1)
            return
        assert time.monotonic() < deadline, f"{column}: no option {value!r} in {texts}"
        time.sleep(1)


def open_time_and_absences(tb, fusion) -> None:
    fusion.go_home()
    fusion.wait_ready()
    fusion.navigate("Me > Time and Absences")
    fusion.wait_ready()


def add_absence(tb, fusion, absence_type: str, start: str, reason: str) -> None:
    """Time and Absences > Add Absence > Continue Without Journey; enter a one-day absence and Save."""
    open_time_and_absences(tb, fusion)
    fusion.click_action("Add Absence")
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while "Continue Without Journey" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(2)
    rw_button(tb, "Continue Without Journey")
    fusion.wait_ready()
    page = tb.web.page(title="*")
    deadline = time.monotonic() + 60
    while "Absence Type" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(2)
    rw_select(page, "Absence Type", absence_type)
    fusion.wait_ready()
    page.element(css='input[id^="absence-start-date"]', visible=True).input(start, then="TAB")  # fills the end date and times
    fusion.wait_ready()
    rw_select(page, "Reason", reason)
    fusion.wait_ready()
    values = page.javascript(
        "return ['start-date', 'end-date'].map(k => document.querySelector('input[id^=\"absence-' + k + '\"]').value).join('|')")
    assert values == f"{start}|{start}", values
    page.button(text="Save", visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while "Edit Absence" not in _page_text(tb)[:300]:
        assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:300]
        time.sleep(2)


def existing_absences(tb, fusion) -> str:
    """The text of Time and Absences > Existing Absences."""
    open_time_and_absences(tb, fusion)
    fusion.click_action("Existing Absences")
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while "Existing Absences" not in _page_text(tb)[:200]:
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(2)
    time.sleep(3)  # the list fills in after the header
    return _page_text(tb)


def add_time_card(tb, fusion, day: str) -> str:
    """Open a new time card for the period that holds `day` (m/d/yy); return the period text."""
    open_time_and_absences(tb, fusion)
    fusion.click_action("Add Time Card")
    fusion.wait_ready()
    page = tb.web.page(title="*")
    deadline = time.monotonic() + 60
    while "Time card period" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(2)
    rw_input(page, "Date", day, then="TAB")
    time.sleep(2)
    found = re.search(r"Period (\d+/\d+/\d+ - \d+/\d+/\d+)", _page_text(tb))
    assert found, _page_text(tb)[:300]
    page.button(text="Add", visible=True).click()
    fusion.wait_ready()
    start, end = found.group(1).split(" - ")
    deadline = time.monotonic() + 60
    while f"Time Card Period {start} to {end}" not in _page_text(tb):
        assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:300]
        time.sleep(2)
    return found.group(1)


def submit_time_card(tb, fusion) -> None:
    """Submit the open time card; fail with Fusion's messages if it is refused."""
    page = tb.web.page(title="*")
    page.button(text="Submit", visible=True).click()
    deadline = time.monotonic() + 90
    while "Time Card Period" in _page_text(tb):
        assert not fusion.errors(), fusion.errors()
        assert time.monotonic() < deadline, "The time card was not submitted"
        time.sleep(2)


# Project Management (Projects > Project Management; its Tasks panel opens Redwood pages in a new tab)

def rw_button(tb, label: str) -> None:
    """Click the visible Redwood button whose aria-label, title or text is `label`."""
    page = tb.web.page(title="*")
    found = page.javascript(
        "document.querySelectorAll('[data-tbx=\"btn\"]').forEach(e => e.removeAttribute('data-tbx'));"
        "const b = Array.from(document.querySelectorAll('button, oj-button, a')).find(e => e.offsetParent &&"
        f" (e.getAttribute('aria-label') || e.title || e.textContent).trim() === {json.dumps(label)});"
        "if (b) { b.setAttribute('data-tbx', 'btn'); return 'ok'; } return '';")
    assert found, f"No button {label!r}"
    page.element(css='[data-tbx="btn"]').click()


def open_project_management_task(tb, fusion, project: str, task: str) -> None:
    """In Project Management, select `project` and open the Tasks panel link `task` (it opens in a new tab)."""
    fusion.go_home()
    fusion.wait_ready()
    page = tb.web.page(title="*")
    page.link(id="groupNode_projects").click()
    time.sleep(1)
    page.link(id="itemNode_projects_pjt_project_management_0").click()
    fusion.wait_ready()
    projects = fusion.table("My Projects")
    projects.click_cell(str(projects.find(project).row), "Project Number")  # the task links act on the selected project
    time.sleep(1)
    page.element(css='a[id$=":_FOTsr1:0:sdi2::disAcr"]', visible=True).click()  # the Tasks panel icon
    time.sleep(2)
    page.link(text=task, visible=True).click()
    # Redwood tasks open in a new tab, ADF ones (Manage Issues) in this one.
    deadline = time.monotonic() + 60
    while True:
        tabs = tb.web.pages()
        if len(tabs) > 1 or not tabs[0].title.startswith("Manage Project Plan"):
            break
        assert time.monotonic() < deadline, f"{task} did not open"
        time.sleep(2)
    if len(tabs) > 1:
        tb.web.page(title="Manage Project Plan*").close_tab()  # keep one tab, so page(title="*") finds the new one
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while project not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(2)


def redwood_rows(tb) -> list[str]:
    """The text of each visible row of the Redwood list on the page."""
    return tb.web.page(title="*").javascript(
        "return Array.from(document.querySelectorAll('oj-table tbody tr, oj-list-view li[role=row]'))"
        ".filter(e => e.offsetParent).map(r => r.innerText.replace(/\\s+/g, ' ').trim()).filter(x => x)"
        ".join('\\n')").splitlines()


def create_change_request(tb, fusion, name: str, number: str, description: str) -> None:
    """On Manage Change Requests, create a Medium / Technical Issue change request, save it and return to the list."""
    page = tb.web.page(title="*")
    rw_button(tb, "Create Change Request")
    fusion.wait_ready()
    deadline = time.monotonic() + 30
    while "Create Change Request" not in _page_text(tb)[:200]:
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(1)
    rw_input(page, "Name", name)
    rw_input(page, "Number", number)
    rw_select(page, "Priority", "Medium")
    rw_select(page, "Reason", "Technical Issue")
    rw_input(page, "Description", description)
    for label, value in [("Name", name), ("Number", number), ("Description", description)]:
        assert rw_read(page, label) == value, (label, rw_read(page, label))
    page.button(text="Save", visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while "Last updated" not in _page_text(tb)[:400]:  # the saved request shows its name and update time
        assert time.monotonic() < deadline, fusion.errors() or _page_text(tb)[:400]
        time.sleep(2)
    page.button(text="Cancel", visible=True).click()
    fusion.wait_ready()


def create_project_issue(tb, fusion, summary: str, need_by: str, description: str) -> None:
    """On Manage Issues (ADF), create a General / Medium / New issue and save it."""
    fusion.click_action("Create")
    fusion.wait_ready()
    fusion.fill("Summary", summary)
    fusion.select("Priority", "Medium")
    fusion.select("Status", "New")
    fusion.set_date("Need-by Date", need_by)
    fusion.fill("Description", description)
    fusion.wait_ready()
    for label, value in [("Summary", summary), ("Type", "General"), ("Priority", "Medium"),
                         ("Status", "New"), ("Need-by Date", need_by)]:
        assert fusion.read(label) == value, (label, fusion.read(label))
    fusion.click_action("Save and Close")
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()


def find_project_issue(tb, fusion, summary: str, timeout_s: int = 180) -> str:
    """Search Manage Issues for `summary` (the default "Open action items" filter hides new issues); return its row text."""
    deadline = time.monotonic() + timeout_s
    removed = False
    while True:
        if not removed and "Open action items" in _page_text(tb):
            fusion.click_action("Remove Filter: Open action items")
            fusion.wait_ready()
            removed = True
        fusion.search("Sea&rch", summary)
        fusion.wait_ready()
        text = _page_text(tb)
        found = re.search(rf"\w+ {re.escape(summary)} Status \S+ Owner .+? Due \S+", text)
        if found:
            return found.group(0)
        assert time.monotonic() < deadline, f"Issue {summary!r} not found: {text[text.find('Sort By'):][:300]}"
        time.sleep(15)


def project_change_order_state(tb, fusion, name: str, show: str | None = None, timeout_s: int = 120) -> tuple[str, str]:
    """(Stage, Status) of change order `name` on Manage Change Orders (optionally switching the Show filter)."""
    deadline = time.monotonic() + timeout_s
    while True:
        if show and fusion.read("Show") != show:
            # The first change away from the default "Requiring attention" does not reach the list query
            # (it keeps showing No data); a second change does. So go through another value first.
            for value in ("All" if show != "All" else "Completed", show):
                fusion.select("Show", value)
                fusion.wait_ready()
                time.sleep(4)
        fusion.search("Name", name)  # the list only renders its first rows
        fusion.wait_ready()
        time.sleep(3)
        found = re.search(rf"{re.escape(name)} Owner .+? Stage (\S+) Status "
                          r"(In Progress|Draft|Approved|Rejected|Completed|Canceled|\S+)", _page_text(tb))
        if found:
            return found.group(1), found.group(2)
        assert time.monotonic() < deadline, (
            f"Change order {name} not listed (Show={fusion.read('Show')!r}): {_page_text(tb)[:400]}")
        time.sleep(5)


def create_project_change_order(tb, fusion, name: str, description: str, participant: str) -> None:
    """Manage Change Orders > Create: Medium / General Modifications, `participant` as Assessor, Reviewer and Approver; Save; Cancel."""
    fusion.click_action("Create")
    fusion.wait_ready()
    fusion.fill("Name", name)
    fusion.fill("Description", description)
    fusion.select("Priority", "Medium")
    fusion.wait_ready()
    assert fusion.read("Reason") == "General Modifications", fusion.read("Reason")
    fusion.fill("Participant", participant)
    fusion.wait_ready()
    fusion.click_action("Add Participant")
    fusion.wait_ready()
    # The participant row's checkboxes are, in order, Assessor, Reviewer, Approver and Implementor.
    page = tb.web.page(title="*")
    for index in (1, 2, 3):
        page.element(css='input[type=checkbox][id$="::content"]', visible=True, index=index).click()
        fusion.wait_ready()
    row = fusion.table("Results").record_at(1)
    assert row["Name"].startswith(participant), row
    assert (row["Assessor"], row["Reviewer"], row["Approver"]) == ("true", "true", "true"), row
    fusion.click_action("Save")
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()
    fusion.click_action("Cancel")
    fusion.wait_ready()


def open_project_change_order(tb, fusion, name: str) -> None:
    tb.web.page(title="*").link(text=name, visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while not fusion.page_title().startswith(f"Edit Change Order: {name}"):
        assert time.monotonic() < deadline, fusion.page_title()
        time.sleep(2)


# Projects (Projects > Project Financial Management)

def create_financial_project(tb, fusion, name: str, number: str, start: str, finish: str,
                             template: str, manager: str) -> None:
    """Create a project from `template` (Manage Projects > Create); leave its Financial Project Plan open."""
    fusion.go_home()
    fusion.wait_ready()
    page = tb.web.page(title="*")
    page.link(id="groupNode_projects").click()
    time.sleep(1)
    page.link(id="itemNode_projects_projects_0").click()  # Project Financial Management
    fusion.wait_ready()
    fusion.click_action("Create")
    fusion.wait_ready()
    fusion.select("Source Template", template)
    fusion.wait_ready()
    fusion.fill("Project Name", name)
    fusion.fill("Project Number", number)
    fusion.set_date("Project Start Date", start)
    fusion.set_date("Project Finish Date", finish)
    fusion.wait_ready()
    fusion.select_lov("Project Manager", manager)
    fusion.wait_ready()
    assert (fusion.read("Project Start Date"), fusion.read("Project Finish Date")) == (start, finish)
    assert fusion.read("Project Manager") == manager, fusion.read("Project Manager")
    page.button(text="Save and Continue", visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 90
    while not fusion.page_title().startswith("Manage Financial Project Plan"):
        assert not fusion.errors(), fusion.errors()
        assert time.monotonic() < deadline, fusion.page_title()
        time.sleep(2)
    plan = fusion.table("Manage Project Plan")
    assert plan.record_at(1)["Task Name"] == name, plan.record_at(1)


def my_financial_project(fusion, name: str) -> dict:
    """The row of project `name` in Manage Projects (My Projects) after the plan is closed."""
    results = fusion.table("Search Results")
    rows = [results.record_at(i) for i in range(1, results.row_count() + 1)]
    found = [r for r in rows if r["Project Name"] == name]
    assert found, f"Project {name!r} not in My Projects: {[r['Project Name'] for r in rows]}"
    return found[0]


def change_project_status(fusion, name: str, status: str) -> bool:
    """Click the project's Project Status in Manage Projects and change it to `status`.

    Returns False (and changes nothing) when the project already has that status.
    """
    if my_financial_project(fusion, name)["Project Status"] == status:
        return False
    results = fusion.table("Search Results")
    results.click_cell(str(results.find(name).row), "Project Status")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Change Project Status", dialog
    fusion.select("To", status)
    fusion.wait_ready()
    assert fusion.read("To") == status, f"Change Status To is {fusion.read('To')!r}, not {status!r}: {dialog.body_text[:300]}"
    fusion.confirm_dialog("Save and Close")
    fusion.wait_ready()
    assert not fusion.dialog() and not fusion.errors(), fusion.dialog() or fusion.errors()
    return True


def _plan_rows(fusion) -> list[dict]:
    plan = fusion.table("Manage Project Plan")
    return [plan.record_at(i) for i in range(1, plan.row_count() + 1)]


def add_plan_task(tb, fusion, kind: str, after: str, number: str, name: str, start: str, finish: str) -> None:
    """Create Task > `kind` ("Subtask", "Peer Task", "Milestone as Peer", ...) next to the row `after`; fill it in."""
    page = tb.web.page(title="*")
    fusion.table("Manage Project Plan").click_row(after)
    time.sleep(1)
    fusion.click_action("Create Task")
    time.sleep(1)
    items = '[role="menuitem"]'
    texts = [page.element(css=items, visible=True, index=i).read().strip()
             for i in range(1, page.element(css=items, visible=True).count() + 1)]
    assert kind in texts, texts
    page.element(css=items, visible=True, index=texts.index(kind) + 1).click()
    fusion.wait_ready()
    blank = [i for i, r in enumerate(_plan_rows(fusion), 1) if not r["Task Number"]]
    assert len(blank) == 1, f"Expected one new plan row, found {blank}"
    row = str(blank[0])
    plan = fusion.table("Manage Project Plan")
    plan.edit_cell(row, "Task Number", number)
    plan.edit_cell(row, "Task Name", name)
    if not kind.startswith("Milestone"):  # a milestone's start follows its finish
        plan.edit_cell(row, "Planned Start Date", start)
    plan.edit_cell(row, "Planned Finish Date", finish)
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()
    record = fusion.table("Manage Project Plan").record_at(int(row))
    assert (record["Task Number"], record["Task Name"], record["Planned Start Date"], record["Planned Finish Date"]) == (
        number, name, start, finish), record


def _open_task_resources(fusion, task: str) -> None:
    plan = fusion.table("Manage Project Plan")
    plan.click_cell(str(plan.find(task).row), "Resources")
    fusion.wait_ready()
    dialog = fusion.dialog()
    if dialog and dialog.title == "Warning":  # "Changes to the project plan will be saved"
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title.startswith("Manage Resources"), dialog


def assign_task_resource(tb, fusion, task: str, resource: str, quantity: str) -> None:
    """Assign the labor resource `resource` with `quantity` planned hours to plan task `task`."""
    _open_task_resources(fusion, task)
    resources = fusion.table("Resources")
    if resources.record_at(1)["Resource"]:  # the dialog offers one blank row for a task without resources
        fusion.confirm_dialog("Assign Planning Resource")
        fusion.wait_ready()
    resources = fusion.table("Resources")
    row = next(i for i in range(1, resources.row_count() + 1) if not resources.record_at(i)["Resource"])
    resources.edit_cell(str(row), "Resource", resource)
    resources.edit_cell(str(row), "Quantity > Planned", quantity)
    fusion.wait_ready()
    assert fusion.table("Resources").record_at(row)["Resource"] == resource
    fusion.confirm_dialog("Save and Close")
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()


def task_resources(tb, fusion, task: str) -> list[str]:
    """The resources assigned to plan task `task` (reads Manage Resources, then cancels it)."""
    _open_task_resources(fusion, task)
    resources = fusion.table("Resources")
    names = [resources.record_at(i)["Resource"] for i in range(1, resources.row_count() + 1)]
    fusion.confirm_dialog("Cancel")
    fusion.wait_ready()
    return [n for n in names if n]


# Product Information Management (items and change orders)

def create_pim_item(tb, fusion, item: str, description: str, organization: str = "000", uom: str = "Bx") -> None:
    """Create a stocked, transactable Finished Good item without lot or serial control and save it."""
    with tb.group(f"Create the item {item}"):
        fusion.navigate("Product Information Management")
        fusion.wait_ready()
        fusion.open_task("Create Item")
        fusion.wait_ready()
        fusion.fill("Organization", organization)
        fusion.wait_ready()
        assert fusion.read("Organization") == organization and fusion.read("Number of Items") == "1"
        assert fusion.read("Item Class"), "Item Class did not default"
        fusion.confirm_dialog("OK")
        fusion.wait_ready()
        dialog = fusion.dialog()
        if dialog and "Yes" in dialog.buttons:  # "Ensure that item classes ... are redeployed. Do you want to continue?"
            fusion.confirm_dialog("Yes")
            fusion.wait_ready()
        fusion.fill("Item", item)
        fusion.fill("Description", description)
        fusion.select("User Item Type", "Finished Good")
        fusion.fill("Primary Unit of Measure", uom)
        fusion.wait_ready()
        for label, value in [("Item", item), ("Description", description), ("User Item Type", "Finished Good"),
                             ("Primary Unit of Measure", uom)]:
            assert fusion.read(label) == value, (label, fusion.read(label))

    with tb.group("Set the inventory attributes and save"):
        fusion.open_tab("Specifications")
        fusion.wait_ready()
        tb.web.page(title="*").link(text="Inventory", visible=True).click()
        fusion.wait_ready()
        for label in ("Inventory Item", "Stocked", "Transaction Enabled"):
            fusion.select(label, "Yes")
        fusion.wait_ready()
        # Lot and serial "Control" / "Generation" share a section label; check their selected values.
        selected = tb.web.page(title="*").javascript(
            "return Array.from(document.querySelectorAll('select')).filter(e => e.offsetParent)"
            ".map(e => e.options[e.selectedIndex] ? e.options[e.selectedIndex].text : '').join('|')").split("|")
        assert "No lot control" in selected and "No serial number control" in selected, selected
        fusion.click_action("Save")
        fusion.wait_ready()
        deadline = time.monotonic() + 60
        while f"Edit Item: {item} ({organization})" not in _page_text(tb):
            assert time.monotonic() < deadline, fusion.errors() or fusion.messages() or _page_text(tb)[:300]
            time.sleep(2)


def search_pim_items(tb, fusion, item: str) -> list[dict]:
    """Search Manage Items (already open) for `item`; return the result rows (one per organization)."""
    expand = tb.web.page(title="*").element(css='a[title="Expand Advanced Search"]', visible=True)
    if expand.count():  # the search region collapses after a search or a mass change
        expand.click()
        fusion.wait_ready()
    fusion.fill("Item", item)
    fusion.click_action("Search")
    fusion.wait_ready()
    results = fusion.table("Item Search Results")
    return [r for r in (results.record_at(i) for i in range(1, results.row_count() + 1)) if r["Item"] == item]


def assign_item_to_organization(tb, fusion, item: str, organization_code: str) -> str:
    """Manage Items: Manage Item Mass Changes > Assign to Organizations for `item`; return the process message."""
    fusion.open_task("Manage Items")
    fusion.wait_ready()
    rows = search_pim_items(tb, fusion, item)
    assert rows, f"{item} not found in Manage Items"
    results = fusion.table("Item Search Results")
    results.click_cell(str(results.find(item).row), "Organization")  # select the row (not its item link)
    time.sleep(1)
    fusion.click_menu("Manage Item Mass Changes > Assign to Organizations")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Assign Items to Organizations", dialog
    fusion.confirm_dialog("Select and Add")
    fusion.wait_ready()
    fusion.fill("Organization Code", organization_code)
    fusion.confirm_dialog("Search")
    fusion.wait_ready()
    organizations = fusion.table("Item Organization")
    organizations.click_row(organization_code)
    fusion.confirm_dialog("Apply")
    fusion.wait_ready()
    fusion.confirm_dialog("Done")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Assign Items to Organizations", dialog
    assert f" {organization_code} " in f" {dialog.body_text} ", dialog.body_text[:400]
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Process Details", dialog
    fusion.confirm_dialog("Submit")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and "was submitted" in dialog.body_text, dialog
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    return dialog.body_text


def open_pim_item(tb, fusion, item: str, organization: str = "000") -> None:
    """Manage Items: open `item` in `organization` from the search results."""
    fusion.open_task("Manage Items")
    fusion.wait_ready()
    rows = search_pim_items(tb, fusion, item)
    assert organization in [r["Organization"] for r in rows], rows
    tb.web.page(title="*").link(text=item, visible=True, index=1).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while f"Edit Item: {item} ({organization})" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(2)


def create_item_structure(tb, fusion, item: str, name: str, organization: str = "000") -> list[dict]:
    """Tasks > Create Item Structure (Create New) for `item`, save the item; return the Structures tab rows."""
    fusion.open_task("Create Item Structure")
    fusion.wait_ready()
    fusion.fill("Organization", organization)
    fusion.wait_ready()
    fusion.fill("Item", item)
    fusion.wait_ready()
    assert (fusion.read("Organization"), fusion.read("Item")) == (organization, item)
    fusion.confirm_dialog("OK")  # Create New is the default
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Create New Item Structure" and item in dialog.body_text, dialog
    fusion.fill("Name", name)
    fusion.wait_ready()
    assert fusion.read("Name") == name, fusion.read("Name")
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    assert not fusion.dialog() and not fusion.errors(), fusion.dialog() or fusion.errors()
    fusion.open_tab("Structures")
    fusion.wait_ready()
    fusion.click_action("Save")
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()
    structures = fusion.table("Item Structures")
    return [structures.record_at(i) for i in range(1, structures.row_count() + 1)]


def create_pack(tb, fusion, item: str, pack_item: str, organization: str = "000") -> str:
    """Tasks > Create Pack for `item`, adding `pack_item` above it; save. Returns the pack hierarchy text."""
    fusion.open_task("Create Pack")
    fusion.wait_ready()
    fusion.fill("Organization", organization)
    fusion.wait_ready()
    fusion.fill("Item", item)
    fusion.wait_ready()
    assert (fusion.read("Organization"), fusion.read("Item")) == (organization, item)
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Create Pack" and item in dialog.body_text, dialog
    # "Add pack item" and "Above" are the defaults.
    checked = tb.web.page(title="*").javascript(
        "return Array.from(document.querySelectorAll('input[type=radio]')).filter(e => e.offsetParent && e.checked)"
        ".map(e => (e.closest('td,span,div') || {}).textContent.trim()).join('|')").split("|")
    assert "Add pack item" in checked and "Above" in checked, checked
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Add Pack Item", dialog
    fusion.fill("Item", pack_item)
    fusion.confirm_dialog("Search")
    fusion.wait_ready()
    fusion.table("Search Results").click_row(pack_item)
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    assert not fusion.dialog() and f"Edit Item: {item} ({organization})" in _page_text(tb), fusion.dialog() or _page_text(tb)[:300]
    fusion.click_action("Save")
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()
    found = re.search(rf"\S+ {re.escape(pack_item)} .*?{re.escape(item)}", _page_text(tb))
    assert found, f"{pack_item} is not above {item} in the pack hierarchy"
    return found.group(0)


def add_item_to_change_order(tb, fusion, item: str, change_order: str, organization: str = "000") -> str:
    """Manage Items: add `item` to the existing change order and open it (Save and Edit); return its page text."""
    fusion.open_task("Manage Items")
    fusion.wait_ready()
    fusion.fill("Item", item)
    fusion.click_action("Search")
    fusion.wait_ready()
    results = fusion.table("Item Search Results")
    row = results.row_where({"Item": item}).values
    assert row["Organization"] == organization, row
    results.click_cell(str(results.find(item).row), "Organization")  # select the row (not its item link)
    time.sleep(1)
    fusion.click_menu("Actions > Add to Change Order")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and "Select Change Order" in dialog.title, dialog
    assert f"({organization})" in dialog.body_text, dialog.body_text
    tb.web.page(title="*").element(css='input[id$=":selectChangeOption2::content"]', visible=True).click()  # Add to Existing
    fusion.wait_ready()
    fusion.fill("Change Order", change_order)
    fusion.wait_ready()
    fusion.confirm_dialog("Next")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and "Add to Existing Change Order" in dialog.title, dialog
    assert f"Number {change_order}" in dialog.body_text and item in dialog.body_text, dialog.body_text
    fusion.confirm_dialog("Save and Edit")
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while not fusion.page_title().startswith(f"Change Order : {change_order}"):
        assert time.monotonic() < deadline, fusion.errors() or fusion.page_title()
        time.sleep(2)
    return _page_text(tb)


# HR (My Client Groups > New Person and Person Management)

def _tag_table_input(tb, table: str, suffix: str, name: str) -> str:
    """Mark the visible input whose id ends with `suffix` inside the ADF table `table` with data-tbx=`name`."""
    found = tb.web.page(title="*").javascript(
        "const t = Array.from(document.querySelectorAll('table,div')).find(e => e.offsetParent &&"
        f" (e.getAttribute('summary') || e.getAttribute('aria-label') || '') === {json.dumps(table)});"
        "if (!t) return '';"
        f"const i = Array.from(t.querySelectorAll('input')).find(e => e.offsetParent && e.id.endsWith({json.dumps(suffix)}));"
        f"if (!i) return ''; i.setAttribute('data-tbx', {json.dumps(name)}); return 'ok';")
    assert found, f"No input {suffix!r} in table {table!r}"
    return f'[data-tbx="{name}"]'


def _pick_from_search_dialog(fusion, field: str, value: str, column: str) -> None:
    """In an open "Search and Select" dialog, search `field` = `value` and pick the row whose `column` is `value`."""
    fusion.fill(field, value)
    fusion.confirm_dialog("Search")
    fusion.wait_ready()
    results = fusion.table("Results")
    rows = [results.record_at(i)[column] for i in range(1, results.row_count() + 1)]
    assert value in rows, f"{value!r} not found: {rows}"
    results.click_row(str(rows.index(value) + 1))
    fusion.confirm_dialog("OK")
    fusion.wait_ready()


def hire_employee(tb, fusion, first: str, last: str, birth_date: str, email: str, salary: str) -> None:
    """New Person > Hire an Employee in US1 Legal Entity (New York address, work phone and email, US1 Annual Salary)."""
    page = tb.web.page(title="*")
    with tb.group("Identification"):
        fusion.go_home()
        fusion.wait_ready()
        fusion.navigate("My Client Groups > New Person")
        fusion.wait_ready()
        page.link(text="Hire an Employee", visible=True, index=2).click()  # the first is the task's icon
        fusion.wait_ready()
        deadline = time.monotonic() + 60
        while "Hire an Employee: Identification" not in _page_text(tb):
            assert time.monotonic() < deadline, _page_text(tb)[:300]
            time.sleep(2)
        assert fusion.read("Hire Date"), "Hire Date did not default"
        fusion.select("Hire Action", "Hire")
        fusion.wait_ready()
        fusion.select("Hire Reason", "Mergers & Aquisitions")  # sic
        fusion.fill("Legal Employer", "US1 Legal Entity")
        fusion.wait_ready()
        fusion.fill("Last Name", last)
        fusion.fill("First Name", first)
        fusion.select("Title", "Mr.")
        fusion.select("Gender", "Male")
        fusion.set_date("Date of Birth", birth_date)
        fusion.wait_ready()
        for label, value in [("Hire Action", "Hire"), ("Legal Employer", "US1 Legal Entity"), ("Last Name", last),
                             ("First Name", first), ("Date of Birth", birth_date)]:
            assert fusion.read(label) == value, (label, fusion.read(label))
        fusion.click_action("Next")
        fusion.wait_ready()
        dialog = fusion.dialog()
        if dialog and "Matching" in dialog.title:  # continue without choosing a match
            fusion.confirm_dialog("Continue")
            fusion.wait_ready()

    with tb.group("Person Information"):
        assert "Hire an Employee: Person Information" in _page_text(tb), fusion.errors() or _page_text(tb)[:300]
        fusion.fill("Address Line 1", "123 ELM ST")
        fusion.fill("ZIP Code", "10001")  # fills State NY, City Manhattan and County New York
        fusion.wait_ready()
        assert (fusion.read("State"), fusion.read("City"), fusion.read("County")) == ("NY", "Manhattan", "New York")
        fusion.select("Marital Status", "Single")
        fusion.table("Phone Details").add_row()
        fusion.wait_ready()
        page.element(css=_tag_table_input(tb, "Phone Details", ":soc1::content", "phone-type"), visible=True).input(
            "Work Phone", then="TAB")
        fusion.wait_ready()
        page.element(css=_tag_table_input(tb, "Phone Details", ":it3::content", "phone"), visible=True).input(
            "1234567", then="TAB")
        fusion.wait_ready()
        # The Country Code list loads lazily; its Search... dialog finds United States.
        page.element(css=_tag_table_input(tb, "Phone Details", ":iclov1::content", "phone-cc"), visible=True).click()
        tb.web.page(title="*").javascript(
            "const t = Array.from(document.querySelectorAll('table,div')).find(e => e.offsetParent &&"
            " (e.getAttribute('summary') || e.getAttribute('aria-label') || '') === 'Phone Details');"
            "Array.from(t.querySelectorAll('a')).find(e => e.offsetParent && /iclov1.*lovIconId/.test(e.id))"
            ".setAttribute('data-tbx', 'phone-cc-lov');")
        page.element(css='[data-tbx="phone-cc-lov"]').click()
        time.sleep(2)
        page.link(text="Search...", visible=True).click()
        fusion.wait_ready()
        _pick_from_search_dialog(fusion, "Country", "United States", "Country")
        fusion.table("Email Details").add_row()
        fusion.wait_ready()
        page.element(css=_tag_table_input(tb, "Email Details", ":soc1::content", "email-type"), visible=True).input(
            "Work Email", then="TAB")
        fusion.wait_ready()
        page.element(css=_tag_table_input(tb, "Email Details", ":it1::content", "email"), visible=True).input(
            email, then="TAB")
        fusion.wait_ready()
        phone = fusion.table("Phone Details").record_at(1)
        assert (phone["Type"], phone["Country Code"], phone["Number"]) == ("Work Phone", "United States 1", "1234567"), phone
        mail = fusion.table("Email Details").record_at(1)
        assert (mail["Type"], mail["Email"]) == ("Work Email", email), mail
        assert not fusion.errors(), fusion.errors()
        fusion.click_action("Next")
        fusion.wait_ready()

    with tb.group("Employment Information"):
        assert "Hire an Employee: Employment Information" in _page_text(tb), fusion.errors() or _page_text(tb)[:300]
        for label, value in [("I-9 Status", "Verified"), ("E-Verify Status", "Employment Authorized"),
                             ("Business Unit", "US1 Business Unit")]:
            fusion.fill(label, value)
            fusion.wait_ready()
            assert fusion.read(label) == value, (label, fusion.read(label))
        assert fusion.read("Assignment Status") == "Active - Payroll Eligible", fusion.read("Assignment Status")
        fusion.click_action("Next")
        fusion.wait_ready()

    with tb.group("Compensation"):
        assert "Hire an Employee: Compensation" in _page_text(tb), fusion.errors() or _page_text(tb)[:300]
        fusion.fill("Salary Basis", "US1 Annual Salary")
        fusion.wait_ready()
        fusion.fill("Salary Amount", salary)
        fusion.wait_ready()
        assert fusion.read("Salary Basis") == "US1 Annual Salary" and amount(fusion.read("Salary Amount")) == float(salary)
        fusion.click_action("Next")
        fusion.wait_ready()

    with tb.group("Review and submit"):
        text = _page_text(tb)
        assert "Hire an Employee: Review" in text and "US1 Annual Salary" in text and "USD" in text, text[:300]
        _submit_hr_request(fusion)


def _submit_hr_request(fusion) -> None:
    """Submit an HR request: confirm the warning and close the confirmation."""
    fusion.click_action("Submit")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and "will be submitted" in dialog.body_text, dialog or fusion.errors()
    fusion.confirm_dialog("Yes")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and "The request was submitted" in dialog.body_text, dialog or fusion.errors()
    fusion.confirm_dialog("OK")
    fusion.wait_ready()


def find_person(tb, fusion, last: str, timeout_s: int = 300) -> dict:
    """Person Management: search Name = `last` until one person is found (new hires take a minute); return the row."""
    deadline = time.monotonic() + timeout_s
    while True:
        fusion.go_home()
        fusion.wait_ready()
        fusion.navigate("My Client Groups > Person Management")
        fusion.wait_ready()
        fusion.fill("Name", last)
        fusion.click_action("Search")
        fusion.wait_ready()
        results = fusion.table("Search Results")
        rows = [results.record_at(i) for i in range(1, results.row_count() + 1)]
        if rows:
            assert len(rows) == 1, rows
            return rows[0]
        assert time.monotonic() < deadline, f"No person named {last!r} after {timeout_s} s"
        time.sleep(20)


def change_assignment(tb, fusion, name: str, department: str, location: str) -> None:
    """Open `name` from Person Management results; Edit > Update (Assignment Change) to `department` and `location`."""
    page = tb.web.page(title="*")
    page.link(text=name, visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while "Employment" not in fusion.page_title():
        assert time.monotonic() < deadline, fusion.page_title()
        time.sleep(2)
    page.element(css='[id$=":Manag1:0:AP1:edit"] a', visible=True, index=1).click()  # the assignment's Edit menu
    time.sleep(1)
    _click_menu_item(tb, "Update")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Update Employment", dialog
    assert fusion.read("Effective Start Date"), "Effective Start Date did not default"
    fusion.select("Action", "Assignment Change")
    fusion.wait_ready()
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    assert "Edit Employment: Assignment Change" in _page_text(tb), fusion.errors() or _page_text(tb)[:300]
    # The department's name must be exact; its list only offers Search..., so use the search dialog.
    fusion.click_action("Search Departments")
    time.sleep(2)
    page.link(text="Search...", visible=True).click()
    fusion.wait_ready()
    _pick_from_search_dialog(fusion, "Name", department, "Name")
    fusion.fill("Location", location)
    fusion.wait_ready()
    assert (fusion.read("Department"), fusion.read("Location")) == (department, location), fusion.errors()
    fusion.click_action("Review")
    fusion.wait_ready()
    text = _page_text(tb)
    assert f"Department {department}" in text and f"Location {location}" in text, text[:500]
    _submit_hr_request(fusion)


# Redwood fields that the pack does not reach (oj-select-single, barcode inputs)

_RW_OPTION = 'li[role="row"], li[role="option"], li[role="gridcell"]'
_RW_TAG_JS = """
const want = %s, kind = %s;
const visible = e => e && e.offsetParent;
for (const l of Array.from(document.querySelectorAll('label, oj-label, span, div'))) {
  if (!visible(l) || l.children.length > 1 || l.textContent.trim() !== want) continue;
  let c = l;
  for (let k = 0; k < 6 && c; k++, c = c.parentElement) {
    // the first visible input or textarea after the label (not one that comes before it)
    const inp = Array.from(c.querySelectorAll('input:not([type=checkbox]):not([id^=oj-searchselect-filter]), textarea'))
      .find(e => visible(e) && (l.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_FOLLOWING));
    if (!inp) continue;
    const target = kind === 'select' ? inp.closest('oj-select-single, oj-c-select-single') : inp;
    if (!target) continue;
    document.querySelectorAll('[data-tbx="' + want + '"]').forEach(e => e.removeAttribute('data-tbx'));
    target.setAttribute('data-tbx', want);
    return 'ok';
  }
}
return '';
"""


def _rw_tag(page, label: str, kind: str) -> str:
    """Mark the input (or select) labelled `label` with data-tbx and return its CSS."""
    found = page.javascript(_RW_TAG_JS % (json.dumps(label), json.dumps(kind)))
    assert found, f"No Redwood field labelled {label!r}"
    return f'[data-tbx="{label}"]'


def rw_input(page, label: str, value: str, then: str | None = None) -> None:
    """Type into the Redwood text or barcode field labelled `label`."""
    target = page.element(css=_rw_tag(page, label, "input"), visible=True)
    if then:
        target.input(value, then=then)
    else:
        target.input(value)


def rw_read(page, label: str) -> str:
    """The value of the Redwood field labelled `label`."""
    css = _rw_tag(page, label, "input")
    return page.javascript(f"return document.querySelector('{css}').value")


def rw_select(page, label: str, value: str, timeout_s: int = 30) -> None:
    """Pick `value` in the Redwood select (oj-select-single) labelled `label`."""
    css = _rw_tag(page, label, "select")
    page.element(css=css, visible=True).click()
    time.sleep(1)
    page.element(css=f"{css} input", visible=True, index=1).input(value)
    deadline = time.monotonic() + timeout_s
    while True:
        options = page.element(css=_RW_OPTION, visible=True)
        for i in range(1, options.count() + 1):
            option = page.element(css=_RW_OPTION, visible=True, index=i)
            if option.read().strip() == value:
                option.click()
                time.sleep(1)
                selected = page.javascript(f"return document.querySelector('{css} input').value")
                assert selected == value, (label, selected)
                return
        assert time.monotonic() < deadline, f"{label}: no option {value!r}"
        time.sleep(1)


# Interorganization transfers (Redwood Inventory Management)

def open_interorganization_transfer(tb, fusion, organization: str) -> None:
    """Start an Interorganization Transfer from `organization` (Inventory Management > View all actions)."""
    open_inventory_management(fusion)
    fusion.click_action("View all actions")
    fusion.wait_ready()
    fusion.click_action("Interorganization Transfer")
    fusion.wait_ready()
    page = tb.web.page(title="*")
    rw_select(page, "Organization Name", organization)
    page.button(text="Continue", visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 30
    while "Destination Organization" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(1)


def open_subinventory_transfer(tb, fusion, organization: str, reason: str) -> None:
    """Start a Subinventory Transfer in `organization` with `reason` (Inventory Management > View all actions)."""
    open_inventory_management(fusion)
    fusion.click_action("View all actions")
    fusion.wait_ready()
    fusion.click_action("Subinventory Transfer")
    fusion.wait_ready()
    page = tb.web.page(title="*")
    rw_select(page, "Organization Name", organization)
    page.button(text="Continue", visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 30
    while "Reason" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(1)
    rw_select(page, "Reason", reason)
    page.button(text="Continue", visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 30
    while "Item or GTIN Barcode" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(1)


def available_quantity(tb) -> float:
    """The "Available quantity is N" hint under a transfer line's Quantity."""
    deadline = time.monotonic() + 30
    while True:
        found = re.search(r"Available quantity is (-?[\d,.]+)", _page_text(tb))
        if found:
            return amount(found.group(1))
        assert time.monotonic() < deadline, "No available quantity shown"
        time.sleep(1)


def start_transfer_line(tb, fusion, item: str, subinventory: str) -> float:
    """Open the line drawer for `item` from `subinventory`; return its available quantity."""
    page = tb.web.page(title="*")
    rw_input(page, "Item or GTIN Barcode", item, then="ENTER")
    fusion.wait_ready()
    deadline = time.monotonic() + 30
    while "Source Subinventory" not in _page_text(tb):
        assert time.monotonic() < deadline, _page_text(tb)[:300]
        time.sleep(1)
    rw_input(page, "Source Subinventory Barcode", subinventory, then="ENTER")
    fusion.wait_ready()
    return available_quantity(tb)


# Suppliers (Procurement > Suppliers)


def open_supplier_task(tb, fusion, task: str) -> None:
    """Open a task from the Suppliers work area's Tasks drawer with SDK clicks.

    (Register Supplier opens a new tab, which fusion.open_task does not follow.)
    """
    fusion.navigate("Procurement > Suppliers")
    fusion.wait_ready()
    page = tb.web.page(title="*")
    page.link(id="*_FndTasksList::disAcr", tag="A", visible=True).click()  # the Tasks drawer
    page.link(text=task, visible=True).click()


def register_supplier(tb, fusion, company: str, contact_last_name: str, address: str = "500 Oracle Pkwy") -> str:
    """Register a prospective supplier (US1, Individual) with a contact and address ABC; return the request number.

    The registration is a Redwood guided process in a new tab; the Suppliers
    tab is closed so that one tab stays open. The address is looked up
    (api.addressy.com); the questionnaire's compliance answer needs an
    attachment, so a URL is attached.
    """
    with tb.group("Open Register Supplier"):
        open_supplier_task(tb, fusion, "Register Supplier")
        time.sleep(5)  # the registration opens in a new tab
        tb.web.page(title="Overview - Suppliers*").close_tab()
        page = tb.web.page(title="Registration*")
        fusion.wait_ready()
        dialog = fusion.dialog()
        if dialog and dialog.title == "Continue with your registration?":  # a draft from an earlier run
            fusion.confirm_dialog("Start Over")
            fusion.wait_ready()

    with tb.group("Company details"):
        fusion.fill("Company", company)
        for label, value in [
            ("Business Relationship", "Prospective"),
            ("Procurement BU", "US1 Business Unit"),
            ("Request Reason", "New Supply Source"),
            ("Country", "United States"),
            ("Organization Type", "Individual"),
            ("Supplier Type", "Supplier"),
        ]:
            fusion.select(label, value)
            fusion.wait_ready()
            assert fusion.read(label) == value, (label, fusion.read(label))
        assert fusion.read("Company") == company
        fusion.continue_step()
        fusion.wait_ready()

    with tb.group("Contact"):
        email = f"{contact_last_name.lower()}@example.com"
        fusion.fill("First Name", "Test")
        fusion.fill("Last Name", contact_last_name)
        fusion.fill("Email", email)
        fusion.wait_ready()
        assert fusion.read("Last Name") == contact_last_name and fusion.read("Email") == email
        fusion.continue_step()
        fusion.wait_ready()

    with tb.group("Address ABC"):
        fusion.fill("Address Name", "ABC")
        fusion.fill("Enter Address", address)
        match = page.element(css='[id^="lovDropdown_main-input-address-0"] li[role="row"]', visible=True)
        deadline = time.monotonic() + 30
        while not match.count():  # the address lookup answers after a few seconds
            assert time.monotonic() < deadline, f"No address found for {address!r}"
            time.sleep(1)
        page.element(css='[id^="lovDropdown_main-input-address-0"] li[role="row"]', visible=True, index=1).click()
        fusion.wait_ready()
        assert fusion.read("Address Name") == "ABC"
        assert address.lower() in fusion.read("Enter Address").lower(), fusion.read("Enter Address")

    with tb.group("Business classifications to questionnaire"):
        for _ in range(6):
            if not page.button(text="Continue", visible=True).count():
                break
            fusion.continue_step()
            fusion.wait_ready()
        page.radio(business_params={"AssociatedLabel": "a. Full Compliance"}, visible=True).click()
        fusion.click_action("Add Attachments")
        dialog = fusion.dialog()
        assert dialog and dialog.title == "Attach URL", dialog
        fusion.fill("URL", "https://example.com/compliance-report")
        fusion.confirm_dialog("Add URL")
        fusion.wait_ready()
        assert "Add Attachments (1)" in _page_text(tb), "The compliance report was not attached"

    with tb.group("Submit the registration"):
        page.button(text="Submit", visible=True).click()
        deadline = time.monotonic() + 60
        while True:
            found = re.search(r"Your registration request (\d+) was submitted", _page_text(tb))
            if found:
                break
            assert time.monotonic() < deadline, f"Registration not submitted: {fusion.messages()}"
            time.sleep(2)
        fusion.go_home()  # back to Fusion in this tab
        fusion.wait_ready()
    return found.group(1)


def wait_for_worklist_task(tb, fusion, search: str, timeout_s: int = 600) -> str:
    """Wait until a task matching `search` is in the signed-in user's worklist; return its title."""
    fusion.navigate("Worklist")
    fusion.wait_ready()
    loaded = time.monotonic() + 90
    while "Tasklist is loading" in _page_text(tb):
        assert time.monotonic() < loaded, "The worklist did not load"
        time.sleep(3)
    deadline = time.monotonic() + timeout_s
    while True:
        fusion.search("Search", search)
        fusion.wait_ready()
        tasks = fusion.table("Main Task List")
        if tasks.row_count():
            return tasks.find(search).cells[1]
        assert time.monotonic() < deadline, f"No worklist task for {search!r} after {timeout_s} s"
        time.sleep(20)
        fusion.click_action("Refresh")
        fusion.wait_ready()


# --- Cash Management: bank statements and transfers -------------------------------------------


def create_bank_statement(
    tb,
    fusion,
    bank_account: str,
    statement_id: str,
    date: str,
    amount: str,
    transaction_code: str = "195",
    flow_indicator: str = "Credit",
    sequence_number: str = "1",
) -> list[dict]:
    """Bank Statements and Reconciliation > Create Bank Statement with one line and a closing balance.

    Saves with Save and Close and returns the statement lines as shown before the save.
    """
    fusion.navigate("Cash Management > Bank Statements and Reconciliation")
    fusion.wait_ready()
    fusion.open_task("Create Bank Statement")
    fusion.wait_ready()
    fusion.fill("Bank Account", bank_account)
    fusion.wait_ready()
    fusion.fill("Statement ID", statement_id)
    fusion.fill("Sequence Number", sequence_number)
    fusion.set_date("Period Start Date", date)
    fusion.set_date("Period End Date", date)
    fusion.wait_ready()
    assert not fusion.errors(), f"Header errors: {fusion.errors()}"

    fusion.open_tab("Statement Lines")
    fusion.wait_ready()
    fusion.click_action("Create")
    fusion.wait_ready()
    fusion.set_date("Booking Date", date)
    fusion.set_date("Value Date", date)
    fusion.fill("Transaction Code", transaction_code)
    fusion.wait_ready()
    fusion.select("Flow Indicator", flow_indicator)
    fusion.fill("Amount", amount)
    fusion.wait_ready()
    assert not fusion.errors(), f"Statement line errors: {fusion.errors()}"
    fusion.click_action("OK")
    fusion.wait_ready()
    lines = fusion.table("Statement Lines")
    rows = [lines.record_at(i) for i in range(1, lines.row_count() + 1)]

    fusion.open_tab("Balances")
    fusion.wait_ready()
    balances = fusion.table("Balances")
    closing = [i for i in range(1, balances.row_count() + 1) if balances.record_at(i)["Balance Code"] == "CLBD"]
    assert closing, "No closing booked (CLBD) balance line"
    balances.edit_cell(str(closing[0]), "Amount", amount)
    fusion.wait_ready()
    # The pack treats the save confirmation as a refusal; click the button and read the dialog instead.
    submit(tb, fusion, "Your changes were saved", label="Save and Close", tag=None)
    return rows


def find_bank_statement(tb, fusion, statement_id: str) -> dict:
    """Tasks > Manage Bank Statements: search `statement_id`, expand the bank account row, return its row."""
    fusion.open_task("Manage Bank Statements")
    fusion.wait_ready()
    if tb.web.page(title="*").element(css='[title="Expand Search"]', visible=True).count():
        fusion.click_action("Expand Search")
        fusion.wait_ready()
    fusion.fill("Statement ID", statement_id)
    fusion.click_action("Search")
    fusion.wait_ready()
    fusion.click_action("Expand")
    fusion.wait_ready()
    table = fusion.table("Manage Bank Statements")
    rows = [table.record_at(i) for i in range(1, table.row_count() + 1)]
    match = [r for r in rows if r["Bank Account and Statement ID"] == statement_id]
    assert match, f"Statement {statement_id} not listed: {rows}"
    return {"parent": rows[0]["Bank Account and Statement ID"], **match[0]}


def open_bank_statement(tb, fusion, statement_id: str) -> str:
    """Open the statement link in Manage Bank Statements; return the Statement ID shown; click Done."""
    fusion.table("Manage Bank Statements").click_cell(statement_id, "Bank Account and Statement ID")
    fusion.wait_ready()
    shown = fusion.read("Statement ID")
    fusion.click_action("Done")
    fusion.wait_ready()
    return shown


def create_bank_account_transfer(
    tb,
    fusion,
    from_account: str,
    to_account: str,
    amount: str,
    business_unit: str,
    payment_method: str,
    payment_profile: str,
) -> str:
    """Cash Balances > Create Bank Account Transfer; Submit, answer Yes; return the transfer number."""
    fusion.navigate("Cash Management > Cash Balances")
    fusion.wait_ready()
    fusion.open_task("Create Bank Account Transfer")
    fusion.wait_ready()
    fusion.fill("From Account", from_account)
    fusion.wait_ready()
    fusion.fill("To Account", to_account)
    fusion.wait_ready()
    fusion.fill("Transfer Amount", amount)
    fusion.wait_ready()
    fusion.fill("Payment Method", payment_method)
    fusion.wait_ready()
    fusion.fill("Payment Profile", payment_profile)
    fusion.wait_ready()
    # Business Unit shows disabled at first but is required; it is editable by now.
    fusion.fill("Business Unit", business_unit)
    fusion.wait_ready()
    assert not fusion.errors(), f"Transfer errors: {fusion.errors()}"
    page = tb.web.page(title="*")
    page.button(text="Submit", visible=True).click()
    deadline = time.monotonic() + 60
    dialog = None
    while time.monotonic() < deadline and not dialog:
        time.sleep(2)
        dialog = fusion.dialog()
        assert not fusion.errors(), f"Submit refused: {fusion.errors()}"
    assert dialog and "A bank account transfer will be submitted" in dialog.body_text, dialog
    match = re.search(r"Transfer Number\s*(\d+)", dialog.body_text)
    assert match, dialog.body_text
    page.button(text="Yes", visible=True).click()
    fusion.wait_ready()
    return match.group(1)


def find_bank_account_transfer(tb, fusion, number: str) -> dict:
    """Tasks > Manage Bank Account Transfers: filter Transfer Number = `number`; return its row."""
    fusion.open_task("Manage Bank Account Transfers")
    fusion.wait_ready()
    page = tb.web.page(title="*")
    field = page.element(css='input[id$="colTransferNumber::content"]', visible=True)
    if not field.count():
        fusion.click_action("Query By Example")
        fusion.wait_ready()
    field.input(number, then="ENTER")
    fusion.wait_ready()
    table = fusion.table("Manage Bank Account Transfers")
    rows = [table.record_at(i) for i in range(1, table.row_count() + 1)]
    match = [r for r in rows if r["Transfer Number"] == number]
    assert match, f"Transfer {number} not listed: {rows}"
    return match[0]


# --- PIM: delete groups (never submitted) ----------------------------------------------------


def _open_delete_item_dialog(tb, fusion, item: str) -> None:
    """Manage Items: search `item`, select its row, Actions > Delete; check the Delete Item dialog opened."""
    fusion.navigate("Product Information Management")
    fusion.wait_ready()
    fusion.open_task("Manage Items")
    fusion.wait_ready()
    assert search_pim_items(tb, fusion, item), f"{item} not found in Manage Items"
    results = fusion.table("Item Search Results")
    results.click_cell(str(results.find(item).row), "Organization")  # select the row (not its item link)
    time.sleep(1)
    fusion.click_menu("Actions > Delete")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Delete Item", dialog


def add_item_to_new_delete_group(tb, fusion, item: str, group: str, description: str = "") -> None:
    """Actions > Delete on `item`: Create new delete group `group`, Save and Close. Does NOT submit the delete."""
    _open_delete_item_dialog(tb, fusion, item)
    page = tb.web.page(title="*")
    page.element(css='input[id$=":radio1::content"]', visible=True).click()  # Create new delete group
    fusion.wait_ready()
    fusion.fill("Name", group)
    if description:
        fusion.fill("Description", description)
    fusion.wait_ready()
    assert fusion.read("Name") == group and not fusion.errors(), fusion.errors()
    page.button(text="Save and Close", visible=True).click()
    fusion.wait_ready()
    deadline = time.monotonic() + 60
    while fusion.dialog():
        assert not fusion.errors(), f"Save and Close refused: {fusion.errors()}"
        assert time.monotonic() < deadline, f"Delete Item dialog still open: {fusion.dialog()}"
        time.sleep(2)
    assert not fusion.errors(), fusion.errors()


def find_delete_group(tb, fusion, item: str, group: str) -> list[dict]:
    """Open Actions > Delete on `item`, search the existing delete groups for `group`, then Cancel (nothing saved).

    Returns the Search and Select: Delete Group result rows (Name, Description).
    """
    _open_delete_item_dialog(tb, fusion, item)
    fusion.click_action("Search: Name")
    time.sleep(2)
    tb.web.page(title="*").link(text="Search...", visible=True).click()
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.title == "Search and Select: Delete Group", dialog
    fusion.fill("Name", group)
    fusion.click_action("Search")
    fusion.wait_ready()
    table = fusion.table("Results")
    rows = [table.record_at(i) for i in range(1, table.row_count() + 1)]
    fusion.click_action("Cancel")  # the Search and Select dialog
    fusion.wait_ready()
    tb.web.page(title="*").button(text="Cancel", visible=True).click()  # the Delete Item dialog
    fusion.wait_ready()
    assert not fusion.dialog(), fusion.dialog()
    return rows


def update_pim_item_description(tb, fusion, item: str, description: str, organization: str = "000") -> None:
    """Open `item` from Manage Items, change its Description and Save; check the save raised no errors."""
    open_pim_item(tb, fusion, item, organization)
    fusion.fill("Description", description)
    fusion.wait_ready()
    assert fusion.read("Description") == description, fusion.read("Description")
    fusion.click_action("Save")
    fusion.wait_ready()
    assert not fusion.errors(), fusion.errors()
    dialog = fusion.dialog()
    assert not dialog or not dialog.is_error, dialog


def submit_bank_statement_report(tb, fusion, bank_account: str, from_date: str | None = None) -> str:
    """Bank Statements and Reconciliation > Tasks > Bank Statement Report: Submit; return the process ID."""
    fusion.navigate("Cash Management > Bank Statements and Reconciliation")
    fusion.wait_ready()
    fusion.open_task("Bank Statement Report")
    fusion.wait_ready()
    fusion.fill("Bank Account", bank_account)
    fusion.wait_ready()
    if from_date:
        fusion.set_date("From Statement End Date", from_date)
        fusion.wait_ready()
    assert fusion.read("Bank Account") == bank_account and not fusion.errors(), fusion.errors()
    tb.web.page(title="*").button(text="Submit", visible=True).click()
    deadline = time.monotonic() + 60
    dialog = None
    while not dialog:
        assert time.monotonic() < deadline, f"No confirmation within 60 s of Submit: {fusion.errors()}"
        time.sleep(2)
        dialog = fusion.dialog()
    match = re.search(r"Process (\d+) was submitted", dialog.body_text)
    assert match, dialog.body_text
    fusion.confirm_dialog("OK")
    fusion.wait_ready()
    return match.group(1)


def wait_for_scheduled_process(tb, fusion, process_id: str, timeout_s: int = 600) -> dict:
    """Tools > Scheduled Processes: search Process ID, refresh until it ends; return its row (left selected)."""
    fusion.go_home()
    fusion.wait_ready()
    fusion.navigate("Tools > Scheduled Processes")
    fusion.wait_ready()
    if tb.web.page(title="*").element(css='[title="Expand Search"]', visible=True).count():
        fusion.click_action("Expand Search")
        fusion.wait_ready()
    fusion.fill("Process ID", process_id)
    fusion.click_action("Search")
    fusion.wait_ready()
    deadline = time.monotonic() + timeout_s
    while True:
        table = fusion.table("List of Processes Meeting Search Criteria")
        rows = [table.record_at(i) for i in range(1, table.row_count() + 1)]
        row = next((r for r in rows if r.get("Process ID") == process_id), None)
        if row and row.get("Status") in ("Succeeded", "Error", "Warning", "Canceled"):
            table.click_cell(process_id, "Status")  # show Process Details
            fusion.wait_ready()
            return row
        assert time.monotonic() < deadline, f"Process {process_id} did not finish: {row}"
        time.sleep(15)
        fusion.click_action("Refresh")
        fusion.wait_ready()


def scheduled_process_details(tb, process_id: str) -> dict:
    """Read the Process Details pane of the selected process: its text, and its log and output file links."""
    page = tb.web.page(title="*")
    deadline = time.monotonic() + 30
    text = ""
    while time.monotonic() < deadline and process_id not in text:
        time.sleep(2)
        text = page.javascript(
            "const t = document.body.innerText.replace(/\\s+/g, ' '); const i = t.indexOf('Process Details');"
            "return i < 0 ? '' : t.slice(i, i + 1500)")
    log = text.split("Log Attachment", 1)[1].split("Output", 1)[0].strip() if "Log Attachment" in text else ""
    output = text.split("Output", 1)[1].split("Parameters", 1)[0].strip() if "Output" in text else ""
    return {"text": text, "log": log, "output": output}


# --- Sales products (Sales > Products) --------------------------------------------------------


def create_sales_product(tb, fusion, name: str, description: str, product_type: str = "Goods", uom: str = "ALB") -> str:
    """Sales > Products > Create Product; Save and Continue, then Save and Close; return the product number."""
    fusion.navigate("Sales > Products")
    fusion.wait_ready()
    fusion.click_action("Create Product")
    fusion.wait_ready()
    number = fusion.read("Product Number")  # defaulted from the pod's sequence
    assert number, "Product Number did not default"
    fusion.fill("Name", name)
    fusion.fill("Description", description)
    fusion.select("Sales Product Type", product_type)
    fusion.fill("Default UOM", uom)
    fusion.wait_ready()
    for label, value in [("Name", name), ("Sales Product Type", product_type), ("Default UOM", uom)]:
        assert fusion.read(label) == value, (label, fusion.read(label))
    assert not fusion.errors(), fusion.errors()
    fusion.confirm_dialog("Save and Continue")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and dialog.body_text.startswith(f"Edit Product: {number}"), dialog
    fusion.confirm_dialog("Save and Close")
    fusion.wait_ready()
    assert not fusion.dialog() and not fusion.errors(), fusion.dialog() or fusion.errors()
    return number


def find_sales_products(tb, fusion, product_number: str) -> list[dict]:
    """Products page: Find by product number (the only search field here); return the Products rows."""
    tb.web.page(title="*").element(css='input[id$=":srchit::content"]', visible=True).input(product_number, then="ENTER")
    fusion.wait_ready()
    deadline = time.monotonic() + 30
    while True:
        table = fusion.table("Products")
        rows = [table.record_at(i) for i in range(1, table.row_count() + 1)]
        if rows or time.monotonic() > deadline:
            return rows
        time.sleep(2)
