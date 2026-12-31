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
    )
}
DEFAULT_USERS.update(
    {
        "CASH_MANAGER": "PHILIP.CAWLEY",  # alternate: TAD.BAILEY
        "CONTRACT_MANAGER": "CALVIN.ROTH",  # Procurement Manager; alternate: LAURA.PETROVA
        "CONTRACT_APPROVER": "KYLE.HUTCHINS",  # contract approvals are routed to him
        "REQUISITION_APPROVER": "TIFFANY.IRVING",  # requisitions over the limit are routed to her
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


def sign_in(tb, role: str) -> OracleFusion:
    """Open Fusion and sign in as the test user for `role` (e.g. "Buyer")."""
    with tb.group(f"Sign in as {role}"):
        tb.open(app_url(), timeout=90000)
        fusion = OracleFusion(tb)
        fusion.login(user_for(role), password_for(role))
        fusion.wait_ready()
        return fusion



def sign_out(tb, fusion) -> None:
    """Sign out from the Settings and Actions (user) menu and wait for the sign-in page."""
    with tb.group("Sign out"):
        fusion.go_home()
        fusion.wait_ready()
        page = tb.web.page(title="*")
        page.link(id="*_UIScmil3u", tag="A", visible=True).click()  # Settings and Actions
        page.link(text="Sign Out", tag="A", visible=True).click()
        deadline = time.monotonic() + 60
        while "/ui/v1/signin" not in page.url():
            assert time.monotonic() < deadline, f"Not signed out: {page.url()}"
            time.sleep(1)


def switch_user(tb, fusion, role: str) -> OracleFusion:
    """Sign out and sign in again as the test user for `role`."""
    sign_out(tb, fusion)
    return sign_in(tb, role)



def approve_in_worklist(tb, fusion, search: str, timeout_s: int | None = None) -> str:
    """Approve the signed-in user's worklist task that matches `search`; return its title.

    Opens Worklist, searches until the task is assigned (repeating, as the
    notification can take a while), opens it (a new tab), clicks Approve and
    Submit, and checks that the task has left the Assigned list.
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
    fusion.click_action("Approve")
    fusion.wait_ready()
    dialog = fusion.dialog()
    assert dialog and "Approve" in dialog.body_text, dialog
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


def submit(tb, fusion, expected: str | tuple[str, ...], label: str = "Submit") -> bool:
    """Click Submit (or `label`) and check the confirmation contains `expected`, then close it.

    `expected` can be a tuple of texts, any one of which must be in the confirmation.

    Returns False when the pod's CDN (Akamai) refused the page refresh that
    follows the save ("A connection to the server has failed. (status=403)").
    Fusion has saved and submitted the document by then but shows no
    confirmation; this reloads Fusion and the caller must check the outcome.
    """
    guard_native_alerts(tb)
    tb.web.page(title="*").button(text=label, tag="A", visible=True).click()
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
            fusion.confirm_dialog("OK")
            fusion.wait_ready()
            return True
        if any("status=403" in a for a in alerts):
            print(f"The CDN refused the refresh after {label}; checking the result in the next step:", alerts)
            # The refused request leaves the page busy; load Fusion afresh.
            fusion.go_home()
            fusion.wait_ready()
            return False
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


# Purchase orders (Procurement > Purchase Orders)


def search_order(fusion, po_number: str, supplier: str | None = None) -> dict:
    """Search Manage Orders for an order and return its result row."""
    fusion.navigate("Procurement > Purchase Orders")
    fusion.open_task("Manage Orders")
    fusion.wait_ready()
    fusion.expand_section("Search")
    fusion.fill("Order", po_number)
    if supplier:
        fusion.select_lov("Supplier", supplier)
    fusion.click_action("Search > Search")
    fusion.wait_ready()
    row = fusion.table("Headers: Search Results").row_where({"Order": po_number}).values
    if supplier:
        assert row["Supplier"] == supplier, row
    return row


def open_order(fusion, po_number: str) -> None:
    """Open an order from the Manage Orders results."""
    fusion.table("Headers: Search Results").click_cell(po_number, "Order")
    fusion.wait_ready()
    assert fusion.page_title().startswith(f"Purchase Order: {po_number}"), fusion.page_title()


def create_order(fusion, supplier: str, line: dict) -> str:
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
